//! "Only this computer": the app starts its own Docs – the same backend as on a server, shipped inside the app
//! (resources/server: a relocatable Python with the backend, the web app and, on Windows, Tesseract with deu+eng) –
//! as a child process on 127.0.0.1, with its data in the OS user's app-data folder. It is updated with the app.
//!
//! Security: 127.0.0.1 is reachable by every OS user and program of the PC, so Docs runs with DOCS_REQUIRE_TOKEN=1:
//! every request needs the per-install token (kept in the OS keychain), the app's window signs in with a one-time
//! ticket (backend api_auth.py). The Host check stays on (DOCS_ALLOWED_HOSTS=localhost, plus IP addresses).
//!
//! The port is fixed (Settings › Local port, default 8765 or the next free one at the very first start) so AI tools
//! keep their MCP address; when the saved port is taken at start, the app says so and offers the next free one
//! instead of switching silently. A crashed server is restarted (at most 5 times in 5 minutes); its output goes to
//! <data>/logs/server.log.

use serde::Serialize;
use std::fs;
use std::net::TcpListener;
use std::path::{Path, PathBuf};
use std::process::{Child, Command, Stdio};
use std::sync::{Arc, Mutex};
use std::thread;
use std::time::{Duration, Instant};

pub const DEFAULT_PORT: u16 = 8765;
const LOG_MAX: u64 = 5 * 1024 * 1024;

#[derive(Serialize, Clone, Debug, PartialEq)]
#[serde(tag = "state", rename_all = "snake_case")]
pub enum State {
    Stopped,
    Starting,
    Running {
        url: String,
    },
    /// The saved port is used by another program; `free`: the next free one to offer.
    PortTaken {
        port: u16,
        free: Option<u16>,
    },
    /// No server in this installation (a build without the bundle).
    Missing,
    Failed {
        error: String,
    },
}

#[derive(Clone, Debug)]
pub struct Spec {
    /// resources/server of the installed app.
    pub root: PathBuf,
    /// <app data>/local: database, files, backups.
    pub data: PathBuf,
    pub port: u16,
    pub token: String,
}

pub fn port_free(port: u16) -> bool {
    port >= 1024 && TcpListener::bind(("127.0.0.1", port)).is_ok()
}

/// The first free port from `start` on (20 tries).
pub fn next_free(start: u16) -> Option<u16> {
    (start..start.saturating_add(20)).find(|p| port_free(*p))
}

/// Ports the settings accept.
pub fn port_valid(port: u32) -> bool {
    (1024..=65535).contains(&port)
}

/// The Python of the bundle (python-build-standalone layout).
pub fn python(root: &Path) -> PathBuf {
    if cfg!(windows) {
        root.join("python").join("python.exe")
    } else {
        root.join("python").join("bin").join("python3")
    }
}

pub fn bundled(root: &Path) -> bool {
    python(root).exists() && root.join("app").join("main.py").exists()
}

/// The command that starts Docs, with its whole environment (nothing is inherited that could change its behaviour).
pub fn command(spec: &Spec) -> Command {
    let mut c = Command::new(python(&spec.root));
    c.current_dir(&spec.root);
    c.args(["-m", "uvicorn", "app.main:create_app", "--factory", "--host", "127.0.0.1", "--port", &spec.port.to_string()]);
    c.args(["--no-access-log", "--timeout-graceful-shutdown", "5"]);
    for (k, _) in std::env::vars() {
        if k.starts_with("DOCS_") || k.starts_with("PYTHON") || k == "TESSDATA_PREFIX" {
            c.env_remove(k);
        }
    }
    let tess = spec.root.join("tesseract");
    let mut path = std::env::split_paths(&std::env::var_os("PATH").unwrap_or_default()).collect::<Vec<_>>();
    if tess.join(if cfg!(windows) { "tesseract.exe" } else { "tesseract" }).exists() {
        path.insert(0, tess.clone());
        c.env("TESSDATA_PREFIX", tess.join("tessdata"));
    }
    if cfg!(target_os = "macos") {
        // apps started from the Finder get a short PATH; Tesseract from Homebrew lives here
        path.extend([PathBuf::from("/opt/homebrew/bin"), PathBuf::from("/usr/local/bin")]);
    }
    if let Ok(p) = std::env::join_paths(path) {
        c.env("PATH", p);
    }
    let d = &spec.data;
    c.envs([
        ("PYTHONUNBUFFERED", "1".into()),
        ("PYTHONDONTWRITEBYTECODE", "1".into()),
        ("PYTHONNOUSERSITE", "1".into()),
        ("DOCS_AUTH", "none".into()),
        ("DOCS_REQUIRE_TOKEN", "1".into()),
        ("DOCS_SERVICE_TOKEN", spec.token.clone()),
        ("DOCS_ALLOWED_HOSTS", "localhost".into()),
        ("DOCS_DATA_DIR", d.display().to_string()),
        ("DOCS_WEB_DIR", spec.root.join("web").display().to_string()),
        ("DOCS_CONSUME_ROOT", d.join("consume").display().to_string()),
        ("DOCS_IMPORT_DIR", d.join("import").display().to_string()),
        ("DOCS_BACKUP_DIR", d.join("backups").display().to_string()),
        // further OCR languages, installed in Docs (Settings › Administration › Text recognition languages)
        ("DOCS_TESSDATA_DIR", d.join("tessdata").display().to_string()),
        ("DOCS_LOCAL_APP", "desktop".into()),
    ]);
    c.stdin(Stdio::null());
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        c.creation_flags(0x0800_0000); // CREATE_NO_WINDOW
    }
    #[cfg(unix)]
    {
        use std::os::unix::process::CommandExt;
        c.process_group(0); // stop() ends the whole group (Docs' helper processes too)
        #[cfg(target_os = "linux")]
        unsafe {
            // if the app dies, the server goes with it. (The signal follows the *thread* that started the child: each
            // start runs spawn() and then watch() on one long-lived thread, see start().)
            c.pre_exec(|| {
                libc::prctl(libc::PR_SET_PDEATHSIG, libc::SIGTERM);
                Ok(())
            });
        }
    }
    c
}

/// A log file for the server's output; the previous one is kept as server.log.1 when it grew large.
fn log_file(data: &Path) -> std::io::Result<fs::File> {
    let dir = data.join("logs");
    fs::create_dir_all(&dir)?;
    let log = dir.join("server.log");
    if fs::metadata(&log).map(|m| m.len() > LOG_MAX).unwrap_or(false) {
        let _ = fs::rename(&log, dir.join("server.log.1"));
    }
    fs::OpenOptions::new().create(true).append(true).open(log)
}

struct Inner {
    spec: Option<Spec>,
    child: Option<Child>,
    state: State,
    crashes: Vec<Instant>,
    wanted: bool,
    /// Counts starts: a watcher of an earlier start ends.
    generation: u64,
    #[cfg(windows)]
    job: Option<win::Job>,
}

#[derive(Clone)]
pub struct LocalServer {
    inner: Arc<Mutex<Inner>>,
}

impl Default for LocalServer {
    fn default() -> Self {
        Self::new()
    }
}

impl LocalServer {
    pub fn new() -> LocalServer {
        LocalServer {
            inner: Arc::new(Mutex::new(Inner {
                spec: None,
                child: None,
                state: State::Stopped,
                crashes: Vec::new(),
                wanted: false,
                generation: 0,
                #[cfg(windows)]
                job: None,
            })),
        }
    }

    pub fn state(&self) -> State {
        self.inner.lock().unwrap().state.clone()
    }

    pub fn url(&self) -> Option<String> {
        match self.state() {
            State::Running { url } => Some(url),
            _ => None,
        }
    }

    /// Starts Docs (again) with this spec; answers at once, the state follows (Starting → Running/Failed).
    pub fn start(&self, spec: Spec) {
        self.stop();
        {
            let mut g = self.inner.lock().unwrap();
            if !bundled(&spec.root) {
                g.state = State::Missing;
                return;
            }
            if !port_free(spec.port) {
                g.state = State::PortTaken { port: spec.port, free: next_free(spec.port.saturating_add(1)) };
                return;
            }
            g.spec = Some(spec);
            g.wanted = true;
            g.crashes.clear();
            g.generation += 1;
            g.state = State::Starting;
        }
        let me = self.clone();
        let generation = self.inner.lock().unwrap().generation;
        thread::spawn(move || {
            me.spawn();
            me.watch(generation);
        });
    }

    fn spawn(&self) {
        let mut g = self.inner.lock().unwrap();
        let Some(spec) = g.spec.clone() else { return };
        g.state = State::Starting;
        let mut cmd = command(&spec);
        match log_file(&spec.data) {
            Ok(f) => {
                let f2 = f.try_clone().ok();
                cmd.stdout(Stdio::from(f));
                cmd.stderr(f2.map(Stdio::from).unwrap_or_else(Stdio::null));
            }
            Err(_) => {
                cmd.stdout(Stdio::null()).stderr(Stdio::null());
            }
        }
        let _ = fs::create_dir_all(&spec.data);
        match cmd.spawn() {
            Ok(child) => {
                #[cfg(windows)]
                {
                    g.job = win::Job::kill_on_close(&child).ok();
                }
                g.child = Some(child);
                let url = format!("http://127.0.0.1:{}", spec.port);
                drop(g);
                let ok = wait_healthy(&url, Duration::from_secs(120), || self.child_alive());
                let mut g = self.inner.lock().unwrap();
                if g.wanted {
                    g.state =
                        if ok { State::Running { url } } else { State::Failed { error: "did not start, see logs/server.log".into() } };
                }
            }
            Err(e) => g.state = State::Failed { error: format!("cannot start Python: {e}") },
        }
    }

    fn child_alive(&self) -> bool {
        let mut g = self.inner.lock().unwrap();
        matches!(g.child.as_mut().map(|c| c.try_wait()), Some(Ok(None)))
    }

    /// Restarts a crashed server, at most 5 times in 5 minutes, with a growing pause.
    fn watch(&self, generation: u64) {
        loop {
            thread::sleep(Duration::from_secs(1));
            let restart = {
                let mut g = self.inner.lock().unwrap();
                if !g.wanted || g.generation != generation {
                    return;
                }
                let exited = matches!(g.child.as_mut().map(|c| c.try_wait()), Some(Ok(Some(_))) | None);
                if !exited {
                    continue;
                }
                g.child = None;
                let now = Instant::now();
                g.crashes.retain(|t| now.duration_since(*t) < Duration::from_secs(300));
                g.crashes.push(now);
                if g.crashes.len() > 5 {
                    g.wanted = false;
                    g.state = State::Failed { error: "stopped after repeated crashes, see logs/server.log".into() };
                    return;
                }
                g.state = State::Starting;
                Duration::from_secs(2u64.pow(g.crashes.len() as u32).min(60))
            };
            thread::sleep(restart);
            let g = self.inner.lock().unwrap();
            if !g.wanted || g.generation != generation {
                return;
            }
            drop(g);
            self.spawn();
        }
    }

    pub fn stop(&self) {
        let mut g = self.inner.lock().unwrap();
        g.wanted = false;
        if let Some(mut child) = g.child.take() {
            terminate(&mut child);
        }
        #[cfg(windows)]
        {
            g.job = None; // closing the job ends what is left
        }
        if !matches!(g.state, State::Missing | State::PortTaken { .. }) {
            g.state = State::Stopped;
        }
    }
}

/// Polls /health until it answers 200 (false: timeout or the process ended).
pub fn wait_healthy(url: &str, limit: Duration, alive: impl Fn() -> bool) -> bool {
    let client = reqwest::blocking::Client::builder().timeout(Duration::from_secs(3)).build().expect("HTTP client");
    let until = Instant::now() + limit;
    while Instant::now() < until {
        if let Ok(r) = client.get(format!("{url}/health")).send() {
            if r.status().is_success() {
                return true;
            }
        }
        if !alive() {
            return false;
        }
        thread::sleep(Duration::from_millis(400));
    }
    false
}

fn terminate(child: &mut Child) {
    #[cfg(unix)]
    {
        let pgid = child.id() as i32;
        unsafe {
            libc::kill(-pgid, libc::SIGTERM);
        }
        let until = Instant::now() + Duration::from_secs(8);
        while Instant::now() < until {
            if let Ok(Some(_)) = child.try_wait() {
                return;
            }
            thread::sleep(Duration::from_millis(100));
        }
        unsafe {
            libc::kill(-pgid, libc::SIGKILL);
        }
    }
    let _ = child.kill();
    let _ = child.wait();
}

#[cfg(windows)]
mod win {
    //! A job object that ends Docs and every process it started when the app ends – also when the app crashes.
    use std::os::windows::io::AsRawHandle;
    use std::process::Child;
    use windows::Win32::Foundation::{CloseHandle, HANDLE};
    use windows::Win32::System::JobObjects::{
        AssignProcessToJobObject, CreateJobObjectW, JobObjectExtendedLimitInformation, SetInformationJobObject,
        JOBOBJECT_EXTENDED_LIMIT_INFORMATION, JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE,
    };

    pub struct Job(HANDLE);
    unsafe impl Send for Job {}

    impl Job {
        pub fn kill_on_close(child: &Child) -> windows::core::Result<Job> {
            unsafe {
                let h = CreateJobObjectW(None, None)?;
                let mut info = JOBOBJECT_EXTENDED_LIMIT_INFORMATION::default();
                info.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
                SetInformationJobObject(
                    h,
                    JobObjectExtendedLimitInformation,
                    &info as *const _ as *const _,
                    std::mem::size_of::<JOBOBJECT_EXTENDED_LIMIT_INFORMATION>() as u32,
                )?;
                AssignProcessToJobObject(h, HANDLE(child.as_raw_handle()))?;
                Ok(Job(h))
            }
        }
    }

    impl Drop for Job {
        fn drop(&mut self) {
            unsafe {
                let _ = CloseHandle(self.0);
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn ports() {
        assert!(!port_valid(80) && !port_valid(70000) && port_valid(8765));
        let l = TcpListener::bind(("127.0.0.1", 0)).unwrap();
        let taken = l.local_addr().unwrap().port();
        assert!(!port_free(taken));
        assert_ne!(next_free(taken), Some(taken));
    }

    #[test]
    fn command_has_the_token_and_no_inherited_settings() {
        std::env::set_var("DOCS_AUTH", "local");
        let spec = Spec { root: "/srv/server".into(), data: "/home/u/.local/share/docs/local".into(), port: 8765, token: "t0k".into() };
        let c = command(&spec);
        let env: std::collections::HashMap<_, _> =
            c.get_envs().map(|(k, v)| (k.to_string_lossy().to_string(), v.map(|v| v.to_string_lossy().to_string()))).collect();
        assert_eq!(env["DOCS_AUTH"].as_deref(), Some("none"));
        assert_eq!(env["DOCS_REQUIRE_TOKEN"].as_deref(), Some("1"));
        assert_eq!(env["DOCS_SERVICE_TOKEN"].as_deref(), Some("t0k"));
        assert_eq!(env["DOCS_ALLOWED_HOSTS"].as_deref(), Some("localhost"));
        let args: Vec<_> = c.get_args().map(|a| a.to_string_lossy().to_string()).collect();
        assert!(args.windows(2).any(|w| w == ["--host", "127.0.0.1"]));
        assert!(args.windows(2).any(|w| w == ["--port", "8765"]));
        assert!(!bundled(&spec.root));
    }
}
