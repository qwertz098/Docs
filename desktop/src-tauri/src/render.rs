//! HTML → PDF for the own Docs ("Only this computer", owner 2026-12-14): the app offers its local Docs the part of
//! Gotenberg 8's API that Docs uses, on 127.0.0.1, and renders with the operating system's web view (render_view.rs).
//! Office files stay with text: the LibreOffice route answers 404, like a Gotenberg without that module.
//!
//! - `GET|HEAD /health` → `{"status":"up"}` (no sign-in, like Gotenberg).
//! - `POST /forms/chromium/convert/html` (multipart): the page as the file `index.html`, further files (images, style
//!   sheets) next to it; the fields paperWidth, paperHeight, marginTop/Bottom/Left/Right (inches, or with a unit: in,
//!   mm, cm, pt, px, pc), landscape, printBackground, scale. Other Gotenberg fields (skipNetworkIdleEvent, waitDelay,
//!   emulatedMediaType, …) are accepted and ignored: no script runs, nothing is loaded from elsewhere. Answer:
//!   `application/pdf`.
//!
//! Security: a random port and a secret per start of the local Docs, which gets the address with the secret in it
//! (`DOCS_RENDER_URL=http://docs:<secret>@127.0.0.1:<port>`; HTTP basic auth like Gotenberg's
//! `--api-enable-basic-auth`). Every route but /health needs it. Limits: 20 MB per request, 30 seconds per page, one
//! page at a time, a few connections at once. Without a Docs in local mode there is no such server.

use std::io::{BufRead, BufReader, Read, Write};
use std::net::{SocketAddr, TcpListener, TcpStream};
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
use std::sync::{Arc, Mutex};
use std::thread;
use std::time::{Duration, Instant};

/// The largest request (all files and fields together).
pub const MAX_BODY: usize = 20 * 1024 * 1024;
/// Time for one page (Gotenberg's default `--api-timeout`).
pub const TIMEOUT: Duration = Duration::from_secs(30);
/// The user name in the address (the secret is the password).
pub const USER: &str = "docs";
const MAX_HEAD: usize = 32 * 1024;
const MAX_CONNECTIONS: usize = 8;
/// Time to receive a whole request (a slow sender does not hold a connection for ever).
const READ_LIMIT: Duration = Duration::from_secs(60);

/// Lengths in inches (like Gotenberg).
#[derive(Clone, Debug, PartialEq)]
pub struct PdfOptions {
    pub paper_width: f64,
    pub paper_height: f64,
    pub margin_top: f64,
    pub margin_bottom: f64,
    pub margin_left: f64,
    pub margin_right: f64,
    pub landscape: bool,
    pub print_background: bool,
    pub scale: f64,
}

impl Default for PdfOptions {
    /// Gotenberg's defaults, but A4 instead of Letter.
    fn default() -> Self {
        PdfOptions {
            paper_width: 210.0 / 25.4,
            paper_height: 297.0 / 25.4,
            margin_top: 0.39,
            margin_bottom: 0.39,
            margin_left: 0.39,
            margin_right: 0.39,
            landscape: false,
            print_background: false,
            scale: 1.0,
        }
    }
}

/// One page to render: `index.html` and the files next to it.
#[derive(Debug, Default)]
pub struct Job {
    pub files: Vec<(String, Vec<u8>)>,
    pub options: PdfOptions,
}

impl Job {
    pub fn file(&self, name: &str) -> Option<&[u8]> {
        self.files.iter().rev().find(|(n, _)| n == name).map(|(_, b)| b.as_slice())
    }
}

#[derive(Debug, PartialEq)]
pub enum RenderError {
    /// Not done within the time.
    Timeout,
    Failed(String),
}

pub type Renderer = Arc<dyn Fn(Job) -> Result<Vec<u8>, RenderError> + Send + Sync>;

/// The running server; ends when dropped.
pub struct RenderServer {
    url: String,
    addr: SocketAddr,
    stop: Arc<AtomicBool>,
}

struct Ctx {
    auth: String,
    renderer: Renderer,
    /// One page at a time.
    one: Mutex<()>,
    active: AtomicUsize,
}

impl RenderServer {
    /// Starts on a free port of 127.0.0.1 with a new secret.
    pub fn start(renderer: Renderer) -> std::io::Result<RenderServer> {
        let secret = crate::config::random_hex(24);
        Self::start_with(renderer, &secret)
    }

    fn start_with(renderer: Renderer, secret: &str) -> std::io::Result<RenderServer> {
        let listener = TcpListener::bind(("127.0.0.1", 0))?;
        let addr = listener.local_addr()?;
        let stop = Arc::new(AtomicBool::new(false));
        let ctx = Arc::new(Ctx {
            auth: format!("Basic {}", base64(format!("{USER}:{secret}").as_bytes())),
            renderer,
            one: Mutex::new(()),
            active: AtomicUsize::new(0),
        });
        let halt = stop.clone();
        thread::Builder::new().name("render-http".into()).spawn(move || {
            for stream in listener.incoming() {
                if halt.load(Ordering::SeqCst) {
                    break;
                }
                let Ok(mut stream) = stream else { continue };
                if ctx.active.fetch_add(1, Ordering::SeqCst) >= MAX_CONNECTIONS {
                    ctx.active.fetch_sub(1, Ordering::SeqCst);
                    let _ = stream.set_write_timeout(Some(Duration::from_secs(2)));
                    let _ = respond(&mut stream, 503, "text/plain", &[], b"Too many requests", false);
                    continue;
                }
                let c = ctx.clone();
                let spawned = thread::Builder::new().name("render-conn".into()).spawn(move || {
                    handle(stream, &c);
                    c.active.fetch_sub(1, Ordering::SeqCst);
                });
                if spawned.is_err() {
                    ctx.active.fetch_sub(1, Ordering::SeqCst);
                }
            }
        })?;
        Ok(RenderServer { url: format!("http://{USER}:{secret}@127.0.0.1:{}", addr.port()), addr, stop })
    }

    /// The address for Docs, with the secret (`DOCS_RENDER_URL`).
    pub fn url(&self) -> &str {
        &self.url
    }
}

impl Drop for RenderServer {
    fn drop(&mut self) {
        self.stop.store(true, Ordering::SeqCst);
        // wakes the accepting thread, which then ends
        let _ = TcpStream::connect_timeout(&self.addr, Duration::from_secs(1));
    }
}

// --- HTTP --------------------------------------------------------------------------------------------------------------

struct Request {
    method: String,
    path: String,
    headers: Vec<(String, String)>,
}

impl Request {
    fn header(&self, name: &str) -> Option<&str> {
        self.headers.iter().find(|(k, _)| k.eq_ignore_ascii_case(name)).map(|(_, v)| v.as_str())
    }
}

/// An answer that ends the request early (status, text).
type Reject = (u16, &'static str);

fn handle(stream: TcpStream, ctx: &Ctx) {
    let _ = stream.set_read_timeout(Some(Duration::from_secs(10)));
    let _ = stream.set_write_timeout(Some(Duration::from_secs(30)));
    let Ok(mut out) = stream.try_clone() else { return };
    let until = Instant::now() + READ_LIMIT;
    let mut reader = BufReader::new(stream);
    let (status, ctype, body, head_only): (u16, &str, Vec<u8>, bool) = match serve(&mut reader, &mut out, ctx, until) {
        Ok(Reply { ctype, body, head_only }) => (200, ctype, body, head_only),
        Err((status, text)) => (status, "text/plain; charset=utf-8", text.as_bytes().to_vec(), false),
    };
    let extra: &[(&str, &str)] = if status == 401 { &[("WWW-Authenticate", "Basic realm=\"Docs desktop\"")] } else { &[] };
    let _ = respond(&mut out, status, ctype, extra, &body, head_only);
    // a request refused before its body was read: take in what is still coming for a moment, so that closing does not
    // reset the connection before the client has read the answer
    let _ = out.shutdown(std::net::Shutdown::Write);
    let _ = out.set_read_timeout(Some(Duration::from_millis(500)));
    let mut sink = [0u8; 16 * 1024];
    let stop = Instant::now() + Duration::from_secs(2);
    while Instant::now() < stop && matches!(reader.read(&mut sink), Ok(n) if n > 0) {}
}

struct Reply {
    ctype: &'static str,
    body: Vec<u8>,
    head_only: bool,
}

fn serve(reader: &mut impl BufRead, out: &mut impl Write, ctx: &Ctx, until: Instant) -> Result<Reply, Reject> {
    let req = read_head(reader)?;
    if req.path == "/health" {
        return match req.method.as_str() {
            "GET" | "HEAD" => {
                Ok(Reply { ctype: "application/json", body: br#"{"status":"up"}"#.to_vec(), head_only: req.method == "HEAD" })
            }
            _ => Err((405, "Method Not Allowed")),
        };
    }
    if !same(req.header("authorization").unwrap_or("").trim(), &ctx.auth) {
        return Err((401, "Unauthorized"));
    }
    if req.path != "/forms/chromium/convert/html" {
        // the LibreOffice route and everything else: not here (Docs keeps the text of Office files)
        return Err((404, "Not Found"));
    }
    if req.method != "POST" {
        return Err((405, "Method Not Allowed"));
    }
    if req.header("expect").is_some_and(|e| e.eq_ignore_ascii_case("100-continue")) {
        let _ = out.write_all(b"HTTP/1.1 100 Continue\r\n\r\n").and_then(|_| out.flush());
    }
    let body = read_body(reader, &req, until)?;
    let ctype = req.header("content-type").unwrap_or("");
    let form = parse_multipart(ctype, &body).map_err(|_| (400, "Invalid form data: a multipart/form-data body is expected"))?;
    drop(body);
    let job = job_from(form)?;
    let _one = ctx.one.lock().unwrap_or_else(|e| e.into_inner());
    match (ctx.renderer)(job) {
        Ok(pdf) => Ok(Reply { ctype: "application/pdf", body: pdf, head_only: false }),
        Err(RenderError::Timeout) => Err((503, "Timeout: the page was not rendered in time")),
        Err(RenderError::Failed(e)) => {
            eprintln!("render: {e}");
            Err((500, "The page could not be rendered"))
        }
    }
}

fn read_line(reader: &mut impl BufRead, budget: &mut usize) -> Result<String, Reject> {
    let mut line = Vec::new();
    let n = reader.by_ref().take(*budget as u64 + 1).read_until(b'\n', &mut line).map_err(|_| (400, "Bad Request"))?;
    if n == 0 {
        return Err((400, "Bad Request"));
    }
    if n > *budget {
        return Err((431, "Request Header Fields Too Large"));
    }
    *budget -= n;
    let s = String::from_utf8(line).map_err(|_| (400, "Bad Request"))?;
    Ok(s.trim_end_matches(['\r', '\n']).to_string())
}

fn read_head(reader: &mut impl BufRead) -> Result<Request, Reject> {
    let mut budget = MAX_HEAD;
    let first = read_line(reader, &mut budget)?;
    let mut parts = first.split(' ');
    let (Some(method), Some(target), Some(version)) = (parts.next(), parts.next(), parts.next()) else {
        return Err((400, "Bad Request"));
    };
    if !version.starts_with("HTTP/1.") {
        return Err((505, "HTTP Version Not Supported"));
    }
    let path = target.split(['?', '#']).next().unwrap_or("").to_string();
    let mut headers = Vec::new();
    loop {
        let line = read_line(reader, &mut budget)?;
        if line.is_empty() {
            break;
        }
        let (k, v) = line.split_once(':').ok_or((400, "Bad Request"))?;
        headers.push((k.trim().to_string(), v.trim().to_string()));
    }
    Ok(Request { method: method.to_string(), path, headers })
}

fn read_body(reader: &mut impl BufRead, req: &Request, until: Instant) -> Result<Vec<u8>, Reject> {
    let chunked = req.header("transfer-encoding").is_some_and(|t| t.to_ascii_lowercase().contains("chunked"));
    let mut body = Vec::new();
    if chunked {
        let mut budget = MAX_HEAD;
        loop {
            let line = read_line(reader, &mut budget)?;
            let size = usize::from_str_radix(line.split(';').next().unwrap_or("").trim(), 16).map_err(|_| (400, "Bad Request"))?;
            if size == 0 {
                // trailers until the empty line
                while !read_line(reader, &mut budget)?.is_empty() {}
                break;
            }
            if body.len() + size > MAX_BODY {
                return Err((413, "Request Entity Too Large"));
            }
            read_exact(reader, &mut body, size, until)?;
            let mut crlf = [0u8; 2];
            reader.read_exact(&mut crlf).map_err(|_| (400, "Bad Request"))?;
            budget = MAX_HEAD;
        }
        return Ok(body);
    }
    let len: usize = match req.header("content-length") {
        Some(v) => v.trim().parse().map_err(|_| (400, "Bad Request"))?,
        None => return Err((411, "Length Required")),
    };
    if len > MAX_BODY {
        return Err((413, "Request Entity Too Large"));
    }
    read_exact(reader, &mut body, len, until)?;
    Ok(body)
}

fn read_exact(reader: &mut impl Read, body: &mut Vec<u8>, mut n: usize, until: Instant) -> Result<(), Reject> {
    let mut buf = [0u8; 64 * 1024];
    while n > 0 {
        if Instant::now() > until {
            return Err((408, "Request Timeout"));
        }
        let want = n.min(buf.len());
        let got = reader.read(&mut buf[..want]).map_err(|_| (408, "Request Timeout"))?;
        if got == 0 {
            return Err((400, "Bad Request"));
        }
        body.extend_from_slice(&buf[..got]);
        n -= got;
    }
    Ok(())
}

fn reason(status: u16) -> &'static str {
    match status {
        200 => "OK",
        400 => "Bad Request",
        401 => "Unauthorized",
        404 => "Not Found",
        405 => "Method Not Allowed",
        408 => "Request Timeout",
        411 => "Length Required",
        413 => "Payload Too Large",
        431 => "Request Header Fields Too Large",
        500 => "Internal Server Error",
        503 => "Service Unavailable",
        505 => "HTTP Version Not Supported",
        _ => "Error",
    }
}

fn respond(out: &mut impl Write, status: u16, ctype: &str, extra: &[(&str, &str)], body: &[u8], head_only: bool) -> std::io::Result<()> {
    let mut head = format!(
        "HTTP/1.1 {status} {}\r\nContent-Type: {ctype}\r\nContent-Length: {}\r\nConnection: close\r\nCache-Control: no-store\r\n",
        reason(status),
        body.len()
    );
    if ctype == "application/pdf" {
        head.push_str("Content-Disposition: attachment; filename=\"index.pdf\"\r\n");
    }
    for (k, v) in extra {
        head.push_str(&format!("{k}: {v}\r\n"));
    }
    head.push_str("\r\n");
    out.write_all(head.as_bytes())?;
    if !head_only {
        out.write_all(body)?;
    }
    out.flush()
}

/// Equal in constant time (the secret).
fn same(a: &str, b: &str) -> bool {
    a.len() == b.len() && a.bytes().zip(b.bytes()).fold(0u8, |acc, (x, y)| acc | (x ^ y)) == 0
}

fn base64(data: &[u8]) -> String {
    const ABC: &[u8; 64] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    let mut s = String::with_capacity(data.len().div_ceil(3) * 4);
    for c in data.chunks(3) {
        let n = (c[0] as u32) << 16 | (*c.get(1).unwrap_or(&0) as u32) << 8 | *c.get(2).unwrap_or(&0) as u32;
        for (i, shift) in [18, 12, 6, 0].into_iter().enumerate() {
            s.push(if i <= c.len() { ABC[(n >> shift & 63) as usize] as char } else { '=' });
        }
    }
    s
}

// --- multipart/form-data -----------------------------------------------------------------------------------------------

#[derive(Debug, Default, PartialEq)]
pub struct Form {
    pub fields: Vec<(String, String)>,
    pub files: Vec<(String, Vec<u8>)>,
}

fn find(hay: &[u8], needle: &[u8], from: usize) -> Option<usize> {
    let first = *needle.first()?;
    let mut i = from;
    while i + needle.len() <= hay.len() {
        let off = hay[i..=hay.len() - needle.len()].iter().position(|b| *b == first)?;
        i += off;
        if hay[i..].starts_with(needle) {
            return Some(i);
        }
        i += 1;
    }
    None
}

/// A parameter of a header value (`name="x"`, `boundary=y`); `key` without `*` (no RFC 2231 forms).
fn param(value: &str, key: &str) -> Option<String> {
    let mut rest = value;
    while let Some(semi) = rest.find(';') {
        rest = rest[semi + 1..].trim_start();
        let Some((k, v)) = rest.split_once('=') else { continue };
        let v = v.trim_start();
        let (val, after) = if let Some(q) = v.strip_prefix('"') {
            // a quoted string: up to the closing quote, backslash escapes
            let mut out = String::new();
            let mut chars = q.char_indices();
            let mut end = q.len();
            while let Some((i, c)) = chars.next() {
                match c {
                    '\\' => {
                        if let Some((_, n)) = chars.next() {
                            out.push(n);
                        }
                    }
                    '"' => {
                        end = i + 1;
                        break;
                    }
                    _ => out.push(c),
                }
            }
            (out, &q[end.min(q.len())..])
        } else {
            let end = v.find(';').unwrap_or(v.len());
            (v[..end].trim().to_string(), &v[end..])
        };
        if k.trim().eq_ignore_ascii_case(key) {
            return Some(val);
        }
        rest = after;
    }
    None
}

pub fn parse_multipart(content_type: &str, body: &[u8]) -> Result<Form, String> {
    if !content_type.trim_start().to_ascii_lowercase().starts_with("multipart/form-data") {
        return Err("not multipart/form-data".into());
    }
    let boundary = param(content_type, "boundary").filter(|b| !b.is_empty() && b.len() <= 200).ok_or("no boundary")?;
    let delim = format!("--{boundary}").into_bytes();
    let next = format!("\r\n--{boundary}").into_bytes();
    let mut pos = find(body, &delim, 0).ok_or("no first boundary")? + delim.len();
    let mut form = Form::default();
    loop {
        if body[pos..].starts_with(b"--") {
            return Ok(form);
        }
        // optional whitespace after the boundary, then CRLF
        while body.get(pos).is_some_and(|b| *b == b' ' || *b == b'\t') {
            pos += 1;
        }
        if !body[pos..].starts_with(b"\r\n") {
            return Err("bad boundary line".into());
        }
        pos += 2;
        let head_end = find(body, b"\r\n\r\n", pos).ok_or("part without headers end")?;
        let head = std::str::from_utf8(&body[pos..head_end]).map_err(|_| "part headers not UTF-8")?;
        let start = head_end + 4;
        let end = find(body, &next, start).ok_or("part without end")?;
        let content = &body[start..end];
        let disposition = head
            .split("\r\n")
            .filter_map(|l| l.split_once(':'))
            .find(|(k, _)| k.trim().eq_ignore_ascii_case("content-disposition"))
            .map(|(_, v)| v.trim())
            .ok_or("part without Content-Disposition")?;
        let name = param(disposition, "name").unwrap_or_default();
        match param(disposition, "filename") {
            Some(filename) => {
                let base = filename.rsplit(['/', '\\']).next().unwrap_or("").to_string();
                if base.is_empty() || base == "." || base == ".." || base.chars().any(|c| c.is_control()) {
                    return Err(format!("bad file name {filename:?}"));
                }
                form.files.push((base, content.to_vec()));
            }
            None => form.fields.push((name, String::from_utf8_lossy(content).into_owned())),
        }
        pos = end + next.len();
    }
}

// --- the form → a job --------------------------------------------------------------------------------------------------

/// A length in inches: a number (inches) or a number with a unit (in, mm, cm, pt, px, pc), like Gotenberg.
pub fn length(v: &str) -> Option<f64> {
    let v = v.trim().to_ascii_lowercase();
    let split = v.find(|c: char| c.is_ascii_alphabetic()).unwrap_or(v.len());
    let (num, unit) = v.split_at(split);
    let n: f64 = num.trim().parse().ok()?;
    let factor = match unit.trim() {
        "" | "in" => 1.0,
        "mm" => 1.0 / 25.4,
        "cm" => 1.0 / 2.54,
        "pt" => 1.0 / 72.0,
        "px" => 1.0 / 96.0,
        "pc" => 1.0 / 6.0,
        _ => return None,
    };
    let inches = n * factor;
    (inches.is_finite() && inches >= 0.0).then_some(inches)
}

/// Booleans as Go's strconv.ParseBool reads them.
fn boolean(v: &str) -> Option<bool> {
    match v.trim() {
        "1" | "t" | "T" | "true" | "TRUE" | "True" => Some(true),
        "0" | "f" | "F" | "false" | "FALSE" | "False" => Some(false),
        _ => None,
    }
}

pub fn job_from(form: Form) -> Result<Job, Reject> {
    if !form.files.iter().any(|(n, _)| n == "index.html") {
        return Err((400, "Invalid form data: no form file found for extensions: [.html] (index.html is required)"));
    }
    let mut o = PdfOptions::default();
    for (k, v) in &form.fields {
        if v.trim().is_empty() {
            continue;
        }
        let len = || length(v).ok_or((400, "Invalid form data: a length is not valid"));
        let flag = || boolean(v).ok_or((400, "Invalid form data: a boolean is not valid"));
        match k.as_str() {
            "paperWidth" => o.paper_width = len()?,
            "paperHeight" => o.paper_height = len()?,
            "marginTop" => o.margin_top = len()?,
            "marginBottom" => o.margin_bottom = len()?,
            "marginLeft" => o.margin_left = len()?,
            "marginRight" => o.margin_right = len()?,
            "landscape" => o.landscape = flag()?,
            "printBackground" => o.print_background = flag()?,
            "scale" => {
                o.scale = v
                    .trim()
                    .parse::<f64>()
                    .ok()
                    .filter(|s| (0.1..=2.0).contains(s))
                    .ok_or((400, "Invalid form data: scale must be between 0.1 and 2.0"))?
            }
            _ => {} // other Gotenberg fields: nothing to do here
        }
    }
    if o.paper_width < 1.0 || o.paper_height < 1.0 || o.paper_width > 200.0 || o.paper_height > 200.0 {
        return Err((400, "Invalid form data: the paper size is not valid"));
    }
    if o.margin_left + o.margin_right >= o.paper_width || o.margin_top + o.margin_bottom >= o.paper_height {
        return Err((400, "Invalid form data: the margins are larger than the paper"));
    }
    Ok(Job { files: form.files, options: o })
}

#[cfg(test)]
mod tests {
    use super::*;

    const SECRET: &str = "s3cret-for-tests";

    fn multipart(boundary: &str, fields: &[(&str, &str)], files: &[(&str, &[u8])]) -> Vec<u8> {
        let mut b = Vec::new();
        for (k, v) in fields {
            b.extend(format!("--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n").as_bytes());
        }
        for (name, data) in files {
            b.extend(
                format!(
                    "--{boundary}\r\nContent-Disposition: form-data; name=\"files\"; filename=\"{name}\"\r\nContent-Type: text/html\r\n\r\n"
                )
                .as_bytes(),
            );
            b.extend(*data);
            b.extend(b"\r\n");
        }
        b.extend(format!("--{boundary}--\r\n").as_bytes());
        b
    }

    /// A server whose "renderer" records the job and answers a fake PDF.
    fn server(answer: Result<(), RenderError>) -> (RenderServer, Arc<Mutex<Vec<Job>>>) {
        let seen = Arc::new(Mutex::new(Vec::new()));
        let s = seen.clone();
        let answer = Arc::new(Mutex::new(Some(answer)));
        let r: Renderer = Arc::new(move |job: Job| {
            s.lock().unwrap().push(job);
            match answer.lock().unwrap().take().unwrap_or(Ok(())) {
                Ok(()) => Ok(b"%PDF-1.7 fake".to_vec()),
                Err(e) => Err(e),
            }
        });
        (RenderServer::start_with(r, SECRET).unwrap(), seen)
    }

    fn port(s: &RenderServer) -> u16 {
        s.addr.port()
    }

    /// A raw request; the answer's status and body.
    fn raw(port: u16, request: &[u8]) -> (u16, Vec<u8>) {
        let mut c = TcpStream::connect(("127.0.0.1", port)).unwrap();
        c.set_read_timeout(Some(Duration::from_secs(20))).unwrap();
        let _ = c.write_all(request);
        let mut out = Vec::new();
        let _ = c.read_to_end(&mut out);
        let text = String::from_utf8_lossy(&out);
        let status = text.split(' ').nth(1).and_then(|s| s.parse().ok()).unwrap_or(0);
        let body = find(&out, b"\r\n\r\n", 0).map(|i| out[i + 4..].to_vec()).unwrap_or_default();
        (status, body)
    }

    fn auth() -> String {
        format!("Basic {}", base64(format!("{USER}:{SECRET}").as_bytes()))
    }

    fn post(port: u16, path: &str, auth: &str, body: &[u8]) -> (u16, Vec<u8>) {
        let mut req = format!(
            "POST {path} HTTP/1.1\r\nHost: 127.0.0.1\r\nAuthorization: {auth}\r\nContent-Type: multipart/form-data; boundary=XyZ\r\nContent-Length: {}\r\n\r\n",
            body.len()
        )
        .into_bytes();
        req.extend(body);
        raw(port, &req)
    }

    #[test]
    fn base64_matches_rfc_4648() {
        for (i, o) in
            [("", ""), ("f", "Zg=="), ("fo", "Zm8="), ("foo", "Zm9v"), ("foob", "Zm9vYg=="), ("fooba", "Zm9vYmE="), ("foobar", "Zm9vYmFy")]
        {
            assert_eq!(base64(i.as_bytes()), o);
        }
    }

    #[test]
    fn health_needs_no_secret_like_gotenberg() {
        let (s, _) = server(Ok(()));
        let (status, body) = raw(port(&s), b"GET /health HTTP/1.1\r\nHost: x\r\n\r\n");
        assert_eq!(status, 200);
        assert_eq!(serde_json::from_slice::<serde_json::Value>(&body).unwrap()["status"], "up");
        let (status, body) = raw(port(&s), b"HEAD /health HTTP/1.1\r\n\r\n");
        assert_eq!((status, body.len()), (200, 0));
        assert!(s.url().starts_with(&format!("http://docs:{SECRET}@127.0.0.1:")));
    }

    #[test]
    fn everything_else_needs_the_secret() {
        let (s, seen) = server(Ok(()));
        let body = multipart("XyZ", &[], &[("index.html", b"<p>x</p>")]);
        let wrong = format!("Basic {}", base64(format!("{USER}:other").as_bytes()));
        for a in ["", "Bearer s3cret-for-tests", wrong.as_str()] {
            assert_eq!(post(port(&s), "/forms/chromium/convert/html", a, &body).0, 401, "{a}");
        }
        assert_eq!(post(port(&s), "/forms/libreoffice/convert", "", &body).0, 401);
        assert!(seen.lock().unwrap().is_empty());
    }

    #[test]
    fn renders_index_html_with_the_options() {
        let (s, seen) = server(Ok(()));
        let body = multipart(
            "XyZ",
            &[
                ("paperWidth", "210mm"),
                ("paperHeight", "11.7"),
                ("marginTop", "1cm"),
                ("marginLeft", "0"),
                ("printBackground", "true"),
                ("landscape", "false"),
                ("skipNetworkIdleEvent", "true"),
                ("scale", "0.9"),
            ],
            &[("index.html", b"<h1>Hallo</h1>"), ("logo.png", b"\x89PNG")],
        );
        let (status, pdf) = post(port(&s), "/forms/chromium/convert/html", &auth(), &body);
        assert_eq!(status, 200);
        assert_eq!(pdf, b"%PDF-1.7 fake");
        let jobs = seen.lock().unwrap();
        let o = &jobs[0].options;
        assert!((o.paper_width - 210.0 / 25.4).abs() < 1e-9 && o.paper_height == 11.7);
        assert!((o.margin_top - 1.0 / 2.54).abs() < 1e-9 && o.margin_left == 0.0 && o.margin_bottom == 0.39);
        assert!(o.print_background && !o.landscape && o.scale == 0.9);
        assert_eq!(jobs[0].file("index.html"), Some(&b"<h1>Hallo</h1>"[..]));
        assert_eq!(jobs[0].file("logo.png"), Some(&b"\x89PNG"[..]));
    }

    #[test]
    fn libre_office_and_unknown_routes_are_not_here() {
        let (s, _) = server(Ok(()));
        let body = multipart("XyZ", &[], &[("a.docx", b"PK")]);
        assert_eq!(post(port(&s), "/forms/libreoffice/convert", &auth(), &body).0, 404);
        assert_eq!(post(port(&s), "/forms/chromium/convert/url", &auth(), &body).0, 404);
        let get = format!("GET /forms/chromium/convert/html HTTP/1.1\r\nAuthorization: {}\r\n\r\n", auth());
        assert_eq!(raw(port(&s), get.as_bytes()).0, 405);
    }

    #[test]
    fn bad_forms_are_refused() {
        let (s, seen) = server(Ok(()));
        let p = port(&s);
        let path = "/forms/chromium/convert/html";
        // no index.html
        assert_eq!(post(p, path, &auth(), &multipart("XyZ", &[], &[("page.html", b"x")])).0, 400);
        // not multipart
        assert_eq!(post(p, path, &auth(), b"<html>").0, 400);
        // bad values
        for (k, v) in [("paperWidth", "wide"), ("marginTop", "-1"), ("landscape", "yes"), ("scale", "5"), ("paperWidth", "3furlong")] {
            assert_eq!(post(p, path, &auth(), &multipart("XyZ", &[(k, v)], &[("index.html", b"x")])).0, 400, "{k}={v}");
        }
        assert!(seen.lock().unwrap().is_empty());
    }

    #[test]
    fn too_large_requests_are_refused_before_reading() {
        let (s, seen) = server(Ok(()));
        let req = format!(
            "POST /forms/chromium/convert/html HTTP/1.1\r\nAuthorization: {}\r\nContent-Type: multipart/form-data; boundary=XyZ\r\nContent-Length: {}\r\n\r\n",
            auth(),
            MAX_BODY + 1
        );
        assert_eq!(raw(port(&s), req.as_bytes()).0, 413);
        // no length at all
        let req = format!("POST /forms/chromium/convert/html HTTP/1.1\r\nAuthorization: {}\r\n\r\n", auth());
        assert_eq!(raw(port(&s), req.as_bytes()).0, 411);
        // a head without end
        let mut big = b"GET /health HTTP/1.1\r\nX: ".to_vec();
        big.extend(vec![b'a'; MAX_HEAD + 10]);
        assert_eq!(raw(port(&s), &big).0, 431);
        assert!(seen.lock().unwrap().is_empty());
    }

    #[test]
    fn chunked_bodies_and_expect_continue() {
        let (s, seen) = server(Ok(()));
        let body = multipart("XyZ", &[("printBackground", "1")], &[("index.html", b"<p>chunked</p>")]);
        let (a, b) = body.split_at(10);
        let mut req = format!(
            "POST /forms/chromium/convert/html HTTP/1.1\r\nAuthorization: {}\r\nContent-Type: multipart/form-data; boundary=\"XyZ\"\r\nTransfer-Encoding: chunked\r\nExpect: 100-continue\r\n\r\n",
            auth()
        )
        .into_bytes();
        for c in [a, b] {
            req.extend(format!("{:x}\r\n", c.len()).as_bytes());
            req.extend(c);
            req.extend(b"\r\n");
        }
        req.extend(b"0\r\n\r\n");
        let mut c = TcpStream::connect(("127.0.0.1", port(&s))).unwrap();
        c.write_all(&req).unwrap();
        let mut out = String::new();
        c.read_to_string(&mut out).unwrap();
        assert!(out.starts_with("HTTP/1.1 100 Continue\r\n\r\nHTTP/1.1 200 OK"), "{out}");
        assert!(out.contains("Content-Type: application/pdf"));
        assert_eq!(seen.lock().unwrap()[0].file("index.html"), Some(&b"<p>chunked</p>"[..]));
    }

    #[test]
    fn render_errors_become_5xx() {
        let body = multipart("XyZ", &[], &[("index.html", b"x")]);
        let (s, _) = server(Err(RenderError::Timeout));
        assert_eq!(post(port(&s), "/forms/chromium/convert/html", &auth(), &body).0, 503);
        let (s, _) = server(Err(RenderError::Failed("no web view".into())));
        let (status, text) = post(port(&s), "/forms/chromium/convert/html", &auth(), &body);
        assert_eq!(status, 500);
        assert!(!String::from_utf8_lossy(&text).contains("web view"), "details stay in the app");
    }

    #[test]
    fn the_server_ends_when_dropped() {
        let (s, _) = server(Ok(()));
        let p = port(&s);
        drop(s);
        thread::sleep(Duration::from_millis(200));
        assert!(TcpStream::connect(("127.0.0.1", p)).is_err());
    }

    #[test]
    fn multipart_parsing() {
        let body = b"preamble\r\n--b\r\nContent-Disposition: form-data; name=\"a\"\r\n\r\n1\r\n--b\r\ncontent-disposition: form-data; name=\"files\"; filename=\"../x/in\\\"dex.html\"\r\n\r\n<p>\r\n-b</p>\r\n--b--\r\n";
        let f = parse_multipart("multipart/form-data; boundary=b", body).unwrap();
        assert_eq!(f.fields, vec![("a".to_string(), "1".to_string())]);
        assert_eq!(f.files, vec![("in\"dex.html".to_string(), b"<p>\r\n-b</p>".to_vec())]);
        assert!(parse_multipart("text/plain", body).is_err());
        assert!(parse_multipart("multipart/form-data", body).is_err());
        assert!(
            parse_multipart("multipart/form-data; boundary=b", b"--b\r\nContent-Disposition: form-data; name=\"a\"\r\n\r\nno end").is_err()
        );
        let bad = b"--b\r\nContent-Disposition: form-data; name=\"files\"; filename=\"..\"\r\n\r\nx\r\n--b--";
        assert!(parse_multipart("multipart/form-data; boundary=b", bad).is_err());
    }

    #[test]
    fn lengths_like_gotenberg() {
        let near = |v: &str, want: f64| length(v).is_some_and(|l| (l - want).abs() < 1e-9);
        assert!(near("8.5", 8.5));
        for one in ["1in", "25.4mm", "2.54 cm", "72pt", "96px", "6pc", "1 IN"] {
            assert!(near(one, 1.0), "{one}");
        }
        for bad in ["-1", "1km", "NaN", "inf", "", "mm"] {
            assert_eq!(length(bad), None, "{bad}");
        }
    }
}
