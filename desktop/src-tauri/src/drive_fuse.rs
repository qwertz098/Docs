//! The archive as a drive on Linux: the tree of drive.rs as a FUSE file system (crate `fuser`, MIT, pure Rust: it
//! mounts through the kernel's /dev/fuse itself, or with `fusermount3` for a normal user; libfuse is not linked).
//!
//! Read only: opening for writing, deleting, renaming, moving, new folders and changed times answer EROFS ("read-only
//! file system") and the app says once why (drive_app.rs). The one exception is the folder "Eingang" at the top: a file
//! written there is kept in the app's data folder while it is written and, once closed (or renamed to its final name),
//! goes to the profile's upload queue and leaves the folder. Attributes and entries live one second in the kernel, so
//! a change in Docs shows at the next look after the change token changed.

use crate::drive::{Error, File, Node, Refused, Tree, Upload, ignored_upload};
use fuser::{
    Config, Errno, FileAttr, FileHandle, FileType, Filesystem, FopenFlags, Generation, INodeNo, LockOwner, MountOption, OpenAccMode,
    OpenFlags, Owner, RenameFlags, ReplyAttr, ReplyCreate, ReplyData, ReplyDirectory, ReplyEmpty, ReplyEntry, ReplyOpen, ReplyWrite,
    Request, SecurityContext, SessionACL, SetAttr, WriteFlags,
};
use std::collections::HashMap;
use std::ffi::OsStr;
use std::fs;
use std::io::{Read, Seek, SeekFrom, Write};
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};
use std::time::{Duration, SystemTime, UNIX_EPOCH};

const TTL: Duration = Duration::from_secs(1);
const ROOT: u64 = 1;

#[derive(Clone, Debug)]
enum Kind {
    Tree(Node),
    /// A file being written in "Eingang" (its content in the staging folder).
    Staged(PathBuf),
}

#[derive(Clone, Debug)]
struct Entry {
    parent: u64,
    name: String,
    kind: Kind,
}

struct Inodes {
    by_ino: HashMap<u64, Entry>,
    by_key: HashMap<(u64, String), u64>,
    next: u64,
}

pub struct DriveFs {
    tree: Arc<Tree>,
    inodes: Mutex<Inodes>,
    staging: PathBuf,
    upload: Upload,
    refused: Refused,
    uid: u32,
    gid: u32,
}

fn errno(e: &Error) -> Errno {
    match e {
        Error::NotFound => Errno::ENOENT,
        Error::NoReadScope | Error::NotConnected => Errno::EACCES,
        Error::Offline(_) => Errno::EIO,
    }
}

impl DriveFs {
    pub fn new(tree: Arc<Tree>, staging: PathBuf, upload: Upload, refused: Refused) -> DriveFs {
        let mut by_ino = HashMap::new();
        by_ino.insert(ROOT, Entry { parent: ROOT, name: String::new(), kind: Kind::Tree(Node::Dir(Vec::new())) });
        // SAFETY: getuid/getgid only read the process's ids
        let (uid, gid) = unsafe { (libc::getuid(), libc::getgid()) };
        let _ = fs::create_dir_all(&staging);
        // what an earlier run left half-written is not uploaded by itself: it stays in the staging folder
        DriveFs { tree, inodes: Mutex::new(Inodes { by_ino, by_key: HashMap::new(), next: ROOT + 1 }), staging, upload, refused, uid, gid }
    }

    fn entry(&self, ino: INodeNo) -> Option<Entry> {
        self.inodes.lock().unwrap().by_ino.get(&ino.0).cloned()
    }

    /// The inode of (parent, name), the same one as long as the drive is mounted; its node brought up to date.
    fn remember(&self, parent: u64, name: &str, kind: Kind) -> u64 {
        let mut i = self.inodes.lock().unwrap();
        let key = (parent, name.to_string());
        let ino = match i.by_key.get(&key) {
            Some(n) => *n,
            None => {
                let n = i.next;
                i.next += 1;
                i.by_key.insert(key, n);
                n
            }
        };
        i.by_ino.insert(ino, Entry { parent, name: name.to_string(), kind });
        ino
    }

    fn drop_entry(&self, parent: u64, name: &str) {
        let mut i = self.inodes.lock().unwrap();
        if let Some(ino) = i.by_key.remove(&(parent, name.to_string())) {
            i.by_ino.remove(&ino);
        }
    }

    fn attr(&self, ino: u64, kind: &Kind) -> FileAttr {
        let (ft, size, perm, mtime, ctime) = match kind {
            Kind::Tree(Node::Dir(_)) => (FileType::Directory, 0, 0o555, UNIX_EPOCH, UNIX_EPOCH),
            Kind::Tree(Node::Inbox) => (FileType::Directory, 0, 0o755, UNIX_EPOCH, UNIX_EPOCH),
            Kind::Tree(Node::File(f)) => (FileType::RegularFile, f.size, 0o444, f.modified_time(), f.created_time()),
            Kind::Staged(p) => {
                let m = fs::metadata(p).ok();
                let size = m.as_ref().map(|m| m.len()).unwrap_or(0);
                let t = m.and_then(|m| m.modified().ok()).unwrap_or_else(SystemTime::now);
                (FileType::RegularFile, size, 0o644, t, t)
            }
        };
        FileAttr {
            ino: INodeNo(ino),
            size,
            blocks: size.div_ceil(512),
            atime: mtime,
            mtime,
            ctime: mtime,
            crtime: ctime,
            kind: ft,
            perm,
            nlink: if ft == FileType::Directory { 2 } else { 1 },
            uid: self.uid,
            gid: self.gid,
            rdev: 0,
            blksize: 4096,
            flags: 0,
        }
    }

    fn staged_path(&self, name: &str) -> Option<PathBuf> {
        if name.is_empty() || name.contains('/') || name == "." || name == ".." {
            return None;
        }
        Some(self.staging.join(name))
    }

    fn is_inbox(&self, ino: u64) -> bool {
        self.entry(INodeNo(ino)).is_some_and(|e| matches!(e.kind, Kind::Tree(Node::Inbox)))
    }

    fn refuse(&self) -> Errno {
        (self.refused)();
        Errno::EROFS
    }

    /// A finished file in "Eingang": into the upload queue, then out of the folder.
    fn finish(&self, parent: u64, name: &str, path: &Path) {
        if ignored_upload(name) || fs::metadata(path).map(|m| m.len() == 0).unwrap_or(true) {
            return;
        }
        if (self.upload)(path, name).is_ok() {
            let _ = fs::remove_file(path);
            self.drop_entry(parent, name);
        }
    }

    fn file_of(&self, ino: INodeNo) -> Result<File, Errno> {
        match self.entry(ino).map(|e| e.kind) {
            Some(Kind::Tree(Node::File(f))) => Ok(f),
            Some(_) => Err(Errno::EISDIR),
            None => Err(Errno::ENOENT),
        }
    }
}

impl Filesystem for DriveFs {
    fn lookup(&self, _req: &Request, parent: INodeNo, name: &OsStr, reply: ReplyEntry) {
        let Some(name) = name.to_str() else { return reply.error(Errno::ENOENT) };
        let Some(p) = self.entry(parent) else { return reply.error(Errno::ENOENT) };
        let kind = match &p.kind {
            Kind::Tree(Node::Inbox) => match self.staged_path(name).filter(|x| x.is_file()) {
                Some(path) => Kind::Staged(path),
                None => return reply.error(Errno::ENOENT),
            },
            Kind::Tree(node @ Node::Dir(_)) => match self.tree.child(node, name) {
                Ok(Some(n)) => Kind::Tree(n),
                Ok(None) => return reply.error(Errno::ENOENT),
                Err(e) => return reply.error(errno(&e)),
            },
            _ => return reply.error(Errno::ENOTDIR),
        };
        let ino = self.remember(parent.0, name, kind.clone());
        reply.entry(&TTL, &self.attr(ino, &kind), Generation(0));
    }

    fn getattr(&self, _req: &Request, ino: INodeNo, _fh: Option<FileHandle>, reply: ReplyAttr) {
        match self.entry(ino) {
            Some(e) => reply.attr(&TTL, &self.attr(ino.0, &e.kind)),
            None => reply.error(Errno::ENOENT),
        }
    }

    fn setattr(&self, _req: &Request, ino: INodeNo, changes: SetAttr, _fh: Option<FileHandle>, _kill: bool, reply: ReplyAttr) {
        match self.entry(ino) {
            Some(Entry { kind: Kind::Staged(path), .. }) => {
                if let Some(size) = changes.size
                    && let Err(e) = fs::OpenOptions::new().write(true).open(&path).and_then(|f| f.set_len(size))
                {
                    return reply.error(Errno::from_i32(e.raw_os_error().unwrap_or(libc::EIO)));
                }
                reply.attr(&TTL, &self.attr(ino.0, &Kind::Staged(path)))
            }
            Some(_) => reply.error(self.refuse()),
            None => reply.error(Errno::ENOENT),
        }
    }

    fn mkdir(
        &self,
        _r: &Request,
        _p: INodeNo,
        _n: &OsStr,
        _m: fuser::Mode,
        _u: fuser::Mode,
        _o: Owner,
        _s: &[SecurityContext<'_>],
        reply: ReplyEntry,
    ) {
        reply.error(self.refuse());
    }

    fn unlink(&self, _req: &Request, parent: INodeNo, name: &OsStr, reply: ReplyEmpty) {
        let Some(name) = name.to_str() else { return reply.error(Errno::ENOENT) };
        if self.is_inbox(parent.0) {
            return match self.staged_path(name) {
                Some(p) if p.is_file() => {
                    let _ = fs::remove_file(&p);
                    self.drop_entry(parent.0, name);
                    reply.ok()
                }
                _ => reply.error(Errno::ENOENT),
            };
        }
        reply.error(self.refuse());
    }

    fn rmdir(&self, _req: &Request, _parent: INodeNo, _name: &OsStr, reply: ReplyEmpty) {
        reply.error(self.refuse());
    }

    fn rename(
        &self,
        _r: &Request,
        parent: INodeNo,
        name: &OsStr,
        newparent: INodeNo,
        newname: &OsStr,
        _f: RenameFlags,
        _o: Option<Owner>,
        reply: ReplyEmpty,
    ) {
        // only a file being written in "Eingang" may change its name there (editors write "x.tmp", then rename)
        let (Some(name), Some(newname)) = (name.to_str(), newname.to_str()) else { return reply.error(Errno::ENOENT) };
        if !(self.is_inbox(parent.0) && parent == newparent) {
            return reply.error(self.refuse());
        }
        let (Some(from), Some(to)) = (self.staged_path(name), self.staged_path(newname)) else { return reply.error(Errno::EINVAL) };
        if let Err(e) = fs::rename(&from, &to) {
            return reply.error(Errno::from_i32(e.raw_os_error().unwrap_or(libc::EIO)));
        }
        self.drop_entry(parent.0, name);
        self.remember(parent.0, newname, Kind::Staged(to.clone()));
        reply.ok();
        self.finish(parent.0, newname, &to);
    }

    fn link(&self, _req: &Request, _ino: INodeNo, _np: INodeNo, _nn: &OsStr, reply: ReplyEntry) {
        reply.error(self.refuse());
    }

    fn symlink(&self, _r: &Request, _p: INodeNo, _n: &OsStr, _t: &Path, _o: Owner, _s: &[SecurityContext<'_>], reply: ReplyEntry) {
        reply.error(self.refuse());
    }

    fn open(&self, _req: &Request, ino: INodeNo, flags: OpenFlags, _kill: bool, reply: ReplyOpen) {
        match self.entry(ino).map(|e| e.kind) {
            Some(Kind::Tree(Node::File(_))) if flags.acc_mode() != OpenAccMode::O_RDONLY || flags.0 & libc::O_TRUNC != 0 => {
                reply.error(self.refuse())
            }
            Some(Kind::Tree(Node::File(_))) => reply.opened(FileHandle(0), FopenFlags::empty()),
            Some(Kind::Staged(_)) => reply.opened(FileHandle(0), FopenFlags::empty()),
            Some(_) => reply.error(Errno::EISDIR),
            None => reply.error(Errno::ENOENT),
        }
    }

    fn read(
        &self,
        _r: &Request,
        ino: INodeNo,
        _fh: FileHandle,
        offset: u64,
        size: u32,
        _f: OpenFlags,
        _l: Option<LockOwner>,
        reply: ReplyData,
    ) {
        if let Some(Entry { kind: Kind::Staged(path), .. }) = self.entry(ino) {
            let mut buf = vec![0; size as usize];
            let n = fs::File::open(&path).and_then(|mut f| {
                f.seek(SeekFrom::Start(offset))?;
                f.read(&mut buf)
            });
            return match n {
                Ok(n) => reply.data(&buf[..n]),
                Err(_) => reply.error(Errno::EIO),
            };
        }
        match self.file_of(ino) {
            Ok(f) => match self.tree.read(&f, offset, size as u64) {
                Ok(d) => reply.data(&d),
                Err(e) => reply.error(errno(&e)),
            },
            Err(e) => reply.error(e),
        }
    }

    fn write(
        &self,
        _r: &Request,
        ino: INodeNo,
        _fh: FileHandle,
        offset: u64,
        data: &[u8],
        _w: WriteFlags,
        _f: OpenFlags,
        _l: Option<LockOwner>,
        reply: ReplyWrite,
    ) {
        let Some(Entry { kind: Kind::Staged(path), .. }) = self.entry(ino) else { return reply.error(self.refuse()) };
        let r = fs::OpenOptions::new().write(true).open(&path).and_then(|mut f| {
            f.seek(SeekFrom::Start(offset))?;
            f.write_all(data)
        });
        match r {
            Ok(()) => reply.written(data.len() as u32),
            Err(e) => reply.error(Errno::from_i32(e.raw_os_error().unwrap_or(libc::EIO))),
        }
    }

    fn release(
        &self,
        _r: &Request,
        ino: INodeNo,
        _fh: FileHandle,
        flags: OpenFlags,
        _l: Option<LockOwner>,
        _flush: bool,
        reply: ReplyEmpty,
    ) {
        let e = self.entry(ino);
        reply.ok();
        if let Some(Entry { parent, name, kind: Kind::Staged(path) }) = e
            && flags.acc_mode() != OpenAccMode::O_RDONLY
        {
            self.finish(parent, &name, &path);
        }
    }

    fn readdir(&self, _req: &Request, ino: INodeNo, _fh: FileHandle, offset: u64, mut reply: ReplyDirectory) {
        let Some(e) = self.entry(ino) else { return reply.error(Errno::ENOENT) };
        let kids: Vec<(String, Kind)> = match &e.kind {
            Kind::Tree(Node::Inbox) => {
                let mut v: Vec<(String, Kind)> = fs::read_dir(&self.staging)
                    .map(|rd| {
                        rd.flatten()
                            .filter(|x| x.file_type().map(|t| t.is_file()).unwrap_or(false))
                            .filter_map(|x| x.file_name().to_str().map(|n| (n.to_string(), Kind::Staged(x.path()))))
                            .collect()
                    })
                    .unwrap_or_default();
                v.sort_by(|a, b| a.0.cmp(&b.0));
                v
            }
            Kind::Tree(node @ Node::Dir(_)) => match self.tree.children(node) {
                Ok(k) => k.into_iter().map(|(n, node)| (n, Kind::Tree(node))).collect(),
                Err(err) => return reply.error(errno(&err)),
            },
            _ => return reply.error(Errno::ENOTDIR),
        };
        let mut all = vec![(ino.0, FileType::Directory, ".".to_string()), (e.parent, FileType::Directory, "..".to_string())];
        for (name, kind) in kids {
            let ft = match &kind {
                Kind::Tree(n) if n.is_dir() => FileType::Directory,
                _ => FileType::RegularFile,
            };
            let child = self.remember(ino.0, &name, kind);
            all.push((child, ft, name));
        }
        for (i, (child, ft, name)) in all.into_iter().enumerate().skip(offset as usize) {
            if reply.add(INodeNo(child), (i + 1) as u64, ft, &name) {
                break;
            }
        }
        reply.ok();
    }

    fn create(
        &self,
        _r: &Request,
        parent: INodeNo,
        name: &OsStr,
        _m: fuser::Mode,
        _u: fuser::Mode,
        _f: OpenFlags,
        _k: bool,
        _o: Owner,
        _s: &[SecurityContext<'_>],
        reply: ReplyCreate,
    ) {
        let Some(name) = name.to_str() else { return reply.error(Errno::EINVAL) };
        if !self.is_inbox(parent.0) {
            return reply.error(self.refuse());
        }
        let Some(path) = self.staged_path(name) else { return reply.error(Errno::EINVAL) };
        if let Err(e) = fs::OpenOptions::new().write(true).create(true).truncate(true).open(&path) {
            return reply.error(Errno::from_i32(e.raw_os_error().unwrap_or(libc::EIO)));
        }
        let kind = Kind::Staged(path);
        let ino = self.remember(parent.0, name, kind.clone());
        reply.created(&TTL, &self.attr(ino, &kind), Generation(0), FileHandle(0), FopenFlags::empty());
    }
}

/// Mounts the drive (the folder is made when missing; a mount a crashed app left behind is cleared first). Dropping
/// the session unmounts it.
pub fn mount(fs_: DriveFs, at: &Path, name: &str) -> std::io::Result<fuser::BackgroundSession> {
    clear_stale(at);
    fs::create_dir_all(at)?;
    let mut cfg = Config::default();
    cfg.mount_options = vec![
        MountOption::FSName(format!("docs:{name}")),
        MountOption::Subtype("docs".into()),
        MountOption::NoExec,
        MountOption::NoSuid,
        MountOption::NoDev,
        MountOption::NoAtime,
    ];
    cfg.acl = SessionACL::Owner;
    cfg.n_threads = Some(4);
    fuser::spawn_mount(fs_, at, &cfg)
}

/// A FUSE mount whose process is gone answers "Transport endpoint is not connected": unmount it lazily.
fn clear_stale(at: &Path) {
    if let Err(e) = fs::metadata(at)
        && e.raw_os_error() == Some(libc::ENOTCONN)
    {
        let _ = std::process::Command::new("fusermount3").arg("-uz").arg(at).status();
        if let Ok(c) = std::ffi::CString::new(at.as_os_str().as_encoded_bytes()) {
            // SAFETY: a valid C string; MNT_DETACH only detaches (root only, else it fails harmlessly)
            unsafe { libc::umount2(c.as_ptr(), libc::MNT_DETACH) };
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::drive::tests::Fake;
    use std::sync::atomic::{AtomicUsize, Ordering};

    /// A real mount (needs /dev/fuse and the right to mount: root, or fusermount3): `ls`, `cat`, refused delete, a file
    /// dropped into "Eingang". Skipped where FUSE is not available.
    #[test]
    fn mount_list_read_refuse_and_inbox() {
        if !Path::new("/dev/fuse").exists() || std::env::var_os("DOCS_NO_FUSE").is_some() {
            eprintln!("no /dev/fuse: skipped");
            return;
        }
        let base = std::env::temp_dir().join(format!("docs-drive-test-{}", std::process::id()));
        let mnt = base.join("mnt");
        let staging = base.join("staging");
        let queued = base.join("queued");
        fs::create_dir_all(&queued).unwrap();
        let tree = Arc::new(Tree::new(Box::new(Arc::new(Fake::sample())), Some("Eingang".into())));
        let q = queued.clone();
        let upload: Upload = Arc::new(move |p: &Path, n: &str| fs::copy(p, q.join(n)).map(|_| ()).map_err(|e| e.to_string()));
        let refusals = Arc::new(AtomicUsize::new(0));
        let r2 = refusals.clone();
        let refused: Refused = Arc::new(move || {
            r2.fetch_add(1, Ordering::SeqCst);
        });
        let session = match mount(DriveFs::new(tree, staging, upload, refused), &mnt, "test") {
            Ok(s) => s,
            Err(e) => {
                eprintln!("cannot mount here ({e}): skipped");
                return;
            }
        };
        let names = |p: &Path| {
            let mut v: Vec<String> = fs::read_dir(p).unwrap().flatten().map(|e| e.file_name().to_string_lossy().to_string()).collect();
            v.sort();
            v
        };
        assert_eq!(names(&mnt), ["Eingang", "Jahre", "Schlagworte"]);
        assert_eq!(names(&mnt.join("Schlagworte/A")), ["2026-01-02 a-b.txt", "2026-01-03 a.pdf", "B"]);
        let doc = mnt.join("Schlagworte/A/B/2026-01-02 a-b.txt");
        assert_eq!(fs::read(&doc).unwrap(), b"Brief an A und B");
        assert_eq!(fs::metadata(&doc).unwrap().len(), 16);
        // read only: deleting, renaming, writing and new folders are refused
        assert_eq!(fs::remove_file(&doc).unwrap_err().raw_os_error(), Some(libc::EROFS));
        assert_eq!(fs::rename(&doc, mnt.join("Schlagworte/A/x.txt")).unwrap_err().raw_os_error(), Some(libc::EROFS));
        assert_eq!(fs::OpenOptions::new().write(true).open(&doc).unwrap_err().raw_os_error(), Some(libc::EROFS));
        assert_eq!(fs::create_dir(mnt.join("Schlagworte/Neu")).unwrap_err().raw_os_error(), Some(libc::EROFS));
        assert_eq!(fs::write(mnt.join("Schlagworte/neu.txt"), b"x").unwrap_err().raw_os_error(), Some(libc::EROFS));
        assert!(refusals.load(Ordering::SeqCst) >= 5);
        // "Eingang": written, queued, gone
        fs::write(mnt.join("Eingang/Scan 1.pdf"), b"%PDF neu").unwrap();
        // the kernel sends the release after close() returned
        for _ in 0..50 {
            if queued.join("Scan 1.pdf").exists() {
                break;
            }
            std::thread::sleep(Duration::from_millis(40));
        }
        assert_eq!(fs::read(queued.join("Scan 1.pdf")).unwrap(), b"%PDF neu");
        assert!(names(&mnt.join("Eingang")).is_empty());
        drop(session);
        let _ = fs::remove_dir_all(&base);
    }
}
