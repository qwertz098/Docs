//! A preset Docs server for rollouts (owner 2026-12-14: „2. ja“): `docs-desktop --server <address>` or a file
//! `docs-desktop.json` that an administrator puts where the app finds it:
//!
//! ```json
//! { "server": "https://docs.example.com", "label": "Firma", "local_allowed": false }
//! ```
//!
//! `server` is required; `label` names the profile (empty: the computer and account name, as in the start assistant);
//! `local_allowed: false` hides "Only this computer" in the start assistant (a company that wants every document on
//! its server). Unknown keys are refused, so a typo shows instead of being ignored.
//!
//! Where the file is looked for (the first one found counts):
//! - Windows: next to `docs-desktop.exe` in the install folder. The installer copies a `docs-desktop.json` lying next to
//!   the setup `.exe` there (windows/hooks.nsh), so a rollout puts both side by side.
//! - macOS: next to the executable (inside `Docs.app/Contents/MacOS`), next to `Docs.app`, and
//!   `/Library/Application Support/Docs/docs-desktop.json` (for device management).
//! - Linux: next to the executable and `/etc/docs-desktop.json`.
//!
//! Effect: on the first start without profiles the app makes the server profile from the preset and goes straight to
//! the pairing code; the start assistant is otherwise unchanged, and existing profiles are never changed. The address
//! goes through the same checks as one typed in (plain http to a host on the internet asks first). The mode stays
//! the person's choice in the start assistant, never the installer's.

use crate::config;
use serde::{Deserialize, Serialize};
use std::path::{Path, PathBuf};

pub const FILE_NAME: &str = "docs-desktop.json";

#[derive(Deserialize, Debug, Clone, PartialEq)]
#[serde(deny_unknown_fields)]
struct File {
    server: String,
    #[serde(default)]
    label: Option<String>,
    #[serde(default = "yes")]
    local_allowed: bool,
}

fn yes() -> bool {
    true
}

/// The preset as the window sees it.
#[derive(Serialize, Debug, Clone, PartialEq)]
pub struct Preset {
    /// The address, normalized like one typed into the start assistant.
    pub server: String,
    pub label: String,
    pub local_allowed: bool,
    /// Where it came from: the file's path or `--server`.
    pub source: String,
}

/// The places the file is looked for, for an app whose executable is `exe`.
pub fn paths(exe: &Path) -> Vec<PathBuf> {
    let mut out = Vec::new();
    if let Some(dir) = exe.parent() {
        out.push(dir.join(FILE_NAME));
        #[cfg(target_os = "macos")]
        {
            out.extend(beside_bundle(dir));
            out.push(PathBuf::from("/Library/Application Support/Docs").join(FILE_NAME));
        }
    }
    #[cfg(all(unix, not(target_os = "macos")))]
    out.push(PathBuf::from("/etc").join(FILE_NAME));
    out
}

/// macOS: …/Docs.app/Contents/MacOS (the executable's folder) → the file next to Docs.app.
#[cfg_attr(not(target_os = "macos"), allow(dead_code))]
fn beside_bundle(exe_dir: &Path) -> Option<PathBuf> {
    let bundle = exe_dir.parent()?.parent()?;
    bundle.extension().is_some_and(|e| e == "app").then(|| bundle.parent()).flatten().map(|apps| apps.join(FILE_NAME))
}

/// Reads one preset file: Ok(None) when it does not exist.
fn read(path: &Path) -> Result<Option<File>, String> {
    let bytes = match std::fs::read(path) {
        Ok(b) => b,
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => return Ok(None),
        Err(e) => return Err(format!("{}: {e}", path.display())),
    };
    if bytes.len() > 64 * 1024 {
        return Err(format!("{}: too large", path.display()));
    }
    let text = String::from_utf8_lossy(&bytes);
    serde_json::from_str(text.trim_start_matches('\u{feff}')).map(Some).map_err(|e| format!("{}: {e}", path.display()))
}

/// The preset of this start: `--server` wins over a file's address; label and `local_allowed` come from the file.
/// Returns the preset and, when a file or the address is unusable, what the window tells the person.
pub fn load(cli_server: Option<&str>, places: &[PathBuf]) -> (Option<Preset>, Option<String>) {
    let mut found = None;
    for p in places {
        match read(p) {
            Ok(Some(f)) => {
                found = Some((f, p.display().to_string()));
                break;
            }
            Ok(None) => {}
            Err(e) => return (cli_server.and_then(|s| from(s, None, true, "--server").ok()), Some(e)),
        }
    }
    let result = match (cli_server, found) {
        (Some(s), file) => {
            let (label, local) = file.map(|(f, _)| (f.label, f.local_allowed)).unwrap_or((None, true));
            from(s, label, local, "--server")
        }
        (None, Some((f, source))) => from(&f.server, f.label, f.local_allowed, &source),
        (None, None) => return (None, None),
    };
    match result {
        Ok(p) => (Some(p), None),
        Err(e) => (None, Some(e)),
    }
}

fn from(server: &str, label: Option<String>, local_allowed: bool, source: &str) -> Result<Preset, String> {
    let server = config::normalize_server(server).map_err(|e| format!("{source}: {e}"))?;
    let label = label.unwrap_or_default().trim().chars().filter(|c| !c.is_control()).take(60).collect();
    Ok(Preset { server, label, local_allowed, source: source.to_string() })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn dir() -> PathBuf {
        let d = std::env::temp_dir().join(format!("docs-preset-{}", config::random_hex(6)));
        std::fs::create_dir_all(&d).unwrap();
        d
    }

    #[test]
    fn a_file_next_to_the_app() {
        let d = dir();
        let f = d.join(FILE_NAME);
        std::fs::write(&f, "\u{feff}{\"server\": \"docs.example.com/\", \"label\": \"Firma\", \"local_allowed\": false}").unwrap();
        let (p, err) = load(None, &[d.join("missing.json"), f.clone()]);
        assert_eq!(err, None);
        let p = p.unwrap();
        assert_eq!(p.server, "https://docs.example.com");
        assert_eq!(p.label, "Firma");
        assert!(!p.local_allowed);
        assert_eq!(p.source, f.display().to_string());
        std::fs::remove_dir_all(d).unwrap();
    }

    #[test]
    fn the_command_line_wins_and_keeps_the_files_label() {
        let d = dir();
        let f = d.join(FILE_NAME);
        std::fs::write(&f, r#"{"server": "https://a.example.com", "label": "A"}"#).unwrap();
        let (p, _) = load(Some("http://nas:8080"), std::slice::from_ref(&f));
        let p = p.unwrap();
        assert_eq!((p.server.as_str(), p.label.as_str(), p.local_allowed, p.source.as_str()), ("http://nas:8080", "A", true, "--server"));
        let (p, _) = load(Some("https://b.example.com"), &[]);
        assert_eq!(p.unwrap().label, "");
        std::fs::remove_dir_all(d).unwrap();
    }

    #[test]
    fn mistakes_are_shown_not_ignored() {
        let d = dir();
        let f = d.join(FILE_NAME);
        std::fs::write(&f, r#"{"sever": "https://a.example.com"}"#).unwrap();
        let (p, err) = load(None, std::slice::from_ref(&f));
        assert!(p.is_none() && err.unwrap().contains("sever"));
        std::fs::write(&f, r#"{"server": "ftp://a.example.com"}"#).unwrap();
        assert!(load(None, std::slice::from_ref(&f)).1.is_some());
        std::fs::write(&f, "not json").unwrap();
        assert!(load(None, std::slice::from_ref(&f)).1.is_some());
        // a broken file does not swallow the address given on the command line
        let (p, err) = load(Some("https://c.example.com"), std::slice::from_ref(&f));
        assert_eq!(p.unwrap().server, "https://c.example.com");
        assert!(err.is_some());
        assert_eq!(load(Some("ftp://x"), &[]).0, None);
        assert_eq!(load(None, &[d.join("none.json")]), (None, None));
        std::fs::remove_dir_all(d).unwrap();
    }

    #[test]
    fn places_per_system() {
        let p = paths(Path::new("/opt/docs/docs-desktop"));
        assert_eq!(p[0], Path::new("/opt/docs").join(FILE_NAME));
        #[cfg(all(unix, not(target_os = "macos")))]
        assert_eq!(p.last().unwrap(), &Path::new("/etc").join(FILE_NAME));
        assert_eq!(beside_bundle(Path::new("/Applications/Docs.app/Contents/MacOS")), Some(Path::new("/Applications").join(FILE_NAME)));
        assert_eq!(beside_bundle(Path::new("/opt/docs")), None);
        #[cfg(target_os = "macos")]
        {
            let p = paths(Path::new("/Applications/Docs.app/Contents/MacOS/docs-desktop"));
            assert!(p.contains(&Path::new("/Applications").join(FILE_NAME)));
        }
    }
}
