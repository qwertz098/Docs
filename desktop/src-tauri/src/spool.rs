//! The offline queue of a profile for files that are not in its watched folder: "Send to › Docs", the command line
//! and scans. A file is copied in (the original stays where it was), uploaded when Docs answers, then removed. One
//! folder per profile (<app data>/queue/<profile>), so a queued file can only ever go up with its own profile's token.

use crate::watch::unique;
use std::fs;
use std::io;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};
use std::time::{SystemTime, UNIX_EPOCH};

static SEQ: AtomicU64 = AtomicU64::new(0);

pub struct Spool {
    pub dir: PathBuf,
}

impl Spool {
    pub fn new(dir: PathBuf) -> Spool {
        Spool { dir }
    }

    /// "<millis>-<seq>-<original name>": sorts in the order the files came; the name after the prefix is what Docs
    /// gets as the file name.
    fn slot(&self, name: &str) -> PathBuf {
        let ms = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_millis()).unwrap_or(0);
        let n = SEQ.fetch_add(1, Ordering::SeqCst);
        let clean: String = name.chars().map(|c| if c.is_control() || "/\\".contains(c) { '_' } else { c }).collect();
        self.dir.join(format!("{ms:013}-{n:04}-{clean}"))
    }

    pub fn add_copy(&self, src: &Path) -> io::Result<PathBuf> {
        let meta = fs::metadata(src)?;
        if !meta.is_file() {
            return Err(io::Error::other("not a file"));
        }
        let name = src.file_name().map(|n| n.to_string_lossy().to_string()).unwrap_or_else(|| "file".into());
        let data = fs::read(src)?;
        self.add_bytes(&name, &data)
    }

    pub fn add_bytes(&self, name: &str, data: &[u8]) -> io::Result<PathBuf> {
        fs::create_dir_all(&self.dir)?;
        let target = self.slot(name);
        let part = target.with_extension("part-queue");
        fs::write(&part, data)?;
        fs::rename(&part, &target)?;
        Ok(target)
    }

    /// Queued files, oldest first (half-written ones are left out).
    pub fn pending(&self) -> Vec<PathBuf> {
        let mut out: Vec<PathBuf> = fs::read_dir(&self.dir)
            .map(|rd| {
                rd.flatten()
                    .filter(|e| e.file_type().map(|t| t.is_file()).unwrap_or(false))
                    .map(|e| e.path())
                    .filter(|p| !p.to_string_lossy().ends_with(".part-queue"))
                    .collect()
            })
            .unwrap_or_default();
        out.sort();
        out
    }

    /// The file name Docs gets.
    pub fn original_name(path: &Path) -> String {
        let full = path.file_name().map(|n| n.to_string_lossy().to_string()).unwrap_or_default();
        let mut parts = full.splitn(3, '-');
        match (parts.next(), parts.next(), parts.next()) {
            (Some(_), Some(_), Some(rest)) if !rest.is_empty() => rest.to_string(),
            _ => full,
        }
    }

    /// Docs has it: out of the queue (Err: it stays, the worker remembers it was sent).
    pub fn done(&self, path: &Path) -> io::Result<()> {
        match fs::remove_file(path) {
            Err(e) if e.kind() != io::ErrorKind::NotFound => Err(e),
            _ => Ok(()),
        }
    }

    /// A refused file is kept for a look: <refused folder>/<original name>.
    pub fn refuse(&self, path: &Path, refused_dir: &Path) -> io::Result<PathBuf> {
        fs::create_dir_all(refused_dir)?;
        let target = unique(&refused_dir.join(Self::original_name(path)));
        fs::rename(path, &target).or_else(|_| fs::copy(path, &target).and_then(|_| fs::remove_file(path)))?;
        Ok(target)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::config::random_hex;

    #[test]
    fn queue_keeps_order_names_and_originals() {
        let dir = std::env::temp_dir().join(format!("docs-spool-{}", random_hex(6)));
        let src = dir.join("src");
        fs::create_dir_all(&src).unwrap();
        fs::write(src.join("Brief 1.pdf"), b"one").unwrap();
        let q = Spool::new(dir.join("queue"));
        let a = q.add_copy(&src.join("Brief 1.pdf")).unwrap();
        let b = q.add_bytes("scan-2.pdf", b"two").unwrap();
        assert!(src.join("Brief 1.pdf").exists()); // Send to keeps the original
        assert_eq!(q.pending(), vec![a.clone(), b.clone()]);
        assert_eq!(Spool::original_name(&a), "Brief 1.pdf");
        assert_eq!(Spool::original_name(&b), "scan-2.pdf");
        q.done(&a).unwrap();
        let r = q.refuse(&b, &dir.join("refused")).unwrap();
        assert_eq!(r, dir.join("refused").join("scan-2.pdf"));
        assert!(q.pending().is_empty());
        assert!(q.add_copy(&dir).is_err()); // folders are not queued
        fs::remove_dir_all(dir).unwrap();
    }
}
