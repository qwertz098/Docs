//! The watched folder of a profile, read the way the server reads its personal drop folders (backend sources.py):
//! every file below the folder, sub-folder names become tags; symbolic links, names starting with a dot, empty files
//! and the app's own sub-folders are skipped. A file is taken only when its size and time did not change between two
//! looks (a scanner or a copy may still be writing). Afterwards it moves to the "sent" sub-folder (or "Docs-abgelehnt"
//! when Docs refused it), keeping its sub-folder path.

use crate::config::{REFUSED_DIR, SERVER_DONE_DIR};
use std::collections::HashMap;
use std::fs;
use std::io;
use std::path::{Path, PathBuf};
use std::time::SystemTime;

#[derive(Debug, Clone, PartialEq)]
pub struct Candidate {
    pub path: PathBuf,
    /// Sub-folder names between the watched folder and the file.
    pub tags: Vec<String>,
}

/// Files a program is still writing or that belong to the system.
fn ignored(name: &str) -> bool {
    let lower = name.to_lowercase();
    name.starts_with('.')
        || name.starts_with("~$")
        || matches!(lower.as_str(), "desktop.ini" | "thumbs.db")
        || [".tmp", ".part", ".crdownload", ".partial", ".download", ".lnk"].iter().any(|s| lower.ends_with(s))
}

#[derive(Default)]
pub struct Watcher {
    last: HashMap<PathBuf, (u64, Option<SystemTime>)>,
}

impl Watcher {
    /// The files that are ready: seen with the same size and time at the previous look.
    pub fn ready(&mut self, root: &Path, sent_dir: &str) -> Vec<Candidate> {
        let now = list(root, sent_dir);
        let mut out = Vec::new();
        let mut next = HashMap::new();
        for (c, size, mtime) in now {
            if self.last.get(&c.path) == Some(&(size, mtime)) {
                out.push(c.clone());
            }
            next.insert(c.path, (size, mtime));
        }
        self.last = next;
        out
    }
}

/// Every file below `root` with its sub-folder names, sorted.
pub fn list(root: &Path, sent_dir: &str) -> Vec<(Candidate, u64, Option<SystemTime>)> {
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
            if ft.is_dir() {
                let top = dir == root;
                if !(top && (name == sent_dir || name == REFUSED_DIR || name == SERVER_DONE_DIR)) {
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
            out.push((Candidate { path, tags }, meta.len(), meta.modified().ok()));
        }
    }
    out.sort_by(|a, b| a.0.path.cmp(&b.0.path));
    out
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
        assert!(w.ready(&root, "Gesendet").is_empty()); // first look: not yet stable
        let ready = w.ready(&root, "Gesendet");
        assert_eq!(ready.len(), 2);
        let tags = |name: &str| ready.iter().find(|c| c.path.ends_with(name)).unwrap().tags.clone();
        assert_eq!(tags("a.pdf"), Vec::<String>::new());
        assert_eq!(tags("b.pdf"), vec!["Rechnungen".to_string(), "Strom".to_string()]);
        // still growing: not taken
        fs::write(root.join("a.pdf"), b"%PDF-1.4 a, longer now").unwrap();
        let ready = w.ready(&root, "Gesendet");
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
        for f in ["scan.tmp", "load.crdownload", "~$doc.docx", ".dot", "Thumbs.db", "empty.pdf"] {
            fs::write(root.join(f), if f == "empty.pdf" { &b""[..] } else { &b"x"[..] }).unwrap();
        }
        let names: Vec<_> =
            list(&root, "Gesendet").into_iter().map(|(c, _, _)| c.path.strip_prefix(&root).unwrap().to_path_buf()).collect();
        // only the top-level "Gesendet" is the app's folder; a sub-folder of that name is a normal tag folder
        assert_eq!(names, vec![PathBuf::from("Sub/Gesendet/x.pdf")]);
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
