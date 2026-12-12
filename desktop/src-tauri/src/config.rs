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
}

fn default_sent() -> String {
    "Gesendet".into()
}

#[derive(Serialize, Deserialize, Clone, Debug, Default)]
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
}

impl Config {
    pub fn load(dir: &Path) -> Config {
        fs::read(dir.join("config.json")).ok().and_then(|b| serde_json::from_slice(&b).ok()).unwrap_or_default()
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
    fn config_round_trip() {
        let dir = std::env::temp_dir().join(format!("docs-conf-{}", random_hex(6)));
        let mut c = Config::default();
        c.profiles.push(Profile { id: "x".into(), label: "K".into(), server: "https://d".into(), ..Default::default() });
        c.active = Some("x".into());
        c.save(&dir).unwrap();
        let back = Config::load(&dir);
        assert_eq!(back.profiles, c.profiles);
        assert_eq!(back.active_profile().unwrap().id, "x");
        fs::remove_dir_all(dir).unwrap();
    }
}
