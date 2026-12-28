//! Docs desktop app (Tauri 2), decision of 2026-12-11: the Docs window, profiles per person, a watched folder per
//! profile, "Send to › Docs", the scanner (WIA), the tray icon, autostart – as a client of a Docs server or, "only
//! this computer", with its own Docs started in the background (local_server.rs).
//!
//! Windows: one window per profile showing that profile's Docs, each with its own web data folder (cookies, sign-in),
//! so two people on one OS account never share a sign-in (macOS 14+: a WKWebsiteDataStore per profile; older macOS has
//! one store for the app, so switching the profile signs the other window out); and the local settings window
//! ("settings", ui/), the only one that may call the app's commands (capabilities/settings.json). Docs pages get no
//! access to the app, and a Docs window stays on its Docs: other addresses open in the browser.
//!
//! Fourth review D6: the upload worker owns its state on its own thread; the window and the tray read only the shared
//! status (its own short lock). The commands are async and run their blocking work (network, files, starting and
//! stopping the own Docs) on the blocking pool, never on the main thread.
//!
//! 2026-12-14: updates (update.rs: check at the start and once a day, install with a click where the build carries the
//! updater key) and a preset server for rollouts (preset.rs: `--server`, `docs-desktop.json`).
//! Also: HTML → PDF for the own Docs with the system web view (render.rs: Gotenberg's route on 127.0.0.1;
//! render_view.rs: a hidden window per page, JavaScript off, nothing loaded from elsewhere).

pub mod api;
pub mod cli;
pub mod config;
pub mod drive;
pub mod drive_app;
#[cfg(windows)]
pub mod drive_cfapi;
#[cfg(target_os = "linux")]
pub mod drive_fuse;
pub mod keychain;
pub mod local_server;
pub mod pdf;
pub mod preset;
pub mod render;
pub mod render_view;
pub mod revoke;
pub mod scan;
pub mod spool;
pub mod update;
pub mod watch;
pub mod worker;

use config::{Config, Mode, Profile};
use keychain::{Keychain, TokenStore};
use local_server::{LocalServer, Spec, State as ServerState};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::collections::HashMap;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Condvar, Mutex};
use std::time::{Duration, Instant};
use tauri::menu::{CheckMenuItem, Menu, MenuItem, PredefinedMenuItem};
use tauri::tray::{TrayIcon, TrayIconBuilder, TrayIconEvent};
use tauri::webview::{NewWindowResponse, PageLoadEvent};
use tauri::{AppHandle, Manager, RunEvent, WebviewUrl, WebviewWindow, WebviewWindowBuilder, WindowEvent};
use tauri_plugin_autostart::ManagerExt as _;
use tauri_plugin_dialog::DialogExt;
use worker::{Statuses, Target, Worker};

const LOCAL_TOKEN_KEY: &str = "local";
/// The AI tools' token of the own Docs (DOCS_AI_TOKEN, only /mcp): shown in "Connect AI tools", renewable on its own.
const LOCAL_AI_TOKEN_KEY: &str = "localai";
const TEXTS: &str = include_str!("../../ui/i18n.json");

struct Pairing {
    code: String,
    until: Instant,
    /// The page that asks the person to approve (the key in the fragment, never sent to a server or a log).
    url: tauri::Url,
}

pub struct AppState {
    app: AppHandle,
    config_dir: PathBuf,
    data_dir: PathBuf,
    server_root: PathBuf,
    config: Mutex<Config>,
    tokens: Arc<dyn TokenStore>,
    /// The upload status of every profile (the worker thread writes it, the window and the tray read it).
    status: Statuses,
    /// The settings file could not be read at start: shown in the window until the next save.
    config_warning: Mutex<Option<String>>,
    /// The profile whose Docs window was shown last (older macOS: one browser store, see show_docs).
    last_profile: Mutex<Option<String>>,
    wake: (Mutex<bool>, Condvar),
    server: LocalServer,
    /// HTML → PDF for the own Docs (render.rs), while it runs; a new port and secret at each start.
    render: Mutex<Option<render::RenderServer>>,
    pairing: Mutex<HashMap<String, Pairing>>,
    scan_pages: Mutex<Vec<PathBuf>>,
    client: api::Client,
    tray: Mutex<Option<TrayIcon>>,
    /// Updates (update.rs): what the last check found, while installing the progress.
    update: Mutex<update::Status>,
    /// When to ask GitHub again, and the Docs servers for their minimum app version (Unix seconds).
    next_check: Mutex<Option<u64>>,
    next_server_check: Mutex<Option<u64>>,
    /// This build installs updates itself (Windows, macOS, with the updater key).
    can_install: bool,
    /// The preset server of this start (preset.rs) and what is wrong with a preset file.
    preset: Mutex<Option<preset::Preset>>,
    preset_warning: Mutex<Option<String>>,
    /// The archive as a drive, per profile (drive_app.rs).
    drives: drive_app::Drives,
}

type Res<T> = Result<T, String>;

impl AppState {
    fn save(&self, c: &Config) -> Res<()> {
        c.save(&self.config_dir).map_err(|e| e.to_string())?;
        *self.config_warning.lock().unwrap() = None;
        Ok(())
    }

    fn wake(&self) {
        let (m, cv) = &self.wake;
        *m.lock().unwrap() = true;
        cv.notify_all();
    }

    fn lang(&self) -> String {
        self.config.lock().unwrap().lang.clone().unwrap_or_else(system_lang)
    }

    /// A token of the own Docs: the stored one, a new one only when there is none – never when the keychain answers
    /// with an error (fourth review): that would lock out the AI tools and hide the problem.
    fn stored_token(&self, key: &str) -> Res<String> {
        match self.tokens.read(key)? {
            Some(t) => Ok(t),
            None => {
                let t = config::random_hex(32);
                self.tokens.set(key, &t)?;
                Ok(t)
            }
        }
    }

    fn local_token(&self) -> Res<String> {
        self.stored_token(LOCAL_TOKEN_KEY)
    }

    fn local_ai_token(&self) -> Res<String> {
        self.stored_token(LOCAL_AI_TOKEN_KEY)
    }

    /// Starts (or restarts) the own Docs when a local profile exists.
    fn start_local(&self) {
        let (has_local, port) = {
            let c = self.config.lock().unwrap();
            (c.profiles.iter().any(|p| p.mode == Mode::Local), c.local_port)
        };
        if !has_local {
            self.server.stop();
            *self.render.lock().unwrap() = None;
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
        match (self.local_token(), self.local_ai_token()) {
            (Ok(token), Ok(ai_token)) => {
                let render_url = self.start_render();
                self.server.start(Spec {
                    root: self.server_root.clone(),
                    data: self.data_dir.join("local"),
                    port,
                    token,
                    ai_token,
                    render_url,
                })
            }
            (Err(e), _) | (_, Err(e)) => self.server.fail(format!("{}: {e}", text(&self.lang(), "tokenUnreadable"))),
        }
    }

    /// A new render server (render.rs) for the own Docs; its address with the secret goes to Docs. Without it Docs
    /// keeps the text of HTML files, as without Gotenberg.
    fn start_render(&self) -> Option<String> {
        let mut slot = self.render.lock().unwrap();
        *slot = None;
        let app = self.app.clone();
        let dir = render_view::work_dir(&self.data_dir);
        let renderer: render::Renderer = Arc::new(move |job| render_view::render(&app, &dir, job));
        match render::RenderServer::start(renderer) {
            Ok(s) => {
                let url = s.url().to_string();
                *slot = Some(s);
                Some(url)
            }
            Err(e) => {
                eprintln!("render server: {e}");
                None
            }
        }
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
                    token: self.local_token().ok(),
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
        if let Ok(v) = std::env::var(k)
            && v.len() >= 2
            && v != "C"
            && v != "POSIX"
        {
            return v[..2].to_lowercase();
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
        let r = reqwest::blocking::Client::builder()
            .timeout(Duration::from_secs(20))
            .build()
            .map_err(|e| e.to_string())?
            .post(format!("{base}/api/v1/auth/local-ticket"))
            .bearer_auth(s.local_token()?)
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

/// The Docs address of a profile (for the navigation boundary).
fn base_of(app: &AppHandle, p: &Profile) -> Option<String> {
    match p.mode {
        Mode::Server => Some(p.server.clone()),
        Mode::Local => st(app).server.url(),
    }
}

/// Another address than Docs: the browser opens it (http, https and mail only).
fn open_external(url: &tauri::Url) {
    if !matches!(url.scheme(), "http" | "https" | "mailto") {
        return;
    }
    let program = if cfg!(windows) {
        "explorer"
    } else if cfg!(target_os = "macos") {
        "open"
    } else {
        "xdg-open"
    };
    let _ = std::process::Command::new(program).arg(url.as_str()).spawn();
}

/// The browser-data profile of a Docs profile (macOS 14+, WebView2): 16 bytes from its id.
#[allow(dead_code)]
fn web_profile_id(id: &str) -> [u8; 16] {
    let d = Sha256::digest(format!("docs-profile:{id}").as_bytes());
    let mut out = [0u8; 16];
    out.copy_from_slice(&d[..16]);
    out
}

/// Older macOS (before 14) keeps one browser store for the whole app: profiles would share their sign-in.
fn shared_web_store() -> bool {
    #[cfg(target_os = "macos")]
    {
        static OLD: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
        *OLD.get_or_init(|| {
            std::process::Command::new("sw_vers")
                .arg("-productVersion")
                .output()
                .ok()
                .and_then(|o| config::macos_major(&String::from_utf8_lossy(&o.stdout)))
                .map(|major| major < 14)
                .unwrap_or(true)
        })
    }
    #[cfg(not(target_os = "macos"))]
    {
        false
    }
}

/// Shows the profile's Docs window (made when needed) at `url`.
fn show_docs(app: &AppHandle, p: &Profile, url: tauri::Url, navigate: bool) -> Res<WebviewWindow> {
    let label = window_label(&p.id);
    // one browser store for all profiles (older macOS): switching the profile signs the other one out
    let switching = shared_web_store() && st(app).last_profile.lock().unwrap().as_deref() != Some(p.id.as_str());
    if switching {
        for (l, w) in app.webview_windows() {
            if l.starts_with("docs-") && l != label {
                let _ = w.destroy();
            }
        }
    }
    *st(app).last_profile.lock().unwrap() = Some(p.id.clone());
    if let Some(w) = app.get_webview_window(&label) {
        if switching {
            let _ = w.clear_all_browsing_data();
        }
        if navigate || switching {
            w.navigate(url).map_err(|e| e.to_string())?;
        }
        let _ = w.show();
        let _ = w.unminimize();
        let _ = w.set_focus();
        return Ok(w);
    }
    let data = st(app).data_dir.join("webview").join(config::safe_id(&p.id));
    let base = base_of(app, p).unwrap_or_else(|| url.origin().ascii_serialization());
    let (h, id) = (app.clone(), p.id.clone());
    let first = if switching { tauri::Url::parse("about:blank").unwrap() } else { url.clone() };
    #[allow(unused_mut)]
    let mut b = WebviewWindowBuilder::new(app, &label, WebviewUrl::External(first))
        .title(format!("Docs – {}", p.label))
        .inner_size(1280.0, 860.0)
        .min_inner_size(420.0, 500.0)
        .data_directory(data)
        // the window stays on this Docs; links elsewhere open in the browser (fourth review)
        .on_navigation(move |u| {
            if config::nav_allowed(&base, u) {
                true
            } else {
                open_external(u);
                false
            }
        })
        .on_new_window(|u, _| {
            open_external(&u);
            NewWindowResponse::Deny
        })
        // pairing: after a sign-in service sent the person back, show the approval again (the key rides in the
        // fragment, which a redirect loses)
        .on_page_load(move |w, payload| {
            if payload.event() != PageLoadEvent::Finished {
                return;
            }
            let wanted = st(&h).pairing.lock().unwrap().get(&id).filter(|x| x.until > Instant::now()).map(|x| x.url.clone());
            if let Some(pair) = wanted {
                let here = payload.url();
                if here.origin() == pair.origin() && here.path() == pair.path() && here.fragment().is_none() {
                    let _ = w.navigate(pair);
                }
            }
        });
    #[cfg(target_os = "macos")]
    {
        // macOS 14+: a WKWebsiteDataStore of its own per profile (data_directory is ignored by WKWebView)
        b = b.profile_identifier(web_profile_id(&p.id));
    }
    let w = b.build().map_err(|e| e.to_string())?;
    if switching {
        let _ = w.clear_all_browsing_data();
        w.navigate(url).map_err(|e| e.to_string())?;
    }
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
    if let Some(notice) = update_notice(app, &lang) {
        menu.append(&MenuItem::with_id(app, "update", notice, true, None::<&str>)?)?;
        menu.append(&PredefinedMenuItem::separator(app)?)?;
    }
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

/// The oldest app version a profile's Docs expects, when this app is older (client mode).
fn server_min(s: &AppState, p: &Profile) -> Option<String> {
    if p.mode != Mode::Server {
        return None;
    }
    s.client.min_version(&p.server).filter(|min| update::below(update::CURRENT, min))
}

/// "Update to <v> available", or that a Docs server expects a newer app: the tray's menu item and tooltip.
fn update_notice(app: &AppHandle, lang: &str) -> Option<String> {
    let s = st(app);
    if let Some(v) = s.update.lock().unwrap().available.clone() {
        return Some(if s.can_install { text(lang, "updateAvailable") } else { text(lang, "updateNewVersion") }.replace("{0}", &v));
    }
    let profiles = s.config.lock().unwrap().profiles.clone();
    profiles.iter().find_map(|p| server_min(&s, p)).map(|min| text(lang, "serverMinVersion").replace("{0}", &min))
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
    let status = s.status.lock().unwrap().clone();
    let waiting: usize = status.values().map(|x| x.waiting).sum();
    let offline = status.values().any(|x| x.state == "offline");
    let tip = if offline {
        text(&lang, "tipOffline").replace("{0}", &waiting.to_string())
    } else if waiting > 0 {
        text(&lang, "tipWaiting").replace("{0}", &waiting.to_string())
    } else if let Some(notice) = update_notice(app, &lang) {
        format!("Docs – {notice}")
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
        "update" => show_settings(app, "about"),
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
            // ending the own Docs may take seconds: not on the main thread (D6)
            let h = app.clone();
            std::thread::spawn(move || {
                st(&h).server.stop();
                h.exit(0);
            });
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
    // a second start with --server while the app has no profile yet (a rollout script that starts it again)
    if !first && a.server.is_some() && st(app).config.lock().unwrap().profiles.is_empty() {
        load_preset(app, a.server.as_deref());
        show_settings(app, "start");
        return;
    }
    if !a.send.is_empty() {
        let h = app.clone();
        std::thread::spawn(move || match queue_files(&h, &a.send) {
            Ok(n) => {
                let lang = st(&h).lang();
                if let Some(tray) = st(&h).tray.lock().unwrap().as_ref() {
                    let _ = tray.set_tooltip(Some(text(&lang, "tipQueued").replace("{0}", &n.to_string())));
                }
            }
            Err(_) => show_settings(&h, "start"),
        });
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

/// Reads the preset server (preset.rs) for this start.
fn load_preset(app: &AppHandle, cli_server: Option<&str>) {
    let places = std::env::current_exe().map(|exe| preset::paths(&exe)).unwrap_or_default();
    let (p, warning) = preset::load(cli_server, &places);
    let s = st(app);
    *s.preset.lock().unwrap() = p;
    *s.preset_warning.lock().unwrap() = warning;
}

/// Is the start assistant to make the preset's profile by itself (the first start without profiles)?
fn preset_pending(s: &AppState) -> bool {
    let c = s.config.lock().unwrap();
    s.preset.lock().unwrap().is_some() && c.profiles.is_empty() && !c.preset_done
}

/// Queues files for the active profile (Send to, command line, Open with).
fn queue_files(app: &AppHandle, files: &[PathBuf]) -> Res<usize> {
    let s = st(app);
    let id = s.config.lock().unwrap().active_profile().map(|p| p.id.clone()).ok_or("no profile")?;
    let spool = worker::spool_for(&s.data_dir, &id);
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
// All async (fourth review D6): Tauri runs them off the main thread; blocking work goes to the blocking pool.

/// Runs blocking work (files, network, the own Docs) on the blocking pool.
async fn blocking<T: Send + 'static>(f: impl FnOnce() -> Res<T> + Send + 'static) -> Res<T> {
    tauri::async_runtime::spawn_blocking(f).await.map_err(|e| e.to_string())?
}

#[tauri::command]
async fn state(app: AppHandle) -> Res<Value> {
    blocking(move || {
        let s = st(&app);
        let c = s.config.lock().unwrap().clone();
        let status = s.status.lock().unwrap().clone();
        let pairing: HashMap<String, String> =
            s.pairing.lock().unwrap().iter().filter(|(_, x)| x.until > Instant::now()).map(|(k, x)| (k.clone(), x.code.clone())).collect();
        let port = c.local_port;
        let profiles: Vec<Value> = c
            .profiles
            .iter()
            .map(|p| {
                json!({
                    "id": p.id, "mode": p.mode, "label": p.label, "server": p.server, "folder": p.folder, "login": p.login,
                    "open": p.open, "sent_dir": p.sent_dir,
                    "connected": p.mode == Mode::Local || p.open || s.tokens.get(&p.id).is_some(),
                    "insecure": p.mode == Mode::Server && config::insecure_remote(&p.server),
                    "pairing": pairing.get(&p.id),
                    "status": status.get(&p.id),
                    "min_version": server_min(&s, p),
                    "drive": drive_app::state_of(&app, p),
                })
            })
            .collect();
        let upd = s.update.lock().unwrap().clone();
        let preset = s.preset.lock().unwrap().clone();
        Ok(json!({
            "version": env!("CARGO_PKG_VERSION"),
            "update": {
                "check": c.update_check,
                "can_install": s.can_install,
                "page": update::release_page(upd.available.as_deref()),
                "status": upd,
            },
            "preset": preset.map(|p| json!({
                "server": p.server, "label": p.label, "local_allowed": p.local_allowed, "source": p.source,
                "insecure": config::insecure_remote(&p.server),
                "auto": preset_pending(&s),
            })),
            "preset_warning": s.preset_warning.lock().unwrap().clone(),
            "os": std::env::consts::OS,
            "lang": s.lang(),
            "profiles": profiles,
            "active": c.active_profile().map(|p| p.id.clone()),
            "paused": c.paused,
            "scan": scan::kind(),
            "scan_pages": s.scan_pages.lock().unwrap().len(),
            "token_store": s.tokens.kind(),
            "config_warning": s.config_warning.lock().unwrap().clone(),
            "revoke_waiting": c.revoke.len(),
            "shared_web_store": shared_web_store(),
            "autostart": app.autolaunch().is_enabled().unwrap_or(false),
            "local": {
                "bundled": local_server::bundled(&s.server_root),
                "server": s.server.state(),
                "port": port,
                "mcp": port.map(|p| format!("http://127.0.0.1:{p}/mcp")),
                "render": s.render.lock().unwrap().is_some(),
                "data": s.data_dir.join("local"),
            },
        }))
    })
    .await
}

#[tauri::command]
async fn set_lang(app: AppHandle, lang: String) -> Res<()> {
    blocking(move || {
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
    })
    .await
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
        drive: Default::default(),
    };
    let mut c = s.config.lock().unwrap();
    c.profiles.push(p.clone());
    c.active = Some(p.id.clone());
    if s.preset.lock().unwrap().is_some() {
        c.preset_done = true; // the start assistant made a profile: the preset is not applied by itself again
    }
    s.save(&c)?;
    Ok(p)
}

/// The error the window answers with a confirmation (fourth review D9): plain http to a host on the internet.
const INSECURE_HTTP: &str = "insecure_http";

#[tauri::command]
async fn add_server_profile(app: AppHandle, label: String, server: String, confirm_insecure: Option<bool>) -> Res<Value> {
    let server = config::normalize_server(&server)?;
    if config::insecure_remote(&server) && confirm_insecure != Some(true) {
        return Err(INSECURE_HTTP.into());
    }
    let probe = {
        let srv = server.clone();
        blocking(move || api::Client::new().probe(&srv)).await?
    };
    let open = matches!(probe, api::Probe::Open(_));
    let p = {
        let (h, label, server) = (app.clone(), label.clone(), server.clone());
        blocking(move || new_profile(&h, Mode::Server, &label, server, open)).await?
    };
    refresh_tray(&app);
    st(&app).wake();
    if open {
        let (h, id) = (app.clone(), p.id.clone());
        let _ = blocking(move || open_profile(&h, &id, "/")).await;
        Ok(json!({ "id": p.id, "paired": true }))
    } else {
        let code = connect(app.clone(), p.id.clone()).await?;
        Ok(json!({ "id": p.id, "paired": false, "code": code }))
    }
}

#[tauri::command]
async fn add_local_profile(app: AppHandle, label: String) -> Res<Value> {
    blocking(move || {
        let s = st(&app);
        if s.config.lock().unwrap().profiles.iter().any(|p| p.mode == Mode::Local) {
            return Err(text(&s.lang(), "localExists"));
        }
        if s.preset.lock().unwrap().as_ref().is_some_and(|p| !p.local_allowed) {
            return Err(text(&s.lang(), "presetNoLocal"));
        }
        if !local_server::bundled(&s.server_root) {
            return Err(text(&s.lang(), "localMissing"));
        }
        let p = new_profile(&app, Mode::Local, &label, String::new(), false)?;
        s.start_local();
        refresh_tray(&app);
        Ok(json!({ "id": p.id }))
    })
    .await
}

/// Ends a device token in Docs, or keeps it to try again later (removing a profile, connecting it again).
fn revoke_token(app: &AppHandle, server: &str, token: &str) {
    let s = st(app);
    let client = api::Client::new();
    let ended = |srv: &str, tok: &str| client.disconnect(srv, tok).is_ok();
    let mut c = s.config.lock().unwrap().clone();
    if revoke::revoke(&mut c, s.tokens.as_ref(), server, token, &ended) {
        let mut cur = s.config.lock().unwrap();
        cur.revoke = c.revoke;
        let _ = s.save(&cur);
    }
}

#[tauri::command]
async fn remove_profile(app: AppHandle, id: String) -> Res<()> {
    let s = st(&app);
    let p = s.config.lock().unwrap().profile(&id).cloned().ok_or("unknown profile")?;
    if let Some(w) = app.get_webview_window(&window_label(&id)) {
        let _ = w.destroy();
    }
    {
        let (h, id, p) = (app.clone(), id.clone(), p.clone());
        blocking(move || {
            let s = st(&h);
            if p.mode == Mode::Server {
                if let Some(token) = s.tokens.get(&id) {
                    revoke_token(&h, &p.server, &token); // ends it now, or later when Docs answers again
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
            drive_app::sync(&h); // its drive goes (Windows: the sync root and its folder)
            s.pairing.lock().unwrap().remove(&id);
            if s.last_profile.lock().unwrap().as_deref() == Some(id.as_str()) {
                *s.last_profile.lock().unwrap() = None;
            }
            if p.mode == Mode::Local {
                s.server.stop(); // the data of the own Docs stays (app data/local)
            }
            // its queue (not sent yet) and its browser data (cookies, sign-in) go with it
            worker::remove_profile_data(&s.data_dir, &id).map_err(|e| e.to_string())
        })
        .await?;
    }
    #[cfg(target_os = "macos")]
    {
        let _ = app.remove_profile(web_profile_id(&id)).await; // the WKWebsiteDataStore of the profile (macOS 14+)
    }
    s.wake();
    refresh_tray(&app);
    Ok(())
}

#[tauri::command]
async fn rename_profile(app: AppHandle, id: String, label: String) -> Res<()> {
    blocking(move || {
        let s = st(&app);
        let mut c = s.config.lock().unwrap();
        let p = c.profile_mut(&id).ok_or("unknown profile")?;
        p.label = label.trim().chars().take(60).collect();
        s.save(&c)?;
        drop(c);
        refresh_tray(&app);
        Ok(())
    })
    .await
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
    blocking(move || {
        let picked = app.dialog().file().blocking_pick_folder();
        let Some(path) = picked.and_then(|p| p.into_path().ok()) else { return Ok(None) };
        set_folder_of(&app, &id, Some(path.clone()))?;
        Ok(Some(path.display().to_string()))
    })
    .await
}

#[tauri::command]
async fn clear_folder(app: AppHandle, id: String) -> Res<()> {
    blocking(move || set_folder_of(&app, &id, None)).await
}

/// The page where the person approves the app: the key goes in the fragment (fourth review), so it is never sent to
/// a server, a proxy or a log, and never in a Referer.
pub fn pairing_url(server: &str, key: &str, device: &str) -> Res<tauri::Url> {
    let mut url = tauri::Url::parse(&format!("{server}/settings")).map_err(|e| e.to_string())?;
    let frag: String = tauri::Url::parse("x:/")
        .unwrap()
        .query_pairs_mut()
        .append_pair("device_key", key)
        .append_pair("device_name", device)
        .finish()
        .query()
        .unwrap_or("")
        .to_string();
    url.set_fragment(Some(&frag));
    Ok(url)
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
    let url = pairing_url(&p.server, &key, &config::device_name())?;
    s.pairing
        .lock()
        .unwrap()
        .insert(id.clone(), Pairing { code: code.clone(), until: Instant::now() + Duration::from_secs(600), url: url.clone() });
    let (h, prof) = (app.clone(), p.clone());
    blocking(move || show_docs(&h, &prof, url, true).map(|_| ())).await?;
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
                // connected again: the old token must not keep working (fourth review)
                if let Some(old) = s.tokens.get(&id).filter(|t| *t != claimed.token) {
                    revoke_token(&handle, &p.server, &old);
                }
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
                let _ = s.client.me(&p.server, Some(&claimed.token)); // the server's minimum app version, if any
                return;
            }
        }
        st(&handle).pairing.lock().unwrap().remove(&id);
    });
    Ok(code)
}

#[tauri::command]
async fn open_docs(app: AppHandle, id: String, path: Option<String>) -> Res<()> {
    let path = path.filter(|p| p.starts_with('/') && !p.starts_with("//")).unwrap_or_else(|| "/".into());
    blocking(move || {
        let s = st(&app);
        {
            let mut c = s.config.lock().unwrap();
            c.active = Some(id.clone());
            s.save(&c)?;
        }
        refresh_tray(&app);
        open_profile(&app, &id, &path)
    })
    .await
}

#[tauri::command]
async fn set_active(app: AppHandle, id: String) -> Res<()> {
    blocking(move || {
        let s = st(&app);
        let mut c = s.config.lock().unwrap();
        c.profile(&id).ok_or("unknown profile")?;
        c.active = Some(id);
        s.save(&c)?;
        drop(c);
        refresh_tray(&app);
        Ok(())
    })
    .await
}

#[tauri::command]
async fn set_paused(app: AppHandle, paused: bool) -> Res<()> {
    blocking(move || {
        let s = st(&app);
        let mut c = s.config.lock().unwrap();
        c.paused = paused;
        s.save(&c)?;
        drop(c);
        s.wake();
        refresh_tray(&app);
        Ok(())
    })
    .await
}

#[tauri::command]
async fn set_autostart(app: AppHandle, on: bool) -> Res<()> {
    blocking(move || {
        let a = app.autolaunch();
        if on { a.enable() } else { a.disable() }.map_err(|e| e.to_string())
    })
    .await
}

#[tauri::command]
async fn scan_page(app: AppHandle) -> Res<usize> {
    let s = st(&app);
    let dir = s.data_dir.join("scan");
    let first = s.scan_pages.lock().unwrap().len() + 1;
    let pages = blocking(move || scan::acquire(&dir, first)).await?;
    let mut all = s.scan_pages.lock().unwrap();
    all.extend(pages);
    Ok(all.len())
}

fn discard_scan(app: &AppHandle) {
    for p in st(app).scan_pages.lock().unwrap().drain(..) {
        let _ = std::fs::remove_file(p);
    }
}

#[tauri::command]
async fn scan_discard(app: AppHandle) -> Res<()> {
    blocking(move || {
        discard_scan(&app);
        Ok(())
    })
    .await
}

/// The scanned pages as one PDF into the active profile's queue.
#[tauri::command]
async fn scan_send(app: AppHandle, title: String) -> Res<String> {
    blocking(move || {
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
        worker::spool_for(&s.data_dir, &id).add_bytes(&file, &doc).map_err(|e| e.to_string())?;
        discard_scan(&app);
        s.wake();
        Ok(file)
    })
    .await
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
    blocking(move || {
        let picked = app.dialog().file().blocking_pick_files().unwrap_or_default();
        let files: Vec<PathBuf> = picked.into_iter().filter_map(|p| p.into_path().ok()).collect();
        queue_files(&app, &files)
    })
    .await
}

// own Docs ("only this computer")

/// The token for AI tools (only /mcp, changes become proposals). The app's own token never leaves the app.
#[tauri::command]
async fn local_ai_token(app: AppHandle) -> Res<String> {
    blocking(move || st(&app).local_ai_token()).await
}

/// A new token for AI tools (the old one stops working; Docs restarts with the new one).
#[tauri::command]
async fn local_renew_ai_token(app: AppHandle) -> Res<()> {
    blocking(move || {
        let s = st(&app);
        s.tokens.set(LOCAL_AI_TOKEN_KEY, &config::random_hex(32))?;
        s.start_local();
        Ok(())
    })
    .await
}

#[tauri::command]
async fn local_set_port(app: AppHandle, port: u32) -> Res<()> {
    blocking(move || {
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
    })
    .await
}

#[tauri::command]
async fn local_restart(app: AppHandle) -> Res<()> {
    blocking(move || {
        st(&app).start_local();
        Ok(())
    })
    .await
}

#[tauri::command]
async fn open_path(app: AppHandle, what: String, id: Option<String>) -> Res<()> {
    blocking(move || {
        let s = st(&app);
        let path = match what.as_str() {
            "folder" => s.config.lock().unwrap().profile(id.as_deref().unwrap_or("")).and_then(|p| p.folder.clone()).ok_or("no folder")?,
            "logs" => s.data_dir.join("local").join("logs"),
            "backups" => s.data_dir.join("local").join("backups"),
            _ => return Err("unknown".into()),
        };
        std::fs::create_dir_all(&path).map_err(|e| e.to_string())?;
        reveal(&path)
    })
    .await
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

// --- updates (update.rs) ---------------------------------------------------------------------------------------------

/// Asks GitHub for the latest published version (only that request goes out).
fn check_updates(app: &AppHandle) {
    let s = st(app);
    {
        let mut u = s.update.lock().unwrap();
        if u.checking || u.installing {
            return;
        }
        u.checking = true;
        u.error = None;
    }
    let found = update::fetch_latest(&update::http());
    let now = update::now();
    {
        let mut u = s.update.lock().unwrap();
        u.checking = false;
        match &found {
            Ok(v) => {
                u.checked = Some(now);
                u.available = update::newer(update::CURRENT, v).then(|| v.to_string());
            }
            Err(e) => u.error = Some(e.chars().take(300).collect()),
        }
    }
    *s.next_check.lock().unwrap() = Some(update::next_check(found.is_ok(), now));
    refresh_tray(app);
}

/// Asks each connected Docs server which app version it expects at least (client mode, /device/me).
fn check_servers(app: &AppHandle) {
    let s = st(app);
    let profiles = s.config.lock().unwrap().profiles.clone();
    for p in profiles.iter().filter(|p| p.mode == Mode::Server) {
        let token = s.tokens.get(&p.id);
        if token.is_some() || p.open {
            let _ = s.client.me(&p.server, token.as_deref());
        }
    }
    *s.next_server_check.lock().unwrap() = Some(update::next_check(true, update::now()));
    refresh_tray(app);
}

/// Shortly after the start, then once a day (wall-clock time); GitHub only while "Check for updates" is on.
fn update_loop(app: AppHandle) {
    std::thread::sleep(update::FIRST_CHECK);
    loop {
        let s = st(&app);
        let now = update::now();
        if s.config.lock().unwrap().update_check && update::due(*s.next_check.lock().unwrap(), now) {
            check_updates(&app);
        }
        if update::due(*s.next_server_check.lock().unwrap(), now) {
            check_servers(&app);
        }
        std::thread::sleep(Duration::from_secs(15 * 60));
    }
}

#[tauri::command]
async fn set_update_check(app: AppHandle, on: bool) -> Res<()> {
    blocking(move || {
        let s = st(&app);
        let mut c = s.config.lock().unwrap();
        c.update_check = on;
        s.save(&c)?;
        drop(c);
        if on {
            *s.next_check.lock().unwrap() = None; // the background check looks again within a quarter of an hour
        } else {
            s.update.lock().unwrap().available = None;
        }
        refresh_tray(&app);
        Ok(())
    })
    .await
}

/// "Check now" (Settings › About): GitHub and the connected Docs servers.
#[tauri::command]
async fn update_check_now(app: AppHandle) -> Res<update::Status> {
    blocking(move || {
        check_updates(&app);
        check_servers(&app);
        let u = st(&app).update.lock().unwrap().clone();
        match &u.error {
            Some(e) => Err(e.clone()),
            None => Ok(u),
        }
    })
    .await
}

/// The release page in the browser (builds that cannot install, Linux, or when installing failed).
#[tauri::command]
async fn open_release(app: AppHandle) -> Res<()> {
    let version = st(&app).update.lock().unwrap().available.clone();
    let url = tauri::Url::parse(&update::release_page(version.as_deref())).map_err(|e| e.to_string())?;
    open_external(&url);
    Ok(())
}

/// Download, check the signature, stop the own Docs, install, restart – only on the person's click, never by itself.
#[tauri::command]
async fn update_install(app: AppHandle) -> Res<()> {
    let s = st(&app);
    if !s.can_install {
        return Err(text(&s.lang(), "updateNoInstall"));
    }
    {
        let mut u = s.update.lock().unwrap();
        if u.installing {
            return Ok(());
        }
        u.installing = true;
        u.done = 0;
        u.total = None;
    }
    let result = install_update(&app).await;
    let mut u = s.update.lock().unwrap();
    u.installing = false;
    if let Err(e) = &result {
        u.error = Some(e.chars().take(300).collect());
    }
    result
}

async fn install_update(app: &AppHandle) -> Res<()> {
    use tauri_plugin_updater::UpdaterExt;
    let lang = st(app).lang();
    let endpoint = tauri::Url::parse(update::LATEST_URL).map_err(|e| e.to_string())?;
    let updater = app.updater_builder().endpoints(vec![endpoint]).map_err(|e| e.to_string())?.build().map_err(|e| e.to_string())?;
    let found = updater.check().await.map_err(|e| format!("{}: {e}", text(&lang, "updateNoPackage")))?;
    let Some(pkg) = found else { return Err(text(&lang, "updateNoPackage")) };
    let h = app.clone();
    // the download is checked against the signature before anything is installed
    let bytes = pkg
        .download(
            move |n, total| {
                let s = st(&h);
                let mut u = s.update.lock().unwrap();
                u.done += n as u64;
                u.total = total;
            },
            || {},
        )
        .await
        .map_err(|e| e.to_string())?;
    // the own Docs ends cleanly first (its lock file, the job object on Windows): the installer replaces its files;
    // its pre-migration backup protects the database at the next start
    let had_local = st(app).server.url().is_some();
    {
        let h = app.clone();
        blocking(move || {
            st(&h).server.stop();
            Ok(())
        })
        .await?;
    }
    // Windows: the installer takes over and ends the app here; macOS: the new app is in place, start it
    if let Err(e) = pkg.install(&bytes) {
        if had_local {
            let h = app.clone();
            let _ = blocking(move || {
                st(&h).start_local();
                Ok(())
            })
            .await;
        }
        return Err(e.to_string());
    }
    app.restart()
}

// --- start -----------------------------------------------------------------------------------------------------------

pub fn run() {
    let context = tauri::generate_context!();
    // installing updates only in a build with the updater key (the workflow injects it), never on Linux (update.rs)
    let can_install = update::can_install(context.config());
    let mut builder = tauri::Builder::default();
    if can_install {
        builder = builder.plugin(tauri_plugin_updater::Builder::new().build());
    }
    builder
        .plugin(tauri_plugin_single_instance::init(|app, argv, cwd| {
            handle_args(app, cli::parse(&argv, Path::new(&cwd)), false);
        }))
        .plugin(tauri_plugin_autostart::init(tauri_plugin_autostart::MacosLauncher::LaunchAgent, Some(vec!["--minimized"])))
        .plugin(tauri_plugin_dialog::init())
        .register_uri_scheme_protocol(render_view::SCHEME, render_view::protocol)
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
            local_ai_token,
            local_renew_ai_token,
            local_set_port,
            local_restart,
            open_path,
            set_update_check,
            update_check_now,
            update_install,
            open_release,
            drive_app::set_drive,
            drive_app::drive_allow_read,
            drive_app::drive_open,
            drive_app::drive_pick_mount,
        ])
        .setup(move |app| {
            let handle = app.handle().clone();
            let config_dir = app.path().app_config_dir()?;
            let data_dir = app.path().app_local_data_dir()?;
            let server_root = std::env::var_os("DOCS_DESKTOP_SERVER_DIR")
                .map(PathBuf::from)
                .or_else(|| app.path().resource_dir().ok().map(|r| r.join("server")))
                .unwrap_or_default();
            // only the OS user may read the settings, the tokens and the data (fourth review D2), also in an
            // installation made before this rule
            local_server::secure_data(&config_dir)?;
            local_server::secure_data(&data_dir)?;
            let (config, config_warning) = Config::load_checked(&config_dir);
            let status = Statuses::default();
            app.manage(render_view::Jobs::default());
            app.manage(AppState {
                app: handle.clone(),
                tokens: Arc::new(Keychain::new(config_dir.clone())),
                config: Mutex::new(config),
                status: status.clone(),
                config_warning: Mutex::new(config_warning),
                last_profile: Mutex::new(None),
                config_dir,
                data_dir,
                server_root,
                wake: (Mutex::new(false), Condvar::new()),
                server: LocalServer::new(),
                render: Mutex::new(None),
                pairing: Mutex::new(HashMap::new()),
                scan_pages: Mutex::new(Vec::new()),
                client: api::Client::new(),
                tray: Mutex::new(None),
                update: Mutex::new(update::Status::default()),
                next_check: Mutex::new(None),
                next_server_check: Mutex::new(None),
                can_install,
                preset: Mutex::new(None),
                preset_warning: Mutex::new(None),
                drives: drive_app::Drives::default(),
            });

            let argv: Vec<String> = std::env::args().collect();
            let cwd = std::env::current_dir().unwrap_or_default();
            let mut args = cli::parse(&argv, &cwd);
            // the preset server matters only while there is no profile (existing profiles are never changed)
            if st(&handle).config.lock().unwrap().profiles.is_empty() {
                load_preset(&handle, args.server.as_deref());
                if preset_pending(&st(&handle)) {
                    args.minimized = false; // the first start of a rollout shows the pairing code
                }
            }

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
            drive_app::sync(&handle);

            // the upload worker: owns its state on this thread; only the status is shared (D6)
            let h = handle.clone();
            let mut worker = Worker::new(st(&handle).data_dir.clone(), status);
            let mut last_revoke = Instant::now() - Duration::from_secs(3600);
            std::thread::spawn(move || {
                loop {
                    let s = st(&h);
                    let targets = s.targets();
                    worker.tick(&targets, &s.client);
                    tray_tooltip(&h);
                    // device tokens of removed profiles that Docs could not end yet: once a minute
                    if last_revoke.elapsed() > Duration::from_secs(60) && !s.config.lock().unwrap().revoke.is_empty() {
                        last_revoke = Instant::now();
                        let mut c = s.config.lock().unwrap().clone();
                        let ended = |srv: &str, tok: &str| s.client.disconnect(srv, tok).is_ok();
                        if revoke::retry(&mut c, s.tokens.as_ref(), &ended) {
                            let mut cur = s.config.lock().unwrap();
                            cur.revoke.retain(|r| c.revoke.contains(r));
                            let _ = s.save(&cur);
                        }
                    }
                    let (m, cv) = &s.wake;
                    let mut woken = m.lock().unwrap();
                    if !*woken {
                        woken = cv.wait_timeout(woken, Duration::from_secs(3)).unwrap().0;
                    }
                    *woken = false;
                }
            });

            // updates: shortly after the start, then once a day
            let h = handle.clone();
            std::thread::spawn(move || update_loop(h));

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
            if let WindowEvent::Focused(true) = event {
                st(window.app_handle()).drives.poke_all(); // the drive asks Docs now whether anything changed
            }
            if let WindowEvent::CloseRequested { api, .. } = event {
                // windows close to the tray; "Quit" in the tray ends the app
                api.prevent_close();
                let _ = window.hide();
            }
        })
        .build(context)
        .expect("error while building the Docs desktop app")
        .run(|app, event| match event {
            RunEvent::ExitRequested { code: None, api, .. } => api.prevent_exit(),
            RunEvent::Exit => {
                st(app).drives.stop_all();
                st(app).server.stop();
                *st(app).render.lock().unwrap() = None;
            }
            _ => {}
        });
}
