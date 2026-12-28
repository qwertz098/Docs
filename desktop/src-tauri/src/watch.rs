//! A watched folder of a profile (folders.rs), read the way the server reads its personal drop folders (backend
//! sources.py): every file below the folder, sub-folder names become tags (or what the folder's levels say);
//! symbolic links, names starting with a dot, partial downloads, empty files, the folder's exclude patterns and the
//! app's own sub-folders are skipped. A file is taken only when its size and time did not change between two looks (a
//! scanner or a copy may still be writing). Afterwards it stays, moves to the "sent" sub-folder (or "Docs-abgelehnt"
//! when Docs refused it), keeping its sub-folder path, or is deleted – as the folder says (worker.rs).

use crate::config::{REFUSED_DIR, SERVER_DONE_DIR};
use crate::folders::excluded;
use std::collections::{HashMap, HashSet};
use std::fs;
use std::io;
use std::path::{Path, PathBuf};
use std::time::SystemTime;

#[derive(Debug, Clone, PartialEq)]
pub struct Candidate {
    pub path: PathBuf,
    /// Sub-folder names between the watched folder and the file.
    pub tags: Vec<String>,
    /// The path below the watched folder, "/" between the parts (the key of the sent-files state).
    pub rel: String,
    pub size: u64,
    pub modified: Option<SystemTime>,
}

/// Files a program is still writing, hidden ones and links: never sent, whatever the folder's patterns say.
fn ignored(name: &str) -> bool {
    let lower = name.to_lowercase();
    name.starts_with('.')
        || name.starts_with("~$")
        || [".tmp", ".part", ".crdownload", ".partial", ".download", ".lnk"].iter().any(|s| lower.ends_with(s))
}

/// How one folder is read: its "sent" sub-folder (skipped at the top) and its exclude patterns.
#[derive(Debug, Clone, Default)]
pub struct Rules<'a> {
    pub sent_dir: &'a str,
    pub exclude: &'a [String],
}

#[derive(Default)]
pub struct Watcher {
    last: HashMap<PathBuf, (u64, Option<SystemTime>)>,
}

impl Watcher {
    /// The files that are ready – seen with the same size and time at the previous look – and the paths (`rel`) of
    /// every file there is now (for forgetting files that are gone).
    pub fn look(&mut self, root: &Path, rules: &Rules) -> (Vec<Candidate>, HashSet<String>) {
        let now = list(root, rules);
        let mut out = Vec::new();
        let mut next = HashMap::new();
        let mut present = HashSet::new();
        for c in now {
            if self.last.get(&c.path) == Some(&(c.size, c.modified)) {
                out.push(c.clone());
            }
            present.insert(c.rel.clone());
            next.insert(c.path, (c.size, c.modified));
        }
        self.last = next;
        (out, present)
    }

    /// The files that are ready (`look` without the list of all).
    pub fn ready(&mut self, root: &Path, rules: &Rules) -> Vec<Candidate> {
        self.look(root, rules).0
    }
}

/// Every file below `root` with its sub-folder names, sorted.
pub fn list(root: &Path, rules: &Rules) -> Vec<Candidate> {
    let mut out = Vec::new();
    let mut stack = vec![root.to_path_buf()];
    while let Some(dir) = stack.pop() {
        let Ok(entries) = fs::read_dir(&dir) else { continue };
        for e in entries.flatten() {
            let name = e.file_name().to_string_lossy().to_string();
            let Ok(ft) = e.file_type() else { continue };
            if ft.is_symlink() || ignored(&name) {
                continue;
            }
            let path = e.path();
            let rel = rel_of(root, &path);
            if excluded(rules.exclude, &rel, ft.is_dir()) {
                continue;
            }
            if ft.is_dir() {
                let top = dir == root;
                if !(top && (name == rules.sent_dir || name == REFUSED_DIR || name == SERVER_DONE_DIR)) {
                    stack.push(path);
                }
                continue;
            }
            if !ft.is_file() {
                continue;
            }
            let Ok(meta) = e.metadata() else { continue };
            if meta.len() == 0 {
                continue;
            }
            let tags = path
                .parent()
                .and_then(|p| p.strip_prefix(root).ok())
                .map(|rel| rel.components().map(|c| c.as_os_str().to_string_lossy().to_string()).collect())
                .unwrap_or_default();
            out.push(Candidate { path, tags, rel, size: meta.len(), modified: meta.modified().ok() });
        }
    }
    out.sort_by(|a, b| a.path.cmp(&b.path));
    out
}

/// `path` below `root` with "/" between the parts.
pub fn rel_of(root: &Path, path: &Path) -> String {
    path.strip_prefix(root)
        .map(|r| r.components().map(|c| c.as_os_str().to_string_lossy().to_string()).collect::<Vec<_>>().join("/"))
        .unwrap_or_default()
}

/// Moves a file of the watched folder into `root/<sub>/<its sub-folders>/`, with " (2)", " (3)" … when the name is
/// taken there. Refuses anything outside `root`.
pub fn move_into(root: &Path, file: &Path, sub: &str) -> io::Result<PathBuf> {
    let rel = file.strip_prefix(root).map_err(|_| io::Error::other("file outside the watched folder"))?;
    let target = unique(&root.join(sub).join(rel));
    if let Some(parent) = target.parent() {
        fs::create_dir_all(parent)?;
    }
    match fs::rename(file, &target) {
        Ok(()) => Ok(target),
        Err(_) => {
            // another drive or a share that refuses renames: copy, then remove
            fs::copy(file, &target)?;
            fs::remove_file(file)?;
            Ok(target)
        }
    }
}

/// `path`, or the first free "name (n).ext" next to it.
pub fn unique(path: &Path) -> PathBuf {
    if !path.exists() {
        return path.to_path_buf();
    }
    let stem = path.file_stem().map(|s| s.to_string_lossy().to_string()).unwrap_or_default();
    let ext = path.extension().map(|e| format!(".{}", e.to_string_lossy())).unwrap_or_default();
    let parent = path.parent().unwrap_or(Path::new(""));
    (2..).map(|n| parent.join(format!("{stem} ({n}){ext}"))).find(|p| !p.exists()).unwrap()
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::config::random_hex;

    fn tmp() -> PathBuf {
        let d = std::env::temp_dir().join(format!("docs-watch-{}", random_hex(6)));
        fs::create_dir_all(&d).unwrap();
        d
    }

    #[test]
    fn files_are_taken_after_two_equal_looks_with_folder_tags() {
        let root = tmp();
        fs::create_dir_all(root.join("Rechnungen/Strom")).unwrap();
        fs::write(root.join("a.pdf"), b"%PDF-1.4 a").unwrap();
        fs::write(root.join("Rechnungen/Strom/b.pdf"), b"%PDF-1.4 b").unwrap();
        let mut w = Watcher::default();
        let rules = Rules { sent_dir: "Gesendet", exclude: &[] };
        assert!(w.ready(&root, &rules).is_empty()); // first look: not yet stable
        let (ready, present) = w.look(&root, &rules);
        assert_eq!(present, HashSet::from(["a.pdf".to_string(), "Rechnungen/Strom/b.pdf".into()]));
        assert_eq!(ready.len(), 2);
        let tags = |name: &str| ready.iter().find(|c| c.path.ends_with(name)).unwrap().tags.clone();
        assert_eq!(tags("a.pdf"), Vec::<String>::new());
        assert_eq!(tags("b.pdf"), vec!["Rechnungen".to_string(), "Strom".to_string()]);
        // still growing: not taken
        fs::write(root.join("a.pdf"), b"%PDF-1.4 a, longer now").unwrap();
        let ready = w.ready(&root, &rules);
        assert_eq!(ready.len(), 1);
        fs::remove_dir_all(root).unwrap();
    }

    #[test]
    fn own_folders_temp_files_and_empty_files_are_skipped() {
        let root = tmp();
        for d in ["Gesendet", "Docs-abgelehnt", "Docs-abgelegt", ".hidden", "Sub/Gesendet"] {
            fs::create_dir_all(root.join(d)).unwrap();
            fs::write(root.join(d).join("x.pdf"), b"x").unwrap();
        }
        for f in ["scan.tmp", "load.crdownload", "~$doc.docx", ".dot", "Thumbs.db", "empty.pdf", "Notiz.bak"] {
            fs::write(root.join(f), if f == "empty.pdf" { &b""[..] } else { &b"x"[..] }).unwrap();
        }
        fs::create_dir_all(root.join("Entwürfe")).unwrap();
        fs::write(root.join("Entwürfe/e.pdf"), b"x").unwrap();
        let names = |rules: &Rules| -> Vec<String> { list(&root, rules).into_iter().map(|c| c.rel).collect() };
        // only the top-level "Gesendet" is the app's folder; a sub-folder of that name is a normal tag folder
        let exclude = vec!["Thumbs.db".to_string(), "*.bak".into(), "Entwürfe".into()];
        assert_eq!(names(&Rules { sent_dir: "Gesendet", exclude: &exclude }), vec!["Sub/Gesendet/x.pdf".to_string()]);
        // without patterns the system's files are documents like any other; partial downloads never are
        assert_eq!(
            names(&Rules { sent_dir: "Gesendet", exclude: &[] }),
            vec!["Entwürfe/e.pdf".to_string(), "Notiz.bak".into(), "Sub/Gesendet/x.pdf".into(), "Thumbs.db".into()]
        );
        fs::remove_dir_all(root).unwrap();
    }

    #[test]
    fn move_keeps_sub_folders_and_never_overwrites() {
        let root = tmp();
        fs::create_dir_all(root.join("A")).unwrap();
        fs::write(root.join("A/x.pdf"), b"1").unwrap();
        let t1 = move_into(&root, &root.join("A/x.pdf"), "Gesendet").unwrap();
        assert_eq!(t1, root.join("Gesendet/A/x.pdf"));
        fs::write(root.join("A/x.pdf"), b"2").unwrap();
        let t2 = move_into(&root, &root.join("A/x.pdf"), "Gesendet").unwrap();
        assert_eq!(t2, root.join("Gesendet/A/x (2).pdf"));
        assert_eq!(fs::read(t1).unwrap(), b"1");
        assert!(move_into(&root, Path::new("/elsewhere/x.pdf"), "Gesendet").is_err());
        fs::remove_dir_all(root).unwrap();
    }
}
