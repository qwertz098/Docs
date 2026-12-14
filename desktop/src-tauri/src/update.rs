//! Updates of the app (owner 2026-12-14: „1. ok“). The app asks the published GitHub release for its `latest.json`
//! shortly after the start and then once a day (Settings › About: "Check for updates", on by default; "Check now").
//! Only the request for that file goes out – no data, no ids; the user agent names the app's version. Drafts are not
//! visible under `releases/latest`, so only a release Kristian publishes counts.
//!
//! Installing (Windows, macOS) needs a build that carries the updater public key: the workflow puts it into the
//! config (`plugins.updater.pubkey`) from a repository variable and signs the update files with the private key from
//! the repository secrets. Without a key – a local build, a build without the secret, and always on Linux (deb/rpm,
//! no AppImage) – the app only says that a new version exists and links the release page. Installing is always a
//! click of the person: download, check the signature, stop the own Docs cleanly, install, restart.
//!
//! In client mode a Docs server may expect a newer app (`DOCS_DESKTOP_MIN_VERSION`, in `/api/v1/device/me`).

use serde::Serialize;
use std::io::Read;
use std::time::Duration;

/// The update manifest of the latest published release (written by .github/workflows/desktop.yml).
pub const LATEST_URL: &str = "https://github.com/qwertz098/Docs/releases/latest/download/latest.json";
/// The release pages (the hint without install links here).
pub const RELEASES_URL: &str = "https://github.com/qwertz098/Docs/releases";
/// The first check after the start: the app has settled, the own Docs is starting.
pub const FIRST_CHECK: Duration = Duration::from_secs(30);
/// Then once a day while the app runs.
pub const EVERY: Duration = Duration::from_secs(24 * 3600);
/// latest.json is a few kilobytes; anything much larger is not it.
const MAX_MANIFEST: u64 = 1024 * 1024;

pub const CURRENT: &str = env!("CARGO_PKG_VERSION");

/// What the window and the tray show about updates.
#[derive(Serialize, Clone, Debug, Default, PartialEq)]
pub struct Status {
    /// A check is running.
    pub checking: bool,
    /// Unix seconds of the last answer of GitHub.
    pub checked: Option<u64>,
    /// A newer published version.
    pub available: Option<String>,
    /// The last check failed (offline, GitHub unreachable).
    pub error: Option<String>,
    /// Downloading and installing.
    pub installing: bool,
    /// Bytes downloaded so far and the size, while installing.
    pub done: u64,
    pub total: Option<u64>,
}

/// The version a `latest.json` announces ("0.2.0" or "v0.2.0").
pub fn version_of(body: &str) -> Result<semver::Version, String> {
    let v: serde_json::Value = serde_json::from_str(body).map_err(|e| format!("latest.json: {e}"))?;
    let s = v.get("version").and_then(|x| x.as_str()).ok_or("latest.json: no version")?;
    parse(s).ok_or_else(|| format!("latest.json: not a version: {}", s.chars().take(40).collect::<String>()))
}

/// "1.2.3", "v1.2.3", "1.2.3-rc.1" → a version; anything else (build metadata included) is refused, so a version
/// only ever reaches a link as digits, dots, letters and hyphens.
pub fn parse(s: &str) -> Option<semver::Version> {
    let v = semver::Version::parse(s.trim().trim_start_matches('v')).ok()?;
    v.build.is_empty().then_some(v)
}

/// Is `latest` newer than this app (`current`)?
pub fn newer(current: &str, latest: &semver::Version) -> bool {
    parse(current).is_some_and(|c| *latest > c)
}

/// Does a server expecting at least `min` refuse this app (`current`)? An unreadable `min` refuses nothing.
pub fn below(current: &str, min: &str) -> bool {
    match (parse(current), parse(min)) {
        (Some(c), Some(m)) => c < m,
        _ => false,
    }
}

/// The page of a published version (the version is checked by `parse`).
pub fn release_page(version: Option<&str>) -> String {
    match version.and_then(parse) {
        Some(v) => format!("{RELEASES_URL}/tag/v{v}"),
        None => format!("{RELEASES_URL}/latest"),
    }
}

/// The updater public key the build carries (`plugins.updater.pubkey`, injected by the workflow), if any.
pub fn pubkey(config: &tauri::Config) -> Option<String> {
    config
        .plugins
        .0
        .get("updater")
        .and_then(|u| u.get("pubkey"))
        .and_then(|k| k.as_str())
        .map(str::trim)
        .filter(|k| !k.is_empty())
        .map(String::from)
}

/// May this build install updates itself? Windows and macOS with a public key; Linux never (packages of the
/// distribution's format: the person installs the new .deb or .rpm).
pub fn can_install(config: &tauri::Config) -> bool {
    cfg!(any(windows, target_os = "macos")) && pubkey(config).is_some()
}

/// The HTTP client of the check: https only (also after redirects), short limits.
pub fn http() -> reqwest::blocking::Client {
    reqwest::blocking::Client::builder()
        .user_agent(concat!("docs-desktop/", env!("CARGO_PKG_VERSION")))
        .https_only(true)
        .connect_timeout(Duration::from_secs(10))
        .timeout(Duration::from_secs(30))
        .build()
        .expect("HTTP client")
}

/// Asks GitHub for the latest published version.
pub fn fetch_latest(http: &reqwest::blocking::Client) -> Result<semver::Version, String> {
    let r = http.get(LATEST_URL).send().map_err(|e| e.to_string())?;
    match r.status().as_u16() {
        200 => {}
        404 => return Err("no published release with latest.json".into()),
        s => return Err(format!("HTTP {s}")),
    }
    let mut body = String::new();
    r.take(MAX_MANIFEST).read_to_string(&mut body).map_err(|e| e.to_string())?;
    version_of(&body)
}

/// Unix seconds now.
pub fn now() -> u64 {
    std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map(|d| d.as_secs()).unwrap_or(0)
}

/// When to look again after a check at `now`: a day after an answer, an hour after a failure (offline at the start).
pub fn next_check(ok: bool, now: u64) -> u64 {
    now + if ok { EVERY.as_secs() } else { 3600 }
}

/// Is a check due (`next`: from `next_check`)? Counted in wall-clock time, so a computer that slept through the night
/// checks when it wakes; a clock that went back does not postpone it.
pub fn due(next: Option<u64>, now: u64) -> bool {
    next.is_none_or(|n| now >= n || n > now + EVERY.as_secs())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn versions_from_latest_json() {
        let body = r#"{"version":"0.2.0","notes":"x","pub_date":"2026-12-14T10:00:00Z","platforms":{}}"#;
        assert_eq!(version_of(body).unwrap().to_string(), "0.2.0");
        assert_eq!(version_of(r#"{"version":"v1.0.0-rc.1"}"#).unwrap().to_string(), "1.0.0-rc.1");
        assert!(version_of(r#"{"version":"1.0"}"#).is_err());
        assert!(version_of(r#"{"version":"1.0.0+evil/../x"}"#).is_err());
        assert!(version_of(r#"{"version":"1.0.0-a/b"}"#).is_err());
        assert!(version_of(r#"{"notes":"x"}"#).is_err());
        assert!(version_of("<html>").is_err());
    }

    #[test]
    fn newer_and_below() {
        let v = |s: &str| parse(s).unwrap();
        assert!(newer("0.1.0", &v("0.2.0")));
        assert!(newer("0.1.0", &v("0.1.1")));
        assert!(!newer("0.2.0", &v("0.2.0")));
        assert!(!newer("0.3.0", &v("0.2.9")));
        assert!(newer("0.2.0-rc.1", &v("0.2.0"))); // the release follows its candidate
        assert!(!newer("0.2.0", &v("0.2.0-rc.1")));
        assert!(below("0.1.0", "0.2.0"));
        assert!(!below("0.2.0", "0.2.0"));
        assert!(!below("0.3.0", "0.2.0"));
        assert!(!below("0.1.0", "soon")); // an unreadable minimum refuses nothing
        assert!(below("0.1.0", "v0.1.1"));
    }

    #[test]
    fn release_pages() {
        assert_eq!(release_page(Some("0.2.0")), "https://github.com/qwertz098/Docs/releases/tag/v0.2.0");
        assert_eq!(release_page(Some("v0.2.0")), "https://github.com/qwertz098/Docs/releases/tag/v0.2.0");
        assert_eq!(release_page(Some("x\"><script>")), "https://github.com/qwertz098/Docs/releases/latest");
        assert_eq!(release_page(None), "https://github.com/qwertz098/Docs/releases/latest");
    }

    #[test]
    fn install_only_with_a_public_key() {
        let mut c: tauri::Config = serde_json::from_value(serde_json::json!({ "identifier": "app.werkbank.docs" })).unwrap();
        assert_eq!(pubkey(&c), None);
        assert!(!can_install(&c));
        c.plugins.0.insert("updater".into(), serde_json::json!({ "pubkey": "  " }));
        assert_eq!(pubkey(&c), None); // an empty variable in the workflow is no key
        c.plugins.0.insert("updater".into(), serde_json::json!({ "pubkey": "dW50cnVzdGVk", "endpoints": [LATEST_URL] }));
        assert_eq!(pubkey(&c).as_deref(), Some("dW50cnVzdGVk"));
        assert_eq!(can_install(&c), cfg!(any(windows, target_os = "macos"))); // Linux: never the installer
    }

    #[test]
    fn once_a_day() {
        assert!(due(None, 1000));
        assert!(!due(Some(next_check(true, 1000)), 1000 + 3600));
        assert!(due(Some(next_check(true, 1000)), 1000 + 24 * 3600));
        assert!(due(Some(next_check(false, 1000)), 1000 + 3600)); // failed: again in an hour
        assert!(due(Some(next_check(true, 1_000_000)), 1000)); // the clock went back
    }

    #[test]
    fn the_endpoint_is_the_published_release() {
        assert!(LATEST_URL.starts_with("https://github.com/qwertz098/Docs/releases/latest/download/"));
        assert!(parse(CURRENT).is_some());
    }
}
