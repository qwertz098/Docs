//! Command line: `docs-desktop --send <files>` (also what "Send to › Docs", "Open with" and the Linux file manager
//! action call), `--scan`, `--settings`, `--minimized` (autostart: only the tray icon), `--server <address>` (a preset
//! Docs server for rollouts, preset.rs; also `--server=<address>`). Plain file names without an option are sent as
//! well. A second start hands its command line to the running app (single instance).

use std::path::{Path, PathBuf};

#[derive(Debug, Default, PartialEq)]
pub struct Args {
    pub send: Vec<PathBuf>,
    pub scan: bool,
    pub settings: bool,
    pub minimized: bool,
    /// `--server <address>`: the preset server (used only while the app has no profile).
    pub server: Option<String>,
}

pub fn parse(argv: &[String], cwd: &Path) -> Args {
    let mut a = Args::default();
    let mut it = argv.iter().skip(1);
    while let Some(arg) = it.next() {
        match arg.as_str() {
            "--send" => {}
            "--server" => a.server = it.next().cloned(),
            s if s.starts_with("--server=") => a.server = s.strip_prefix("--server=").map(String::from),
            "--scan" => a.scan = true,
            "--settings" => a.settings = true,
            "--minimized" => a.minimized = true,
            s if s.starts_with("--") => {}
            s if s.starts_with("file://") => {
                if let Ok(u) = tauri::Url::parse(s)
                    && let Ok(p) = u.to_file_path()
                {
                    a.send.push(p);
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
        assert_eq!(a.server, None);
    }

    #[test]
    fn preset_server() {
        let v = |x: &[&str]| x.iter().map(|s| s.to_string()).collect::<Vec<_>>();
        // the address is never taken for a file to send
        let a = parse(&v(&["docs-desktop", "--server", "https://docs.example.com", "--minimized"]), Path::new("/"));
        assert_eq!(a.server.as_deref(), Some("https://docs.example.com"));
        assert!(a.minimized && a.send.is_empty());
        let a = parse(&v(&["docs-desktop", "--server=http://nas:8080"]), Path::new("/"));
        assert_eq!(a.server.as_deref(), Some("http://nas:8080"));
        assert!(a.send.is_empty());
        assert_eq!(parse(&v(&["docs-desktop", "--server"]), Path::new("/")).server, None);
    }
}
