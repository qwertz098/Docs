//! The archive as a drive on Windows: a sync root of the Cloud Files API (crate `cloud-filter`, MIT), like OneDrive –
//! no driver of our own, the system's cldflt.sys does the work. Registered per profile ("Docs (profile)") in the
//! user's folder; Explorer shows it in its navigation pane.
//!
//! - Folders are filled when opened (FETCH_PLACEHOLDERS from drive.rs), files are placeholders of about 1 KB that load
//!   when opened (FETCH_DATA, through the read scope of the device token). Online-only by default; "Always keep on this
//!   device" pins a file, "Free up space" gives the space back (dehydration is allowed).
//! - Read only: deleting, renaming and moving answer "access denied", and the app tells the person why (drive_app.rs).
//!   A file put anywhere else than "Eingang" is moved there. "Eingang" is an ordinary folder at the top: what lands
//!   there is queued for upload once it stays unchanged for a moment, then leaves the folder.
//! - A change in Docs (the change token, drive.rs): every folder that was opened once is compared with its listing –
//!   new entries become placeholders, gone or changed ones are removed (and made again). Which folders were opened is
//!   kept in `populated.json` next to the app's data, so that also works after a restart.
//!
//! Not verified on a real Windows (built and linted only, see README › Desktop app): whether the unpackaged NSIS
//! installation gets every shell part (navigation pane, status icons) and how virus scanners treat the placeholders.

use crate::drive::{Error, File, Node, Refused, Tree, Upload, ignored_upload};
use cloud_filter::error::{CResult, CloudErrorKind};
use cloud_filter::filter::{Request, SyncFilter, info, ticket};
use cloud_filter::metadata::Metadata;
use cloud_filter::placeholder::Placeholder;
use cloud_filter::placeholder_create_info::PlaceholderCreateInfo;
use cloud_filter::root::{
    Connection, HydrationType, PopulationType, ProtectionMode, SecurityId, Session, SyncRootId, SyncRootIdBuilder, SyncRootInfo,
};
use cloud_filter::utility::{FileTime, WriteAt};
use std::collections::{HashMap, HashSet};
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};
use std::time::{Duration, SystemTime};

/// Files are handed to Windows in pieces of this size (a multiple of 4 KiB, as the API wants).
const CHUNK: u64 = 4 * 1024 * 1024;
const FILE_ATTRIBUTE_READONLY: u32 = 0x1;
const PROVIDER: &str = "Docs";

/// The identity a placeholder carries: "d:" + the folder path, "f:" + the document id.
fn dir_blob(path: &[String]) -> Vec<u8> {
    format!("d:{}", path.join("/")).into_bytes()
}

fn file_blob(f: &File) -> Vec<u8> {
    format!("f:{}", f.id).into_bytes()
}

fn path_of(blob: &[u8]) -> Option<Vec<String>> {
    let s = std::str::from_utf8(blob).ok()?;
    let rest = s.strip_prefix("d:")?;
    Some(if rest.is_empty() { Vec::new() } else { rest.split('/').map(String::from).collect() })
}

fn doc_of(blob: &[u8]) -> Option<String> {
    std::str::from_utf8(blob).ok()?.strip_prefix("f:").map(String::from)
}

fn time(t: SystemTime) -> FileTime {
    FileTime::try_from(t).unwrap_or(FileTime::UNIX_EPOCH)
}

fn placeholder(name: &str, node: &Node) -> Option<PlaceholderCreateInfo> {
    match node {
        Node::Dir(p) => Some(PlaceholderCreateInfo::new(name).metadata(Metadata::directory()).blob(dir_blob(p)).mark_in_sync()),
        Node::File(f) => {
            let (m, c) = (time(f.modified_time()), time(f.created_time()));
            let meta = Metadata::file().size(f.size).written(m).changed(m).accessed(m).created(c).attributes(FILE_ATTRIBUTE_READONLY);
            Some(PlaceholderCreateInfo::new(name).metadata(meta).blob(file_blob(f)).mark_in_sync())
        }
        Node::Inbox => None, // an ordinary folder, made by the app
    }
}

struct Shared {
    tree: Arc<Tree>,
    root: PathBuf,
    inbox: Option<PathBuf>,
    refused: Refused,
    /// Paths the app removes itself (a refresh): their delete is allowed.
    removing: Mutex<HashSet<PathBuf>>,
    /// Folders filled once (relative to the root), kept in `state`.
    populated: Mutex<HashMap<PathBuf, Vec<String>>>,
    state: PathBuf,
}

impl Shared {
    fn save(&self) {
        let p = self.populated.lock().unwrap();
        let list: Vec<(String, Vec<String>)> = p.iter().map(|(k, v)| (k.to_string_lossy().to_string(), v.clone())).collect();
        if let Ok(data) = serde_json::to_vec(&list) {
            let _ = crate::config::write_private(&self.state, &data);
        }
    }

    fn load(&self) {
        let Ok(data) = fs::read(&self.state) else { return };
        let Ok(list) = serde_json::from_slice::<Vec<(String, Vec<String>)>>(&data) else { return };
        let mut p = self.populated.lock().unwrap();
        for (k, v) in list {
            p.insert(PathBuf::from(k), v);
        }
    }

    fn rel(&self, p: &Path) -> PathBuf {
        p.strip_prefix(&self.root).map(Path::to_path_buf).unwrap_or_default()
    }

    fn in_inbox(&self, p: &Path) -> bool {
        self.inbox.as_deref().is_some_and(|i| p.starts_with(i))
    }

    fn allowed(&self, p: &Path) -> bool {
        self.removing.lock().unwrap().iter().any(|r| p.starts_with(r))
    }
}

struct Provider(Arc<Shared>);

fn kind(e: &Error) -> CloudErrorKind {
    match e {
        Error::NotFound => CloudErrorKind::Unsuccessful,
        Error::NoReadScope | Error::NotConnected => CloudErrorKind::AuthenticationFailed,
        Error::Offline(_) => CloudErrorKind::NetworkUnavailable,
    }
}

impl SyncFilter for Provider {
    fn fetch_data(&self, request: Request, ticket: ticket::FetchData, info: info::FetchData) -> CResult<()> {
        let Some(id) = doc_of(request.file_blob()) else { return Err(CloudErrorKind::InvalidRequest) };
        let size = request.file_size();
        let want = info.required_file_range();
        let mut at = want.start - want.start % 4096;
        let end = want.end.min(size);
        while at < end {
            let last = (at + CHUNK).min(size) - 1;
            match self.0.tree.fetch(&id, at, Some(last)) {
                Ok(data) if !data.is_empty() => {
                    ticket.write_at(&data, at).map_err(|_| CloudErrorKind::Unsuccessful)?;
                    at += data.len() as u64;
                    let _ = ticket.report_progress(size, at);
                }
                Ok(_) => return Err(CloudErrorKind::Unsuccessful),
                Err(e) => {
                    let _ = ticket.fail(kind(&e));
                    return Err(kind(&e));
                }
            }
        }
        Ok(())
    }

    fn fetch_placeholders(&self, request: Request, ticket: ticket::FetchPlaceholders, _info: info::FetchPlaceholders) -> CResult<()> {
        let dir = request.path();
        let path = path_of(request.file_blob()).unwrap_or_default();
        let kids = self.0.tree.children(&Node::Dir(path.clone())).map_err(|e| kind(&e))?;
        let have: HashSet<String> =
            fs::read_dir(&dir).map(|rd| rd.flatten().map(|e| e.file_name().to_string_lossy().to_lowercase()).collect()).unwrap_or_default();
        let mut list: Vec<PlaceholderCreateInfo> =
            kids.iter().filter(|(n, _)| !have.contains(&n.to_lowercase())).filter_map(|(n, node)| placeholder(n, node)).collect();
        ticket.pass_with_placeholders(&mut list).map_err(|_| CloudErrorKind::Unsuccessful)?;
        self.0.populated.lock().unwrap().insert(self.0.rel(&dir), path);
        self.0.save();
        Ok(())
    }

    fn dehydrate(&self, _request: Request, ticket: ticket::Dehydrate, _info: info::Dehydrate) -> CResult<()> {
        ticket.pass().map_err(|_| CloudErrorKind::Unsuccessful) // "Free up space"
    }

    fn delete(&self, request: Request, ticket: ticket::Delete, _info: info::Delete) -> CResult<()> {
        if self.0.allowed(&request.path()) || self.0.in_inbox(&request.path()) {
            return ticket.pass().map_err(|_| CloudErrorKind::Unsuccessful);
        }
        (self.0.refused)();
        Err(CloudErrorKind::AccessDenied)
    }

    fn rename(&self, request: Request, ticket: ticket::Rename, _info: info::Rename) -> CResult<()> {
        if self.0.allowed(&request.path()) {
            return ticket.pass().map_err(|_| CloudErrorKind::Unsuccessful);
        }
        (self.0.refused)();
        Err(CloudErrorKind::AccessDenied)
    }

    fn state_changed(&self, event: cloud_filter::filter::StateWatchEvent) {
        let cloud_filter::filter::StateWatchEvent::Changed(paths) = event else { return };
        for p in paths {
            // a new file outside "Eingang": not a placeholder of ours → into "Eingang", where it is uploaded
            if self.0.in_inbox(&p) || !p.is_file() {
                continue;
            }
            let ours = Placeholder::open(&p).ok().and_then(|ph| ph.info().ok()).flatten().is_some();
            if ours {
                continue;
            }
            if let (Some(inbox), Some(name)) = (&self.0.inbox, p.file_name()) {
                let _ = fs::create_dir_all(inbox);
                if fs::rename(&p, crate::drive::unique_path(&inbox.join(name))).is_ok() {
                    (self.0.refused)();
                }
            }
        }
    }
}

/// The mounted drive of one profile: the sync root stays registered while the drive is on; dropping this only
/// disconnects (placeholders stay, Explorer shows them offline).
pub struct Mounted {
    shared: Arc<Shared>,
    _conn: Connection<Provider>,
    upload: Upload,
    seen: Mutex<HashMap<PathBuf, (u64, SystemTime)>>,
}

fn sync_root_id(profile: &str) -> Result<SyncRootId, String> {
    let sid = SecurityId::current_user().map_err(|e| e.to_string())?;
    let account: String = profile.chars().filter(|c| c.is_ascii_alphanumeric()).take(32).collect();
    Ok(SyncRootIdBuilder::new(PROVIDER).user_security_id(sid).account_name(account).build())
}

/// Registers (once) and connects the sync root at `root`, shown as `label` ("Docs (profile)").
pub fn mount(
    tree: Arc<Tree>,
    root: &Path,
    label: &str,
    profile: &str,
    state: PathBuf,
    upload: Upload,
    refused: Refused,
) -> Result<Mounted, String> {
    if !cloud_filter::root::is_supported().unwrap_or(false) {
        return Err("this Windows has no Cloud Files API (Windows 10 1709 or newer, NTFS)".into());
    }
    fs::create_dir_all(root).map_err(|e| format!("{}: {e}", root.display()))?;
    let id = sync_root_id(profile)?;
    if !id.is_registered().map_err(|e| e.to_string())? {
        let icon = std::env::current_exe()
            .map(|p| format!("{},0", p.display()))
            .unwrap_or_else(|_| "%SystemRoot%\\system32\\imageres.dll,-1043".into());
        let info = SyncRootInfo::default()
            .with_display_name(label)
            .with_icon(icon)
            .with_version(env!("CARGO_PKG_VERSION"))
            .with_hydration_type(HydrationType::Full)
            .with_population_type(PopulationType::Full)
            .with_protection_mode(ProtectionMode::Personal)
            .with_allow_pinning(true)
            .with_path(root)
            .map_err(|e| e.to_string())?;
        id.register(info).map_err(|e| e.to_string())?;
    }
    let inbox = tree.inbox_name().map(|n| root.join(n));
    if let Some(i) = &inbox {
        fs::create_dir_all(i).map_err(|e| format!("{}: {e}", i.display()))?;
    }
    let shared = Arc::new(Shared {
        tree,
        root: root.to_path_buf(),
        inbox,
        refused,
        removing: Mutex::new(HashSet::new()),
        populated: Mutex::new(HashMap::new()),
        state,
    });
    shared.load();
    let conn = Session::new().connect(root, Provider(shared.clone())).map_err(|e| e.to_string())?;
    Ok(Mounted { shared, _conn: conn, upload, seen: Mutex::new(HashMap::new()) })
}

/// Ends the drive of a profile for good: disconnect, unregister, and remove the folder – files waiting in "Eingang"
/// are queued first, and when anything of the person's is still there (a file that is not a placeholder), the folder
/// stays.
pub fn remove(m: Option<Mounted>, root: &Path, profile: &str) {
    if let Some(m) = m {
        m.inbox_tick(true);
        drop(m);
    }
    let theirs = own_files(root);
    if let Ok(id) = sync_root_id(profile) {
        let _ = id.unregister();
    }
    if !theirs {
        let _ = fs::remove_dir_all(root);
    }
}

/// Is there a file in the folder that is not one of the drive's placeholders?
fn own_files(dir: &Path) -> bool {
    let Ok(rd) = fs::read_dir(dir) else { return false };
    rd.flatten().any(|e| {
        let p = e.path();
        match e.file_type() {
            Ok(t) if t.is_dir() => own_files(&p),
            Ok(_) => Placeholder::open(&p).ok().and_then(|ph| ph.info().ok()).flatten().is_none(),
            Err(_) => true,
        }
    })
}

impl Mounted {
    /// Docs changed: every folder opened once is brought in line with its listing.
    pub fn refresh(&self) {
        let dirs: Vec<(PathBuf, Vec<String>)> = self.shared.populated.lock().unwrap().iter().map(|(k, v)| (k.clone(), v.clone())).collect();
        for (rel, path) in dirs {
            let dir = self.shared.root.join(&rel);
            let kids = match self.shared.tree.children(&Node::Dir(path)) {
                Ok(k) => k,
                Err(Error::NotFound) => {
                    self.shared.populated.lock().unwrap().remove(&rel);
                    continue;
                }
                Err(_) => return, // offline: later
            };
            let want: HashMap<String, &Node> = kids.iter().map(|(n, node)| (n.to_lowercase(), node)).collect();
            let Ok(rd) = fs::read_dir(&dir) else {
                self.shared.populated.lock().unwrap().remove(&rel);
                continue;
            };
            for e in rd.flatten() {
                let name = e.file_name().to_string_lossy().to_string();
                let p = e.path();
                if self.shared.in_inbox(&p) {
                    continue;
                }
                let keep = match (want.get(&name.to_lowercase()), e.metadata()) {
                    (Some(Node::Dir(_)), Ok(m)) => m.is_dir(),
                    (Some(Node::File(f)), Ok(m)) => {
                        m.is_file() && m.len() == f.size && m.modified().ok().map(|t| same_second(t, f.modified_time())).unwrap_or(false)
                    }
                    _ => false,
                };
                if !keep {
                    self.shared.removing.lock().unwrap().insert(p.clone());
                    let _ = if p.is_dir() { fs::remove_dir_all(&p) } else { fs::remove_file(&p) };
                    self.shared.removing.lock().unwrap().remove(&p);
                    let gone = self.shared.rel(&p);
                    self.shared.populated.lock().unwrap().retain(|k, _| !k.starts_with(&gone));
                }
            }
            let have: HashSet<String> = fs::read_dir(&dir)
                .map(|rd| rd.flatten().map(|e| e.file_name().to_string_lossy().to_lowercase()).collect())
                .unwrap_or_default();
            for (n, node) in &kids {
                if !have.contains(&n.to_lowercase())
                    && let Some(ph) = placeholder(n, node)
                {
                    let _ = ph.create(&dir);
                }
            }
        }
        self.shared.save();
    }

    /// Files in "Eingang" that stayed unchanged since the last look go to the upload queue and leave the folder
    /// (`all`: every one, the drive is being turned off).
    pub fn inbox_tick(&self, all: bool) {
        let Some(inbox) = &self.shared.inbox else { return };
        let Ok(rd) = fs::read_dir(inbox) else { return };
        let mut seen = self.seen.lock().unwrap();
        let mut now = HashMap::new();
        for e in rd.flatten() {
            let p = e.path();
            let name = e.file_name().to_string_lossy().to_string();
            let Ok(m) = e.metadata() else { continue };
            if !m.is_file() || m.len() == 0 || ignored_upload(&name) {
                continue;
            }
            let stamp = (m.len(), m.modified().unwrap_or(SystemTime::UNIX_EPOCH));
            let stable = all || seen.get(&p) == Some(&stamp);
            if stable && fs::OpenOptions::new().read(true).write(true).open(&p).is_ok() && (self.upload)(&p, &name).is_ok() {
                let _ = fs::remove_file(&p);
                continue;
            }
            now.insert(p, stamp);
        }
        *seen = now;
    }
}

fn same_second(a: SystemTime, b: SystemTime) -> bool {
    let d = a.duration_since(b).or_else(|_| b.duration_since(a)).unwrap_or(Duration::ZERO);
    d < Duration::from_secs(2)
}
