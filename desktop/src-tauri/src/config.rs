//! Settings of the desktop app, per operating-system account (the app's config folder lies in the OS user's app-data
//! folder). Several profiles serve a shared computer with one OS account (Kristian, 2026-12-11): each profile is one
//! Docs address, one Docs person (its own device token, in the OS keychain) and its own watched folder. A profile's
//! files only ever go up with that profile's token.
//!
//! Two modes (Kristian, 2026-12-11): `Server` – the app is a client of a Docs server; `Local` – "only this computer":
//! the app starts its own Docs (local_server.rs) on 127.0.0.1, without sign-in. At most one local profile.

use serde::{Deserialize, Serialize};
use std::fs;
use std::io::{self, Write};
use std::path::{Path, PathBuf};

/// Sub-folder for refused files, the same name the server uses for its folder sources.
pub const REFUSED_DIR: &str = "Docs-abgelehnt";
/// The server's "processed" folder: never read as input either.
pub const SERVER_DONE_DIR: &str = "Docs-abgelegt";

#[derive(Serialize, Deserialize, Clone, Copy, Debug, PartialEq, Eq, Default)]
#[serde(rename_all = "lowercase")]
pub enum Mode {
    #[default]
    Server,
    Local,
}

#[derive(Serialize, Deserialize, Clone, Debug, PartialEq, Default)]
pub struct Profile {
    pub id: String,
    #[serde(default)]
    pub mode: Mode,
    /// Shown in the window and the tray, usually the person's name.
    pub label: String,
    /// Base address of the Docs instance, e.g. https://docs.example.com (no trailing slash). Empty for `Local`: the
    /// address of the own Docs is known only while it runs.
    #[serde(default)]
    pub server: String,
    /// The watched folder (None: no folder; Send to and the scanner still work).
    #[serde(default)]
    pub folder: Option<PathBuf>,
    /// Name of the sub-folder sent files move to, fixed when the profile was made (in the language of that moment).
    #[serde(default = "default_sent")]
    pub sent_dir: String,
    /// Docs runs without sign-in (DOCS_AUTH=none, always so for `Local`): no token needed.
    #[serde(default)]
    pub open: bool,
    /// The Docs person this profile is connected as (from the device token).
    #[serde(default)]
    pub login: Option<String>,
    /// The archive as a drive (drive.rs): off by default.
    #[serde(default)]
    pub drive: DriveSettings,
}

/// "Archive as a drive" of a profile (drive_app.rs). Reading needs the read scope the person grants in Docs.
#[derive(Serialize, Deserialize, Clone, Debug, PartialEq)]
pub struct DriveSettings {
    #[serde(default)]
    pub enabled: bool,
    /// Where the drive appears (None: "Docs (<profile>)" in the user's folder).
    #[serde(default)]
    pub mount: Option<PathBuf>,
    /// Name in Explorer's navigation pane (None: "Docs (<profile>)").
    #[serde(default)]
    pub label: Option<String>,
    /// How often the app asks Docs whether anything changed, in seconds.
    #[serde(default = "refresh_default")]
    pub refresh_secs: u64,
}

fn refresh_default() -> u64 {
    crate::drive::DEFAULT_REFRESH_SECS
}

impl Default for DriveSettings {
    fn default() -> Self {
        DriveSettings { enabled: false, mount: None, label: None, refresh_secs: refresh_default() }
    }
}

fn default_sent() -> String {
    "Gesendet".into()
}

#[derive(Serialize, Deserialize, Clone, Debug)]
pub struct Config {
    #[serde(default)]
    pub profiles: Vec<Profile>,
    /// The profile shown in the window and used by "Send to" and the scanner.
    #[serde(default)]
    pub active: Option<String>,
    /// Watched folders paused (tray).
    #[serde(default)]
    pub paused: bool,
    /// Language of the app's own texts (en de fr es it zh ja); None: from the system.
    #[serde(default)]
    pub lang: Option<String>,
    /// Port of the own Docs ("only this computer"); chosen once, then kept so AI tools keep their MCP address.
    #[serde(default)]
    pub local_port: Option<u16>,
    /// Device tokens still to be ended in Docs (a removed profile, a profile connected again) while Docs could not
    /// be reached; the token itself waits in the keychain under `key`, never in this file (fourth review).
    #[serde(default)]
    pub revoke: Vec<Revocation>,
    /// Look for a new version of the app at the start and once a day (update.rs; Settings › About; on by default).
    #[serde(default = "yes")]
    pub update_check: bool,
    /// The preset server (preset.rs) made its profile once: it is not made again by itself (the start assistant still
    /// shows the address).
    #[serde(default)]
    pub preset_done: bool,
}

fn yes() -> bool {
    true
}

impl Default for Config {
    fn default() -> Self {
        Config {
            profiles: Vec::new(),
            active: None,
            paused: false,
            lang: None,
            local_port: None,
            revoke: Vec::new(),
            update_check: true,
            preset_done: false,
        }
    }
}

#[derive(Serialize, Deserialize, Clone, Debug, PartialEq)]
pub struct Revocation {
    pub key: String,
    pub server: String,
}

impl Config {
    pub fn load(dir: &Path) -> Config {
        Self::load_checked(dir).0
    }

    /// The settings and, when the file could not be read, what the window tells the person: a damaged file is kept as
    /// config.json.broken-<time> next to it (fourth review), never silently replaced by empty settings.
    pub fn load_checked(dir: &Path) -> (Config, Option<String>) {
        let path = dir.join("config.json");
        let bytes = match fs::read(&path) {
            Ok(b) => b,
            Err(e) if e.kind() == io::ErrorKind::NotFound => return (Config::default(), None),
            Err(e) => return (Config::default(), Some(format!("{}: {e}", path.display()))),
        };
        match serde_json::from_slice(&bytes) {
            Ok(c) => (c, None),
            Err(e) => {
                let secs = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map(|d| d.as_secs()).unwrap_or(0);
                let backup = dir.join(format!("config.json.broken-{secs}"));
                let kept = fs::rename(&path, &backup).is_ok();
                let note = if kept { backup.display().to_string() } else { path.display().to_string() };
                (Config::default(), Some(format!("{note} ({e})")))
            }
        }
    }

    pub fn save(&self, dir: &Path) -> io::Result<()> {
        write_private(&dir.join("config.json"), &serde_json::to_vec_pretty(self).map_err(io::Error::other)?)
    }

    pub fn profile(&self, id: &str) -> Option<&Profile> {
        self.profiles.iter().find(|p| p.id == id)
    }

    pub fn profile_mut(&mut self, id: &str) -> Option<&mut Profile> {
        self.profiles.iter_mut().find(|p| p.id == id)
    }

    pub fn active_profile(&self) -> Option<&Profile> {
        self.active.as_deref().and_then(|id| self.profile(id)).or(self.profiles.first())
    }

    /// Two profiles must never watch the same folder, or one inside the other: a file would belong to two people.
    pub fn folder_taken(&self, folder: &Path, except: &str) -> Option<&Profile> {
        let f = normalize(folder);
        self.profiles
            .iter()
            .filter(|p| p.id != except)
            .find(|p| p.folder.as_deref().map(normalize).is_some_and(|o| f.starts_with(&o) || o.starts_with(&f)))
    }
}

fn normalize(p: &Path) -> PathBuf {
    fs::canonicalize(p).unwrap_or_else(|_| p.to_path_buf())
}

/// Writes a file only the OS user may read (the device tokens, the settings), via a temporary file and a rename.
pub fn write_private(path: &Path, data: &[u8]) -> io::Result<()> {
    if let Some(dir) = path.parent() {
        fs::create_dir_all(dir)?;
    }
    let tmp = path.with_extension("tmp");
    {
        let mut opts = fs::OpenOptions::new();
        opts.write(true).create(true).truncate(true);
        #[cfg(unix)]
        {
            use std::os::unix::fs::OpenOptionsExt;
            opts.mode(0o600);
        }
        let mut f = opts.open(&tmp)?;
        f.write_all(data)?;
        f.sync_all()?;
    }
    fs::rename(&tmp, path)
}

/// Profile ids are made by the app (hex); anything else is reduced to a safe file name.
pub fn safe_id(id: &str) -> String {
    id.chars().filter(|c| c.is_ascii_alphanumeric()).take(32).collect()
}

pub fn random_hex(bytes: usize) -> String {
    let mut buf = vec![0u8; bytes];
    getrandom::fill(&mut buf).expect("no random numbers from the operating system");
    buf.iter().map(|b| format!("{b:02x}")).collect()
}

/// The address as typed → `https://host[:port][/path]` without a trailing slash. Without a scheme https is assumed.
pub fn normalize_server(input: &str) -> Result<String, String> {
    let s = input.trim().trim_end_matches('/');
    if s.is_empty() {
        return Err("empty".into());
    }
    let with_scheme = if s.contains("://") { s.to_string() } else { format!("https://{s}") };
    let url = tauri::Url::parse(&with_scheme).map_err(|e| e.to_string())?;
    if !matches!(url.scheme(), "http" | "https") || url.host_str().is_none() {
        return Err("only http:// or https:// addresses".into());
    }
    if !url.username().is_empty() || url.password().is_some() || url.query().is_some() || url.fragment().is_some() {
        return Err("the address must not contain a user, query or fragment".into());
    }
    Ok(url.as_str().trim_end_matches('/').to_string())
}

/// Is this an address where documents and the device token would cross the network unencrypted (fourth review D9):
/// `http://` to a host that is not this computer or a private network (10/8, 172.16/12, 192.168/16, 100.64/10,
/// link-local, fc00::/7, single-label names and .local, .lan, .home.arpa, .internal, .fritz.box). The window asks
/// for an explicit confirmation then.
pub fn insecure_remote(server: &str) -> bool {
    let Ok(url) = tauri::Url::parse(server) else { return false };
    if url.scheme() != "http" {
        return false;
    }
    let host = url.host_str().unwrap_or("").trim_start_matches('[').trim_end_matches(']').trim_end_matches('.').to_lowercase();
    !local_host(&host)
}

/// May the Docs window of a profile go to `url` (fourth review: a navigation boundary)? Only Docs itself – the same
/// scheme, host and port as `base` – and, for a sign-in service in front, a host of the same site (docs.example.com
/// and auth.example.com). Everything else opens in the browser.
pub fn nav_allowed(base: &str, url: &tauri::Url) -> bool {
    if url.as_str() == "about:blank" {
        return true;
    }
    let Ok(b) = tauri::Url::parse(base) else { return false };
    if !matches!(url.scheme(), "http" | "https") {
        return false;
    }
    if url.scheme() == b.scheme() && url.host_str() == b.host_str() && url.port_or_known_default() == b.port_or_known_default() {
        return true;
    }
    // the sign-in service: https, same registrable part of the name (the last two labels), never for addresses
    let (Some(h), Some(bh)) = (url.host_str(), b.host_str()) else { return false };
    if url.scheme() != "https"
        || url.port().is_some()
        || h.parse::<std::net::IpAddr>().is_ok()
        || bh.trim_matches(['[', ']']).parse::<std::net::IpAddr>().is_ok()
    {
        return false;
    }
    let site = |host: &str| host.rsplit('.').take(2).map(String::from).collect::<Vec<String>>();
    let s = site(bh);
    s.len() == 2 && site(h) == s
}

/// The major version from `sw_vers -productVersion` ("13.6.1" → 13).
pub fn macos_major(version: &str) -> Option<u32> {
    version.trim().split('.').next()?.parse().ok()
}

fn local_host(host: &str) -> bool {
    use std::net::IpAddr;
    if let Ok(ip) = host.parse::<IpAddr>() {
        return match ip {
            IpAddr::V4(v) => {
                let o = v.octets();
                v.is_loopback() || v.is_private() || v.is_link_local() || (o[0] == 100 && (64..128).contains(&o[1]))
            }
            IpAddr::V6(v) => {
                let first = v.segments()[0];
                v.is_loopback() || (first & 0xfe00) == 0xfc00 || (first & 0xffc0) == 0xfe80
            }
        };
    }
    host == "localhost"
        || !host.contains('.')
        || [".localhost", ".local", ".lan", ".home.arpa", ".internal", ".fritz.box"].iter().any(|s| host.ends_with(s))
}

/// The default watched folder of a profile: <Documents>/Docs/<name>; the Documents folder comes from the system
/// (Windows: known folder, Linux: XDG user dirs), so it is localized ("Dokumente").
pub fn default_folder(documents: &Path, label: &str) -> PathBuf {
    let clean: String = label
        .chars()
        .map(|c| if c.is_control() || "<>:\"/\\|?*".contains(c) { '_' } else { c })
        .collect::<String>()
        .trim()
        .trim_matches('.')
        .chars()
        .take(60)
        .collect();
    documents.join("Docs").join(if clean.is_empty() { "Docs".to_string() } else { clean })
}

/// Name of the "sent" sub-folder in a language.
pub fn sent_dir_name(lang: &str) -> &'static str {
    match lang.get(..2).unwrap_or("") {
        "de" => "Gesendet",
        "fr" => "Envoyé",
        "es" => "Enviado",
        "it" => "Inviato",
        "zh" => "已发送",
        "ja" => "送信済み",
        _ => "Sent",
    }
}

/// The name this computer and OS account show in Docs (Settings › Desktop app).
pub fn device_name() -> String {
    let host = std::env::var("COMPUTERNAME")
        .or_else(|_| std::env::var("HOSTNAME"))
        .ok()
        .or_else(|| fs::read_to_string("/etc/hostname").ok())
        .map(|s| s.trim().to_string())
        .filter(|s| !s.is_empty())
        .unwrap_or_else(|| "Desktop".into());
    let user = std::env::var("USERNAME").or_else(|_| std::env::var("USER")).unwrap_or_default();
    let name = if user.is_empty() { host } else { format!("{host} ({user})") };
    name.chars().filter(|c| !c.is_control()).take(80).collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn server_addresses() {
        assert_eq!(normalize_server("docs.example.com/").unwrap(), "https://docs.example.com");
        assert_eq!(normalize_server(" http://nas:8080 ").unwrap(), "http://nas:8080");
        assert_eq!(normalize_server("https://x.org/docs/").unwrap(), "https://x.org/docs");
        assert!(normalize_server("ftp://x").is_err());
        assert!(normalize_server("https://u:p@x").is_err());
        assert!(normalize_server("").is_err());
    }

    #[test]
    fn plain_http_only_warns_outside_this_computer_and_private_networks() {
        for local in [
            "http://localhost:8765",
            "http://127.0.0.1:8765",
            "http://192.168.1.20",
            "http://10.0.0.5:8080",
            "http://172.20.1.1",
            "http://100.101.102.103",
            "http://169.254.3.4",
            "http://[::1]:8765",
            "http://[fd12:3456::1]",
            "http://[fe80::1]",
            "http://nas:8080",
            "http://nas.local",
            "http://docs.home.arpa",
            "http://fritz.box.fritz.box",
            "http://docs.lan",
        ] {
            assert!(!insecure_remote(local), "{local}");
        }
        for remote in ["http://docs.example.com", "http://8.8.8.8", "http://172.32.0.1", "http://[2001:db8::1]", "http://docs.example.com."]
        {
            assert!(insecure_remote(remote), "{remote}");
        }
        // https never warns, wherever it is
        assert!(!insecure_remote("https://docs.example.com"));
        assert!(!insecure_remote("not an address"));
    }

    #[test]
    fn macos_versions() {
        assert_eq!(macos_major("13.6.1\n"), Some(13));
        assert_eq!(macos_major("14.0"), Some(14));
        assert_eq!(macos_major(""), None);
    }

    #[test]
    fn the_docs_window_stays_on_docs() {
        let u = |s: &str| tauri::Url::parse(s).unwrap();
        let base = "https://docs.example.com";
        assert!(nav_allowed(base, &u("https://docs.example.com/settings#x")));
        assert!(nav_allowed(base, &u("https://auth.example.com/?rd=https://docs.example.com/"))); // sign-in service
        assert!(nav_allowed(base, &u("about:blank")));
        assert!(!nav_allowed(base, &u("https://evil.example.org/")));
        assert!(!nav_allowed(base, &u("http://auth.example.com/"))); // the sign-in only over https
        assert!(!nav_allowed(base, &u("https://docs.example.com:8443/")));
        assert!(!nav_allowed(base, &u("file:///etc/passwd")));
        assert!(!nav_allowed(base, &u("mailto:a@example.com")));
        let local = "http://127.0.0.1:8765";
        assert!(nav_allowed(local, &u("http://127.0.0.1:8765/api/v1/auth/local?ticket=x")));
        assert!(!nav_allowed(local, &u("http://127.0.0.1:9999/")));
        assert!(!nav_allowed(local, &u("https://127.0.0.2/")));
    }

    #[test]
    fn a_damaged_settings_file_is_kept_and_reported() {
        let dir = std::env::temp_dir().join(format!("docs-broken-{}", random_hex(6)));
        fs::create_dir_all(&dir).unwrap();
        assert!(Config::load_checked(&dir).1.is_none()); // no file yet: no warning
        fs::write(dir.join("config.json"), b"{\"profiles\": [ broken").unwrap();
        let (c, warning) = Config::load_checked(&dir);
        assert!(c.profiles.is_empty());
        let warning = warning.expect("the window says so");
        assert!(warning.contains("config.json.broken-"), "{warning}");
        let kept: Vec<_> = fs::read_dir(&dir).unwrap().flatten().map(|e| e.file_name().to_string_lossy().to_string()).collect();
        assert!(kept.iter().any(|n| n.starts_with("config.json.broken-")));
        assert!(!dir.join("config.json").exists()); // the next save writes a fresh one; the damaged one stays as a copy
        fs::remove_dir_all(dir).unwrap();
    }

    #[test]
    fn default_folder_is_documents_docs_name() {
        let d = default_folder(Path::new("/home/k/Dokumente"), "Kristian K.");
        assert_eq!(d, Path::new("/home/k/Dokumente/Docs/Kristian K"));
        assert_eq!(default_folder(Path::new("/d"), "a/b:c"), Path::new("/d/Docs/a_b_c"));
        assert_eq!(default_folder(Path::new("/d"), "  "), Path::new("/d/Docs/Docs"));
    }

    #[test]
    fn folders_of_two_profiles_never_overlap() {
        let tmp = std::env::temp_dir().join(format!("docs-cfg-{}", random_hex(6)));
        let a = tmp.join("A");
        fs::create_dir_all(a.join("inner")).unwrap();
        let cfg =
            Config { profiles: vec![Profile { id: "a".into(), folder: Some(a.clone()), ..Default::default() }], ..Default::default() };
        assert!(cfg.folder_taken(&a, "b").is_some());
        assert!(cfg.folder_taken(&a.join("inner"), "b").is_some());
        assert!(cfg.folder_taken(&tmp, "b").is_some());
        assert!(cfg.folder_taken(&tmp.join("B"), "b").is_none());
        assert!(cfg.folder_taken(&a, "a").is_none());
        fs::remove_dir_all(tmp).unwrap();
    }

    #[test]
    fn updates_are_checked_unless_switched_off() {
        assert!(Config::default().update_check);
        let old: Config = serde_json::from_str(r#"{"profiles": []}"#).unwrap(); // a file from before the setting
        assert!(old.update_check);
        let off: Config = serde_json::from_str(r#"{"update_check": false}"#).unwrap();
        assert!(!off.update_check);
    }

    #[test]
    fn config_round_trip() {
        let dir = std::env::temp_dir().join(format!("docs-conf-{}", random_hex(6)));
        let mut c = Config::default();
        c.profiles.push(Profile { id: "x".into(), label: "K".into(), server: "https://d".into(), ..Default::default() });
        c.active = Some("x".into());
        c.save(&dir).unwrap();
        let back = Config::load(&dir);
        assert_eq!(back.profiles, c.profiles);
        assert!(back.update_check && !back.preset_done);
        assert_eq!(back.active_profile().unwrap().id, "x");
        fs::remove_dir_all(dir).unwrap();
    }
}
