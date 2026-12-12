//! The upload worker: every few seconds, for every profile, its queue (Send to, scans) and its watched folder go up
//! to that profile's Docs with that profile's token – never another one's. Offline: the files stay where they are
//! (the folder and the queue are the offline queue) and are tried again later, with a growing pause.

use crate::api::{Failure, Outcome};
use crate::config::REFUSED_DIR;
use crate::spool::Spool;
use crate::watch::{self, Watcher};
use serde::Serialize;
use std::collections::HashMap;
use std::path::{Path, PathBuf};
use std::time::{Duration, Instant};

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
}

pub struct Worker {
    data_dir: PathBuf,
    watchers: HashMap<String, Watcher>,
    retry_at: HashMap<String, (Instant, Duration)>,
    pub status: HashMap<String, Status>,
}

const MIN_WAIT: Duration = Duration::from_secs(5);
const MAX_WAIT: Duration = Duration::from_secs(300);

impl Worker {
    pub fn new(data_dir: PathBuf) -> Worker {
        Worker { data_dir, watchers: HashMap::new(), retry_at: HashMap::new(), status: HashMap::new() }
    }

    pub fn spool(&self, profile: &str) -> Spool {
        Spool::new(self.data_dir.join("queue").join(crate::config::safe_id(profile)))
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
        self.status.retain(|k, _| ids.contains(k));
        self.retry_at.retain(|k, _| ids.contains(k));
    }

    pub fn tick(&mut self, targets: &[Target], up: &dyn Uploader) {
        let ids: Vec<String> = targets.iter().map(|t| t.id.clone()).collect();
        self.retain(&ids);
        for t in targets {
            self.run_profile(t, up);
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
        let mut status = self.status.remove(&t.id).unwrap_or_default();
        status.waiting = items.len();
        let mut sent = 0;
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
                match up.upload(server, t.token.as_deref(), path, name, tags) {
                    Ok(outcome) => {
                        let refused = matches!(outcome, Outcome::Refused(_));
                        let moved = if *queued {
                            if refused {
                                spool.refuse(path, &self.refused_dir(t)).map(|_| ())
                            } else {
                                {
                                    spool.done(path);
                                    Ok(())
                                }
                            }
                        } else {
                            let folder = t.folder.as_deref().unwrap();
                            watch::move_into(folder, path, if refused { REFUSED_DIR } else { &t.sent_dir }).map(|_| ())
                        };
                        if let Outcome::Refused(why) = outcome {
                            status.refused += 1;
                            status.error = Some(format!("{name}: {why}"));
                        } else {
                            status.sent += 1;
                            sent += 1;
                            status.last = Some(name.clone());
                        }
                        if let Err(e) = moved {
                            status.error = Some(format!("{name}: {e}"));
                        }
                        status.waiting = status.waiting.saturating_sub(1);
                        status.state = "ok".into();
                        self.retry_at.remove(&t.id);
                    }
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
        self.status.insert(t.id.clone(), status);
        sent
    }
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
        let w = Worker::new(dir.join("data"));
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
        assert_eq!(w.status["anna"].sent, 1);
        assert_eq!(w.status["ben"].sent, 2);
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
        assert_eq!(w.status["anna"].state, "not_connected");
        assert_eq!(w.status["anna"].waiting, 1);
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
        assert_eq!(w.status["anna"].state, "offline");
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
        assert_eq!((w.status["anna"].sent, w.status["anna"].refused), (1, 2));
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
        assert_eq!(w.status["anna"].state, "not_connected");
        assert!(anna.folder.unwrap().join("wait.pdf").exists());
        fs::remove_dir_all(dir).unwrap();
    }
}
