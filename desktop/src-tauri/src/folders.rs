//! Watched folders of a profile (decision 2026-12-28, item 1, like Paperless AI Desktop): several per profile, each with
//! its own tags, correspondent, document type, custom field values and folder levels (what the backend takes along with
//! a device upload, given.py, the same keys as the folder script's `--levels`), exclude patterns, and what happens to a
//! file once Docs has it: it stays (default for a new folder), it moves to the "sent" sub-folder (the behaviour before,
//! kept for folders of older settings), or it is deleted.
//!
//! The settings window's commands for them are here too; the worker reads the folders through `worker::Target`.

use crate::config::{self, Config, Profile};
use serde::{Deserialize, Serialize};
use std::path::{Path, PathBuf};
use tauri::AppHandle;
use tauri_plugin_dialog::DialogExt;

/// What happens to a file of the folder once Docs has it.
#[derive(Serialize, Deserialize, Clone, Copy, Debug, PartialEq, Eq, Default)]
#[serde(rename_all = "lowercase")]
pub enum After {
    /// "Dateien liegen lassen": the file stays; its checksum is remembered, a changed file becomes a new version.
    #[default]
    Keep,
    /// Into the "sent" sub-folder, keeping its sub-folder path.
    Move,
    /// Deleted.
    Delete,
}

/// Patterns a new folder starts with (editable): files of Office, Windows and macOS that are no documents. Partial
/// downloads, names starting with a dot and links are skipped anyway (watch.rs).
pub const DEFAULT_EXCLUDE: [&str; 7] = ["*.tmp", "~$*", "Thumbs.db", "desktop.ini", ".DS_Store", "*.bak", "*.lnk"];

pub const MAX_TAGS: usize = 10;
pub const MAX_FIELDS: usize = 10;
pub const MAX_EXCLUDE: usize = 100;
pub const MAX_LEVELS: usize = 20;

#[derive(Serialize, Deserialize, Clone, Debug, PartialEq)]
pub struct WatchedFolder {
    pub id: String,
    pub path: PathBuf,
    /// Tags every file of this folder gets (besides its sub-folder names).
    #[serde(default)]
    pub tags: Vec<String>,
    #[serde(default)]
    pub correspondent: String,
    #[serde(default)]
    pub doctype: String,
    /// Custom field values, "Name=Value".
    #[serde(default)]
    pub fields: Vec<String>,
    /// What each sub-folder level is, as the folder script's `--levels` ("korrespondent,feld:Jahr"); empty: every
    /// sub-folder name is a tag.
    #[serde(default)]
    pub levels: String,
    #[serde(default = "default_exclude")]
    pub exclude: Vec<String>,
    #[serde(default)]
    pub after: After,
    /// Name of the "sent" sub-folder (After::Move), fixed when the folder was added (in the language of that moment).
    #[serde(default = "default_sent")]
    pub sent_dir: String,
    /// Off: the folder is not read (the others go on).
    #[serde(default = "yes")]
    pub enabled: bool,
}

fn default_exclude() -> Vec<String> {
    DEFAULT_EXCLUDE.iter().map(|s| s.to_string()).collect()
}

fn default_sent() -> String {
    "Gesendet".into()
}

fn yes() -> bool {
    true
}

impl WatchedFolder {
    /// A new folder with the defaults: files stay, the default exclude patterns, no tags.
    pub fn new(path: PathBuf, lang: &str) -> WatchedFolder {
        WatchedFolder {
            id: config::random_hex(6),
            path,
            tags: Vec::new(),
            correspondent: String::new(),
            doctype: String::new(),
            fields: Vec::new(),
            levels: String::new(),
            exclude: default_exclude(),
            after: After::Keep,
            sent_dir: config::sent_dir_name(lang).to_string(),
            enabled: true,
        }
    }

    /// The folder of settings from before several folders: its files moved to "sent", as they always did.
    pub fn migrated(path: PathBuf, sent_dir: &str) -> WatchedFolder {
        let mut f = WatchedFolder::new(path, "de");
        f.after = After::Move;
        f.sent_dir = if sent_dir.trim().is_empty() { default_sent() } else { sent_dir.to_string() };
        f
    }

    /// The settings as the window sent them, checked and tidied; the path and the id stay those of `self`.
    pub fn edited(&self, from: &WatchedFolder) -> Result<WatchedFolder, String> {
        let one = |s: &str, max: usize| s.split_whitespace().collect::<Vec<_>>().join(" ").chars().take(max).collect::<String>();
        let mut tags: Vec<String> = Vec::new();
        for t in from.tags.iter().map(|t| one(t, 60)).filter(|t| !t.is_empty()) {
            if !tags.iter().any(|x| x.to_lowercase() == t.to_lowercase()) {
                tags.push(t);
            }
        }
        if tags.len() > MAX_TAGS {
            return Err(format!("at most {MAX_TAGS} tags"));
        }
        let mut fields = Vec::new();
        for f in from.fields.iter().map(|f| f.trim()).filter(|f| !f.is_empty()) {
            match f.split_once('=') {
                Some((n, v)) if !n.trim().is_empty() && !v.trim().is_empty() => fields.push(format!("{}={}", one(n, 80), one(v, 200))),
                _ => return Err(format!("„{f}“: Name=Value")),
            }
        }
        if fields.len() > MAX_FIELDS {
            return Err(format!("at most {MAX_FIELDS} field values"));
        }
        let exclude: Vec<String> =
            from.exclude.iter().map(|p| p.trim().chars().take(200).collect::<String>()).filter(|p| !p.is_empty()).collect();
        if exclude.len() > MAX_EXCLUDE {
            return Err(format!("at most {MAX_EXCLUDE} exclude patterns"));
        }
        let levels = levels_checked(&from.levels)?;
        let sent_dir = one(&from.sent_dir, 60);
        if from.after == After::Move && (sent_dir.is_empty() || sent_dir.contains(['/', '\\']) || sent_dir == "." || sent_dir == "..") {
            return Err("the name of the sent folder".into());
        }
        Ok(WatchedFolder {
            id: self.id.clone(),
            path: self.path.clone(),
            tags,
            correspondent: one(&from.correspondent, 120),
            doctype: one(&from.doctype, 120),
            fields,
            levels,
            exclude,
            after: from.after,
            sent_dir: if sent_dir.is_empty() { self.sent_dir.clone() } else { sent_dir },
            enabled: from.enabled,
        })
    }
}

/// `levels` as the backend reads it (given.levels_of): tag, correspondent, type, field:<name> or skip, also in German;
/// the tidied text, or why not.
pub fn levels_checked(text: &str) -> Result<String, String> {
    if text.trim().is_empty() {
        return Ok(String::new());
    }
    let mut out = Vec::new();
    for raw in text.split(',') {
        let entry = raw.trim();
        let (key, name) = entry.split_once(':').map(|(k, n)| (k.trim(), Some(n.trim()))).unwrap_or((entry, None));
        let k = key.to_lowercase();
        let ok = match name {
            Some(n) => matches!(k.as_str(), "field" | "feld") && !n.is_empty(),
            None => matches!(
                k.as_str(),
                "tag"
                    | "tags"
                    | "schlagwort"
                    | "correspondent"
                    | "korrespondent"
                    | "type"
                    | "doctype"
                    | "dokumentart"
                    | "skip"
                    | "ignorieren"
            ),
        };
        if !ok {
            return Err(format!("„{entry}“: tag, correspondent, type, field:<name>, skip"));
        }
        out.push(match name {
            Some(n) => format!("{k}:{n}"),
            None => k,
        });
    }
    if out.len() > MAX_LEVELS {
        return Err(format!("at most {MAX_LEVELS} levels"));
    }
    Ok(out.join(","))
}

/// Is a file or folder excluded? `rel`: its path below the watched folder with "/" between the parts. A pattern
/// without "/" is matched against the name alone (a folder name excludes everything below it), one with "/" against the
/// whole path ("Entwürfe/*.pdf", "**/alt/*"); a trailing "/" means folders only. `*` and `?` stay within one part,
/// `**` crosses parts; case is ignored. Empty lines and lines starting with "#" are no patterns.
pub fn excluded(patterns: &[String], rel: &str, is_dir: bool) -> bool {
    let name = rel.rsplit('/').next().unwrap_or(rel);
    patterns.iter().any(|p| {
        let p = p.trim();
        if p.is_empty() || p.starts_with('#') {
            return false;
        }
        let (p, dirs_only) = match p.strip_suffix('/') {
            Some(x) => (x, true),
            None => (p, false),
        };
        if dirs_only && !is_dir {
            return false;
        }
        let p = p.replace('\\', "/");
        let p = p.trim_start_matches('/');
        if p.contains('/') { glob(p, rel) } else { glob(p, name) }
    })
}

/// `*` (not across "/"), `**` (across "/"), `?` (one character, not "/"); case ignored.
pub fn glob(pattern: &str, text: &str) -> bool {
    let p: Vec<char> = pattern.to_lowercase().chars().collect();
    let t: Vec<char> = text.to_lowercase().chars().collect();
    fn go(p: &[char], t: &[char]) -> bool {
        match p.first() {
            None => t.is_empty(),
            Some('*') if p.get(1) == Some(&'*') => {
                let rest = if p.get(2) == Some(&'/') { &p[3..] } else { &p[2..] };
                (0..=t.len()).any(|i| go(rest, &t[i..])) || go(&p[2..], t)
            }
            Some('*') => {
                let mut i = 0;
                loop {
                    if go(&p[1..], &t[i..]) {
                        return true;
                    }
                    if i == t.len() || t[i] == '/' {
                        return false;
                    }
                    i += 1;
                }
            }
            Some('?') => t.first().is_some_and(|c| *c != '/') && go(&p[1..], &t[1..]),
            Some(c) => t.first() == Some(c) && go(&p[1..], &t[1..]),
        }
    }
    go(&p, &t)
}

impl Config {
    /// Settings from before several folders per profile: the one folder becomes the first watched folder, its files
    /// moving to "sent" as before. True when something changed (the caller saves).
    pub fn migrate_folders(&mut self) -> bool {
        let mut changed = false;
        for p in &mut self.profiles {
            if let Some(f) = p.folder.take() {
                if p.folders.iter().all(|x| x.path != f) {
                    p.folders.insert(0, WatchedFolder::migrated(f, &p.sent_dir));
                }
                changed = true;
            }
        }
        changed
    }

    /// Two watched folders must never be the same, or one inside the other – not of two profiles (a file would belong
    /// to two people) and not of one (it would go up twice). The profile that has it, `except`: the folder being edited.
    pub fn folder_taken(&self, folder: &Path, except: &str) -> Option<&Profile> {
        let f = normalize(folder);
        self.profiles.iter().find(|p| {
            p.folders.iter().filter(|w| w.id != except).any(|w| {
                let o = normalize(&w.path);
                f.starts_with(&o) || o.starts_with(&f)
            })
        })
    }

    pub fn watched_mut(&mut self, profile: &str, folder: &str) -> Option<&mut WatchedFolder> {
        self.profile_mut(profile)?.folders.iter_mut().find(|f| f.id == folder)
    }
}

fn normalize(p: &Path) -> PathBuf {
    std::fs::canonicalize(p).unwrap_or_else(|_| p.to_path_buf())
}

// --- commands of the settings window ---------------------------------------------------------------------------------

use crate::{Res, blocking, st, text};

/// Adds a folder the person picks (None: the dialog was closed).
pub fn add_folder(app: &AppHandle, id: &str, path: PathBuf) -> Res<WatchedFolder> {
    let s = st(app);
    std::fs::create_dir_all(&path).map_err(|e| format!("{}: {e}", path.display()))?;
    let mut c = s.config.lock().unwrap();
    if let Some(other) = c.folder_taken(&path, "") {
        return Err(text(&s.lang(), "folderTaken").replace("{0}", &other.label));
    }
    let f = WatchedFolder::new(path, &s.lang());
    c.profile_mut(id).ok_or("unknown profile")?.folders.push(f.clone());
    s.save(&c)?;
    drop(c);
    s.wake();
    Ok(f)
}

#[tauri::command]
pub async fn folder_add(app: AppHandle, id: String) -> Res<Option<WatchedFolder>> {
    blocking(move || {
        let picked = app.dialog().file().blocking_pick_folder();
        let Some(path) = picked.and_then(|p| p.into_path().ok()) else { return Ok(None) };
        add_folder(&app, &id, path).map(Some)
    })
    .await
}

#[tauri::command]
pub async fn folder_save(app: AppHandle, id: String, folder: WatchedFolder) -> Res<WatchedFolder> {
    blocking(move || {
        let s = st(&app);
        let mut c = s.config.lock().unwrap();
        let w = c.watched_mut(&id, &folder.id).ok_or("unknown folder")?;
        let new = w.edited(&folder)?;
        *w = new.clone();
        s.save(&c)?;
        drop(c);
        s.wake();
        Ok(new)
    })
    .await
}

/// Removes a folder from the profile: its files stay where they are, what the app remembered of them goes.
#[tauri::command]
pub async fn folder_remove(app: AppHandle, id: String, folder: String) -> Res<()> {
    blocking(move || {
        let s = st(&app);
        let mut c = s.config.lock().unwrap();
        let p = c.profile_mut(&id).ok_or("unknown profile")?;
        p.folders.retain(|f| f.id != folder);
        s.save(&c)?;
        drop(c);
        crate::worker::forget_folder(&s.status, &id, &folder);
        s.wake();
        Ok(())
    })
    .await
}

/// "Check now": the worker looks at the profile's folders at once, also within a pause after Docs did not answer.
#[tauri::command]
pub async fn folder_check(app: AppHandle, id: String) -> Res<()> {
    let s = st(&app);
    crate::worker::request_check(&s.status, &id);
    s.wake();
    Ok(())
}

#[tauri::command]
pub async fn folder_open(app: AppHandle, id: String, folder: String) -> Res<()> {
    blocking(move || {
        let s = st(&app);
        let path = s.config.lock().unwrap().profile(&id).and_then(|p| p.folders.iter().find(|f| f.id == folder)).map(|f| f.path.clone());
        let path = path.ok_or("unknown folder")?;
        std::fs::create_dir_all(&path).map_err(|e| e.to_string())?;
        crate::reveal(&path)
    })
    .await
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::fs;

    fn pats(p: &[&str]) -> Vec<String> {
        p.iter().map(|s| s.to_string()).collect()
    }

    #[test]
    fn exclude_patterns() {
        let d = default_exclude();
        for name in ["scan.TMP", "~$Brief.docx", "thumbs.db", "Sub/Desktop.ini", "a/b/.DS_Store", "alt.bak", "Verknüpfung.lnk"] {
            assert!(excluded(&d, name, false), "{name}");
        }
        for name in ["Brief.docx", "tmp.pdf", "Rechnungen/strom.pdf", "x~$y.pdf"] {
            assert!(!excluded(&d, name, false), "{name}");
        }
        let p = pats(&["Entwürfe", "privat/", "Archiv/*.pdf", "**/alt/*", "?.txt", "# comment", "  "]);
        assert!(excluded(&p, "Entwürfe", true)); // a folder name: everything below it is skipped
        assert!(excluded(&p, "A/entwürfe", true));
        assert!(excluded(&p, "Privat", true) && !excluded(&p, "privat", false)); // a trailing "/": folders only
        assert!(excluded(&p, "Archiv/x.pdf", false) && !excluded(&p, "Archiv/sub/x.pdf", false) && !excluded(&p, "B/Archiv/x.pdf", false));
        assert!(excluded(&p, "alt/x.pdf", false) && excluded(&p, "a/b/alt/x.pdf", false) && !excluded(&p, "alt.pdf", false));
        assert!(excluded(&p, "a.txt", false) && !excluded(&p, "ab.txt", false));
        assert!(!excluded(&p, "# comment", false));
        assert!(!excluded(&[], "anything", false));
    }

    #[test]
    fn globs() {
        assert!(glob("*", "") && glob("*", "abc") && !glob("*", "a/b"));
        assert!(glob("**", "a/b") && glob("a/**", "a/b/c") && glob("**/c", "c") && glob("**/c", "a/b/c"));
        assert!(glob("*.PDF", "x.pdf") && !glob("*.pdf", "x.pdf.part"));
        assert!(glob("a*b*c", "aXXbYYc") && !glob("a*b*c", "aXXbYY"));
        assert!(glob("Größe?", "größe1") && !glob("?", ""));
    }

    #[test]
    fn levels_are_checked_like_the_server() {
        assert_eq!(levels_checked("").unwrap(), "");
        assert_eq!(levels_checked(" Korrespondent , feld: Jahr ,skip").unwrap(), "korrespondent,feld:Jahr,skip");
        assert_eq!(levels_checked("type,tag,ignorieren,field:Projekt").unwrap(), "type,tag,ignorieren,field:Projekt");
        for bad in ["year", "field:", "tag:x", "korrespondent,,tag"] {
            assert!(levels_checked(bad).is_err(), "{bad}");
        }
        assert!(levels_checked(&vec!["tag"; 21].join(",")).is_err());
    }

    #[test]
    fn editing_a_folder_keeps_its_place_and_tidies_the_values() {
        let w = WatchedFolder::new(PathBuf::from("/d/Scans"), "de");
        assert_eq!((w.after, w.sent_dir.as_str(), w.enabled), (After::Keep, "Gesendet", true));
        assert_eq!(w.exclude.len(), DEFAULT_EXCLUDE.len());
        let mut from = w.clone();
        from.id = "other".into();
        from.path = PathBuf::from("/elsewhere");
        from.tags = vec![" Steuer  2026 ".into(), "steuer 2026".into(), "".into()];
        from.fields = vec!["Projekt = Nord".into(), " ".into()];
        from.exclude = vec![" *.tmp ".into(), "".into()];
        from.levels = "Korrespondent".into();
        from.after = After::Move;
        from.sent_dir = "Erledigt".into();
        let e = w.edited(&from).unwrap();
        assert_eq!((e.id.as_str(), e.path.as_path()), (w.id.as_str(), Path::new("/d/Scans")));
        assert_eq!(e.tags, vec!["Steuer 2026".to_string()]);
        assert_eq!(e.fields, vec!["Projekt=Nord".to_string()]);
        assert_eq!(e.exclude, vec!["*.tmp".to_string()]);
        assert_eq!((e.levels.as_str(), e.after, e.sent_dir.as_str()), ("korrespondent", After::Move, "Erledigt"));
        for bad in [
            WatchedFolder { fields: vec!["NoValue".into()], ..w.clone() },
            WatchedFolder { levels: "jahr".into(), ..w.clone() },
            WatchedFolder { tags: (0..11).map(|i| format!("t{i}")).collect(), ..w.clone() },
            WatchedFolder { after: After::Move, sent_dir: "a/b".into(), ..w.clone() },
        ] {
            assert!(w.edited(&bad).is_err(), "{bad:?}");
        }
    }

    #[test]
    fn older_settings_keep_their_folder_and_its_behaviour() {
        let old = r#"{"profiles":[{"id":"a","label":"Anna","server":"https://d","folder":"/home/anna/Docs/Anna","sent_dir":"Sent"},
                                  {"id":"b","label":"Ben","server":"https://d"}]}"#;
        let mut c: Config = serde_json::from_str(old).unwrap();
        assert!(c.migrate_folders());
        let a = c.profile("a").unwrap();
        assert!(a.folder.is_none());
        assert_eq!(a.folders.len(), 1);
        let f = &a.folders[0];
        assert_eq!((f.path.as_path(), f.after, f.sent_dir.as_str()), (Path::new("/home/anna/Docs/Anna"), After::Move, "Sent"));
        assert!(f.enabled && f.tags.is_empty() && f.levels.is_empty());
        assert!(c.profile("b").unwrap().folders.is_empty());
        assert!(!c.migrate_folders()); // once only
        // written and read again: the same, and no "folder" key any more
        let json = serde_json::to_string(&c).unwrap();
        assert!(!json.contains("\"folder\":"));
        let back: Config = serde_json::from_str(&json).unwrap();
        assert_eq!(back.profiles, c.profiles);
    }

    #[test]
    fn folders_never_overlap_within_or_across_profiles() {
        let tmp = std::env::temp_dir().join(format!("docs-folders-{}", config::random_hex(6)));
        let (a, b) = (tmp.join("A"), tmp.join("B"));
        fs::create_dir_all(a.join("inner")).unwrap();
        let wa = WatchedFolder::new(a.clone(), "en");
        let cfg =
            Config { profiles: vec![Profile { id: "p".into(), folders: vec![wa.clone()], ..Default::default() }], ..Default::default() };
        assert!(cfg.folder_taken(&a, "").is_some());
        assert!(cfg.folder_taken(&a.join("inner"), "").is_some());
        assert!(cfg.folder_taken(&tmp, "").is_some());
        assert!(cfg.folder_taken(&b, "").is_none());
        assert!(cfg.folder_taken(&a, &wa.id).is_none()); // the folder itself, being edited
        fs::remove_dir_all(tmp).unwrap();
    }
}
