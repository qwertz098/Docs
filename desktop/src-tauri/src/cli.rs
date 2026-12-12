//! Command line: `docs-desktop --send <files>` (also what "Send to › Docs", "Open with" and the Linux file manager
//! action call), `--scan`, `--settings`, `--minimized` (autostart: only the tray icon). Plain file names without an
//! option are sent as well. A second start hands its command line to the running app (single instance).

use std::path::{Path, PathBuf};

#[derive(Debug, Default, PartialEq)]
pub struct Args {
    pub send: Vec<PathBuf>,
    pub scan: bool,
    pub settings: bool,
    pub minimized: bool,
}

pub fn parse(argv: &[String], cwd: &Path) -> Args {
    let mut a = Args::default();
    for arg in argv.iter().skip(1) {
        match arg.as_str() {
            "--send" => {}
            "--scan" => a.scan = true,
            "--settings" => a.settings = true,
            "--minimized" => a.minimized = true,
            s if s.starts_with("--") => {}
            s if s.starts_with("file://") => {
                if let Ok(u) = tauri::Url::parse(s) {
                    if let Ok(p) = u.to_file_path() {
                        a.send.push(p);
                    }
                }
            }
            s => {
                let p = PathBuf::from(s);
                a.send.push(if p.is_absolute() { p } else { cwd.join(p) });
            }
        }
    }
    a
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn send_to_and_options() {
        let v = |x: &[&str]| x.iter().map(|s| s.to_string()).collect::<Vec<_>>();
        let a = parse(&v(&["docs-desktop", "--send", "a.pdf", "/abs/b.pdf"]), Path::new("/home/k"));
        assert_eq!(a.send, vec![PathBuf::from("/home/k/a.pdf"), PathBuf::from("/abs/b.pdf")]);
        let a = parse(&v(&["docs-desktop", "--minimized"]), Path::new("/"));
        assert!(a.minimized && a.send.is_empty());
        let a = parse(&v(&["docs-desktop", "--scan", "--unknown", "file:///tmp/x%20y.pdf"]), Path::new("/"));
        assert!(a.scan);
        assert_eq!(a.send, vec![PathBuf::from("/tmp/x y.pdf")]);
    }
}
