//! The upload worker: every few seconds, for every profile, its queue (Send to, scans) and its watched folders go up
//! to that profile's Docs with that profile's token – never another one's. Offline: the files stay where they are
//! (the folders and the queue are the offline queue) and are tried again later, with a growing pause.
//!
//! Fourth review: the worker runs on its own thread and owns its state; only the status is shared, behind its own
//! short lock, so the window and the tray never wait for an upload (D6). A file that cannot be read is skipped and
//! shown, the others go on (D3b). A file that went up but could not be moved is remembered by its checksum and not
//! uploaded again, only the move is tried again (D3c). A watched file that changed while it went up stays where it is
//! and goes up again once it is stable (it is never moved to "sent" unsent).
//!
//! Watched folders (decision 2026-12-28, folders.rs, sent.rs): a file's SHA-256 is compared with what this profile
//! sent before and, for content it never sent, Docs is asked once per round which it holds already (device.has_files)
//! – those are not sent again. A file that stays in its folder and changes becomes a new version of its document.
//! What happens to a file once Docs has it is the folder's choice: it stays, it moves to "sent", or it is deleted.

use crate::api::{Failure, Outcome, Upload};
use crate::config::REFUSED_DIR;
use crate::folders::{After, WatchedFolder};
use crate::sent::{self, Plan, Store};
use crate::spool::Spool;
use crate::watch::{self, Candidate, Rules, Watcher};
use serde::Serialize;
use sha2::{Digest, Sha256};
use std::collections::HashMap;
use std::io::Read;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

pub trait Uploader {
    fn upload(&self, server: &str, token: Option<&str>, path: &Path, u: &Upload) -> Result<Outcome, Failure>;

    /// Which of these checksums Docs holds already (checksum → document); empty where Docs cannot say.
    fn has_files(&self, _server: &str, _token: Option<&str>, _hashes: &[String]) -> Result<HashMap<String, String>, Failure> {
        Ok(HashMap::new())
    }
}

impl Uploader for crate::api::Client {
    fn upload(&self, server: &str, token: Option<&str>, path: &Path, u: &Upload) -> Result<Outcome, Failure> {
        crate::api::Client::upload(self, server, token, path, u)
    }

    fn has_files(&self, server: &str, token: Option<&str>, hashes: &[String]) -> Result<HashMap<String, String>, Failure> {
        crate::api::Client::has_files(self, server, token, hashes)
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
    pub folders: Vec<WatchedFolder>,
    pub paused: bool,
}

/// The status of one watched folder (the settings window: last look, last file, what went wrong).
#[derive(Serialize, Clone, Debug, Default, PartialEq)]
pub struct FolderStatus {
    /// When the folder was last looked at (Unix seconds).
    pub checked: Option<u64>,
    /// The last file sent from it, and when.
    pub last: Option<String>,
    pub last_at: Option<u64>,
    pub sent: u64,
    /// Files not sent because Docs has their content already (renamed, copied, sent before).
    pub known: u64,
    pub waiting: usize,
    pub error: Option<String>,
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
    /// Per watched folder (its id).
    pub folders: HashMap<String, FolderStatus>,
    /// "Check now" was asked for (folder_check): the next round runs also within a pause.
    #[serde(skip)]
    pub check: bool,
}

/// The status of every profile, shared with the window and the tray.
pub type Statuses = Arc<Mutex<HashMap<String, Status>>>;

/// "Check now" for a profile: the worker's next round (woken by the caller) ignores the pause after Docs did not answer.
pub fn request_check(statuses: &Statuses, profile: &str) {
    statuses.lock().unwrap().entry(profile.to_string()).or_default().check = true;
}

/// A folder was removed from a profile: its status goes.
pub fn forget_folder(statuses: &Statuses, profile: &str, folder: &str) {
    if let Some(s) = statuses.lock().unwrap().get_mut(profile) {
        s.folders.remove(folder);
    }
}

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

fn now_secs() -> u64 {
    SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs()).unwrap_or(0)
}

/// One file of a round: from the queue, or from a watched folder (its index in `Target::folders`).
struct Item {
    path: PathBuf,
    name: String,
    folder: Option<(usize, Candidate)>,
    fp: Option<Fingerprint>,
    plan: Plan,
}

impl Item {
    fn key(&self, t: &Target) -> Option<String> {
        self.folder.as_ref().map(|(i, c)| sent::key(&t.folders[*i].id, &c.rel))
    }
}

/// What a file of a folder goes up with: the folder's tags and values, its sub-folder names as tags or by the folder's
/// levels (like the folder script), and the document it is a new version of.
pub fn upload_of(f: &WatchedFolder, c: &Candidate, name: &str, version_of: Option<String>) -> Upload {
    let opt = |s: &str| (!s.trim().is_empty()).then(|| s.trim().to_string());
    let mut tags = f.tags.clone();
    let (folder, levels) = if f.levels.trim().is_empty() {
        tags.extend(c.tags.iter().cloned());
        (None, None)
    } else {
        ((!c.tags.is_empty()).then(|| c.tags.join("/")), Some(f.levels.clone()))
    };
    Upload {
        name: name.to_string(),
        tags,
        folder,
        levels,
        correspondent: opt(&f.correspondent),
        doctype: opt(&f.doctype),
        fields: f.fields.clone(),
        version_of,
    }
}

pub struct Worker {
    data_dir: PathBuf,
    /// Per profile and folder id.
    watchers: HashMap<(String, String), Watcher>,
    retry_at: HashMap<String, (Instant, Duration)>,
    /// Queued files Docs has, whose move out of the queue failed: path → checksum. Not uploaded again while the
    /// content is the same. (Files of watched folders are remembered in their profile's `sent::Store`.)
    uploaded: HashMap<PathBuf, String>,
    stores: HashMap<String, Store>,
    status: Statuses,
}

const MIN_WAIT: Duration = Duration::from_secs(5);
const MAX_WAIT: Duration = Duration::from_secs(300);

impl Worker {
    pub fn new(data_dir: PathBuf, status: Statuses) -> Worker {
        Worker { data_dir, watchers: HashMap::new(), retry_at: HashMap::new(), uploaded: HashMap::new(), stores: HashMap::new(), status }
    }

    pub fn spool(&self, profile: &str) -> Spool {
        spool_for(&self.data_dir, profile)
    }

    /// A copy of a profile's status (tests, the tray).
    pub fn status_of(&self, profile: &str) -> Status {
        self.status.lock().unwrap().get(profile).cloned().unwrap_or_default()
    }

    /// The status to work on; a "check now" is taken (the shared flag is cleared).
    fn take_status(&self, profile: &str) -> Status {
        let mut all = self.status.lock().unwrap();
        let shared = all.entry(profile.to_string()).or_default();
        let out = shared.clone();
        shared.check = false;
        out
    }

    fn refused_dir(&self, t: &Target) -> PathBuf {
        match t.folders.first() {
            Some(f) => f.path.join(REFUSED_DIR),
            None => self.data_dir.join("refused").join(crate::config::safe_id(&t.id)),
        }
    }

    /// Forget profiles that are gone.
    pub fn retain(&mut self, ids: &[String]) {
        self.watchers.retain(|k, _| ids.contains(&k.0));
        self.status.lock().unwrap().retain(|k, _| ids.contains(k));
        self.retry_at.retain(|k, _| ids.contains(k));
        self.stores.retain(|k, _| ids.contains(k));
    }

    pub fn tick(&mut self, targets: &[Target], up: &dyn Uploader) {
        let ids: Vec<String> = targets.iter().map(|t| t.id.clone()).collect();
        self.retain(&ids);
        for t in targets {
            self.run_profile(t, up);
        }
    }

    fn publish(&self, id: &str, mut status: Status) {
        let mut all = self.status.lock().unwrap();
        status.check = all.get(id).is_some_and(|s| s.check); // asked for meanwhile: the next round
        all.insert(id.to_string(), status);
    }

    /// A file of a folder that Docs has (or refused) leaves as the folder says; Err: it stays (and is remembered).
    fn put_away_folder(f: &WatchedFolder, path: &Path, refused: bool) -> std::io::Result<()> {
        match (f.after, refused) {
            (After::Keep, _) => Ok(()),
            (_, true) => watch::move_into(&f.path, path, REFUSED_DIR).map(|_| ()),
            (After::Move, false) => watch::move_into(&f.path, path, &f.sent_dir).map(|_| ()),
            (After::Delete, false) => match std::fs::remove_file(path) {
                Err(e) if e.kind() != std::io::ErrorKind::NotFound => Err(e),
                _ => Ok(()),
            },
        }
    }

    /// One round for one profile; returns how many files went up.
    pub fn run_profile(&mut self, t: &Target, up: &dyn Uploader) -> usize {
        let spool = self.spool(&t.id);
        let mut status = self.take_status(&t.id);
        if status.check {
            self.retry_at.remove(&t.id);
            status.check = false;
        }
        status.skipped.clear();
        status.folders.retain(|k, _| t.folders.iter().any(|f| &f.id == k));
        let mut store = self.stores.remove(&t.id).unwrap_or_else(|| Store::open(&self.data_dir, &t.id));
        store.retain_folders(&t.folders.iter().map(|f| f.id.clone()).collect::<Vec<_>>());

        let mut items: Vec<Item> = spool
            .pending()
            .into_iter()
            .map(|p| Item { name: Spool::original_name(&p), path: p, folder: None, fp: None, plan: Plan::New })
            .collect();
        // files of the folders Docs has already and that are still to be moved or deleted (index, path, key)
        let mut leave: Vec<(usize, PathBuf, String)> = Vec::new();
        if !t.paused {
            for (i, f) in t.folders.iter().enumerate().filter(|(_, f)| f.enabled) {
                let w = self.watchers.entry((t.id.clone(), f.id.clone())).or_default();
                let (ready, present) = w.look(&f.path, &Rules { sent_dir: &f.sent_dir, exclude: &f.exclude });
                store.forget_missing(&f.id, &present);
                let fs = status.folders.entry(f.id.clone()).or_default();
                fs.checked = Some(now_secs());
                fs.waiting = 0;
                for c in ready {
                    let key = sent::key(&f.id, &c.rel);
                    if let Some(e) = store.unchanged(&key, c.size, c.modified) {
                        if f.after != After::Keep && !e.refused {
                            fs.waiting += 1;
                            leave.push((i, c.path.clone(), key));
                        }
                        continue;
                    }
                    fs.waiting += 1;
                    let name = c.path.file_name().map(|n| n.to_string_lossy().to_string()).unwrap_or_default();
                    items.push(Item { path: c.path.clone(), name, folder: Some((i, c)), fp: None, plan: Plan::New });
                }
            }
        }
        status.waiting = items.len() + leave.len();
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
            if items.is_empty() && leave.is_empty() {
                if status.state != "offline" {
                    status.state = "ok".into();
                }
                return;
            }
            if let Some((at, _)) = self.retry_at.get(&t.id)
                && Instant::now() < *at
            {
                return;
            }
            let token = t.token.as_deref();
            // Docs has these already, only the move or the deletion is left (it failed before, or the folder's choice
            // changed)
            for (i, path, key) in &leave {
                let f = &t.folders[*i];
                let fs = status.folders.entry(f.id.clone()).or_default();
                match Self::put_away_folder(f, path, false) {
                    Ok(()) => {
                        store.gone(key);
                        status.waiting = status.waiting.saturating_sub(1);
                        fs.waiting = fs.waiting.saturating_sub(1);
                    }
                    Err(e) => fs.error = Some(format!("{}: {e}", watch::rel_of(&f.path, path))),
                }
            }
            // the checksums of the folders' new and changed files; content this profile sent before is not sent again
            let mut ask: Vec<String> = Vec::new();
            for it in items.iter_mut() {
                let Some((i, c)) = &it.folder else { continue };
                let f = &t.folders[*i];
                match fingerprint(&it.path) {
                    Ok(fp) => {
                        let key = sent::key(&f.id, &c.rel);
                        it.plan = store.plan(&key, &fp.sha256, f.after == After::Keep);
                        if !matches!(it.plan, Plan::Known(_)) {
                            ask.push(fp.sha256.clone());
                        }
                        it.fp = Some(fp);
                    }
                    Err(e) => status.skipped.push(format!("{}: {e}", it.name)),
                }
            }
            items.retain(|it| it.folder.is_none() || it.fp.is_some());
            // which of the others Docs holds already (one question per round)
            if !ask.is_empty() {
                ask.sort();
                ask.dedup();
                match up.has_files(server, token, &ask) {
                    Ok(known) => {
                        for it in items.iter_mut().filter(|it| it.fp.is_some()) {
                            if let Some(doc) = known.get(&it.fp.as_ref().unwrap().sha256) {
                                it.plan = Plan::Known(Some(doc.clone()));
                            }
                        }
                    }
                    Err(f) => return self.failed(t, &mut status, f),
                }
            }
            for it in &items {
                let before = match &it.fp {
                    Some(fp) => fp.clone(),
                    None => match fingerprint(&it.path) {
                        Ok(f) => f,
                        Err(e) => {
                            status.skipped.push(format!("{}: {e}", it.name));
                            continue;
                        }
                    },
                };
                let key = it.key(t);
                let folder = it.folder.as_ref().map(|(i, c)| (&t.folders[*i], c));
                // Docs has this content already: remembered, then left, moved or deleted as for a sent file
                if let (Plan::Known(doc), Some((f, _)), Some(key)) = (&it.plan, folder, &key) {
                    store.sent(key, &before.sha256, before.size, before.modified, doc.clone());
                    let fs = status.folders.entry(f.id.clone()).or_default();
                    fs.known += 1;
                    match Self::put_away_folder(f, &it.path, false) {
                        Ok(()) => {
                            if f.after != After::Keep {
                                store.gone(key);
                            }
                            status.waiting = status.waiting.saturating_sub(1);
                            fs.waiting = fs.waiting.saturating_sub(1);
                        }
                        Err(e) => fs.error = Some(format!("{}: {e}", it.name)),
                    }
                    continue;
                }
                // a queued file Docs has, only the move failed before: try the move again, never a second upload
                if folder.is_none() && self.uploaded.get(&it.path) == Some(&before.sha256) {
                    match spool.done(&it.path) {
                        Ok(()) => {
                            self.uploaded.remove(&it.path);
                            status.waiting = status.waiting.saturating_sub(1);
                        }
                        Err(e) => status.error = Some(format!("{}: {e}", it.name)),
                    }
                    continue;
                }
                let u = match (folder, &it.plan) {
                    (Some((f, c)), Plan::Version(doc)) => upload_of(f, c, &it.name, Some(doc.clone())),
                    (Some((f, c)), _) => upload_of(f, c, &it.name, None),
                    (None, _) => Upload { name: it.name.clone(), ..Default::default() },
                };
                match up.upload(server, token, &it.path, &u) {
                    Ok(outcome) => {
                        status.state = "ok".into();
                        self.retry_at.remove(&t.id);
                        let (refused, doc) = match &outcome {
                            Outcome::Refused(why) => {
                                status.refused += 1;
                                status.error = Some(format!("{}: {why}", it.name));
                                (true, None)
                            }
                            Outcome::Stored(d) | Outcome::Duplicate(d) => {
                                status.sent += 1;
                                sent += 1;
                                status.last = Some(it.name.clone());
                                (false, d.clone())
                            }
                        };
                        match (folder, &key) {
                            (Some((f, _)), Some(key)) => {
                                // written to while it went up: Docs got a version that may be incomplete; the file stays
                                // and goes up again once it is stable
                                if fingerprint(&it.path).ok().as_ref() != Some(&before) {
                                    status.error = Some(format!("{}: changed while it was sent; it goes up again", it.name));
                                    continue;
                                }
                                let fs = status.folders.entry(f.id.clone()).or_default();
                                if refused {
                                    fs.error = status.error.clone();
                                    store.refused(key, &before.sha256, before.size, before.modified);
                                } else {
                                    store.sent(key, &before.sha256, before.size, before.modified, doc);
                                    fs.sent += 1;
                                    fs.last = Some(c_rel(it));
                                    fs.last_at = Some(now_secs());
                                    fs.error = None;
                                }
                                match Self::put_away_folder(f, &it.path, refused) {
                                    Ok(()) => {
                                        if f.after != After::Keep {
                                            store.gone(key);
                                        }
                                        status.waiting = status.waiting.saturating_sub(1);
                                        fs.waiting = fs.waiting.saturating_sub(1);
                                    }
                                    Err(e) => {
                                        status.error = Some(format!("{}: {e}", it.name));
                                        fs.error = status.error.clone();
                                    }
                                }
                            }
                            _ => {
                                let done =
                                    if refused { spool.refuse(&it.path, &self.refused_dir(t)).map(|_| ()) } else { spool.done(&it.path) };
                                match done {
                                    Ok(()) => {
                                        self.uploaded.remove(&it.path);
                                        status.waiting = status.waiting.saturating_sub(1);
                                    }
                                    Err(e) => {
                                        if !refused {
                                            self.uploaded.insert(it.path.clone(), before.sha256.clone());
                                        }
                                        status.error = Some(format!("{}: {e}", it.name));
                                    }
                                }
                            }
                        }
                    }
                    Err(Failure::Unreadable(why)) => status.skipped.push(format!("{}: {why}", it.name)),
                    Err(f) => return self.failed(t, &mut status, f),
                }
            }
        })();
        if let Some(s) = status.skipped.first()
            && status.error.is_none()
        {
            status.error = Some(s.clone());
        }
        self.uploaded.retain(|p, _| p.exists());
        if let Err(e) = store.save() {
            status.error = Some(format!("{}: {e}", sent::Store::path_for(&self.data_dir, &t.id).display()));
        }
        self.stores.insert(t.id.clone(), store);
        self.publish(&t.id, status);
        sent
    }

    /// Docs did not take the round: not connected (the token is gone), or offline (a growing pause).
    fn failed(&mut self, t: &Target, status: &mut Status, f: Failure) {
        match f {
            Failure::NotConnected => status.state = "not_connected".into(),
            Failure::Offline(why) | Failure::Unreadable(why) => {
                let wait = self.retry_at.get(&t.id).map(|(_, w)| (*w * 2).min(MAX_WAIT)).unwrap_or(MIN_WAIT);
                self.retry_at.insert(t.id.clone(), (Instant::now() + wait, wait));
                status.state = "offline".into();
                status.error = Some(why);
            }
        }
    }
}

/// The path of a folder's file below the folder (the status shows it).
fn c_rel(it: &Item) -> String {
    it.folder.as_ref().map(|(_, c)| c.rel.clone()).unwrap_or_else(|| it.name.clone())
}

/// Removing a profile (fourth review D7): its queue (files not sent yet), its refused queue files, what it remembers of
/// sent files and its browser data (cookies, sign-in) go with it. The watched folders are the person's own and stay.
pub fn remove_profile_data(data_dir: &Path, profile: &str) -> std::io::Result<()> {
    let id = crate::config::safe_id(profile);
    if id.is_empty() {
        return Ok(());
    }
    match std::fs::remove_file(Store::path_for(data_dir, profile)) {
        Err(e) if e.kind() != std::io::ErrorKind::NotFound => return Err(e),
        _ => {}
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
            Recorder { calls: RefCell::new(vec![]), answer: Box::new(|_| Ok(Outcome::Stored(None))) }
        }
    }

    impl Uploader for Recorder {
        fn upload(&self, server: &str, token: Option<&str>, _p: &Path, u: &Upload) -> Result<Outcome, Failure> {
            self.calls.borrow_mut().push((server.into(), token.map(String::from), u.name.clone(), u.tags.clone()));
            (self.answer)(&u.name)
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
            folders: vec![WatchedFolder::migrated(folder, "Gesendet")],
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
        let fa = anna.folders[0].path.clone();
        let fb = ben.folders[0].path.clone();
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
        fs::write(anna.folders[0].path.join("x.pdf"), b"%PDF").unwrap();
        let up = Recorder::ok();
        two_rounds(&mut w, &[anna.clone(), ben], &up);
        assert!(up.calls.borrow().is_empty());
        assert_eq!(w.status_of("anna").state, "not_connected");
        assert_eq!(w.status_of("anna").waiting, 1);
        assert!(anna.folders[0].path.join("x.pdf").exists());
        fs::remove_dir_all(dir).unwrap();
    }

    #[test]
    fn offline_keeps_files_and_waits_longer_each_time() {
        let (dir, mut w, anna, _) = setup();
        let f = anna.folders[0].path.clone();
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
        let f = anna.folders[0].path.clone();
        fs::write(f.join("virus.exe"), b"MZ").unwrap();
        fs::write(f.join("again.pdf"), b"%PDF").unwrap();
        w.spool("anna").add_bytes("bad.bin", b"x").unwrap();
        let up = Recorder {
            calls: RefCell::new(vec![]),
            answer: Box::new(|n| if n == "again.pdf" { Ok(Outcome::Duplicate(None)) } else { Ok(Outcome::Refused("type".into())) }),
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
        fs::write(anna.folders[0].path.join("wait.pdf"), b"%PDF").unwrap();
        w.spool("anna").add_bytes("send.pdf", b"%PDF").unwrap();
        let up = Recorder::ok();
        two_rounds(&mut w, &[anna.clone()], &up);
        assert_eq!(up.calls.borrow().iter().map(|c| c.2.clone()).collect::<Vec<_>>(), vec!["send.pdf".to_string()]);
        anna.paused = false;
        let up = Recorder { calls: RefCell::new(vec![]), answer: Box::new(|_| Err(Failure::NotConnected)) };
        two_rounds(&mut w, &[anna.clone()], &up);
        assert_eq!(w.status_of("anna").state, "not_connected");
        assert!(anna.folders[0].path.join("wait.pdf").exists());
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
            folders: vec![WatchedFolder::migrated(dir.join("Docs/Anna"), "Gesendet")],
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
        fn upload(&self, _s: &str, _t: Option<&str>, path: &Path, u: &Upload) -> Result<Outcome, Failure> {
            self.calls.borrow_mut().push(u.name.clone());
            (self.answer)(path, &u.name)
        }
    }

    #[test]
    fn a_file_that_cannot_be_read_is_skipped_and_the_others_go_on() {
        let (dir, mut w, t) = setup();
        let f = t.folders[0].path.clone();
        for n in ["a.pdf", "locked.pdf", "c.pdf"] {
            fs::write(f.join(n), format!("%PDF {n}")).unwrap();
        }
        let up = Fake {
            calls: RefCell::new(vec![]),
            answer: Box::new(|_, n| {
                if n == "locked.pdf" { Err(Failure::Unreadable("in use by another program".into())) } else { Ok(Outcome::Stored(None)) }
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
        let f = t.folders[0].path.clone();
        fs::create_dir_all(f.join("A")).unwrap();
        fs::write(f.join("A/x.pdf"), b"%PDF x").unwrap();
        // "Gesendet" cannot be made (a dangling link in its place): the move fails
        std::os::unix::fs::symlink(dir.join("nowhere"), f.join("Gesendet")).unwrap();
        let up = Fake { calls: RefCell::new(vec![]), answer: Box::new(|_, _| Ok(Outcome::Stored(None))) };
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
        let f = t.folders[0].path.clone();
        fs::write(f.join("scan.pdf"), b"%PDF page 1").unwrap();
        let first = std::cell::Cell::new(true);
        let up = Fake {
            calls: RefCell::new(vec![]),
            answer: Box::new(move |p, _| {
                if first.replace(false) {
                    fs::write(p, b"%PDF page 1, page 2 (the scanner was still writing)").unwrap();
                }
                Ok(Outcome::Stored(None))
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
        fs::write(t.folders[0].path.join("mine.pdf"), b"%PDF").unwrap();
        remove_profile_data(&data, "anna").unwrap();
        assert!(!queue_dir(&data, "anna").exists());
        assert!(!data.join("webview/anna").exists() && !data.join("refused/anna").exists());
        assert!(data.join("webview/ben").exists() && w.spool("ben").pending().len() == 1);
        assert!(t.folders[0].path.join("mine.pdf").exists()); // the watched folder is the person's own
        remove_profile_data(&data, "anna").unwrap(); // again: nothing left, no error
        remove_profile_data(&data, "../..").unwrap(); // never outside
        assert!(data.exists());
        fs::remove_dir_all(dir).unwrap();
    }
}

#[cfg(test)]
#[allow(clippy::type_complexity)]
mod folders {
    use super::*;
    use crate::config::random_hex;
    use std::cell::RefCell;
    use std::fs;

    /// Records every upload; answers with a new document id per file (or by `answer`); knows `server_has`.
    struct Docs {
        calls: RefCell<Vec<Upload>>,
        asked: RefCell<Vec<Vec<String>>>,
        server_has: HashMap<String, String>,
        answer: Box<dyn Fn(&Upload) -> Result<Outcome, Failure>>,
    }

    impl Docs {
        fn new() -> Docs {
            Docs {
                calls: RefCell::new(vec![]),
                asked: RefCell::new(vec![]),
                server_has: HashMap::new(),
                answer: Box::new(|u| Ok(Outcome::Stored(Some(u.version_of.clone().unwrap_or_else(|| format!("doc-{}", u.name)))))),
            }
        }
        fn names(&self) -> Vec<String> {
            self.calls.borrow().iter().map(|u| u.name.clone()).collect()
        }
    }

    impl Uploader for Docs {
        fn upload(&self, _s: &str, _t: Option<&str>, _p: &Path, u: &Upload) -> Result<Outcome, Failure> {
            self.calls.borrow_mut().push(u.clone());
            (self.answer)(u)
        }
        fn has_files(&self, _s: &str, _t: Option<&str>, hashes: &[String]) -> Result<HashMap<String, String>, Failure> {
            self.asked.borrow_mut().push(hashes.to_vec());
            Ok(self.server_has.iter().filter(|(k, _)| hashes.contains(k)).map(|(k, v)| (k.clone(), v.clone())).collect())
        }
    }

    fn setup(after: After) -> (PathBuf, Worker, Target) {
        let dir = std::env::temp_dir().join(format!("docs-wf-{}", random_hex(6)));
        let root = dir.join("Scans");
        fs::create_dir_all(&root).unwrap();
        let mut f = WatchedFolder::new(root, "de");
        f.after = after;
        let t = Target {
            id: "anna".into(),
            server: Some("https://docs.example".into()),
            token: Some("dsk_anna".into()),
            open: false,
            folders: vec![f],
            paused: false,
        };
        (dir.clone(), Worker::new(dir.join("data"), Statuses::default()), t)
    }

    fn rounds(w: &mut Worker, t: &Target, up: &dyn Uploader, n: usize) {
        for _ in 0..n {
            w.tick(std::slice::from_ref(t), up);
        }
    }

    fn sha(data: &[u8]) -> String {
        Sha256::digest(data).iter().map(|b| format!("{b:02x}")).collect()
    }

    #[test]
    fn files_stay_go_up_once_renames_are_not_sent_and_changes_become_versions() {
        let (dir, mut w, t) = setup(After::Keep);
        let root = t.folders[0].path.clone();
        fs::write(root.join("liste.txt"), b"Inventar Januar").unwrap();
        let up = Docs::new();
        rounds(&mut w, &t, &up, 5);
        assert_eq!(up.names(), vec!["liste.txt".to_string()], "once, not every round");
        assert!(root.join("liste.txt").exists() && !root.join("Gesendet").exists());
        let st = w.status_of("anna");
        assert_eq!((st.sent, st.waiting), (1, 0));
        let fs_ = &st.folders[&t.folders[0].id];
        assert_eq!((fs_.sent, fs_.last.as_deref(), fs_.waiting), (1, Some("liste.txt"), 0));
        assert!(fs_.checked.is_some() && fs_.last_at.is_some());
        // renamed: the same content, not sent again
        fs::rename(root.join("liste.txt"), root.join("inventar.txt")).unwrap();
        rounds(&mut w, &t, &up, 3);
        assert_eq!(up.calls.borrow().len(), 1);
        assert_eq!(w.status_of("anna").folders[&t.folders[0].id].known, 1);
        // changed where it lies: a new version of the document it made
        fs::write(root.join("inventar.txt"), b"Inventar Februar, mehr Zeilen").unwrap();
        rounds(&mut w, &t, &up, 3);
        let calls = up.calls.borrow().clone();
        assert_eq!(calls.len(), 2);
        assert_eq!(calls[1].version_of.as_deref(), Some("doc-liste.txt"));
        // the app starts again: what it sent is remembered, nothing goes up twice
        let mut again = Worker::new(dir.join("data"), Statuses::default());
        rounds(&mut again, &t, &up, 3);
        assert_eq!(up.calls.borrow().len(), 2);
        fs::remove_dir_all(dir).unwrap();
    }

    #[test]
    fn what_docs_has_already_is_not_sent_and_leaves_as_the_folder_says() {
        let (dir, mut w, t) = setup(After::Move);
        let root = t.folders[0].path.clone();
        fs::write(root.join("alt.pdf"), b"%PDF schon in Docs").unwrap();
        fs::write(root.join("neu.pdf"), b"%PDF neu").unwrap();
        let mut up = Docs::new();
        up.server_has.insert(sha(b"%PDF schon in Docs"), "d-alt".into());
        rounds(&mut w, &t, &up, 2);
        assert_eq!(up.names(), vec!["neu.pdf".to_string()]);
        assert_eq!(up.asked.borrow().len(), 1, "one question per round");
        assert_eq!(up.asked.borrow()[0].len(), 2);
        assert!(root.join("Gesendet/alt.pdf").exists() && root.join("Gesendet/neu.pdf").exists());
        // the same file dropped in again: known here, not even asked
        fs::write(root.join("noch einmal.pdf"), b"%PDF neu").unwrap();
        rounds(&mut w, &t, &up, 2);
        assert_eq!(up.calls.borrow().len(), 1);
        assert_eq!(up.asked.borrow().len(), 1);
        assert!(root.join("Gesendet/noch einmal.pdf").exists());
        // a file of the same name with new content in a folder that moves its files: a new document, never a version
        fs::write(root.join("neu.pdf"), b"%PDF ganz anders").unwrap();
        rounds(&mut w, &t, &up, 2);
        assert_eq!(up.calls.borrow()[1].version_of, None);
        fs::remove_dir_all(dir).unwrap();
    }

    #[test]
    fn delete_after_sending_and_refused_files_stay_in_a_keeping_folder() {
        let (dir, mut w, t) = setup(After::Delete);
        let root = t.folders[0].path.clone();
        fs::write(root.join("weg.pdf"), b"%PDF weg").unwrap();
        let up = Docs::new();
        rounds(&mut w, &t, &up, 2);
        assert!(!root.join("weg.pdf").exists());
        assert_eq!(up.calls.borrow().len(), 1);

        let (dir2, mut w, t) = setup(After::Keep);
        let root = t.folders[0].path.clone();
        fs::write(root.join("virus.exe"), b"MZ").unwrap();
        let mut up = Docs::new();
        up.answer = Box::new(|_| Ok(Outcome::Refused("type".into())));
        rounds(&mut w, &t, &up, 5);
        assert_eq!(up.calls.borrow().len(), 1, "refused once, not tried every round");
        assert!(root.join("virus.exe").exists() && !root.join("Docs-abgelehnt").exists());
        assert!(w.status_of("anna").folders[&t.folders[0].id].error.as_deref().unwrap().contains("type"));
        fs::write(root.join("virus.exe"), b"MZ changed").unwrap(); // changed: tried again
        rounds(&mut w, &t, &up, 2);
        assert_eq!(up.calls.borrow().len(), 2);
        fs::remove_dir_all(dir).unwrap();
        fs::remove_dir_all(dir2).unwrap();
    }

    #[test]
    fn each_folder_sends_its_own_tags_values_and_levels_and_skips_its_patterns() {
        let (dir, mut w, mut t) = setup(After::Keep);
        let a = t.folders[0].path.clone();
        t.folders[0].tags = vec!["Scanner".into()];
        t.folders[0].exclude = vec!["*.bak".into(), "Entwürfe".into()];
        let b = dir.join("Rechnungen");
        let mut fb = WatchedFolder::new(b.clone(), "de");
        fb.tags = vec!["Buchhaltung".into()];
        fb.doctype = "Rechnung".into();
        fb.fields = vec!["Projekt=Nord".into()];
        fb.levels = "korrespondent,feld:Jahr".into();
        t.folders.push(fb);
        fs::create_dir_all(a.join("Steuer/2026")).unwrap();
        fs::create_dir_all(a.join("Entwürfe")).unwrap();
        fs::create_dir_all(b.join("Stadtwerke/2026")).unwrap();
        fs::write(a.join("Steuer/2026/bescheid.pdf"), b"%PDF a").unwrap();
        fs::write(a.join("alt.bak"), b"x").unwrap();
        fs::write(a.join("Entwürfe/e.pdf"), b"%PDF e").unwrap();
        fs::write(b.join("Stadtwerke/2026/strom.pdf"), b"%PDF b").unwrap();
        let up = Docs::new();
        rounds(&mut w, &t, &up, 2);
        let calls = up.calls.borrow();
        assert_eq!(calls.len(), 2);
        let by = |n: &str| calls.iter().find(|u| u.name == n).unwrap().clone();
        let u = by("bescheid.pdf");
        assert_eq!(u.tags, vec!["Scanner".to_string(), "Steuer".into(), "2026".into()]);
        assert_eq!((u.folder, u.levels, u.doctype), (None, None, None));
        let u = by("strom.pdf");
        assert_eq!(u.tags, vec!["Buchhaltung".to_string()]);
        assert_eq!(u.folder.as_deref(), Some("Stadtwerke/2026"));
        assert_eq!(u.levels.as_deref(), Some("korrespondent,feld:Jahr"));
        assert_eq!((u.doctype.as_deref(), u.fields.clone()), (Some("Rechnung"), vec!["Projekt=Nord".to_string()]));
        let st = w.status_of("anna");
        assert_eq!(st.folders.len(), 2);
        drop(calls);
        // a folder switched off is not read; the other goes on
        t.folders[1].enabled = false;
        fs::write(b.join("zweite.pdf"), b"%PDF c").unwrap();
        fs::write(a.join("dritte.pdf"), b"%PDF d").unwrap();
        rounds(&mut w, &t, &up, 2);
        assert_eq!(up.names().last().map(String::as_str), Some("dritte.pdf"));
        assert_eq!(up.calls.borrow().len(), 3);
        fs::remove_dir_all(dir).unwrap();
    }

    #[test]
    fn check_now_ends_the_pause_after_docs_did_not_answer() {
        let (dir, mut w, t) = setup(After::Keep);
        fs::write(t.folders[0].path.join("a.pdf"), b"%PDF a").unwrap();
        let mut up = Docs::new();
        up.answer = Box::new(|_| Err(Failure::Offline("no route".into())));
        rounds(&mut w, &t, &up, 3);
        assert_eq!(up.calls.borrow().len(), 1); // the pause holds
        request_check(&w.status, "anna");
        rounds(&mut w, &t, &up, 1);
        assert_eq!(up.calls.borrow().len(), 2);
        assert!(!w.status_of("anna").check);
        forget_folder(&w.status, "anna", &t.folders[0].id);
        assert!(w.status_of("anna").folders.is_empty());
        fs::remove_dir_all(dir).unwrap();
    }

    #[test]
    fn a_new_version_that_docs_has_elsewhere_is_only_remembered() {
        let (dir, mut w, t) = setup(After::Keep);
        let root = t.folders[0].path.clone();
        fs::write(root.join("x.pdf"), b"%PDF 1").unwrap();
        let mut up = Docs::new();
        rounds(&mut w, &t, &up, 2);
        up.server_has.insert(sha(b"%PDF 2"), "d-other".into());
        fs::write(root.join("x.pdf"), b"%PDF 2").unwrap();
        rounds(&mut w, &t, &up, 3);
        assert_eq!(up.calls.borrow().len(), 1);
        assert_eq!(w.status_of("anna").folders[&t.folders[0].id].known, 1);
        fs::remove_dir_all(dir).unwrap();
    }
}
