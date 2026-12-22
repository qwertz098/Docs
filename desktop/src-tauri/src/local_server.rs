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
//!
//! Fourth review:
//! - D1: on Unix the app binds 127.0.0.1:<port> itself and hands the socket to Docs (`uvicorn --fd`), so no other
//!   program can take the port between the check and the start; it keeps the socket across restarts. Everywhere the
//!   app only trusts an answer that proves it knows the token (`/health/proof`: HMAC-SHA256 over a fresh nonce) and
//!   only while its own child process lives; anything else is refused and gets neither the token nor files.
//! - D2: the data folder is 0700, Docs starts with umask 077 (database, files, backups only for the OS user), and
//!   existing installations are tightened at start.
//! - D8: Docs holds an exclusive lock on <data>/server.lock (inherited from the app, with its PID in the file). A Docs
//!   left over from a crashed app (macOS has no "die with the parent") is found by that lock and ended before a new one
//!   starts, so two servers never share one database. Windows: the job object ends it with the app.

use serde::Serialize;
use sha2::{Digest, Sha256};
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
    /// The app's own token (DOCS_SERVICE_TOKEN): the window, the queue, the health proof.
    pub token: String,
    /// The token for AI tools (DOCS_AI_TOKEN): only /mcp, as an agent – `propose` tools become proposals, other
    /// writes run directly, people-only tools are refused (fourth review D5).
    pub ai_token: String,
    /// HTML → PDF in the app (render.rs): `http://docs:<secret>@127.0.0.1:<port>`, as DOCS_RENDER_URL.
    pub render_url: Option<String>,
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
    if cfg!(windows) { root.join("python").join("python.exe") } else { root.join("python").join("bin").join("python3") }
}

pub fn bundled(root: &Path) -> bool {
    python(root).exists() && root.join("app").join("main.py").exists()
}

/// The command that starts Docs, with its whole environment (nothing is inherited that could change its behaviour).
/// `listener`: the socket the app bound (Unix) – Docs serves on it instead of binding the port itself. `lock`: the
/// lock file Docs keeps holding (D8).
pub fn command(spec: &Spec, listener: Option<i32>, lock: Option<i32>) -> Command {
    let mut c = Command::new(python(&spec.root));
    c.current_dir(&spec.root);
    c.args(["-m", "uvicorn", "app.main:create_app", "--factory"]);
    match listener {
        Some(fd) => c.args(["--fd", &fd.to_string()]),
        None => c.args(["--host", "127.0.0.1", "--port", &spec.port.to_string()]),
    };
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
        ("DOCS_AI_TOKEN", spec.ai_token.clone()),
        ("DOCS_ALLOWED_HOSTS", "localhost".into()),
        ("DOCS_DATA_DIR", d.display().to_string()),
        ("DOCS_WEB_DIR", spec.root.join("web").display().to_string()),
        ("DOCS_CONSUME_ROOT", d.join("consume").display().to_string()),
        ("DOCS_IMPORT_DIR", d.join("import").display().to_string()),
        ("DOCS_BACKUP_DIR", d.join("backups").display().to_string()),
        // further OCR languages, installed in Docs (Administration › Text recognition languages)
        ("DOCS_TESSDATA_DIR", d.join("tessdata").display().to_string()),
        ("DOCS_LOCAL_APP", "desktop".into()),
    ]);
    if let Some(url) = &spec.render_url {
        c.env("DOCS_RENDER_URL", url);
    }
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
        let keep: Vec<i32> = listener.into_iter().chain(lock).collect();
        unsafe {
            c.pre_exec(move || {
                // only the OS user reads what Docs writes (D2)
                libc::umask(0o077);
                // the socket and the lock go over to Docs (Rust opens everything close-on-exec)
                for fd in &keep {
                    let flags = libc::fcntl(*fd, libc::F_GETFD);
                    if flags < 0 || libc::fcntl(*fd, libc::F_SETFD, flags & !libc::FD_CLOEXEC) < 0 {
                        return Err(std::io::Error::last_os_error());
                    }
                }
                // if the app dies, the server goes with it. (The signal follows the *thread* that started the child:
                // each start runs spawn() and then watch() on one long-lived thread, see start().)
                #[cfg(target_os = "linux")]
                libc::prctl(libc::PR_SET_PDEATHSIG, libc::SIGTERM);
                Ok(())
            });
        }
    }
    #[cfg(not(unix))]
    let _ = (listener, lock);
    c
}

/// The data folder only for the OS user (D2): 0700 for the folder, 0600 for the database and the key, also for
/// installations made before this rule. Windows: the user's app-data folder is private already.
pub fn secure_data(data: &Path) -> std::io::Result<()> {
    fs::create_dir_all(data)?;
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        fs::set_permissions(data, fs::Permissions::from_mode(0o700))?;
        if let Ok(entries) = fs::read_dir(data) {
            for e in entries.flatten() {
                let name = e.file_name().to_string_lossy().to_string();
                let Ok(ft) = e.file_type() else { continue };
                if ft.is_symlink() {
                    continue;
                }
                let mode = if ft.is_dir() { 0o700 } else { 0o600 };
                if ft.is_dir() || name.starts_with("docs.sqlite3") || name == "secret.key" || name == "files.key" || name == "server.lock" {
                    let _ = fs::set_permissions(e.path(), fs::Permissions::from_mode(mode));
                }
            }
        }
    }
    Ok(())
}

// --- the proof that the own Docs answers (D1) ------------------------------------------------------------------------

/// HMAC-SHA256 (RFC 2104) – sha2 is there already, so no further crate.
pub fn hmac_sha256(key: &[u8], msg: &[u8]) -> [u8; 32] {
    const BLOCK: usize = 64;
    let mut k = [0u8; BLOCK];
    if key.len() > BLOCK {
        k[..32].copy_from_slice(&Sha256::digest(key));
    } else {
        k[..key.len()].copy_from_slice(key);
    }
    let mut inner = Sha256::new();
    inner.update(k.iter().map(|b| b ^ 0x36).collect::<Vec<u8>>());
    inner.update(msg);
    let mut outer = Sha256::new();
    outer.update(k.iter().map(|b| b ^ 0x5c).collect::<Vec<u8>>());
    outer.update(inner.finalize());
    outer.finalize().into()
}

fn hex(bytes: &[u8]) -> String {
    bytes.iter().map(|b| format!("{b:02x}")).collect()
}

/// What Docs must answer on /health/proof for this nonce (backend main.py: health_proof).
pub fn expected_proof(token: &str, nonce: &str) -> String {
    hex(&hmac_sha256(token.as_bytes(), format!("docs-health:{nonce}").as_bytes()))
}

/// Equal in constant time (a proof is not a secret, but this costs nothing).
fn same(a: &str, b: &str) -> bool {
    a.len() == b.len() && a.bytes().zip(b.bytes()).fold(0u8, |acc, (x, y)| acc | (x ^ y)) == 0
}

#[derive(Debug, PartialEq)]
pub enum Health {
    /// The own Docs answered with the right proof.
    Ours,
    /// Something answers on the port but cannot prove it knows the token: never given the token or files.
    Foreign,
    /// The process ended, or no answer in time.
    Gone,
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
    /// Unix: the socket the app bound for Docs (kept across restarts, so the port never comes free in between).
    listener: Option<TcpListener>,
    /// Unix: the lock Docs holds on <data>/server.lock (D8).
    #[cfg(unix)]
    lock: Option<fs::File>,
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
                listener: None,
                #[cfg(unix)]
                lock: None,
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

    /// The address of the own Docs – only while it runs *and* its process is the app's child (D1): the token and
    /// files go nowhere else.
    pub fn url(&self) -> Option<String> {
        let mut g = self.inner.lock().unwrap();
        let alive = matches!(g.child.as_mut().map(|c| c.try_wait()), Some(Ok(None)));
        match &g.state {
            State::Running { url } if alive => Some(url.clone()),
            _ => None,
        }
    }

    /// The token could not be read (keychain error): Docs is not started with a new one (that would lock out AI tools
    /// and the window silently); the settings window shows the error.
    pub fn fail(&self, error: String) {
        self.stop();
        self.inner.lock().unwrap().state = State::Failed { error };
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
            if let Err(e) = secure_data(&spec.data) {
                g.state = State::Failed { error: format!("{}: {e}", spec.data.display()) };
                return;
            }
            #[cfg(unix)]
            {
                // D8: a Docs left over from a crashed app holds the lock: end it first
                match lock::acquire(&spec.data, lock::is_docs) {
                    Ok(f) => g.lock = Some(f),
                    Err(e) => {
                        g.state = State::Failed { error: e };
                        return;
                    }
                }
                // D1: the app binds the port itself and hands it over
                match TcpListener::bind(("127.0.0.1", spec.port)) {
                    Ok(l) if spec.port >= 1024 => g.listener = Some(l),
                    _ => {
                        g.lock = None;
                        g.state = State::PortTaken { port: spec.port, free: next_free(spec.port.saturating_add(1)) };
                        return;
                    }
                }
            }
            #[cfg(not(unix))]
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
        #[cfg(unix)]
        let (listener_fd, lock_fd) = {
            use std::os::unix::io::AsRawFd;
            (g.listener.as_ref().map(|l| l.as_raw_fd()), g.lock.as_ref().map(|f| f.as_raw_fd()))
        };
        #[cfg(not(unix))]
        let (listener_fd, lock_fd) = (None, None);
        let mut cmd = command(&spec, listener_fd, lock_fd);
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
        let _ = secure_data(&spec.data);
        match cmd.spawn() {
            Ok(child) => {
                #[cfg(windows)]
                {
                    g.job = win::Job::kill_on_close(&child).ok();
                }
                #[cfg(unix)]
                if let Some(f) = g.lock.as_mut() {
                    lock::write_pid(f, child.id());
                }
                g.child = Some(child);
                let url = format!("http://127.0.0.1:{}", spec.port);
                drop(g);
                let health = wait_healthy(&url, &spec.token, Duration::from_secs(120), || self.child_alive());
                let mut g = self.inner.lock().unwrap();
                if g.wanted {
                    g.state = match health {
                        Health::Ours => State::Running { url },
                        Health::Foreign => {
                            // never hand the token to whoever answers there; end the own child, it cannot serve anyway
                            if let Some(mut c) = g.child.take() {
                                drop(g);
                                terminate(&mut c);
                                g = self.inner.lock().unwrap();
                            }
                            g.wanted = false;
                            State::Failed {
                                error: format!("another program answers on port {} and cannot prove it is this Docs", spec.port),
                            }
                        }
                        Health::Gone => State::Failed { error: "did not start, see logs/server.log".into() },
                    };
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

    /// Ends the own Docs. The lock on the state is held only to take the process out: waiting for it to end (up to
    /// 8 seconds) happens without it, so the window and the tray keep answering (D6).
    pub fn stop(&self) {
        let (child, listener) = {
            let mut g = self.inner.lock().unwrap();
            g.wanted = false;
            g.generation += 1; // a watcher of the stopped start ends
            if !matches!(g.state, State::Missing | State::PortTaken { .. } | State::Failed { .. }) {
                g.state = State::Stopped;
            }
            (g.child.take(), g.listener.take())
        };
        if let Some(mut child) = child {
            terminate(&mut child);
        }
        drop(listener);
        let mut g = self.inner.lock().unwrap();
        #[cfg(windows)]
        {
            g.job = None; // closing the job ends what is left
        }
        #[cfg(unix)]
        {
            g.lock = None; // the child is gone: the lock goes with the app's handle
        }
        let _ = &mut g;
    }
}

/// Polls /health/proof until the own Docs proves it knows the token (D1). A 200 with a wrong or missing proof is
/// another program on the port: refused at once. `alive`: the app's child still runs.
pub fn wait_healthy(url: &str, token: &str, limit: Duration, alive: impl Fn() -> bool) -> Health {
    let client = reqwest::blocking::Client::builder()
        .timeout(Duration::from_secs(3))
        .redirect(reqwest::redirect::Policy::none())
        .build()
        .expect("HTTP client");
    let until = Instant::now() + limit;
    while Instant::now() < until {
        if !alive() {
            return Health::Gone;
        }
        let nonce = crate::config::random_hex(16);
        if let Ok(r) = client.get(format!("{url}/health/proof?nonce={nonce}")).send() {
            if r.status().is_success() {
                let proof = r.json::<serde_json::Value>().ok().and_then(|v| v["proof"].as_str().map(String::from)).unwrap_or_default();
                return if same(&proof, &expected_proof(token, &nonce)) && alive() { Health::Ours } else { Health::Foreign };
            }
            if r.status().as_u16() != 503 && r.status().as_u16() != 502 {
                // an answer, but not the own Docs (which answers 200 or nothing while it starts)
                return Health::Foreign;
            }
        }
        thread::sleep(Duration::from_millis(400));
    }
    Health::Gone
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

/// D8: the lock file of the own Docs. The app takes an exclusive `flock` on <data>/server.lock and hands the open file
/// to Docs, which keeps holding it as long as it runs – also when the app crashed. The file holds Docs' PID.
#[cfg(unix)]
pub mod lock {
    use std::fs::{self, File, OpenOptions};
    use std::io::{Read, Seek, SeekFrom, Write};
    use std::os::unix::fs::OpenOptionsExt;
    use std::os::unix::io::AsRawFd;
    use std::path::Path;
    use std::time::{Duration, Instant};

    pub const FILE: &str = "server.lock";

    fn open(data: &Path) -> std::io::Result<File> {
        fs::create_dir_all(data)?;
        OpenOptions::new().read(true).write(true).create(true).truncate(false).mode(0o600).open(data.join(FILE))
    }

    /// The lock, if nobody holds it.
    pub fn try_lock(data: &Path) -> std::io::Result<Option<File>> {
        let f = open(data)?;
        let r = unsafe { libc::flock(f.as_raw_fd(), libc::LOCK_EX | libc::LOCK_NB) };
        if r == 0 {
            Ok(Some(f))
        } else {
            let e = std::io::Error::last_os_error();
            if e.raw_os_error() == Some(libc::EWOULDBLOCK) { Ok(None) } else { Err(e) }
        }
    }

    /// The PID written by the app that started the holder.
    pub fn holder(data: &Path) -> Option<u32> {
        let mut s = String::new();
        File::open(data.join(FILE)).ok()?.read_to_string(&mut s).ok()?;
        s.trim().parse().ok().filter(|p| *p > 1)
    }

    pub fn write_pid(f: &mut File, pid: u32) {
        let _ = f.set_len(0);
        let _ = f.seek(SeekFrom::Start(0));
        let _ = write!(f, "{pid}");
        let _ = f.flush();
    }

    /// Is this process a Docs server of this app (python … uvicorn app.main:create_app)?
    pub fn is_docs(pid: u32) -> bool {
        let cmdline = fs::read(format!("/proc/{pid}/cmdline"))
            .map(|b| String::from_utf8_lossy(&b).replace('\0', " "))
            .ok()
            .or_else(|| {
                std::process::Command::new("ps")
                    .args(["-o", "command=", "-p", &pid.to_string()])
                    .output()
                    .ok()
                    .map(|o| String::from_utf8_lossy(&o.stdout).to_string())
            })
            .unwrap_or_default();
        cmdline.contains("uvicorn") && cmdline.contains("app.main:create_app")
    }

    /// Takes the lock; a left-over Docs of this app (found by `is_ours`) is ended first – SIGTERM to its process
    /// group, then SIGKILL after 8 seconds. Something else holding it is an error the window shows.
    pub fn acquire(data: &Path, is_ours: impl Fn(u32) -> bool) -> Result<File, String> {
        let err = |e: std::io::Error| format!("{}: {e}", data.join(FILE).display());
        if let Some(f) = try_lock(data).map_err(err)? {
            return Ok(f);
        }
        let pid = holder(data);
        match pid {
            Some(pid) if is_ours(pid) => {
                let pid = pid as i32;
                unsafe {
                    libc::kill(-pid, libc::SIGTERM); // the group: Docs' helpers too
                    libc::kill(pid, libc::SIGTERM);
                }
                let start = Instant::now();
                let mut killed = false;
                while start.elapsed() < Duration::from_secs(11) {
                    if let Some(f) = try_lock(data).map_err(err)? {
                        return Ok(f);
                    }
                    if !killed && start.elapsed() > Duration::from_secs(8) {
                        unsafe {
                            libc::kill(-pid, libc::SIGKILL);
                            libc::kill(pid, libc::SIGKILL);
                        }
                        killed = true;
                    }
                    std::thread::sleep(Duration::from_millis(100));
                }
                Err(format!("an earlier Docs (process {pid}) does not end; it still uses {}", data.display()))
            }
            Some(pid) => Err(format!("another program (process {pid}) uses {}", data.display())),
            None => Err(format!("another program uses {}", data.display())),
        }
    }
}

#[cfg(windows)]
mod win {
    //! A job object that ends Docs and every process it started when the app ends – also when the app crashes.
    use std::os::windows::io::AsRawHandle;
    use std::process::Child;
    use windows::Win32::Foundation::{CloseHandle, HANDLE};
    use windows::Win32::System::JobObjects::{
        AssignProcessToJobObject, CreateJobObjectW, JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE, JOBOBJECT_EXTENDED_LIMIT_INFORMATION,
        JobObjectExtendedLimitInformation, SetInformationJobObject,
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
    fn command_has_the_tokens_and_no_inherited_settings() {
        // SAFETY (edition 2024 marks set_var unsafe): std serializes its own environment reads and writes, and no
        // test of this crate reads the environment from C code (getenv) while the tests run.
        unsafe { std::env::set_var("DOCS_AUTH", "local") };
        let spec = Spec {
            root: "/srv/server".into(),
            data: "/home/u/.local/share/docs/local".into(),
            port: 8765,
            token: "t0k".into(),
            ai_token: "a1".into(),
            render_url: Some("http://docs:s@127.0.0.1:4711".into()),
        };
        let c = command(&spec, None, None);
        let env: std::collections::HashMap<_, _> =
            c.get_envs().map(|(k, v)| (k.to_string_lossy().to_string(), v.map(|v| v.to_string_lossy().to_string()))).collect();
        assert_eq!(env["DOCS_AUTH"].as_deref(), Some("none"));
        assert_eq!(env["DOCS_REQUIRE_TOKEN"].as_deref(), Some("1"));
        assert_eq!(env["DOCS_SERVICE_TOKEN"].as_deref(), Some("t0k"));
        assert_eq!(env["DOCS_AI_TOKEN"].as_deref(), Some("a1"));
        assert_eq!(env["DOCS_ALLOWED_HOSTS"].as_deref(), Some("localhost"));
        assert_eq!(env["DOCS_RENDER_URL"].as_deref(), Some("http://docs:s@127.0.0.1:4711"));
        let args: Vec<_> = c.get_args().map(|a| a.to_string_lossy().to_string()).collect();
        assert!(args.windows(2).any(|w| w == ["--host", "127.0.0.1"]));
        assert!(args.windows(2).any(|w| w == ["--port", "8765"]));
        assert!(!bundled(&spec.root));
        // Unix: the socket the app bound goes over, Docs binds nothing itself
        let args: Vec<_> = command(&spec, Some(7), Some(8)).get_args().map(|a| a.to_string_lossy().to_string()).collect();
        assert!(args.windows(2).any(|w| w == ["--fd", "7"]));
        assert!(!args.iter().any(|a| a == "--port" || a == "--host"));
    }

    #[test]
    fn hmac_matches_rfc_4231() {
        // RFC 4231, test cases 2 and 6 (a key longer than a block)
        assert_eq!(
            hex(&hmac_sha256(b"Jefe", b"what do ya want for nothing?")),
            "5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843"
        );
        assert_eq!(
            hex(&hmac_sha256(&[0xaa; 131], b"Test Using Larger Than Block-Size Key - Hash Key First")),
            "60e431591ee0b67f0d8a26aacbf5b77f8e0bc6213728c5140546040f0ee37f54"
        );
    }

    /// A tiny HTTP server on a free port that answers every request with `answer(nonce)` (status, body).
    fn responder(answer: impl Fn(&str) -> (u16, String) + Send + 'static) -> String {
        use std::io::{BufRead, BufReader, Write};
        let l = TcpListener::bind(("127.0.0.1", 0)).unwrap();
        let url = format!("http://127.0.0.1:{}", l.local_addr().unwrap().port());
        thread::spawn(move || {
            for stream in l.incoming().flatten() {
                let mut reader = BufReader::new(stream.try_clone().unwrap());
                let mut line = String::new();
                let _ = reader.read_line(&mut line);
                loop {
                    let mut h = String::new();
                    if reader.read_line(&mut h).unwrap_or(0) <= 2 {
                        break;
                    }
                }
                let nonce = line.split("nonce=").nth(1).and_then(|r| r.split([' ', '&']).next()).unwrap_or("").to_string();
                let (status, body) = answer(&nonce);
                let mut out = stream;
                let _ = write!(
                    out,
                    "HTTP/1.1 {status} X\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{body}",
                    body.len()
                );
            }
        });
        url
    }

    #[test]
    fn proof_check_refuses_a_foreign_responder() {
        let token = "app-token-0123456789";
        // another program took the port: it answers /health (and anything) with 200, but cannot prove the token
        let foreign = responder(|_| (200, r#"{"ok":true,"proof":"00"}"#.into()));
        assert_eq!(wait_healthy(&foreign, token, Duration::from_secs(5), || true), Health::Foreign);
        let plain = responder(|_| (200, r#"{"ok":true}"#.into()));
        assert_eq!(wait_healthy(&plain, token, Duration::from_secs(5), || true), Health::Foreign);
        let not_found = responder(|_| (404, r#"{"detail":"Not found"}"#.into()));
        assert_eq!(wait_healthy(&not_found, token, Duration::from_secs(5), || true), Health::Foreign);
        // one that knows another token, or replays an old proof, is foreign too
        let other = responder(|n| (200, format!(r#"{{"proof":"{}"}}"#, expected_proof("other-token-012345678", n))));
        assert_eq!(wait_healthy(&other, token, Duration::from_secs(5), || true), Health::Foreign);
        let replay = expected_proof(token, "00112233445566778899aabbccddeeff");
        let replayer = responder(move |_| (200, format!(r#"{{"proof":"{replay}"}}"#)));
        assert_eq!(wait_healthy(&replayer, token, Duration::from_secs(5), || true), Health::Foreign);
        // the own Docs proves it
        let ours = responder(move |n| (200, format!(r#"{{"ok":true,"proof":"{}"}}"#, expected_proof("app-token-0123456789", n))));
        assert_eq!(wait_healthy(&ours, token, Duration::from_secs(5), || true), Health::Ours);
        // … but not when the app's own child has ended meanwhile (someone else may answer for it)
        assert_eq!(wait_healthy(&ours, token, Duration::from_secs(5), || false), Health::Gone);
    }

    #[cfg(unix)]
    #[test]
    fn data_folder_only_for_the_os_user() {
        use std::os::unix::fs::PermissionsExt;
        let d = std::env::temp_dir().join(format!("docs-ls-{}", crate::config::random_hex(6)));
        fs::create_dir_all(d.join("files")).unwrap();
        fs::write(d.join("docs.sqlite3"), b"x").unwrap();
        fs::write(d.join("secret.key"), b"k").unwrap();
        for p in [&d, &d.join("files")] {
            fs::set_permissions(p, fs::Permissions::from_mode(0o755)).unwrap();
        }
        fs::set_permissions(d.join("docs.sqlite3"), fs::Permissions::from_mode(0o644)).unwrap();
        secure_data(&d).unwrap(); // an installation from before: tightened at start
        let mode = |p: &Path| fs::metadata(p).unwrap().permissions().mode() & 0o777;
        assert_eq!(mode(&d), 0o700);
        assert_eq!(mode(&d.join("files")), 0o700);
        assert_eq!(mode(&d.join("docs.sqlite3")), 0o600);
        assert_eq!(mode(&d.join("secret.key")), 0o600);
        fs::remove_dir_all(d).unwrap();
    }

    #[cfg(unix)]
    #[test]
    fn the_child_gets_umask_077_and_the_handed_over_socket() {
        use std::os::unix::fs::PermissionsExt;
        use std::os::unix::io::AsRawFd;
        // a stand-in for the bundled Python: reports its umask and whether the socket it was given is open
        let root = std::env::temp_dir().join(format!("docs-root-{}", crate::config::random_hex(6)));
        fs::create_dir_all(root.join("python/bin")).unwrap();
        let py = root.join("python/bin/python3");
        fs::write(&py, "#!/bin/sh\nd=$(dirname \"$0\")\nfd=\"\"\nwhile [ $# -gt 0 ]; do [ \"$1\" = --fd ] && fd=$2; shift; done\n{ umask; [ -e /dev/fd/$fd ] && echo open; } > \"$d/out\"\n").unwrap();
        fs::set_permissions(&py, fs::Permissions::from_mode(0o755)).unwrap();
        let spec = Spec { root: root.clone(), data: root.join("data"), port: 1, token: "t".into(), ai_token: "a".into(), render_url: None };
        let l = TcpListener::bind(("127.0.0.1", 0)).unwrap();
        let status = command(&spec, Some(l.as_raw_fd()), None).status().unwrap();
        assert!(status.success());
        let out = fs::read_to_string(root.join("python/bin/out")).unwrap();
        assert!(out.contains("0077"), "{out}");
        assert!(out.contains("open"), "{out}");
        fs::remove_dir_all(root).unwrap();
    }

    #[cfg(unix)]
    #[test]
    fn lock_file_finds_and_ends_a_left_over_docs() {
        use std::os::unix::io::AsRawFd;
        use std::os::unix::process::CommandExt;
        let d = std::env::temp_dir().join(format!("docs-lock-{}", crate::config::random_hex(6)));
        let mut first = lock::try_lock(&d).unwrap().expect("free at first");
        assert!(lock::try_lock(&d).unwrap().is_none(), "held: nobody else gets it");
        // a "Docs" left over from a crashed app: a child that inherited the lock, in its own process group
        let fd = first.as_raw_fd();
        let mut c = Command::new("sleep");
        c.arg("60").process_group(0);
        unsafe {
            c.pre_exec(move || {
                let flags = libc::fcntl(fd, libc::F_GETFD);
                libc::fcntl(fd, libc::F_SETFD, flags & !libc::FD_CLOEXEC);
                Ok(())
            });
        }
        let mut orphan = c.spawn().unwrap();
        lock::write_pid(&mut first, orphan.id());
        drop(first); // the app crashed: only the orphan holds the lock now
        assert!(lock::try_lock(&d).unwrap().is_none());
        assert_eq!(lock::holder(&d), Some(orphan.id()));
        // something that is not this app's Docs is never ended
        assert!(lock::acquire(&d, |_| false).is_err());
        assert!(matches!(orphan.try_wait(), Ok(None)));
        // the own orphan is ended, then the lock is ours
        let pid = orphan.id();
        let got = lock::acquire(&d, |p| p == pid);
        assert!(got.is_ok(), "{:?}", got.err());
        let status = orphan.wait().unwrap();
        assert!(!status.success());
        assert!(!lock::is_docs(std::process::id())); // the test runner is no Docs
        drop(got);
        fs::remove_dir_all(d).unwrap();
    }
}
