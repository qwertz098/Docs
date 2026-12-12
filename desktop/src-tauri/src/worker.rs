//! The upload worker: every few seconds, for every profile, its queue (Send to, scans) and its watched folder go up
//! to that profile's Docs with that profile's token – never another one's. Offline: the files stay where they are
//! (the folder and the queue are the offline queue) and are tried again later, with a growing pause.
//!
//! Fourth review: the worker runs on its own thread and owns its state; only the status is shared, behind its own
//! short lock, so the window and the tray never wait for an upload (D6). A file that cannot be read is skipped and
//! shown, the others go on (D3b). A file that went up but could not be moved is remembered by its checksum and not
//! uploaded again, only the move is tried again (D3c). A watched file that changed while it went up stays where it is
//! and goes up again once it is stable (it is never moved to "sent" unsent).

use crate::api::{Failure, Outcome};
use crate::config::REFUSED_DIR;
use crate::spool::Spool;
use crate::watch::{self, Watcher};
use serde::Serialize;
use sha2::{Digest, Sha256};
use std::collections::HashMap;
use std::io::Read;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant, SystemTime};

pub trait Uploader {
    fn upload(&self, server: &str, token: Option<&str>, path: &Path, name: &str, tags: &[String]) -> Result<Outcome, Failure>;
}

impl Uploader for crate::api::Client {
    fn upload(&self, server: &str, token: Option<&str>, path: &Path, name: &str, tags: &[String]) -> Result<Outcome, Failure> {
        crate::api::Client::upload(self, server, token, path, name, tags)
    }
}

/// What the worker needs of one profile for one round.
#[derive(Clone, Debug)]
pub struct Target {
    pub id: String,
    /// None: not reachable yet (the own Docs is still starting).
    pub server: Option<String>,
    pub token: Option<String>,
    /// Docs without sign-in: no token needed.
    pub open: bool,
    pub folder: Option<PathBuf>,
    pub sent_dir: String,
    pub paused: bool,
}

#[derive(Serialize, Clone, Debug, Default, PartialEq)]
pub struct Status {
    /// ok | offline | not_connected | starting
    pub state: String,
    pub waiting: usize,
    pub sent: u64,
    pub refused: u64,
    pub last: Option<String>,
    pub error: Option<String>,
    /// Files skipped in the last round because they cannot be read (name: why).
    pub skipped: Vec<String>,
}

/// The status of every profile, shared with the window and the tray.
pub type Statuses = Arc<Mutex<HashMap<String, Status>>>;

/// The queue folder of a profile (Send to, scans): <data>/queue/<profile>.
pub fn queue_dir(data_dir: &Path, profile: &str) -> PathBuf {
    data_dir.join("queue").join(crate::config::safe_id(profile))
}

pub fn spool_for(data_dir: &Path, profile: &str) -> Spool {
    Spool::new(queue_dir(data_dir, profile))
}

/// Size, time and SHA-256 of a file: equal before and after an upload means it did not change meanwhile.
#[derive(Clone, Debug, PartialEq)]
pub struct Fingerprint {
    pub size: u64,
    pub modified: Option<SystemTime>,
    pub sha256: String,
}

pub fn fingerprint(path: &Path) -> std::io::Result<Fingerprint> {
    let mut f = std::fs::File::open(path)?;
    let meta = f.metadata()?;
    let mut h = Sha256::new();
    let mut buf = vec![0u8; 64 * 1024];
    loop {
        let n = f.read(&mut buf)?;
        if n == 0 {
            break;
        }
        h.update(&buf[..n]);
    }
    let sha256 = h.finalize().iter().map(|b| format!("{b:02x}")).collect();
    Ok(Fingerprint { size: meta.len(), modified: meta.modified().ok(), sha256 })
}

pub struct Worker {
    data_dir: PathBuf,
    watchers: HashMap<String, Watcher>,
    retry_at: HashMap<String, (Instant, Duration)>,
    /// Files Docs has, whose move (to "sent", out of the queue) failed: path → checksum. Not uploaded again while
    /// the content is the same.
    uploaded: HashMap<PathBuf, String>,
    status: Statuses,
}

const MIN_WAIT: Duration = Duration::from_secs(5);
const MAX_WAIT: Duration = Duration::from_secs(300);

impl Worker {
    pub fn new(data_dir: PathBuf, status: Statuses) -> Worker {
        Worker { data_dir, watchers: HashMap::new(), retry_at: HashMap::new(), uploaded: HashMap::new(), status }
    }

    pub fn spool(&self, profile: &str) -> Spool {
        spool_for(&self.data_dir, profile)
    }

    /// A copy of a profile's status (tests, the tray).
    pub fn status_of(&self, profile: &str) -> Status {
        self.status.lock().unwrap().get(profile).cloned().unwrap_or_default()
    }

    fn refused_dir(&self, t: &Target) -> PathBuf {
        match &t.folder {
            Some(f) => f.join(REFUSED_DIR),
            None => self.data_dir.join("refused").join(crate::config::safe_id(&t.id)),
        }
    }

    /// Forget profiles that are gone.
    pub fn retain(&mut self, ids: &[String]) {
        self.watchers.retain(|k, _| ids.contains(k));
        self.status.lock().unwrap().retain(|k, _| ids.contains(k));
        self.retry_at.retain(|k, _| ids.contains(k));
    }

    pub fn tick(&mut self, targets: &[Target], up: &dyn Uploader) {
        let ids: Vec<String> = targets.iter().map(|t| t.id.clone()).collect();
        self.retain(&ids);
        for t in targets {
            self.run_profile(t, up);
        }
    }

    fn publish(&self, id: &str, status: &Status) {
        self.status.lock().unwrap().insert(id.to_string(), status.clone());
    }

    /// Moves a file Docs has (or refused) out of the way; Err: it stays (and is remembered, see `uploaded`).
    fn put_away(&self, t: &Target, spool: &Spool, path: &Path, queued: bool, refused: bool) -> std::io::Result<()> {
        if queued {
            if refused {
                spool.refuse(path, &self.refused_dir(t)).map(|_| ())
            } else {
                spool.done(path)
            }
        } else {
            let folder = t.folder.as_deref().ok_or_else(|| std::io::Error::other("no folder"))?;
            watch::move_into(folder, path, if refused { REFUSED_DIR } else { &t.sent_dir }).map(|_| ())
        }
    }

    /// One round for one profile; returns how many files went up.
    pub fn run_profile(&mut self, t: &Target, up: &dyn Uploader) -> usize {
        let spool = self.spool(&t.id);
        let mut items: Vec<(PathBuf, String, Vec<String>, bool)> = spool
            .pending()
            .into_iter()
            .map(|p| {
                let name = Spool::original_name(&p);
                (p, name, Vec::new(), true)
            })
            .collect();
        let watcher = self.watchers.entry(t.id.clone()).or_default();
        if let (Some(folder), false) = (&t.folder, t.paused) {
            for c in watcher.ready(folder, &t.sent_dir) {
                let name = c.path.file_name().map(|n| n.to_string_lossy().to_string()).unwrap_or_default();
                items.push((c.path, name, c.tags, false));
            }
        }
        let mut status = self.status_of(&t.id);
        status.waiting = items.len();
        status.skipped.clear();
        let mut sent = 0;
        // no lock is held here: uploads and moves run while the window reads the last published status
        (|| {
            let Some(server) = &t.server else {
                status.state = "starting".into();
                return;
            };
            if t.token.is_none() && !t.open {
                status.state = "not_connected".into();
                return;
            }
            if items.is_empty() {
                if status.state != "offline" {
                    status.state = "ok".into();
                }
                return;
            }
            if let Some((at, _)) = self.retry_at.get(&t.id) {
                if Instant::now() < *at {
                    return;
                }
            }
            for (path, name, tags, queued) in &items {
                let before = match fingerprint(path) {
                    Ok(f) => f,
                    Err(e) => {
                        status.skipped.push(format!("{name}: {e}"));
                        continue;
                    }
                };
                // Docs has it already, only the move failed before: try the move again, never a second upload
                if self.uploaded.get(path) == Some(&before.sha256) {
                    match self.put_away(t, &spool, path, *queued, false) {
                        Ok(()) => {
                            self.uploaded.remove(path);
                            status.waiting = status.waiting.saturating_sub(1);
                        }
                        Err(e) => status.error = Some(format!("{name}: {e}")),
                    }
                    continue;
                }
                match up.upload(server, t.token.as_deref(), path, name, tags) {
                    Ok(outcome) => {
                        let refused = matches!(outcome, Outcome::Refused(_));
                        if let Outcome::Refused(why) = &outcome {
                            status.refused += 1;
                            status.error = Some(format!("{name}: {why}"));
                        } else {
                            status.sent += 1;
                            sent += 1;
                            status.last = Some(name.clone());
                        }
                        status.state = "ok".into();
                        self.retry_at.remove(&t.id);
                        // a watched file written to while it went up: Docs got a version that may be incomplete; the
                        // file stays and goes up again once it is stable
                        if !*queued && fingerprint(path).ok().as_ref() != Some(&before) {
                            status.error = Some(format!("{name}: changed while it was sent; it goes up again"));
                            continue;
                        }
                        match self.put_away(t, &spool, path, *queued, refused) {
                            Ok(()) => {
                                self.uploaded.remove(path);
                                status.waiting = status.waiting.saturating_sub(1);
                            }
                            Err(e) => {
                                if !refused {
                                    self.uploaded.insert(path.clone(), before.sha256.clone());
                                }
                                status.error = Some(format!("{name}: {e}"));
                            }
                        }
                    }
                    Err(Failure::Unreadable(why)) => status.skipped.push(format!("{name}: {why}")),
                    Err(Failure::NotConnected) => {
                        status.state = "not_connected".into();
                        return;
                    }
                    Err(Failure::Offline(why)) => {
                        let wait = self.retry_at.get(&t.id).map(|(_, w)| (*w * 2).min(MAX_WAIT)).unwrap_or(MIN_WAIT);
                        self.retry_at.insert(t.id.clone(), (Instant::now() + wait, wait));
                        status.state = "offline".into();
                        status.error = Some(why);
                        return;
                    }
                }
            }
        })();
        if let Some(s) = status.skipped.first() {
            if status.error.is_none() {
                status.error = Some(s.clone());
            }
        }
        self.uploaded.retain(|p, _| p.exists());
        self.publish(&t.id, &status);
        sent
    }
}

/// Removing a profile (fourth review D7): its queue (files not sent yet), its refused queue files and its browser data
/// (cookies, sign-in) go with it. The watched folder is the person's own and stays.
pub fn remove_profile_data(data_dir: &Path, profile: &str) -> std::io::Result<()> {
    let id = crate::config::safe_id(profile);
    if id.is_empty() {
        return Ok(());
    }
    for dir in [queue_dir(data_dir, profile), data_dir.join("refused").join(&id), data_dir.join("webview").join(&id)] {
        match std::fs::remove_dir_all(&dir) {
            Ok(()) => {}
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => {}
            Err(e) => return Err(e),
        }
    }
    Ok(())
}

#[cfg(test)]
#[allow(clippy::type_complexity, clippy::cloned_ref_to_slice_refs)]
mod tests {
    use super::*;
    use crate::config::random_hex;
    use std::cell::RefCell;
    use std::fs;

    /// Records every upload with the token it was sent with; answers by a rule.
    struct Recorder {
        calls: RefCell<Vec<(String, Option<String>, String, Vec<String>)>>,
        answer: Box<dyn Fn(&str) -> Result<Outcome, Failure>>,
    }

    impl Recorder {
        fn ok() -> Recorder {
            Recorder { calls: RefCell::new(vec![]), answer: Box::new(|_| Ok(Outcome::Stored)) }
        }
    }

    impl Uploader for Recorder {
        fn upload(&self, server: &str, token: Option<&str>, _p: &Path, name: &str, tags: &[String]) -> Result<Outcome, Failure> {
            self.calls.borrow_mut().push((server.into(), token.map(String::from), name.into(), tags.to_vec()));
            (self.answer)(name)
        }
    }

    fn setup() -> (PathBuf, Worker, Target, Target) {
        let dir = std::env::temp_dir().join(format!("docs-worker-{}", random_hex(6)));
        let (fa, fb) = (dir.join("Docs/Anna"), dir.join("Docs/Ben"));
        fs::create_dir_all(fa.join("Rechnungen")).unwrap();
        fs::create_dir_all(&fb).unwrap();
        let target = |id: &str, folder: PathBuf, token: &str| Target {
            id: id.into(),
            server: Some("https://docs.example".into()),
            token: Some(token.into()),
            open: false,
            folder: Some(folder),
            sent_dir: "Gesendet".into(),
            paused: false,
        };
        let w = Worker::new(dir.join("data"), Statuses::default());
        (dir.clone(), w, target("anna", fa, "dsk_anna"), target("ben", fb, "dsk_ben"))
    }

    fn two_rounds(w: &mut Worker, ts: &[Target], up: &dyn Uploader) {
        w.tick(ts, up); // first look: files not yet stable
        w.tick(ts, up);
    }

    #[test]
    fn a_file_in_annas_folder_never_goes_up_with_bens_token() {
        let (dir, mut w, anna, ben) = setup();
        let fa = anna.folder.clone().unwrap();
        let fb = ben.folder.clone().unwrap();
        fs::write(fa.join("Rechnungen/strom.pdf"), b"%PDF anna").unwrap();
        fs::write(fb.join("brief.pdf"), b"%PDF ben").unwrap();
        w.spool("ben").add_bytes("scan.pdf", b"%PDF scan of ben").unwrap();
        let up = Recorder::ok();
        two_rounds(&mut w, &[anna.clone(), ben.clone()], &up);
        let calls = up.calls.borrow();
        assert_eq!(calls.len(), 3);
        for (_, token, name, tags) in calls.iter() {
            match name.as_str() {
                "strom.pdf" => {
                    assert_eq!(token.as_deref(), Some("dsk_anna"));
                    assert_eq!(tags, &vec!["Rechnungen".to_string()]);
                }
                "brief.pdf" | "scan.pdf" => assert_eq!(token.as_deref(), Some("dsk_ben")),
                other => panic!("unexpected {other}"),
            }
        }
        assert!(fa.join("Gesendet/Rechnungen/strom.pdf").exists());
        assert!(fb.join("Gesendet/brief.pdf").exists());
        assert!(w.spool("ben").pending().is_empty());
        assert_eq!(w.status_of("anna").sent, 1);
        assert_eq!(w.status_of("ben").sent, 2);
        fs::remove_dir_all(dir).unwrap();
    }

    #[test]
    fn a_profile_without_token_uploads_nothing_even_if_another_has_one() {
        let (dir, mut w, mut anna, ben) = setup();
        anna.token = None;
        fs::write(anna.folder.as_ref().unwrap().join("x.pdf"), b"%PDF").unwrap();
        let up = Recorder::ok();
        two_rounds(&mut w, &[anna.clone(), ben], &up);
        assert!(up.calls.borrow().is_empty());
        assert_eq!(w.status_of("anna").state, "not_connected");
        assert_eq!(w.status_of("anna").waiting, 1);
        assert!(anna.folder.unwrap().join("x.pdf").exists());
        fs::remove_dir_all(dir).unwrap();
    }

    #[test]
    fn offline_keeps_files_and_waits_longer_each_time() {
        let (dir, mut w, anna, _) = setup();
        let f = anna.folder.clone().unwrap();
        fs::write(f.join("a.pdf"), b"%PDF a").unwrap();
        let up = Recorder { calls: RefCell::new(vec![]), answer: Box::new(|_| Err(Failure::Offline("no route".into()))) };
        two_rounds(&mut w, &[anna.clone()], &up);
        assert_eq!(w.status_of("anna").state, "offline");
        assert!(f.join("a.pdf").exists());
        w.tick(&[anna.clone()], &up); // within the pause: not tried again
        assert_eq!(up.calls.borrow().len(), 1);
        let (_, wait) = w.retry_at["anna"];
        assert_eq!(wait, MIN_WAIT);
        fs::remove_dir_all(dir).unwrap();
    }

    #[test]
    fn refused_and_duplicate_files() {
        let (dir, mut w, anna, _) = setup();
        let f = anna.folder.clone().unwrap();
        fs::write(f.join("virus.exe"), b"MZ").unwrap();
        fs::write(f.join("again.pdf"), b"%PDF").unwrap();
        w.spool("anna").add_bytes("bad.bin", b"x").unwrap();
        let up = Recorder {
            calls: RefCell::new(vec![]),
            answer: Box::new(|n| if n == "again.pdf" { Ok(Outcome::Duplicate) } else { Ok(Outcome::Refused("type".into())) }),
        };
        two_rounds(&mut w, &[anna.clone()], &up);
        assert!(f.join("Docs-abgelehnt/virus.exe").exists());
        assert!(f.join("Docs-abgelehnt/bad.bin").exists()); // a refused queued file lands next to the others
        assert!(f.join("Gesendet/again.pdf").exists());
        assert_eq!((w.status_of("anna").sent, w.status_of("anna").refused), (1, 2));
        fs::remove_dir_all(dir).unwrap();
    }

    #[test]
    fn paused_folder_but_queue_goes_on_and_revoked_token_stops() {
        let (dir, mut w, mut anna, _) = setup();
        anna.paused = true;
        fs::write(anna.folder.as_ref().unwrap().join("wait.pdf"), b"%PDF").unwrap();
        w.spool("anna").add_bytes("send.pdf", b"%PDF").unwrap();
        let up = Recorder::ok();
        two_rounds(&mut w, &[anna.clone()], &up);
        assert_eq!(up.calls.borrow().iter().map(|c| c.2.clone()).collect::<Vec<_>>(), vec!["send.pdf".to_string()]);
        anna.paused = false;
        let up = Recorder { calls: RefCell::new(vec![]), answer: Box::new(|_| Err(Failure::NotConnected)) };
        two_rounds(&mut w, &[anna.clone()], &up);
        assert_eq!(w.status_of("anna").state, "not_connected");
        assert!(anna.folder.unwrap().join("wait.pdf").exists());
        fs::remove_dir_all(dir).unwrap();
    }
}

#[cfg(test)]
#[allow(clippy::type_complexity, clippy::cloned_ref_to_slice_refs)]
mod review4 {
    use super::*;
    use crate::config::random_hex;
    use std::cell::RefCell;
    use std::fs;

    fn target(dir: &Path) -> Target {
        Target {
            id: "anna".into(),
            server: Some("https://docs.example".into()),
            token: Some("dsk_anna".into()),
            open: false,
            folder: Some(dir.join("Docs/Anna")),
            sent_dir: "Gesendet".into(),
            paused: false,
        }
    }

    fn setup() -> (PathBuf, Worker, Target) {
        let dir = std::env::temp_dir().join(format!("docs-w4-{}", random_hex(6)));
        fs::create_dir_all(dir.join("Docs/Anna")).unwrap();
        let w = Worker::new(dir.join("data"), Statuses::default());
        let t = target(&dir);
        (dir, w, t)
    }

    /// Answers by file name and may change the file while "uploading" it.
    struct Fake {
        calls: RefCell<Vec<String>>,
        answer: Box<dyn Fn(&Path, &str) -> Result<Outcome, Failure>>,
    }

    impl Uploader for Fake {
        fn upload(&self, _s: &str, _t: Option<&str>, path: &Path, name: &str, _tags: &[String]) -> Result<Outcome, Failure> {
            self.calls.borrow_mut().push(name.into());
            (self.answer)(path, name)
        }
    }

    #[test]
    fn a_file_that_cannot_be_read_is_skipped_and_the_others_go_on() {
        let (dir, mut w, t) = setup();
        let f = t.folder.clone().unwrap();
        for n in ["a.pdf", "locked.pdf", "c.pdf"] {
            fs::write(f.join(n), format!("%PDF {n}")).unwrap();
        }
        let up = Fake {
            calls: RefCell::new(vec![]),
            answer: Box::new(|_, n| {
                if n == "locked.pdf" {
                    Err(Failure::Unreadable("in use by another program".into()))
                } else {
                    Ok(Outcome::Stored)
                }
            }),
        };
        w.tick(&[t.clone()], &up);
        w.tick(&[t.clone()], &up);
        assert_eq!(*up.calls.borrow(), vec!["a.pdf".to_string(), "c.pdf".into(), "locked.pdf".into()]);
        let st = w.status_of("anna");
        assert_eq!(st.state, "ok"); // not "offline": nothing behind it waits
        assert_eq!(st.sent, 2);
        assert_eq!(st.skipped, vec!["locked.pdf: in use by another program".to_string()]);
        assert!(f.join("Gesendet/a.pdf").exists() && f.join("Gesendet/c.pdf").exists());
        assert!(f.join("locked.pdf").exists());
        assert!(w.retry_at.is_empty());
        fs::remove_dir_all(dir).unwrap();
    }

    #[cfg(unix)]
    #[test]
    fn no_second_upload_when_only_the_move_failed() {
        let (dir, mut w, t) = setup();
        let f = t.folder.clone().unwrap();
        fs::create_dir_all(f.join("A")).unwrap();
        fs::write(f.join("A/x.pdf"), b"%PDF x").unwrap();
        // "Gesendet" cannot be made (a dangling link in its place): the move fails
        std::os::unix::fs::symlink(dir.join("nowhere"), f.join("Gesendet")).unwrap();
        let up = Fake { calls: RefCell::new(vec![]), answer: Box::new(|_, _| Ok(Outcome::Stored)) };
        for _ in 0..5 {
            w.tick(&[t.clone()], &up);
        }
        assert_eq!(up.calls.borrow().len(), 1, "uploaded once, not every round");
        assert!(w.status_of("anna").error.is_some());
        assert!(f.join("A/x.pdf").exists());
        // the way is free again: only the move happens
        fs::remove_file(f.join("Gesendet")).unwrap();
        w.tick(&[t.clone()], &up);
        assert_eq!(up.calls.borrow().len(), 1);
        assert!(f.join("Gesendet/A/x.pdf").exists());
        // a changed file of the same name is a new file: it goes up
        fs::write(f.join("A/x.pdf"), b"%PDF x, second version").unwrap();
        w.tick(&[t.clone()], &up);
        w.tick(&[t.clone()], &up);
        assert_eq!(up.calls.borrow().len(), 2);
        fs::remove_dir_all(dir).unwrap();
    }

    #[test]
    fn a_file_changed_while_it_went_up_is_not_moved_to_sent() {
        let (dir, mut w, t) = setup();
        let f = t.folder.clone().unwrap();
        fs::write(f.join("scan.pdf"), b"%PDF page 1").unwrap();
        let first = std::cell::Cell::new(true);
        let up = Fake {
            calls: RefCell::new(vec![]),
            answer: Box::new(move |p, _| {
                if first.replace(false) {
                    fs::write(p, b"%PDF page 1, page 2 (the scanner was still writing)").unwrap();
                }
                Ok(Outcome::Stored)
            }),
        };
        w.tick(&[t.clone()], &up);
        w.tick(&[t.clone()], &up);
        assert_eq!(up.calls.borrow().len(), 1);
        assert!(f.join("scan.pdf").exists() && !f.join("Gesendet/scan.pdf").exists());
        assert!(w.status_of("anna").error.unwrap().contains("changed"));
        // stable again: it goes up once more and is moved
        w.tick(&[t.clone()], &up);
        w.tick(&[t.clone()], &up);
        assert_eq!(up.calls.borrow().len(), 2);
        assert_eq!(fs::read(f.join("Gesendet/scan.pdf")).unwrap(), b"%PDF page 1, page 2 (the scanner was still writing)");
        fs::remove_dir_all(dir).unwrap();
    }

    #[test]
    fn removing_a_profile_removes_its_queue_and_browser_data_only() {
        let (dir, w, t) = setup();
        let data = dir.join("data");
        w.spool("anna").add_bytes("waiting.pdf", b"%PDF").unwrap();
        w.spool("ben").add_bytes("bens.pdf", b"%PDF").unwrap();
        fs::create_dir_all(data.join("webview/anna/Cookies")).unwrap();
        fs::create_dir_all(data.join("webview/ben")).unwrap();
        fs::create_dir_all(data.join("refused/anna")).unwrap();
        fs::write(t.folder.as_ref().unwrap().join("mine.pdf"), b"%PDF").unwrap();
        remove_profile_data(&data, "anna").unwrap();
        assert!(!queue_dir(&data, "anna").exists());
        assert!(!data.join("webview/anna").exists() && !data.join("refused/anna").exists());
        assert!(data.join("webview/ben").exists() && w.spool("ben").pending().len() == 1);
        assert!(t.folder.unwrap().join("mine.pdf").exists()); // the watched folder is the person's own
        remove_profile_data(&data, "anna").unwrap(); // again: nothing left, no error
        remove_profile_data(&data, "../..").unwrap(); // never outside
        assert!(data.exists());
        fs::remove_dir_all(dir).unwrap();
    }
}
