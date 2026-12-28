//! The archive as a drive in the app (drive.rs): one drive per profile that has it on, each with its own thread – it
//! checks the read scope, mounts (Windows: Cloud Files sync root, drive_cfapi.rs; Linux: FUSE, drive_fuse.rs; macOS:
//! not yet, a File Provider needs an Apple developer account), asks Docs every `refresh_secs` (and when a window gets
//! the focus) whether anything changed, hands files dropped into "Eingang" to the profile's upload queue and unmounts
//! when the drive is turned off, the profile removed or the app quits. The settings window's commands are here too.

use crate::config::{DriveSettings, Mode, Profile};
use crate::drive::{self, Error, HttpSource, Tree};
use crate::{Res, blocking, st, text};
use serde::Serialize;
use serde_json::{Value, json};
use std::collections::HashMap;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Condvar, Mutex};
use std::time::{Duration, Instant};
use tauri::AppHandle;

/// How the drive of a profile is.
#[derive(Serialize, Clone, Debug, PartialEq)]
#[serde(tag = "state", rename_all = "snake_case")]
pub enum Status {
    Off,
    Starting,
    Mounted {
        path: PathBuf,
    },
    /// The person has not allowed this device to read (Settings › Desktop app in Docs).
    NeedsRead,
    NotConnected,
    Unsupported,
    Error {
        message: String,
    },
}

struct Running {
    settings: DriveSettings,
    alive: Arc<AtomicBool>,
    wake: Arc<(Mutex<bool>, Condvar)>,
    status: Arc<Mutex<Status>>,
    thread: Option<std::thread::JoinHandle<()>>,
}

#[derive(Default)]
pub struct Drives {
    running: Mutex<HashMap<String, Running>>,
    last_refusal: Mutex<Option<Instant>>,
}

impl Drives {
    pub fn status(&self, id: &str) -> Status {
        self.running.lock().unwrap().get(id).map(|r| r.status.lock().unwrap().clone()).unwrap_or(Status::Off)
    }

    /// Ask Docs now (a window got the focus).
    pub fn poke_all(&self) {
        for r in self.running.lock().unwrap().values() {
            poke(&r.wake);
        }
    }

    /// Stops every drive (the app quits): unmounted, the Windows sync roots stay registered.
    pub fn stop_all(&self) {
        let all: Vec<Running> = self.running.lock().unwrap().drain().map(|(_, r)| r).collect();
        for r in all {
            stop(r);
        }
    }
}

fn poke(w: &(Mutex<bool>, Condvar)) {
    *w.0.lock().unwrap() = true;
    w.1.notify_all();
}

fn stop(mut r: Running) {
    r.alive.store(false, Ordering::SeqCst);
    poke(&r.wake);
    if let Some(t) = r.thread.take() {
        let _ = t.join();
    }
}

/// Where the drive of a profile appears and how it is named.
pub fn mount_point(p: &Profile) -> PathBuf {
    if let Some(m) = &p.drive.mount {
        return m.clone();
    }
    let home = std::env::var_os(if cfg!(windows) { "USERPROFILE" } else { "HOME" }).map(PathBuf::from).unwrap_or_else(std::env::temp_dir);
    home.join(drive::folder_label(&p.label))
}

pub fn label_of(p: &Profile) -> String {
    p.drive.label.clone().filter(|l| !l.trim().is_empty()).unwrap_or_else(|| drive::folder_label(&p.label))
}

/// Starts the drives that are on and stops the others (after a change of the settings, a profile, the pairing).
pub fn sync(app: &AppHandle) {
    let s = st(app);
    let wanted: HashMap<String, DriveSettings> =
        s.config.lock().unwrap().profiles.iter().filter(|p| p.drive.enabled).map(|p| (p.id.clone(), p.drive.clone())).collect();
    let mut gone = Vec::new();
    {
        let mut run = s.drives.running.lock().unwrap();
        let ids: Vec<String> = run.keys().cloned().collect();
        for id in ids {
            if wanted.get(&id) != run.get(&id).map(|r| &r.settings) {
                gone.push((id.clone(), run.remove(&id).unwrap()));
            }
        }
    }
    for (_, r) in gone {
        stop(r);
    }
    for (id, settings) in wanted {
        if s.drives.running.lock().unwrap().contains_key(&id) {
            continue;
        }
        let alive = Arc::new(AtomicBool::new(true));
        let wake = Arc::new((Mutex::new(false), Condvar::new()));
        let status = Arc::new(Mutex::new(Status::Starting));
        let (h, a, w, stt, pid) = (app.clone(), alive.clone(), wake.clone(), status.clone(), id.clone());
        let thread = std::thread::Builder::new().name(format!("drive-{id}")).spawn(move || run(h, pid, a, w, stt)).ok();
        s.drives.running.lock().unwrap().insert(id, Running { settings, alive, wake, status, thread });
    }
}

/// The source of a profile: its Docs address and token (the own Docs: its service token).
fn source(app: &AppHandle, id: &str) -> Result<(Profile, HttpSource), Status> {
    let s = st(app);
    let p = s.config.lock().unwrap().profile(id).cloned().ok_or(Status::Off)?;
    let lang = s.lang();
    match p.mode {
        Mode::Server => {
            let token = s.tokens.get(id);
            if token.is_none() && !p.open {
                return Err(Status::NotConnected);
            }
            let src = HttpSource::new(&p.server, token, &lang);
            Ok((p, src))
        }
        Mode::Local => {
            let url = s.server.url().ok_or(Status::Starting)?;
            let token = s.local_token().map_err(|e| Status::Error { message: e })?;
            let src = HttpSource::new(&url, Some(token), &lang);
            Ok((p, src))
        }
    }
}

fn upload_to_queue(app: &AppHandle, id: &str) -> drive::Upload {
    let (h, id) = (app.clone(), id.to_string());
    Arc::new(move |path: &Path, _name: &str| {
        let s = st(&h);
        crate::worker::spool_for(&s.data_dir, &id).add_copy(path).map_err(|e| e.to_string())?;
        s.wake();
        Ok(())
    })
}

/// Tells the person once in a while why the drive refused (a delete, a rename, a file outside "Eingang").
fn refusal(app: &AppHandle) -> drive::Refused {
    let h = app.clone();
    Arc::new(move || {
        let s = st(&h);
        {
            let mut last = s.drives.last_refusal.lock().unwrap();
            if last.is_some_and(|t| t.elapsed() < Duration::from_secs(20)) {
                return;
            }
            *last = Some(Instant::now());
        }
        use tauri_plugin_dialog::{DialogExt, MessageDialogKind};
        let lang = s.lang();
        h.dialog().message(text(&lang, "driveReadOnly")).title(text(&lang, "driveTitle")).kind(MessageDialogKind::Info).show(|_| {});
    })
}

#[cfg(target_os = "linux")]
type Platform = fuser::BackgroundSession;
#[cfg(windows)]
type Platform = crate::drive_cfapi::Mounted;
#[cfg(not(any(target_os = "linux", windows)))]
type Platform = ();

#[cfg(target_os = "linux")]
fn mount(app: &AppHandle, p: &Profile, tree: Arc<Tree>) -> Result<Platform, String> {
    let staging = st(app).data_dir.join("drive").join(crate::config::safe_id(&p.id)).join("inbox");
    let fs = crate::drive_fuse::DriveFs::new(tree, staging, upload_to_queue(app, &p.id), refusal(app));
    crate::drive_fuse::mount(fs, &mount_point(p), &label_of(p)).map_err(|e| format!("{}: {e}", mount_point(p).display()))
}

#[cfg(windows)]
fn mount(app: &AppHandle, p: &Profile, tree: Arc<Tree>) -> Result<Platform, String> {
    let state = st(app).data_dir.join("drive").join(crate::config::safe_id(&p.id)).join("populated.json");
    crate::drive_cfapi::mount(tree, &mount_point(p), &label_of(p), &p.id, state, upload_to_queue(app, &p.id), refusal(app))
}

#[cfg(not(any(target_os = "linux", windows)))]
fn mount(_app: &AppHandle, _p: &Profile, _tree: Arc<Tree>) -> Result<Platform, String> {
    Err("unsupported".into())
}

/// Unmounts. `for_good` (turned off, the profile removed, the read scope taken back – not when the app quits): the
/// Windows sync root is unregistered and its folder removed (with what Windows kept of the files); on Linux the empty
/// mount folder goes.
fn unmount(id: &str, at: &Path, m: Option<Platform>, for_good: bool) {
    #[cfg(windows)]
    {
        if for_good {
            crate::drive_cfapi::remove(m, at, id);
        } else {
            drop(m);
        }
    }
    #[cfg(not(windows))]
    {
        let _ = id;
        drop(m);
        if for_good {
            let _ = std::fs::remove_dir(at); // only when empty: never anything of the person's
        }
    }
}

fn run(app: AppHandle, id: String, alive: Arc<AtomicBool>, wake: Arc<(Mutex<bool>, Condvar)>, status: Arc<Mutex<Status>>) {
    let set = |s: Status| *status.lock().unwrap() = s;
    let mut mounted: Option<(Platform, Arc<Tree>, PathBuf)> = None;
    let mut last_poll = Instant::now() - Duration::from_secs(3600);
    while alive.load(Ordering::SeqCst) {
        let refresh = st(&app).config.lock().unwrap().profile(&id).map(|p| p.drive.refresh_secs.clamp(5, 3600)).unwrap_or(30);
        let poked = std::mem::take(&mut *wake.0.lock().unwrap());
        if mounted.is_none() {
            if cfg!(not(any(target_os = "linux", windows))) {
                set(Status::Unsupported);
            } else {
                match source(&app, &id) {
                    Err(s) => set(s),
                    Ok((p, src)) => {
                        let inbox = Some(text(&st(&app).lang(), "driveInbox"));
                        let tree = Arc::new(Tree::new(Box::new(src), inbox));
                        match tree.poll() {
                            Err(Error::NoReadScope) => set(Status::NeedsRead),
                            Err(Error::NotConnected) => set(Status::NotConnected),
                            Err(e) => set(Status::Error { message: e.to_string() }),
                            Ok(_) => match mount(&app, &p, tree.clone()) {
                                Ok(m) => {
                                    let at = mount_point(&p);
                                    set(Status::Mounted { path: at.clone() });
                                    mounted = Some((m, tree, at));
                                    last_poll = Instant::now();
                                }
                                Err(e) => set(Status::Error { message: e }),
                            },
                        }
                    }
                }
            }
        } else if let Some((m, tree, at)) = &mounted {
            #[cfg(windows)]
            m.inbox_tick(false);
            #[cfg(not(windows))]
            let _ = m;
            if poked || last_poll.elapsed() >= Duration::from_secs(refresh) {
                last_poll = Instant::now();
                match tree.poll() {
                    Ok(changed) => {
                        #[cfg(windows)]
                        if changed {
                            m.refresh();
                        }
                        let _ = changed;
                        set(Status::Mounted { path: at.clone() });
                    }
                    // the read scope was taken back or the device removed: the drive goes
                    Err(e @ (Error::NoReadScope | Error::NotConnected)) => {
                        tree.forget();
                        if let Some((m, _, at)) = mounted.take() {
                            unmount(&id, &at, Some(m), true); // nothing of the archive stays on this computer
                        }
                        set(if e == Error::NoReadScope { Status::NeedsRead } else { Status::NotConnected });
                    }
                    Err(_) => {} // offline: the drive stays, its listings too
                }
            }
        }
        let wait = if mounted.is_some() { Duration::from_secs(3) } else { Duration::from_secs(refresh.min(15)) };
        let (lock, cv) = &*wake;
        let g = lock.lock().unwrap();
        if !*g {
            let _ = cv.wait_timeout(g, wait).unwrap();
        }
    }
    let at = mounted
        .as_ref()
        .map(|(_, _, a)| a.clone())
        .unwrap_or_else(|| st(&app).config.lock().unwrap().profile(&id).map(mount_point).unwrap_or_default());
    let still = st(&app).config.lock().unwrap().profile(&id).map(|p| p.drive.enabled).unwrap_or(false);
    unmount(&id, &at, mounted.map(|(m, _, _)| m), !still);
}

/// The drive part of a profile in the window's state.
pub fn state_of(app: &AppHandle, p: &Profile) -> Value {
    let s = st(app);
    json!({
        "enabled": p.drive.enabled,
        "mount": mount_point(p),
        "label": label_of(p),
        "refresh_secs": p.drive.refresh_secs,
        "custom_mount": p.drive.mount.is_some(),
        "status": s.drives.status(&p.id),
        "supported": cfg!(any(target_os = "linux", windows)),
    })
}

// --- commands of the settings window ------------------------------------------------------------------------------

#[tauri::command]
pub async fn set_drive(
    app: AppHandle,
    id: String,
    enabled: bool,
    mount: Option<String>,
    label: Option<String>,
    refresh_secs: Option<u64>,
) -> Res<()> {
    blocking(move || {
        let s = st(&app);
        {
            let mut c = s.config.lock().unwrap();
            let p = c.profile_mut(&id).ok_or("unknown profile")?;
            p.drive.enabled = enabled;
            if let Some(m) = mount {
                let m = m.trim();
                let new = if m.is_empty() { None } else { Some(PathBuf::from(m)) };
                if let Some(path) = &new
                    && new != p.drive.mount
                {
                    // never over the person's own files: a new place must be missing or empty
                    let used = std::fs::read_dir(path).map(|mut rd| rd.next().is_some()).unwrap_or(false);
                    if !path.is_absolute() || path.parent().is_none() || used {
                        return Err(text(&s.lang(), "driveBadMount"));
                    }
                }
                p.drive.mount = new;
            }
            if let Some(l) = label {
                let l: String = l.chars().filter(|c| !c.is_control()).take(80).collect();
                p.drive.label = if l.trim().is_empty() { None } else { Some(l.trim().to_string()) };
            }
            if let Some(r) = refresh_secs {
                p.drive.refresh_secs = r.clamp(5, 3600);
            }
            s.save(&c)?;
        }
        sync(&app);
        Ok(())
    })
    .await
}

/// Opens Docs where the person allows this device to read (Settings › Desktop app), or says why that is not needed.
#[tauri::command]
pub async fn drive_allow_read(app: AppHandle, id: String) -> Res<()> {
    blocking(move || {
        let s = st(&app);
        let p = s.config.lock().unwrap().profile(&id).cloned().ok_or("unknown profile")?;
        if p.mode != Mode::Server || p.open {
            return Ok(()); // the own Docs and Docs without sign-in need no read scope
        }
        let token = s.tokens.get(&id).ok_or_else(|| text(&s.lang(), "driveNotConnected"))?;
        let me = s.client.me(&p.server, Some(&token)).map_err(|_| text(&s.lang(), "driveNotConnected"))?;
        let device = me.device_id.ok_or_else(|| text(&s.lang(), "driveOldDocs"))?;
        crate::open_profile(&app, &id, &format!("/settings#device_read={device}"))?;
        // look again soon: the person may allow it in a moment
        if let Some(r) = s.drives.running.lock().unwrap().get(&id) {
            poke(&r.wake);
        }
        Ok(())
    })
    .await
}

#[tauri::command]
pub async fn drive_open(app: AppHandle, id: String) -> Res<()> {
    blocking(move || {
        let s = st(&app);
        match s.drives.status(&id) {
            Status::Mounted { path } => crate::reveal(&path),
            _ => Err(text(&s.lang(), "driveNotMounted")),
        }
    })
    .await
}

#[tauri::command]
pub async fn drive_pick_mount(app: AppHandle, id: String) -> Res<Option<String>> {
    use tauri_plugin_dialog::DialogExt;
    let picked = blocking({
        let app = app.clone();
        move || Ok(app.dialog().file().blocking_pick_folder())
    })
    .await?;
    let Some(dir) = picked.and_then(|p| p.into_path().ok()) else { return Ok(None) };
    let s = st(&app);
    let enabled = s.config.lock().unwrap().profile(&id).map(|p| p.drive.enabled).unwrap_or(false);
    set_drive(app.clone(), id, enabled, Some(dir.display().to_string()), None, None).await?;
    Ok(Some(dir.display().to_string()))
}
