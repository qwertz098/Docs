//! What the app knows of the files of a profile's watched folders (decision 2026-12-28): for each file it sent, its
//! SHA-256, size, time and the document Docs made of it; and every checksum sent. A file that stays in its folder is
//! not hashed again while its size and time are the same, a renamed or copied file (same checksum) is not sent again,
//! and a changed file (same path, new checksum) becomes a new version of its document.
//!
//! One file per profile, <app data>/sent/<profile>.json, readable only by the OS user; a damaged one is set aside and
//! the app starts afresh (Docs' own duplicate check and device.has_files then keep it from sending files twice).

use serde::{Deserialize, Serialize};
use std::collections::{HashMap, HashSet};
use std::fs;
use std::path::{Path, PathBuf};
use std::time::{SystemTime, UNIX_EPOCH};

#[derive(Serialize, Deserialize, Clone, Debug, PartialEq)]
pub struct Entry {
    pub sha256: String,
    pub size: u64,
    /// Modification time in milliseconds since 1970 (None: the system gives none).
    #[serde(default)]
    pub modified: Option<u128>,
    /// The document Docs made of the file (or holds it in), when Docs said so.
    #[serde(default)]
    pub doc: Option<String>,
    /// Docs refused this content: not tried again until the file changes.
    #[serde(default)]
    pub refused: bool,
}

#[derive(Serialize, Deserialize, Default, Debug, PartialEq)]
struct State {
    /// "<folder id>/<path below the folder>" → what was sent from there.
    #[serde(default)]
    files: HashMap<String, Entry>,
    /// Every checksum Docs has from this profile → its document (None: Docs did not say).
    #[serde(default)]
    hashes: HashMap<String, Option<String>>,
}

/// What to do with a file whose content (checksum) is known now.
#[derive(Debug, Clone, PartialEq)]
pub enum Plan {
    /// Docs has this content: nothing is sent; the file is remembered with this document.
    Known(Option<String>),
    /// The file changed where it lies: a new version of this document.
    Version(String),
    /// A file Docs does not have.
    New,
}

pub struct Store {
    path: PathBuf,
    state: State,
    dirty: bool,
}

pub fn millis(t: Option<SystemTime>) -> Option<u128> {
    t.and_then(|t| t.duration_since(UNIX_EPOCH).ok()).map(|d| d.as_millis())
}

pub fn key(folder: &str, rel: &str) -> String {
    format!("{folder}/{rel}")
}

impl Store {
    pub fn path_for(data_dir: &Path, profile: &str) -> PathBuf {
        data_dir.join("sent").join(format!("{}.json", crate::config::safe_id(profile)))
    }

    pub fn open(data_dir: &Path, profile: &str) -> Store {
        let path = Self::path_for(data_dir, profile);
        let state = match fs::read(&path) {
            Ok(b) => serde_json::from_slice(&b).unwrap_or_else(|_| {
                let _ = fs::rename(&path, path.with_extension("json.broken"));
                State::default()
            }),
            Err(_) => State::default(),
        };
        Store { path, state, dirty: false }
    }

    /// The entry of a file that did not change since it was sent (same size and time): no need to read it again.
    pub fn unchanged(&self, key: &str, size: u64, modified: Option<SystemTime>) -> Option<&Entry> {
        self.state.files.get(key).filter(|e| e.size == size && e.modified == millis(modified) && e.modified.is_some())
    }

    /// Known content (sent from this profile before, from anywhere) → its document.
    pub fn known(&self, sha: &str) -> Option<Option<String>> {
        self.state.hashes.get(sha).cloned()
    }

    /// What to do with a file at `key` with this checksum, before asking Docs. `versions`: a changed file becomes a new
    /// version (the folder keeps its files); else a file at a path that was sent before is a new file.
    pub fn plan(&self, key: &str, sha: &str, versions: bool) -> Plan {
        if let Some(doc) = self.known(sha) {
            return Plan::Known(doc);
        }
        match self.state.files.get(key) {
            Some(e) if versions && e.sha256 != sha && !e.refused => match &e.doc {
                Some(d) => Plan::Version(d.clone()),
                None => Plan::New,
            },
            _ => Plan::New,
        }
    }

    /// Docs has this file (sent now, or known already).
    pub fn sent(&mut self, key: &str, sha: &str, size: u64, modified: Option<SystemTime>, doc: Option<String>) {
        let doc = doc.or_else(|| self.known(sha).flatten());
        self.state.hashes.insert(sha.to_string(), doc.clone());
        self.state.files.insert(key.to_string(), Entry { sha256: sha.into(), size, modified: millis(modified), doc, refused: false });
        self.dirty = true;
    }

    /// Docs refused the file: kept from being tried every round; the document of an earlier version stays its target.
    pub fn refused(&mut self, key: &str, sha: &str, size: u64, modified: Option<SystemTime>) {
        let doc = self.state.files.get(key).and_then(|e| e.doc.clone());
        self.state.files.insert(key.to_string(), Entry { sha256: sha.into(), size, modified: millis(modified), doc, refused: true });
        self.dirty = true;
    }

    /// The file left its place (moved to "sent", deleted, renamed): only its checksum is still remembered.
    pub fn gone(&mut self, key: &str) {
        if self.state.files.remove(key).is_some() {
            self.dirty = true;
        }
    }

    /// Files of `folder` that are no longer there (`present`: the paths there are now).
    pub fn forget_missing(&mut self, folder: &str, present: &HashSet<String>) {
        let prefix = format!("{folder}/");
        let before = self.state.files.len();
        self.state.files.retain(|k, _| !k.starts_with(&prefix) || present.contains(&k[prefix.len()..]));
        self.dirty |= before != self.state.files.len();
    }

    /// Files of folders the profile no longer has.
    pub fn retain_folders(&mut self, folders: &[String]) {
        let before = self.state.files.len();
        self.state.files.retain(|k, _| folders.iter().any(|f| k.starts_with(&format!("{f}/"))));
        self.dirty |= before != self.state.files.len();
    }

    pub fn save(&mut self) -> std::io::Result<()> {
        if !self.dirty {
            return Ok(());
        }
        crate::config::write_private(&self.path, &serde_json::to_vec(&self.state).map_err(std::io::Error::other)?)?;
        self.dirty = false;
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::config::random_hex;
    use std::time::Duration;

    fn tmp() -> PathBuf {
        std::env::temp_dir().join(format!("docs-sent-{}", random_hex(6)))
    }

    #[test]
    fn sent_files_are_remembered_across_starts() {
        let dir = tmp();
        let t = Some(UNIX_EPOCH + Duration::from_secs(1_700_000_000));
        let mut s = Store::open(&dir, "anna");
        assert!(s.unchanged("f/a.pdf", 10, t).is_none());
        s.sent("f/a.pdf", "aa", 10, t, Some("d1".into()));
        s.save().unwrap();
        let s = Store::open(&dir, "anna");
        assert_eq!(s.unchanged("f/a.pdf", 10, t).unwrap().doc.as_deref(), Some("d1"));
        assert!(s.unchanged("f/a.pdf", 11, t).is_none()); // another size: read again
        assert!(s.unchanged("f/a.pdf", 10, None).is_none());
        assert_eq!(s.known("aa"), Some(Some("d1".into())));
        assert!(Store::open(&dir, "ben").known("aa").is_none()); // per profile
        fs::remove_dir_all(dir).unwrap();
    }

    #[test]
    fn versions_renames_and_copies() {
        let dir = tmp();
        let mut s = Store::open(&dir, "anna");
        s.sent("f/liste.ods", "v1", 5, None, Some("d1".into()));
        // the same file under another name (renamed, copied): known, not sent again
        assert_eq!(s.plan("f/neu.ods", "v1", true), Plan::Known(Some("d1".into())));
        // changed where it lies: a new version of its document – only where the folder keeps its files
        assert_eq!(s.plan("f/liste.ods", "v2", true), Plan::Version("d1".into()));
        assert_eq!(s.plan("f/liste.ods", "v2", false), Plan::New);
        // a renamed file that then changes: a version of the same document
        s.sent("f/neu.ods", "v1", 5, None, None);
        assert_eq!(s.plan("f/neu.ods", "v3", true), Plan::Version("d1".into()));
        // an unknown document: a new one
        s.sent("f/x.pdf", "x1", 5, None, None);
        assert_eq!(s.plan("f/x.pdf", "x2", true), Plan::New);
        // refused content is not a version target, but keeps the document for the next change
        s.refused("f/liste.ods", "v2", 6, None);
        assert_eq!(s.plan("f/liste.ods", "v2b", true), Plan::New);
        assert_eq!(s.state.files["f/liste.ods"].doc.as_deref(), Some("d1"));
        fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn files_that_are_gone_are_forgotten_but_not_their_content() {
        let dir = tmp();
        let mut s = Store::open(&dir, "anna");
        s.sent("f1/a.pdf", "a", 1, None, None);
        s.sent("f1/sub/b.pdf", "b", 1, None, None);
        s.sent("f2/c.pdf", "c", 1, None, None);
        s.forget_missing("f1", &HashSet::from(["sub/b.pdf".to_string()]));
        assert!(!s.state.files.contains_key("f1/a.pdf") && s.state.files.contains_key("f1/sub/b.pdf"));
        assert!(s.state.files.contains_key("f2/c.pdf"));
        assert!(s.known("a").is_some()); // dropped in again later: still not sent twice
        s.retain_folders(&["f1".into()]);
        assert!(!s.state.files.contains_key("f2/c.pdf"));
        s.gone("f1/sub/b.pdf");
        assert!(s.state.files.is_empty());
        fs::remove_dir_all(&dir).ok();
    }

    #[test]
    fn a_damaged_state_file_is_set_aside() {
        let dir = tmp();
        let p = Store::path_for(&dir, "anna");
        fs::create_dir_all(p.parent().unwrap()).unwrap();
        fs::write(&p, b"{broken").unwrap();
        let mut s = Store::open(&dir, "anna");
        assert!(s.known("x").is_none());
        assert!(p.with_extension("json.broken").exists());
        s.sent("f/a", "a", 1, None, None);
        s.save().unwrap();
        assert!(Store::open(&dir, "anna").known("a").is_some());
        fs::remove_dir_all(dir).unwrap();
    }
}
