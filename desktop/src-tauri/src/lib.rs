//! Docs desktop app (Tauri 2), decision of 2026-12-11: the Docs window, profiles per person, a watched folder per
//! profile, "Send to › Docs", the scanner (WIA), the tray icon, autostart – as a client of a Docs server or, "only
//! this computer", with its own Docs started in the background (local_server.rs).
//!
//! Windows: one window per profile showing that profile's Docs, each with its own web data folder (cookies, sign-in),
//! so two people on one OS account never share a sign-in; and the local settings window ("settings", ui/), the only
//! one that may call the app's commands (capabilities/settings.json). Docs pages get no access to the app.

pub mod api;
pub mod cli;
pub mod config;
pub mod keychain;
pub mod local_server;
pub mod pdf;
pub mod scan;
pub mod spool;
pub mod watch;
pub mod worker;

use config::{Config, Mode, Profile};
use keychain::{Keychain, TokenStore};
use local_server::{LocalServer, Spec, State as ServerState};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::collections::HashMap;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Condvar, Mutex};
use std::time::{Duration, Instant};
use tauri::menu::{CheckMenuItem, Menu, MenuItem, PredefinedMenuItem};
use tauri::tray::{TrayIcon, TrayIconBuilder, TrayIconEvent};
use tauri::{AppHandle, Manager, RunEvent, WebviewUrl, WebviewWindow, WebviewWindowBuilder, WindowEvent};
use tauri_plugin_autostart::ManagerExt as _;
use tauri_plugin_dialog::DialogExt;
use worker::{Target, Worker};

const LOCAL_TOKEN_KEY: &str = "local";
const TEXTS: &str = include_str!("../../ui/i18n.json");

struct Pairing {
    code: String,
    until: Instant,
}

pub struct AppState {
    config_dir: PathBuf,
    data_dir: PathBuf,
    server_root: PathBuf,
    config: Mutex<Config>,
    tokens: Arc<dyn TokenStore>,
    worker: Mutex<Worker>,
    wake: (Mutex<bool>, Condvar),
    server: LocalServer,
    pairing: Mutex<HashMap<String, Pairing>>,
    scan_pages: Mutex<Vec<PathBuf>>,
    client: api::Client,
    tray: Mutex<Option<TrayIcon>>,
}

type Res<T> = Result<T, String>;

impl AppState {
    fn save(&self, c: &Config) -> Res<()> {
        c.save(&self.config_dir).map_err(|e| e.to_string())
    }

    fn wake(&self) {
        let (m, cv) = &self.wake;
        *m.lock().unwrap() = true;
        cv.notify_all();
    }

    fn lang(&self) -> String {
        self.config.lock().unwrap().lang.clone().unwrap_or_else(system_lang)
    }

    fn local_token(&self) -> String {
        if let Some(t) = self.tokens.get(LOCAL_TOKEN_KEY) {
            return t;
        }
        let t = config::random_hex(32);
        let _ = self.tokens.set(LOCAL_TOKEN_KEY, &t);
        t
    }

    /// Starts (or restarts) the own Docs when a local profile exists.
    fn start_local(&self) {
        let (has_local, port) = {
            let c = self.config.lock().unwrap();
            (c.profiles.iter().any(|p| p.mode == Mode::Local), c.local_port)
        };
        if !has_local {
            self.server.stop();
            return;
        }
        let port = match port {
            Some(p) => p,
            None => {
                let p = local_server::next_free(local_server::DEFAULT_PORT).unwrap_or(local_server::DEFAULT_PORT);
                let mut c = self.config.lock().unwrap();
                c.local_port = Some(p);
                let _ = self.save(&c);
                p
            }
        };
        self.server.start(Spec { root: self.server_root.clone(), data: self.data_dir.join("local"), port, token: self.local_token() });
    }

    fn targets(&self) -> Vec<Target> {
        let c = self.config.lock().unwrap();
        c.profiles
            .iter()
            .map(|p| match p.mode {
                Mode::Server => Target {
                    id: p.id.clone(),
                    server: Some(p.server.clone()),
                    token: self.tokens.get(&p.id),
                    open: p.open,
                    folder: p.folder.clone(),
                    sent_dir: p.sent_dir.clone(),
                    paused: c.paused,
                },
                Mode::Local => Target {
                    id: p.id.clone(),
                    server: self.server.url(),
                    token: Some(self.local_token()),
                    open: false,
                    folder: p.folder.clone(),
                    sent_dir: p.sent_dir.clone(),
                    paused: c.paused,
                },
            })
            .collect()
    }
}

fn system_lang() -> String {
    for k in ["LC_ALL", "LC_MESSAGES", "LANG"] {
        if let Ok(v) = std::env::var(k) {
            if v.len() >= 2 && v != "C" && v != "POSIX" {
                return v[..2].to_lowercase();
            }
        }
    }
    "en".into()
}

/// A text of the app in a language (English where missing).
fn text(lang: &str, key: &str) -> String {
    static ALL: std::sync::OnceLock<Value> = std::sync::OnceLock::new();
    let all = ALL.get_or_init(|| serde_json::from_str(TEXTS).expect("ui/i18n.json"));
    all.get(lang).and_then(|l| l.get(key)).or_else(|| all["en"].get(key)).and_then(|v| v.as_str()).unwrap_or(key).to_string()
}

fn st(app: &AppHandle) -> tauri::State<'_, AppState> {
    app.state::<AppState>()
}

// --- windows ---------------------------------------------------------------------------------------------------------

fn window_label(id: &str) -> String {
    format!("docs-{}", config::safe_id(id))
}

/// The address the profile's window opens: the server, or for the own Docs a one-time sign-in link.
fn start_url(app: &AppHandle, p: &Profile, path: &str) -> Res<tauri::Url> {
    let s = st(app);
    let base = match p.mode {
        Mode::Server => p.server.clone(),
        Mode::Local => s.server.url().ok_or_else(|| text(&s.lang(), "localNotRunning"))?,
    };
    if p.mode == Mode::Local {
        let r = reqwest::blocking::Client::new()
            .post(format!("{base}/api/v1/auth/local-ticket"))
            .bearer_auth(s.local_token())
            .send()
            .map_err(|e| e.to_string())?;
        let ticket = r.json::<Value>().map_err(|e| e.to_string())?["ticket"].as_str().unwrap_or_default().to_string();
        let mut u = tauri::Url::parse(&format!("{base}/api/v1/auth/local")).map_err(|e| e.to_string())?;
        u.query_pairs_mut().append_pair("ticket", &ticket);
        if path != "/" {
            u.query_pairs_mut().append_pair("to", path);
        }
        return Ok(u);
    }
    tauri::Url::parse(&format!("{base}{path}")).map_err(|e| e.to_string())
}

/// Shows the profile's Docs window (made when needed) at `url`.
fn show_docs(app: &AppHandle, p: &Profile, url: tauri::Url, navigate: bool) -> Res<WebviewWindow> {
    let label = window_label(&p.id);
    if let Some(w) = app.get_webview_window(&label) {
        if navigate {
            w.navigate(url).map_err(|e| e.to_string())?;
        }
        let _ = w.show();
        let _ = w.unminimize();
        let _ = w.set_focus();
        return Ok(w);
    }
    let data = st(app).data_dir.join("webview").join(config::safe_id(&p.id));
    let w = WebviewWindowBuilder::new(app, &label, WebviewUrl::External(url))
        .title(format!("Docs – {}", p.label))
        .inner_size(1280.0, 860.0)
        .min_inner_size(420.0, 500.0)
        .data_directory(data)
        .build()
        .map_err(|e| e.to_string())?;
    Ok(w)
}

fn open_profile(app: &AppHandle, id: &str, path: &str) -> Res<()> {
    let p = st(app).config.lock().unwrap().profile(id).cloned().ok_or("unknown profile")?;
    let exists = app.get_webview_window(&window_label(id)).is_some();
    // the own Docs: a fresh sign-in only when the window is new or another page is wanted
    let navigate = path != "/" || !exists;
    let url = if p.mode == Mode::Local && !navigate { tauri::Url::parse("about:blank").unwrap() } else { start_url(app, &p, path)? };
    show_docs(app, &p, url, navigate && exists)?;
    Ok(())
}

fn show_settings(app: &AppHandle, section: &str) {
    if let Some(w) = app.get_webview_window("settings") {
        let _ = w.eval(format!("window.showSection && window.showSection({})", json!(section)));
        let _ = w.show();
        let _ = w.unminimize();
        let _ = w.set_focus();
        return;
    }
    let url = format!("index.html#{section}");
    let _ = WebviewWindowBuilder::new(app, "settings", WebviewUrl::App(url.into()))
        .title("Docs")
        .inner_size(760.0, 720.0)
        .min_inner_size(420.0, 480.0)
        .build();
}

fn show_main(app: &AppHandle) {
    let active = st(app).config.lock().unwrap().active_profile().cloned();
    match active {
        Some(p) => {
            if open_profile(app, &p.id, "/").is_err() {
                show_settings(app, if p.mode == Mode::Local { "local" } else { "profiles" });
            }
        }
        None => show_settings(app, "start"),
    }
}

// --- tray ------------------------------------------------------------------------------------------------------------

fn tray_menu(app: &AppHandle) -> tauri::Result<Menu<tauri::Wry>> {
    let s = st(app);
    let lang = s.lang();
    let c = s.config.lock().unwrap().clone();
    let menu = Menu::new(app)?;
    menu.append(&MenuItem::with_id(app, "open", text(&lang, "trayOpen"), true, None::<&str>)?)?;
    if c.profiles.len() > 1 {
        menu.append(&PredefinedMenuItem::separator(app)?)?;
        let active = c.active_profile().map(|p| p.id.clone());
        for p in &c.profiles {
            let item =
                CheckMenuItem::with_id(app, format!("profile:{}", p.id), &p.label, true, active.as_deref() == Some(&p.id), None::<&str>)?;
            menu.append(&item)?;
        }
    }
    menu.append(&PredefinedMenuItem::separator(app)?)?;
    if scan::available() {
        menu.append(&MenuItem::with_id(app, "scan", text(&lang, "trayScan"), !c.profiles.is_empty(), None::<&str>)?)?;
    }
    menu.append(&CheckMenuItem::with_id(app, "pause", text(&lang, "trayPause"), true, c.paused, None::<&str>)?)?;
    menu.append(&MenuItem::with_id(app, "settings", text(&lang, "traySettings"), true, None::<&str>)?)?;
    menu.append(&PredefinedMenuItem::separator(app)?)?;
    menu.append(&MenuItem::with_id(app, "quit", text(&lang, "trayQuit"), true, None::<&str>)?)?;
    Ok(menu)
}

fn refresh_tray(app: &AppHandle) {
    let menu = tray_menu(app);
    if let (Some(tray), Ok(menu)) = (st(app).tray.lock().unwrap().as_ref(), menu) {
        let _ = tray.set_menu(Some(menu));
    }
}

fn tray_tooltip(app: &AppHandle) {
    let s = st(app);
    let lang = s.lang();
    let status = s.worker.lock().unwrap().status.clone();
    let waiting: usize = status.values().map(|x| x.waiting).sum();
    let offline = status.values().any(|x| x.state == "offline");
    let tip = if offline {
        text(&lang, "tipOffline").replace("{0}", &waiting.to_string())
    } else if waiting > 0 {
        text(&lang, "tipWaiting").replace("{0}", &waiting.to_string())
    } else {
        "Docs".into()
    };
    let tray = s.tray.lock().unwrap();
    if let Some(tray) = tray.as_ref() {
        let _ = tray.set_tooltip(Some(tip));
    }
}

fn on_menu(app: &AppHandle, id: &str) {
    match id {
        "open" => {
            let h = app.clone();
            std::thread::spawn(move || show_main(&h));
        }
        "scan" => show_settings(app, "scan"),
        "settings" => show_settings(app, "profiles"),
        "pause" => {
            let s = st(app);
            let mut c = s.config.lock().unwrap();
            c.paused = !c.paused;
            let _ = s.save(&c);
            drop(c);
            s.wake();
            refresh_tray(app);
        }
        "quit" => {
            st(app).server.stop();
            app.exit(0);
        }
        other => {
            if let Some(pid) = other.strip_prefix("profile:") {
                let s = st(app);
                let mut c = s.config.lock().unwrap();
                c.active = Some(pid.to_string());
                let _ = s.save(&c);
                drop(c);
                refresh_tray(app);
                let (h, pid) = (app.clone(), pid.to_string());
                std::thread::spawn(move || open_profile(&h, &pid, "/"));
            }
        }
    }
}

// --- command line and Send to ----------------------------------------------------------------------------------------

fn handle_args(app: &AppHandle, a: cli::Args, first: bool) {
    if !a.send.is_empty() {
        match queue_files(app, &a.send) {
            Ok(n) => {
                let lang = st(app).lang();
                if let Some(tray) = st(app).tray.lock().unwrap().as_ref() {
                    let _ = tray.set_tooltip(Some(text(&lang, "tipQueued").replace("{0}", &n.to_string())));
                }
            }
            Err(_) => show_settings(app, "start"),
        }
        return;
    }
    if a.scan {
        show_settings(app, "scan");
    } else if a.settings {
        show_settings(app, "profiles");
    } else if !(first && a.minimized) {
        let h = app.clone();
        std::thread::spawn(move || show_main(&h));
    }
}

/// Queues files for the active profile (Send to, command line, Open with).
fn queue_files(app: &AppHandle, files: &[PathBuf]) -> Res<usize> {
    let s = st(app);
    let id = s.config.lock().unwrap().active_profile().map(|p| p.id.clone()).ok_or("no profile")?;
    let spool = s.worker.lock().unwrap().spool(&id);
    let mut n = 0;
    for f in files {
        if f.is_dir() {
            continue;
        }
        spool.add_copy(f).map_err(|e| format!("{}: {e}", f.display()))?;
        n += 1;
    }
    s.wake();
    Ok(n)
}

// --- commands of the settings window ---------------------------------------------------------------------------------

#[tauri::command]
fn state(app: AppHandle) -> Value {
    let s = st(&app);
    let c = s.config.lock().unwrap().clone();
    let status = s.worker.lock().unwrap().status.clone();
    let pairing = s.pairing.lock().unwrap();
    let port = c.local_port;
    let profiles: Vec<Value> = c
        .profiles
        .iter()
        .map(|p| {
            json!({
                "id": p.id, "mode": p.mode, "label": p.label, "server": p.server, "folder": p.folder, "login": p.login,
                "open": p.open, "sent_dir": p.sent_dir,
                "connected": p.mode == Mode::Local || p.open || s.tokens.get(&p.id).is_some(),
                "pairing": pairing.get(&p.id).filter(|x| x.until > Instant::now()).map(|x| x.code.clone()),
                "status": status.get(&p.id),
            })
        })
        .collect();
    json!({
        "version": env!("CARGO_PKG_VERSION"),
        "os": std::env::consts::OS,
        "lang": s.lang(),
        "profiles": profiles,
        "active": c.active_profile().map(|p| p.id.clone()),
        "paused": c.paused,
        "scan": scan::kind(),
        "scan_pages": s.scan_pages.lock().unwrap().len(),
        "token_store": s.tokens.kind(),
        "autostart": app.autolaunch().is_enabled().unwrap_or(false),
        "local": {
            "bundled": local_server::bundled(&s.server_root),
            "server": s.server.state(),
            "port": port,
            "mcp": port.map(|p| format!("http://127.0.0.1:{p}/mcp")),
            "data": s.data_dir.join("local"),
        },
    })
}

#[tauri::command]
fn set_lang(app: AppHandle, lang: String) -> Res<()> {
    let s = st(&app);
    let mut c = s.config.lock().unwrap();
    let lang: String = lang.chars().take(2).collect::<String>().to_lowercase();
    if c.lang.as_deref() != Some(&lang) {
        c.lang = Some(lang);
        s.save(&c)?;
        drop(c);
        refresh_tray(&app);
    }
    Ok(())
}

fn new_profile(app: &AppHandle, mode: Mode, label: &str, server: String, open: bool) -> Res<Profile> {
    let s = st(app);
    let label = label.trim();
    let label = if label.is_empty() { config::device_name() } else { label.chars().take(60).collect() };
    let docs = app.path().document_dir().unwrap_or_else(|_| s.data_dir.clone());
    let mut folder = config::default_folder(&docs, &label);
    {
        let c = s.config.lock().unwrap();
        if c.folder_taken(&folder, "").is_some() {
            folder = config::default_folder(&docs, &format!("{label} {}", c.profiles.len() + 1));
        }
    }
    std::fs::create_dir_all(&folder).map_err(|e| format!("{}: {e}", folder.display()))?;
    let p = Profile {
        id: config::random_hex(6),
        mode,
        label,
        server,
        folder: Some(folder),
        sent_dir: config::sent_dir_name(&s.lang()).to_string(),
        open,
        login: None,
    };
    let mut c = s.config.lock().unwrap();
    c.profiles.push(p.clone());
    c.active = Some(p.id.clone());
    s.save(&c)?;
    Ok(p)
}

#[tauri::command]
async fn add_server_profile(app: AppHandle, label: String, server: String) -> Res<Value> {
    let server = config::normalize_server(&server)?;
    let probe = {
        let srv = server.clone();
        tauri::async_runtime::spawn_blocking(move || api::Client::new().probe(&srv)).await.map_err(|e| e.to_string())??
    };
    let open = matches!(probe, api::Probe::Open(_));
    let p = new_profile(&app, Mode::Server, &label, server, open)?;
    refresh_tray(&app);
    st(&app).wake();
    if open {
        let (h, id) = (app.clone(), p.id.clone());
        let _ = tauri::async_runtime::spawn_blocking(move || open_profile(&h, &id, "/")).await;
        Ok(json!({ "id": p.id, "paired": true }))
    } else {
        let code = connect(app.clone(), p.id.clone()).await?;
        Ok(json!({ "id": p.id, "paired": false, "code": code }))
    }
}

#[tauri::command]
async fn add_local_profile(app: AppHandle, label: String) -> Res<Value> {
    let s = st(&app);
    if s.config.lock().unwrap().profiles.iter().any(|p| p.mode == Mode::Local) {
        return Err(text(&s.lang(), "localExists"));
    }
    if !local_server::bundled(&s.server_root) {
        return Err(text(&s.lang(), "localMissing"));
    }
    let p = new_profile(&app, Mode::Local, &label, String::new(), false)?;
    s.start_local();
    refresh_tray(&app);
    Ok(json!({ "id": p.id }))
}

#[tauri::command]
async fn remove_profile(app: AppHandle, id: String) -> Res<()> {
    let s = st(&app);
    let p = s.config.lock().unwrap().profile(&id).cloned().ok_or("unknown profile")?;
    if p.mode == Mode::Server {
        if let Some(token) = s.tokens.get(&id) {
            let server = p.server.clone();
            let _ = tauri::async_runtime::spawn_blocking(move || api::Client::new().disconnect(&server, &token)).await;
        }
        s.tokens.remove(&id);
    }
    {
        let mut c = s.config.lock().unwrap();
        c.profiles.retain(|x| x.id != id);
        if c.active.as_deref() == Some(&id) {
            c.active = c.profiles.first().map(|x| x.id.clone());
        }
        s.save(&c)?;
    }
    if let Some(w) = app.get_webview_window(&window_label(&id)) {
        let _ = w.destroy();
    }
    if p.mode == Mode::Local {
        s.server.stop(); // the data of the own Docs stays (app data/local)
    }
    s.wake();
    refresh_tray(&app);
    Ok(())
}

#[tauri::command]
fn rename_profile(app: AppHandle, id: String, label: String) -> Res<()> {
    let s = st(&app);
    let mut c = s.config.lock().unwrap();
    let p = c.profile_mut(&id).ok_or("unknown profile")?;
    p.label = label.trim().chars().take(60).collect();
    s.save(&c)?;
    drop(c);
    refresh_tray(&app);
    Ok(())
}

fn set_folder_of(app: &AppHandle, id: &str, folder: Option<PathBuf>) -> Res<()> {
    let s = st(app);
    let mut c = s.config.lock().unwrap();
    if let Some(f) = &folder {
        std::fs::create_dir_all(f).map_err(|e| e.to_string())?;
        if let Some(other) = c.folder_taken(f, id) {
            return Err(text(&s.lang(), "folderTaken").replace("{0}", &other.label));
        }
    }
    c.profile_mut(id).ok_or("unknown profile")?.folder = folder;
    s.save(&c)?;
    drop(c);
    s.wake();
    Ok(())
}

#[tauri::command]
async fn pick_folder(app: AppHandle, id: String) -> Res<Option<String>> {
    let picked = app.dialog().file().blocking_pick_folder();
    let Some(path) = picked.and_then(|p| p.into_path().ok()) else { return Ok(None) };
    set_folder_of(&app, &id, Some(path.clone()))?;
    Ok(Some(path.display().to_string()))
}

#[tauri::command]
fn clear_folder(app: AppHandle, id: String) -> Res<()> {
    set_folder_of(&app, &id, None)
}

#[tauri::command]
async fn connect(app: AppHandle, id: String) -> Res<String> {
    let s = st(&app);
    let p = s.config.lock().unwrap().profile(&id).cloned().ok_or("unknown profile")?;
    if p.mode != Mode::Server {
        return Err("not a server profile".into());
    }
    let secret = config::random_hex(32);
    let key: String = Sha256::digest(secret.as_bytes()).iter().map(|b| format!("{b:02x}")).collect();
    let code = format!("{}-{}", &key[..4], &key[4..8]).to_uppercase();
    let mut url = tauri::Url::parse(&format!("{}/settings", p.server)).map_err(|e| e.to_string())?;
    url.query_pairs_mut().append_pair("device_key", &key).append_pair("device_name", &config::device_name());
    s.pairing.lock().unwrap().insert(id.clone(), Pairing { code: code.clone(), until: Instant::now() + Duration::from_secs(600) });
    let (h, prof) = (app.clone(), p.clone());
    tauri::async_runtime::spawn_blocking(move || show_docs(&h, &prof, url, true).map(|_| ())).await.map_err(|e| e.to_string())??;
    let handle = app.clone();
    let code2 = code.clone();
    std::thread::spawn(move || {
        let client = api::Client::new();
        let until = Instant::now() + Duration::from_secs(600);
        while Instant::now() < until {
            std::thread::sleep(Duration::from_secs(2));
            let s = st(&handle);
            let still = s.pairing.lock().unwrap().get(&id).map(|x| x.code == code2).unwrap_or(false);
            if !still {
                return; // a newer pairing replaced this one
            }
            if let Ok(Some(claimed)) = client.claim(&p.server, &secret) {
                let _ = s.tokens.set(&id, &claimed.token);
                {
                    let mut c = s.config.lock().unwrap();
                    if let Some(prof) = c.profile_mut(&id) {
                        prof.login = Some(claimed.login.clone());
                    }
                    let _ = s.save(&c);
                }
                s.pairing.lock().unwrap().remove(&id);
                s.wake();
                return;
            }
        }
        st(&handle).pairing.lock().unwrap().remove(&id);
    });
    Ok(code)
}

#[tauri::command]
async fn open_docs(app: AppHandle, id: String, path: Option<String>) -> Res<()> {
    let s = st(&app);
    {
        let mut c = s.config.lock().unwrap();
        c.active = Some(id.clone());
        s.save(&c)?;
    }
    refresh_tray(&app);
    let path = path.filter(|p| p.starts_with('/') && !p.starts_with("//")).unwrap_or_else(|| "/".into());
    tauri::async_runtime::spawn_blocking(move || open_profile(&app, &id, &path)).await.map_err(|e| e.to_string())?
}

#[tauri::command]
fn set_active(app: AppHandle, id: String) -> Res<()> {
    let s = st(&app);
    let mut c = s.config.lock().unwrap();
    c.profile(&id).ok_or("unknown profile")?;
    c.active = Some(id);
    s.save(&c)?;
    drop(c);
    refresh_tray(&app);
    Ok(())
}

#[tauri::command]
fn set_paused(app: AppHandle, paused: bool) -> Res<()> {
    let s = st(&app);
    let mut c = s.config.lock().unwrap();
    c.paused = paused;
    s.save(&c)?;
    drop(c);
    s.wake();
    refresh_tray(&app);
    Ok(())
}

#[tauri::command]
fn set_autostart(app: AppHandle, on: bool) -> Res<()> {
    let a = app.autolaunch();
    if on { a.enable() } else { a.disable() }.map_err(|e| e.to_string())
}

#[tauri::command]
async fn scan_page(app: AppHandle) -> Res<usize> {
    let s = st(&app);
    let dir = s.data_dir.join("scan");
    let first = s.scan_pages.lock().unwrap().len() + 1;
    let pages = tauri::async_runtime::spawn_blocking(move || scan::acquire(&dir, first)).await.map_err(|e| e.to_string())??;
    let mut all = s.scan_pages.lock().unwrap();
    all.extend(pages);
    Ok(all.len())
}

#[tauri::command]
fn scan_discard(app: AppHandle) -> Res<()> {
    let s = st(&app);
    for p in s.scan_pages.lock().unwrap().drain(..) {
        let _ = std::fs::remove_file(p);
    }
    Ok(())
}

/// The scanned pages as one PDF into the active profile's queue.
#[tauri::command]
fn scan_send(app: AppHandle, title: String) -> Res<String> {
    let s = st(&app);
    let id = s.config.lock().unwrap().active_profile().map(|p| p.id.clone()).ok_or("no profile")?;
    let files = s.scan_pages.lock().unwrap().clone();
    if files.is_empty() {
        return Err("no pages".into());
    }
    let mut pages = Vec::new();
    for f in &files {
        let bytes = std::fs::read(f).map_err(|e| e.to_string())?;
        pages.push(pdf::page_from_image(&bytes, scan::DPI)?);
    }
    let clean: String = title.trim().chars().filter(|c| !c.is_control() && !"<>:\"/\\|?*".contains(*c)).take(80).collect();
    let name = if clean.is_empty() { format!("Scan {}", stamp()) } else { clean };
    let doc = pdf::build(&pages, &name);
    let file = format!("{name}.pdf");
    s.worker.lock().unwrap().spool(&id).add_bytes(&file, &doc).map_err(|e| e.to_string())?;
    scan_discard(app.clone())?;
    s.wake();
    Ok(file)
}

/// "YYYY-MM-DD HH-MM-SS" (UTC) for scan names.
fn stamp() -> String {
    let secs = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map(|d| d.as_secs()).unwrap_or(0) as i64;
    let (days, rest) = (secs.div_euclid(86400), secs.rem_euclid(86400));
    // civil date from days (Howard Hinnant's algorithm)
    let z = days + 719468;
    let era = z.div_euclid(146097);
    let doe = z - era * 146097;
    let yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153;
    let d = doy - (153 * mp + 2) / 5 + 1;
    let m = if mp < 10 { mp + 3 } else { mp - 9 };
    let y = yoe + era * 400 + i64::from(m <= 2);
    format!("{y:04}-{m:02}-{d:02} {:02}-{:02}-{:02}", rest / 3600, rest / 60 % 60, rest % 60)
}

#[tauri::command]
async fn queue_send(app: AppHandle) -> Res<usize> {
    let picked = app.dialog().file().blocking_pick_files().unwrap_or_default();
    let files: Vec<PathBuf> = picked.into_iter().filter_map(|p| p.into_path().ok()).collect();
    queue_files(&app, &files)
}

// own Docs ("only this computer")

#[tauri::command]
fn local_token(app: AppHandle) -> String {
    st(&app).local_token()
}

#[tauri::command]
fn local_renew_token(app: AppHandle) -> Res<()> {
    let s = st(&app);
    s.tokens.set(LOCAL_TOKEN_KEY, &config::random_hex(32))?;
    s.start_local();
    Ok(())
}

#[tauri::command]
fn local_set_port(app: AppHandle, port: u32) -> Res<()> {
    let s = st(&app);
    if !local_server::port_valid(port) {
        return Err(text(&s.lang(), "portInvalid"));
    }
    let port = port as u16;
    let current = s.config.lock().unwrap().local_port;
    let running_here = current == Some(port) && s.server.url().is_some();
    if !running_here && !local_server::port_free(port) {
        return Err(text(&s.lang(), "portTaken").replace("{0}", &port.to_string()));
    }
    {
        let mut c = s.config.lock().unwrap();
        c.local_port = Some(port);
        s.save(&c)?;
    }
    s.start_local();
    Ok(())
}

#[tauri::command]
fn local_restart(app: AppHandle) {
    st(&app).start_local();
}

#[tauri::command]
fn open_path(app: AppHandle, what: String, id: Option<String>) -> Res<()> {
    let s = st(&app);
    let path = match what.as_str() {
        "folder" => s.config.lock().unwrap().profile(id.as_deref().unwrap_or("")).and_then(|p| p.folder.clone()).ok_or("no folder")?,
        "logs" => s.data_dir.join("local").join("logs"),
        "backups" => s.data_dir.join("local").join("backups"),
        _ => return Err("unknown".into()),
    };
    std::fs::create_dir_all(&path).map_err(|e| e.to_string())?;
    reveal(&path)
}

fn reveal(path: &Path) -> Res<()> {
    let program = if cfg!(windows) {
        "explorer"
    } else if cfg!(target_os = "macos") {
        "open"
    } else {
        "xdg-open"
    };
    std::process::Command::new(program).arg(path).spawn().map(|_| ()).map_err(|e| e.to_string())
}

// --- start -----------------------------------------------------------------------------------------------------------

pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_single_instance::init(|app, argv, cwd| {
            handle_args(app, cli::parse(&argv, Path::new(&cwd)), false);
        }))
        .plugin(tauri_plugin_autostart::init(tauri_plugin_autostart::MacosLauncher::LaunchAgent, Some(vec!["--minimized"])))
        .plugin(tauri_plugin_dialog::init())
        .invoke_handler(tauri::generate_handler![
            state,
            set_lang,
            add_server_profile,
            add_local_profile,
            remove_profile,
            rename_profile,
            pick_folder,
            clear_folder,
            connect,
            open_docs,
            set_active,
            set_paused,
            set_autostart,
            scan_page,
            scan_discard,
            scan_send,
            queue_send,
            local_token,
            local_renew_token,
            local_set_port,
            local_restart,
            open_path,
        ])
        .setup(|app| {
            let handle = app.handle().clone();
            let config_dir = app.path().app_config_dir()?;
            let data_dir = app.path().app_local_data_dir()?;
            let server_root = std::env::var_os("DOCS_DESKTOP_SERVER_DIR")
                .map(PathBuf::from)
                .or_else(|| app.path().resource_dir().ok().map(|r| r.join("server")))
                .unwrap_or_default();
            std::fs::create_dir_all(&config_dir)?;
            std::fs::create_dir_all(&data_dir)?;
            app.manage(AppState {
                tokens: Arc::new(Keychain::new(config_dir.clone())),
                config: Mutex::new(Config::load(&config_dir)),
                worker: Mutex::new(Worker::new(data_dir.clone())),
                config_dir,
                data_dir,
                server_root,
                wake: (Mutex::new(false), Condvar::new()),
                server: LocalServer::new(),
                pairing: Mutex::new(HashMap::new()),
                scan_pages: Mutex::new(Vec::new()),
                client: api::Client::new(),
                tray: Mutex::new(None),
            });

            let tray = TrayIconBuilder::with_id("docs")
                .icon(app.default_window_icon().cloned().ok_or("no icon")?)
                .tooltip("Docs")
                .menu(&tray_menu(&handle)?)
                .show_menu_on_left_click(false)
                .on_menu_event(|app, e| on_menu(app, e.id().as_ref()))
                .on_tray_icon_event(|tray, e| {
                    if let TrayIconEvent::DoubleClick { .. } = e {
                        let h = tray.app_handle().clone();
                        std::thread::spawn(move || show_main(&h));
                    }
                })
                .build(app)?;
            *st(&handle).tray.lock().unwrap() = Some(tray);

            st(&handle).start_local();

            // the upload worker
            let h = handle.clone();
            std::thread::spawn(move || loop {
                let s = st(&h);
                let targets = s.targets();
                s.worker.lock().unwrap().tick(&targets, &s.client);
                tray_tooltip(&h);
                let (m, cv) = &s.wake;
                let mut woken = m.lock().unwrap();
                if !*woken {
                    woken = cv.wait_timeout(woken, Duration::from_secs(3)).unwrap().0;
                }
                *woken = false;
            });

            let argv: Vec<String> = std::env::args().collect();
            let cwd = std::env::current_dir().unwrap_or_default();
            let args = cli::parse(&argv, &cwd);
            let local_first = st(&handle).config.lock().unwrap().active_profile().map(|p| p.mode == Mode::Local).unwrap_or(false);
            if local_first && !args.minimized && args.send.is_empty() && !args.scan && !args.settings {
                // the own Docs needs a moment: the window opens when it answers
                let h = handle.clone();
                std::thread::spawn(move || {
                    let until = Instant::now() + Duration::from_secs(150);
                    while Instant::now() < until {
                        match st(&h).server.state() {
                            ServerState::Running { .. } => return show_main(&h),
                            ServerState::Starting | ServerState::Stopped => std::thread::sleep(Duration::from_millis(300)),
                            _ => return show_settings(&h, "local"),
                        }
                    }
                    show_settings(&h, "local");
                });
            } else {
                handle_args(&handle, args, true);
            }
            Ok(())
        })
        .on_window_event(|window, event| {
            if let WindowEvent::CloseRequested { api, .. } = event {
                // windows close to the tray; "Quit" in the tray ends the app
                api.prevent_close();
                let _ = window.hide();
            }
        })
        .build(tauri::generate_context!())
        .expect("error while building the Docs desktop app")
        .run(|app, event| match event {
            RunEvent::ExitRequested { code: None, api, .. } => api.prevent_exit(),
            RunEvent::Exit => st(app).server.stop(),
            _ => {}
        });
}
