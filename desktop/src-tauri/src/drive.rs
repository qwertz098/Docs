//! The archive as a drive (decision of 2026-12-28): what the person may read in Docs, as virtual folders in the file
//! manager – Windows Explorer through the Cloud Files API (drive_cfapi.rs), Linux through FUSE (drive_fuse.rs). This
//! module is the part both share and is the same on every system: the folder tree of Docs' facet API
//! (backend drive.py: `GET /api/v1/device/drive`, `…/drive/change`, `…/drive/files/{id}`), its cache and the change
//! token, the file contents and the folder "Eingang" at the top.
//!
//! The tree is read only. A folder is a path of facet ids (["tags", "t.<id>", "t.<id>"]), a file is a document (its id
//! is the identity; the name comes from Docs, already safe for Windows and unique in its folder). Listings are kept
//! until the change token changes; the app asks for the token every `refresh_secs` while the drive is on, when its
//! window gets the focus, and lists everything again every few minutes anyway. Files dropped into "Eingang" go to the
//! profile's upload queue (spool.rs) and leave the folder – nothing else is ever written, no original is touched.

use serde::Deserialize;
use std::collections::HashMap;
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

/// Files up to this size are kept in memory once read (FUSE reads in small pieces); larger ones are read in ranges.
pub const CACHE_FILE_MAX: u64 = 64 * 1024 * 1024;
/// All kept file contents together (the oldest go first).
pub const CACHE_TOTAL: u64 = 256 * 1024 * 1024;
/// Listings older than this are fetched again even when the change token stayed (a missed change, see drive.py).
pub const LISTING_MAX_AGE: Duration = Duration::from_secs(600);
pub const DEFAULT_REFRESH_SECS: u64 = 30;

/// What happens to a file finished in "Eingang": queued for upload (Ok) – then it leaves the folder.
pub type Upload = Arc<dyn Fn(&std::path::Path, &str) -> Result<(), String> + Send + Sync>;
/// Someone tried to change the archive: the app tells the person why that cannot work.
pub type Refused = Arc<dyn Fn() + Send + Sync>;
type Listings = HashMap<Vec<String>, (Arc<Listing>, Instant)>;

#[derive(Deserialize, Clone, Debug, PartialEq)]
pub struct Folder {
    pub id: String,
    pub name: String,
    #[serde(default)]
    pub count: u64,
}

#[derive(Deserialize, Clone, Debug, PartialEq)]
pub struct File {
    /// The document id.
    pub id: String,
    pub name: String,
    pub size: u64,
    pub modified: String,
    #[serde(default)]
    pub created: String,
    /// original | pdf (the machine-made PDF of a web page or an Office file)
    #[serde(default)]
    pub kind: String,
}

impl File {
    pub fn modified_time(&self) -> SystemTime {
        parse_time(&self.modified).unwrap_or(UNIX_EPOCH)
    }

    pub fn created_time(&self) -> SystemTime {
        parse_time(&self.created).unwrap_or_else(|| self.modified_time())
    }
}

#[derive(Deserialize, Clone, Debug, PartialEq, Default)]
pub struct Page {
    #[serde(default)]
    pub folders: Vec<Folder>,
    #[serde(default)]
    pub files: Vec<File>,
    #[serde(default)]
    pub next_offset: Option<u64>,
    #[serde(default)]
    pub change: String,
}

/// One folder, all pages together.
#[derive(Clone, Debug, PartialEq, Default)]
pub struct Listing {
    pub folders: Vec<Folder>,
    pub files: Vec<File>,
}

#[derive(Clone, Debug, PartialEq)]
pub enum Error {
    /// The folder or document is gone (deleted, the tag removed, no longer readable).
    NotFound,
    /// The person has not allowed this device to read (Settings › Desktop app › Archive as a drive).
    NoReadScope,
    /// The device token was removed in Docs.
    NotConnected,
    /// No answer, or not one of Docs.
    Offline(String),
}

impl std::fmt::Display for Error {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Error::NotFound => write!(f, "not found"),
            Error::NoReadScope => write!(f, "reading is not allowed for this device"),
            Error::NotConnected => write!(f, "not connected"),
            Error::Offline(e) => write!(f, "{e}"),
        }
    }
}

/// Where the tree comes from: Docs over HTTP (HttpSource), or a stand-in in tests.
pub trait Source: Send + Sync {
    fn page(&self, path: &[String], offset: u64) -> Result<Page, Error>;
    fn change(&self) -> Result<String, Error>;
    /// Bytes `start..=end` of a document's file (end None: to its end).
    fn read(&self, id: &str, start: u64, end: Option<u64>) -> Result<Vec<u8>, Error>;
}

/// A place in the tree.
#[derive(Clone, Debug, PartialEq)]
pub enum Node {
    Dir(Vec<String>),
    /// The folder "Eingang" at the top: files dropped there are uploaded.
    Inbox,
    File(File),
}

impl Node {
    pub fn is_dir(&self) -> bool {
        !matches!(self, Node::File(_))
    }
}

#[derive(Default)]
struct Contents {
    files: HashMap<String, (String, Arc<Vec<u8>>, Instant)>,
    total: u64,
}

pub struct Tree {
    src: Box<dyn Source>,
    /// Name of the upload folder at the top (None: no such folder).
    inbox: Option<String>,
    listings: Mutex<Listings>,
    change: Mutex<Option<String>>,
    contents: Mutex<Contents>,
}

impl Tree {
    pub fn new(src: Box<dyn Source>, inbox: Option<String>) -> Tree {
        Tree { src, inbox, listings: Mutex::new(HashMap::new()), change: Mutex::new(None), contents: Mutex::new(Contents::default()) }
    }

    pub fn inbox_name(&self) -> Option<&str> {
        self.inbox.as_deref()
    }

    /// A folder with all its pages (from the cache while the change token stays and it is young enough).
    pub fn listing(&self, path: &[String]) -> Result<Arc<Listing>, Error> {
        if let Some((l, at)) = self.listings.lock().unwrap().get(path)
            && at.elapsed() < LISTING_MAX_AGE
        {
            return Ok(l.clone());
        }
        let mut out = Listing::default();
        let mut offset = 0;
        let mut change = String::new();
        loop {
            let p = self.src.page(path, offset)?;
            if offset == 0 {
                out.folders = p.folders;
                change = p.change;
            }
            out.files.extend(p.files);
            match p.next_offset {
                Some(n) if n > offset => offset = n,
                _ => break,
            }
        }
        let l = Arc::new(out);
        {
            let mut known = self.change.lock().unwrap();
            if known.as_deref().is_some_and(|k| !change.is_empty() && k != change) {
                // Docs changed while we were away: everything else listed is old
                self.listings.lock().unwrap().clear();
            }
            if !change.is_empty() {
                *known = Some(change);
            }
        }
        self.listings.lock().unwrap().insert(path.to_vec(), (l.clone(), Instant::now()));
        Ok(l)
    }

    /// The entries of a folder, the upload folder first at the top.
    pub fn children(&self, node: &Node) -> Result<Vec<(String, Node)>, Error> {
        let path = match node {
            Node::Dir(p) => p,
            Node::Inbox => return Ok(Vec::new()),
            Node::File(_) => return Err(Error::NotFound),
        };
        let l = self.listing(path)?;
        let mut out = Vec::with_capacity(l.folders.len() + l.files.len() + 1);
        if path.is_empty()
            && let Some(name) = &self.inbox
        {
            out.push((name.clone(), Node::Inbox));
        }
        for f in &l.folders {
            let mut p = path.clone();
            p.push(f.id.clone());
            out.push((f.name.clone(), Node::Dir(p)));
        }
        for f in &l.files {
            out.push((f.name.clone(), Node::File(f.clone())));
        }
        Ok(out)
    }

    /// The entry of this name in a folder: exactly, else ignoring letter case (Windows and macOS do).
    pub fn child(&self, parent: &Node, name: &str) -> Result<Option<Node>, Error> {
        let kids = self.children(parent)?;
        if let Some((_, n)) = kids.iter().find(|(k, _)| k == name) {
            return Ok(Some(n.clone()));
        }
        let low = name.to_lowercase();
        Ok(kids.into_iter().find(|(k, _)| k.to_lowercase() == low).map(|(_, n)| n))
    }

    /// The node at this path of names from the top (None: there is none).
    pub fn resolve<S: AsRef<str>>(&self, names: &[S]) -> Result<Option<Node>, Error> {
        let mut node = Node::Dir(Vec::new());
        for n in names {
            match self.child(&node, n.as_ref())? {
                Some(next) => node = next,
                None => return Ok(None),
            }
        }
        Ok(Some(node))
    }

    /// Asks Docs for its change token; on a change, forgets every listing and kept file. True: something changed.
    pub fn poll(&self) -> Result<bool, Error> {
        let now = self.src.change()?;
        let mut known = self.change.lock().unwrap();
        let changed = known.as_deref() != Some(now.as_str());
        if changed {
            let first = known.is_none();
            *known = Some(now);
            drop(known);
            self.forget();
            return Ok(!first);
        }
        Ok(false)
    }

    /// Lists everything again at the next look (a missed change, the app's window got the focus after a long time).
    pub fn forget(&self) {
        self.listings.lock().unwrap().clear();
        *self.contents.lock().unwrap() = Contents::default();
    }

    /// Bytes `start..=end` of a document's file straight from Docs (Windows keeps what it got itself).
    pub fn fetch(&self, id: &str, start: u64, end: Option<u64>) -> Result<Vec<u8>, Error> {
        self.src.read(id, start, end)
    }

    /// Lists this folder again at the next look.
    pub fn forget_one(&self, path: &[String]) {
        self.listings.lock().unwrap().remove(path);
    }

    /// `size` bytes of a file from `offset` (fewer at its end).
    pub fn read(&self, f: &File, offset: u64, size: u64) -> Result<Vec<u8>, Error> {
        if offset >= f.size || size == 0 {
            return Ok(Vec::new());
        }
        let end = (offset + size).min(f.size);
        if f.size <= CACHE_FILE_MAX {
            let data = self.whole(f)?;
            let a = (offset as usize).min(data.len());
            let b = (end as usize).min(data.len());
            return Ok(data[a..b].to_vec());
        }
        self.src.read(&f.id, offset, Some(end - 1))
    }

    /// The whole file (kept for the next read).
    pub fn whole(&self, f: &File) -> Result<Arc<Vec<u8>>, Error> {
        if let Some((m, d, _)) = self.contents.lock().unwrap().files.get(&f.id)
            && *m == f.modified
        {
            return Ok(d.clone());
        }
        let data = Arc::new(self.src.read(&f.id, 0, None)?);
        let mut c = self.contents.lock().unwrap();
        let len = data.len() as u64;
        if len <= CACHE_FILE_MAX {
            if let Some((_, old, _)) = c.files.remove(&f.id) {
                c.total -= old.len() as u64;
            }
            while c.total + len > CACHE_TOTAL {
                let Some(oldest) = c.files.iter().min_by_key(|(_, (_, _, at))| *at).map(|(k, _)| k.clone()) else { break };
                if let Some((_, d, _)) = c.files.remove(&oldest) {
                    c.total -= d.len() as u64;
                }
            }
            c.total += len;
            c.files.insert(f.id.clone(), (f.modified.clone(), data.clone(), Instant::now()));
        }
        Ok(data)
    }
}

/// "2026-12-28T10:11:12.123456Z" / "+00:00" / "+01:00" (what Docs sends) → a point in time.
pub fn parse_time(s: &str) -> Option<SystemTime> {
    let s = s.trim();
    if s.len() < 19 {
        return None;
    }
    let num = |a: usize, b: usize| s.get(a..b)?.parse::<i64>().ok();
    let (y, mo, d, h, mi, sec) = (num(0, 4)?, num(5, 7)?, num(8, 10)?, num(11, 13)?, num(14, 16)?, num(17, 19)?);
    let mut rest = &s[19..];
    let mut nanos: i64 = 0;
    if let Some(frac) = rest.strip_prefix('.') {
        let digits: String = frac.chars().take_while(|c| c.is_ascii_digit()).collect();
        rest = &frac[digits.len()..];
        let padded: String = digits.chars().chain(std::iter::repeat('0')).take(9).collect();
        nanos = padded.parse().ok()?;
    }
    let offset = match rest {
        "" | "Z" | "z" => 0,
        r if r.len() == 6 && (r.starts_with('+') || r.starts_with('-')) => {
            let sign = if r.starts_with('-') { -1 } else { 1 };
            sign * (r.get(1..3)?.parse::<i64>().ok()? * 3600 + r.get(4..6)?.parse::<i64>().ok()? * 60)
        }
        _ => return None,
    };
    // days from civil (Howard Hinnant)
    let yy = if mo <= 2 { y - 1 } else { y };
    let era = yy.div_euclid(400);
    let yoe = yy - era * 400;
    let doy = (153 * (mo + if mo > 2 { -3 } else { 9 }) + 2) / 5 + d - 1;
    let doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
    let days = era * 146097 + doe - 719468;
    let secs = days * 86400 + h * 3600 + mi * 60 + sec - offset;
    if secs < 0 {
        return Some(UNIX_EPOCH);
    }
    Some(UNIX_EPOCH + Duration::from_secs(secs as u64) + Duration::from_nanos(nanos as u64))
}

/// Docs over HTTP with the profile's device token (or none: Docs without sign-in, the own Docs' service token).
pub struct HttpSource {
    http: reqwest::blocking::Client,
    server: String,
    token: Option<String>,
    lang: String,
}

impl HttpSource {
    pub fn new(server: &str, token: Option<String>, lang: &str) -> HttpSource {
        let http = reqwest::blocking::Client::builder()
            .user_agent(concat!("docs-desktop/", env!("CARGO_PKG_VERSION")))
            .connect_timeout(Duration::from_secs(10))
            .timeout(Duration::from_secs(600))
            .build()
            .expect("HTTP client");
        HttpSource { http, server: server.trim_end_matches('/').to_string(), token, lang: lang.to_string() }
    }

    fn get(&self, path: &str, query: &[(&str, String)]) -> reqwest::blocking::RequestBuilder {
        let base = format!("{}/api/v1/device/{path}", self.server);
        let url = reqwest::Url::parse_with_params(&base, query).map(|u| u.to_string()).unwrap_or(base);
        let r = self.http.get(url);
        match &self.token {
            Some(t) => r.bearer_auth(t),
            None => r,
        }
    }
}

/// What an answer of the drive routes means.
pub fn status_error(status: u16, body: &str) -> Error {
    match status {
        404 => Error::NotFound,
        403 if body.contains("device_read_scope") => Error::NoReadScope,
        401 | 403 => Error::NotConnected,
        s => Error::Offline(format!("HTTP {s}")),
    }
}

impl Source for HttpSource {
    fn page(&self, path: &[String], offset: u64) -> Result<Page, Error> {
        let mut q: Vec<(&str, String)> = path.iter().map(|p| ("path", p.clone())).collect();
        q.push(("offset", offset.to_string()));
        q.push(("limit", "2000".into()));
        q.push(("lang", self.lang.clone()));
        let r = self.get("drive", &q).timeout(Duration::from_secs(60)).send().map_err(|e| Error::Offline(e.to_string()))?;
        let status = r.status().as_u16();
        let body = r.text().map_err(|e| Error::Offline(e.to_string()))?;
        if status != 200 {
            return Err(status_error(status, &body));
        }
        serde_json::from_str(&body).map_err(|e| Error::Offline(format!("unexpected answer: {e}")))
    }

    fn change(&self) -> Result<String, Error> {
        let r = self
            .get("drive/change", &[("lang", self.lang.clone())])
            .timeout(Duration::from_secs(30))
            .send()
            .map_err(|e| Error::Offline(e.to_string()))?;
        let status = r.status().as_u16();
        let body = r.text().map_err(|e| Error::Offline(e.to_string()))?;
        if status != 200 {
            return Err(status_error(status, &body));
        }
        let v: serde_json::Value = serde_json::from_str(&body).map_err(|e| Error::Offline(e.to_string()))?;
        Ok(v.get("change").and_then(|c| c.as_str()).unwrap_or_default().to_string())
    }

    fn read(&self, id: &str, start: u64, end: Option<u64>) -> Result<Vec<u8>, Error> {
        if !id.chars().all(|c| c.is_ascii_alphanumeric() || c == '-') {
            return Err(Error::NotFound);
        }
        let mut r = self.get(&format!("drive/files/{id}"), &[]);
        if start > 0 || end.is_some() {
            r = r.header("Range", format!("bytes={start}-{}", end.map(|e| e.to_string()).unwrap_or_default()));
        }
        let r = r.send().map_err(|e| Error::Offline(e.to_string()))?;
        let status = r.status().as_u16();
        if status != 200 && status != 206 {
            let body = r.text().unwrap_or_default();
            return Err(status_error(status, &body));
        }
        let ranged = status == 206;
        let data = r.bytes().map_err(|e| Error::Offline(e.to_string()))?.to_vec();
        if !ranged && (start > 0 || end.is_some()) {
            // a proxy that dropped the range: cut it here
            let a = (start as usize).min(data.len());
            let b = end.map(|e| (e as usize + 1).min(data.len())).unwrap_or(data.len());
            return Ok(data[a..b].to_vec());
        }
        Ok(data)
    }
}

/// `path`, or "name (2).ext", "name (3).ext" … next to it when that is taken.
pub fn unique_path(path: &std::path::Path) -> std::path::PathBuf {
    if !path.exists() {
        return path.to_path_buf();
    }
    let stem = path.file_stem().map(|s| s.to_string_lossy().to_string()).unwrap_or_default();
    let ext = path.extension().map(|e| format!(".{}", e.to_string_lossy())).unwrap_or_default();
    let parent = path.parent().unwrap_or(std::path::Path::new(""));
    (2..).map(|n| parent.join(format!("{stem} ({n}){ext}"))).find(|p| !p.exists()).unwrap()
}

/// A safe folder name from a profile's label ("Docs (Anna)"): no characters Windows refuses, no trailing dot.
pub fn folder_label(label: &str) -> String {
    let clean: String = label.chars().map(|c| if c.is_control() || "<>:\"/\\|?*".contains(c) { '_' } else { c }).collect();
    let clean = clean.trim().trim_end_matches(['.', ' ']).to_string();
    let clean: String = clean.chars().take(60).collect();
    if clean.is_empty() { "Docs".into() } else { format!("Docs ({clean})") }
}

/// A file name in the upload folder that is still being written or is a temporary file of an editor: left alone.
pub fn ignored_upload(name: &str) -> bool {
    let low = name.to_lowercase();
    low.starts_with("~$")
        || low.starts_with(".~")
        || low.starts_with('.')
        || low.ends_with(".tmp")
        || low.ends_with(".part")
        || low.ends_with(".crdownload")
        || low == "desktop.ini"
        || low == "thumbs.db"
}

#[cfg(test)]
pub mod tests {
    use super::*;
    use std::sync::atomic::{AtomicUsize, Ordering};

    type Dirs = HashMap<Vec<String>, (Vec<Folder>, Vec<File>)>;

    /// A Docs in memory: folders by path, files by id; counts the requests.
    #[derive(Default)]
    pub struct Fake {
        pub dirs: Mutex<Dirs>,
        pub data: Mutex<HashMap<String, Vec<u8>>>,
        pub token: Mutex<String>,
        pub pages: AtomicUsize,
        pub reads: AtomicUsize,
        pub page_size: usize,
    }

    pub fn file(id: &str, name: &str, data: &[u8]) -> File {
        File {
            id: id.into(),
            name: name.into(),
            size: data.len() as u64,
            modified: "2026-12-28T10:00:00Z".into(),
            created: String::new(),
            kind: "original".into(),
        }
    }

    pub fn folder(id: &str, name: &str) -> Folder {
        Folder { id: id.into(), name: name.into(), count: 1 }
    }

    impl Fake {
        /// Tags A and B, the document "a-b" carries both, "a" only A; "Jahre/2026" lists both.
        pub fn sample() -> Fake {
            let f = Fake { page_size: 1000, ..Default::default() };
            *f.token.lock().unwrap() = "t1".into();
            let p = |s: &[&str]| s.iter().map(|x| x.to_string()).collect::<Vec<_>>();
            let ab = file("d1", "2026-01-02 a-b.txt", b"Brief an A und B");
            let a = file("d2", "2026-01-03 a.pdf", b"%PDF nur A");
            let mut d = f.dirs.lock().unwrap();
            d.insert(p(&[]), (vec![folder("tags", "Schlagworte"), folder("years", "Jahre")], vec![]));
            d.insert(p(&["tags"]), (vec![folder("t.A", "A"), folder("t.B", "B")], vec![]));
            d.insert(p(&["tags", "t.A"]), (vec![folder("t.B", "B")], vec![ab.clone(), a.clone()]));
            d.insert(p(&["tags", "t.A", "t.B"]), (vec![], vec![ab.clone()]));
            d.insert(p(&["tags", "t.B"]), (vec![folder("t.A", "A")], vec![ab.clone()]));
            d.insert(p(&["tags", "t.B", "t.A"]), (vec![], vec![ab.clone()]));
            d.insert(p(&["years"]), (vec![folder("y.2026", "2026")], vec![]));
            d.insert(p(&["years", "y.2026"]), (vec![], vec![ab, a]));
            drop(d);
            f.data.lock().unwrap().insert("d1".into(), b"Brief an A und B".to_vec());
            f.data.lock().unwrap().insert("d2".into(), b"%PDF nur A".to_vec());
            f
        }
    }

    impl Source for Arc<Fake> {
        fn page(&self, path: &[String], offset: u64) -> Result<Page, Error> {
            self.pages.fetch_add(1, Ordering::SeqCst);
            let d = self.dirs.lock().unwrap();
            let (folders, files) = d.get(path).ok_or(Error::NotFound)?;
            let n = self.page_size.max(1);
            let off = offset as usize;
            let page: Vec<File> = files.iter().skip(off).take(n).cloned().collect();
            Ok(Page {
                folders: if off == 0 { folders.clone() } else { vec![] },
                next_offset: if off + n < files.len() { Some((off + n) as u64) } else { None },
                files: page,
                change: self.token.lock().unwrap().clone(),
            })
        }

        fn change(&self) -> Result<String, Error> {
            Ok(self.token.lock().unwrap().clone())
        }

        fn read(&self, id: &str, start: u64, end: Option<u64>) -> Result<Vec<u8>, Error> {
            self.reads.fetch_add(1, Ordering::SeqCst);
            let d = self.data.lock().unwrap();
            let data = d.get(id).ok_or(Error::NotFound)?;
            let a = (start as usize).min(data.len());
            let b = end.map(|e| (e as usize + 1).min(data.len())).unwrap_or(data.len());
            Ok(data[a..b].to_vec())
        }
    }

    fn tree(f: &Arc<Fake>) -> Tree {
        Tree::new(Box::new(f.clone()), Some("Eingang".into()))
    }

    #[test]
    fn drill_down_to_a_single_document() {
        let f = Arc::new(Fake::sample());
        let t = tree(&f);
        let top: Vec<String> = t.children(&Node::Dir(vec![])).unwrap().into_iter().map(|(n, _)| n).collect();
        assert_eq!(top, ["Eingang", "Schlagworte", "Jahre"]);
        let Some(Node::File(doc)) = t.resolve(&["Schlagworte", "A", "B", "2026-01-02 a-b.txt"]).unwrap() else { panic!() };
        assert_eq!(doc.id, "d1");
        // the same document under B › A, and by letter case as Windows looks it up
        let Some(Node::File(again)) = t.resolve(&["schlagworte", "b", "a", "2026-01-02 A-B.TXT"]).unwrap() else { panic!() };
        assert_eq!(again.id, "d1");
        assert_eq!(t.resolve(&["Schlagworte", "A", "C"]).unwrap(), None);
        assert_eq!(t.resolve(&["Eingang"]).unwrap(), Some(Node::Inbox));
        assert_eq!(t.read(&doc, 9, 100).unwrap(), b"A und B");
        assert_eq!(t.read(&doc, 100, 5).unwrap(), b"");
    }

    #[test]
    fn listings_are_kept_until_the_change_token_changes() {
        let f = Arc::new(Fake::sample());
        let t = tree(&f);
        assert!(!t.poll().unwrap()); // the first token: nothing to compare with
        t.resolve(&["Schlagworte", "A"]).unwrap();
        let before = f.pages.load(Ordering::SeqCst);
        t.resolve(&["Schlagworte", "A", "B"]).unwrap();
        t.resolve(&["Schlagworte", "A"]).unwrap();
        assert_eq!(f.pages.load(Ordering::SeqCst), before + 1); // only A › B was new
        assert!(!t.poll().unwrap());
        // a new document in A
        f.dirs.lock().unwrap().get_mut(&vec!["tags".to_string(), "t.A".to_string()]).unwrap().1.push(file("d3", "neu.txt", b"x"));
        *f.token.lock().unwrap() = "t2".into();
        assert!(t.poll().unwrap());
        assert!(matches!(t.resolve(&["Schlagworte", "A", "neu.txt"]).unwrap(), Some(Node::File(_))));
        // a listing that comes with a new token makes the others old as well
        *f.token.lock().unwrap() = "t3".into();
        f.dirs.lock().unwrap().get_mut(&vec!["tags".to_string()]).unwrap().0.push(folder("t.C", "C"));
        t.forget_one(&["tags".to_string(), "t.A".to_string()]);
        t.resolve(&["Schlagworte", "A", "neu.txt"]).unwrap();
        assert!(t.resolve(&["Schlagworte", "C"]).unwrap().is_some());
    }

    #[test]
    fn pages_and_kept_contents() {
        let f = Arc::new(Fake { page_size: 2, ..Fake::sample() });
        *f.token.lock().unwrap() = "t1".into();
        let files: Vec<File> = (0..5).map(|i| file(&format!("x{i}"), &format!("f{i}.txt"), b"abc")).collect();
        for x in &files {
            f.data.lock().unwrap().insert(x.id.clone(), b"abc".to_vec());
        }
        f.dirs.lock().unwrap().insert(vec!["years".into(), "y.2025".into()], (vec![], files));
        let t = tree(&f);
        let l = t.listing(&["years".to_string(), "y.2025".to_string()]).unwrap();
        assert_eq!(l.files.len(), 5);
        let one = l.files[0].clone();
        for i in 0..3 {
            assert_eq!(t.read(&one, i, 1).unwrap(), vec![b"abc"[i as usize]]);
        }
        assert_eq!(f.reads.load(Ordering::SeqCst), 1); // read once, the rest from memory
    }

    #[test]
    fn times_and_errors() {
        let t = parse_time("2026-12-28T10:11:12.5Z").unwrap();
        assert_eq!(t.duration_since(UNIX_EPOCH).unwrap().as_millis(), 1_798_452_672_500);
        assert_eq!(parse_time("2026-12-28T11:11:12+01:00").unwrap(), parse_time("2026-12-28T10:11:12Z").unwrap());
        assert_eq!(parse_time("1970-01-01T00:00:00"), Some(UNIX_EPOCH));
        assert_eq!(parse_time("gestern"), None);
        assert_eq!(status_error(403, r#"{"code":"device_read_scope"}"#), Error::NoReadScope);
        assert_eq!(status_error(401, ""), Error::NotConnected);
        assert_eq!(status_error(404, ""), Error::NotFound);
        assert!(matches!(status_error(502, ""), Error::Offline(_)));
        assert!(ignored_upload("~$Brief.docx") && ignored_upload("x.crdownload") && ignored_upload("desktop.ini"));
        assert!(!ignored_upload("Rechnung.pdf"));
    }
}
