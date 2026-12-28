//! The Docs routes the desktop app uses (backend api_devices.py): who the token belongs to, fetching the token once
//! after the person approved the pairing, uploading into the person's own space (a changed file of a watched folder as
//! a new version), which checksums Docs holds already, and disconnecting.

use serde::Deserialize;
use std::collections::HashMap;
use std::path::Path;
use std::sync::Mutex;
use std::time::{Duration, Instant};

#[derive(Debug, Clone, PartialEq)]
pub enum Outcome {
    /// Stored as a new document or a new version (or held in Docs' quarantine: Docs has it); the document's id when
    /// Docs said it.
    Stored(Option<String>),
    /// Docs has the same file already: counts as sent; the document that holds it, when Docs said it.
    Duplicate(Option<String>),
    /// Docs refused the file (type, size, virus …): it goes to "Docs-abgelehnt".
    Refused(String),
}

#[derive(Debug, Clone, PartialEq)]
pub enum Failure {
    /// No answer, or the server is unwell: try again later (the offline queue).
    Offline(String),
    /// The token was removed in Docs (or never given): the profile must be connected again.
    NotConnected,
    /// This one file cannot be read (locked, no permission, gone): skipped, the others go on (fourth review D3b).
    Unreadable(String),
}

#[derive(Deserialize)]
struct UploadBody {
    #[serde(default)]
    added: Vec<Added>,
    #[serde(default)]
    errors: Vec<UploadError>,
}

#[derive(Deserialize)]
struct Added {
    #[serde(default)]
    id: Option<String>,
}

#[derive(Deserialize)]
struct UploadError {
    #[serde(default)]
    message: String,
    #[serde(default)]
    status: Option<u16>,
    /// 409: the document that holds the file already (Docs from 0.2).
    #[serde(default)]
    document_id: Option<String>,
}

/// One file to send and what goes with it (backend given.py): fixed tags of the watched folder, its sub-folder names
/// (as tags, or by `levels` like the folder script), correspondent, document type, custom field values, and the
/// document a changed file becomes a new version of.
#[derive(Debug, Clone, Default, PartialEq)]
pub struct Upload {
    pub name: String,
    pub tags: Vec<String>,
    /// The file's sub-folder path below the watched folder ("Stadtwerke/2026"), sent with `levels`.
    pub folder: Option<String>,
    pub levels: Option<String>,
    pub correspondent: Option<String>,
    pub doctype: Option<String>,
    /// Name=Value
    pub fields: Vec<String>,
    pub version_of: Option<String>,
}

/// The error body Docs sends (`{"detail": …, "code"?: …}`; FastAPI's own 422 has a list as detail). Anything else –
/// a proxy's HTML page, an empty body – is not Docs speaking.
fn docs_error(body: &str) -> Option<String> {
    let v: serde_json::Value = serde_json::from_str(body).ok()?;
    let obj = v.as_object()?;
    match obj.get("detail") {
        Some(serde_json::Value::String(s)) => Some(s.clone()),
        Some(serde_json::Value::Array(a)) => {
            Some(a.iter().filter_map(|e| e.get("msg").and_then(|m| m.as_str())).collect::<Vec<_>>().join("; ").chars().take(200).collect())
        }
        _ => obj.get("code").and_then(|c| c.as_str()).map(String::from),
    }
}

/// What an answer of /device/upload means for the file. Only Docs itself refuses a file (413, 415, 422 with its JSON
/// error): a 404 or 421 of a misconfigured proxy, or any other answer, keeps the file waiting (fourth review D3a).
pub fn classify(status: u16, body: &str) -> Result<Outcome, Failure> {
    match status {
        200 => {
            let b: UploadBody = serde_json::from_str(body).map_err(|e| Failure::Offline(format!("unexpected answer: {e}")))?;
            if let Some(a) = b.added.into_iter().next() {
                return Ok(Outcome::Stored(a.id));
            }
            match b.errors.first() {
                Some(e) if e.status == Some(409) => Ok(Outcome::Duplicate(e.document_id.clone())),
                Some(e) if e.status == Some(202) => Ok(Outcome::Stored(None)),
                Some(e) => Ok(Outcome::Refused(e.message.clone())),
                None => Err(Failure::Offline("empty answer".into())),
            }
        }
        401 | 403 => Err(Failure::NotConnected),
        413 | 415 | 422 => match docs_error(body) {
            Some(why) => Ok(Outcome::Refused(if why.is_empty() { format!("HTTP {status}") } else { why })),
            None => Err(Failure::Offline(format!("HTTP {status} without an answer of Docs (a proxy in front?)"))),
        },
        400..=499 => Err(Failure::Offline(format!("HTTP {status}: is the address right (a proxy in front)?"))),
        _ => Err(Failure::Offline(format!("HTTP {status}"))),
    }
}

/// Time for one upload (D3d): never the whole queue in one limit, and a large file gets longer – at least 2 minutes,
/// plus one second per 128 KB (about 1 Mbit/s).
pub fn upload_timeout(len: u64) -> Duration {
    Duration::from_secs(120 + len / (128 * 1024))
}

#[derive(Deserialize, Debug, Clone)]
pub struct DeviceMe {
    pub login: String,
    pub name: String,
    pub device: Option<String>,
    pub space: String,
    pub version: String,
    /// The largest file Docs takes (MB); missing in Docs before 0.1.
    #[serde(default)]
    pub max_upload_mb: Option<u64>,
    /// The oldest app version this Docs works with (DOCS_DESKTOP_MIN_VERSION); missing: any.
    #[serde(default)]
    pub desktop_min_version: Option<String>,
    /// May read the archive (archive as a drive); missing in Docs before the drive.
    #[serde(default)]
    pub read: bool,
    /// The id of this connected app in Docs (asking for the read scope).
    #[serde(default)]
    pub device_id: Option<String>,
}

#[derive(Deserialize, Debug, Clone)]
pub struct Claimed {
    pub token: String,
    pub login: String,
}

pub enum Probe {
    /// Docs without sign-in: uploads need no token.
    Open(DeviceMe),
    /// Docs with sign-in: the app must be connected (paired) first.
    NeedsPairing,
}

pub struct Client {
    http: reqwest::blocking::Client,
    /// The upload limit per Docs (from /device/me), asked at most once an hour.
    limits: Mutex<HashMap<String, (Option<u64>, Instant)>>,
    /// The oldest app version each Docs expects (DOCS_DESKTOP_MIN_VERSION), from its last answer of /device/me.
    mins: Mutex<HashMap<String, Option<String>>>,
}

impl Client {
    pub fn new() -> Client {
        let http = reqwest::blocking::Client::builder()
            .user_agent(concat!("docs-desktop/", env!("CARGO_PKG_VERSION")))
            .connect_timeout(Duration::from_secs(10))
            .timeout(Duration::from_secs(60)) // short calls; an upload sets its own (upload_timeout)
            .build()
            .expect("HTTP client");
        Client { http, limits: Mutex::new(HashMap::new()), mins: Mutex::new(HashMap::new()) }
    }

    /// The largest file this Docs takes, in bytes (None: unknown, Docs checks anyway).
    fn limit(&self, server: &str, token: Option<&str>) -> Option<u64> {
        if let Some((v, at)) = self.limits.lock().unwrap().get(server)
            && at.elapsed() < Duration::from_secs(3600)
        {
            return *v;
        }
        let v = self.me(server, token).ok().and_then(|m| m.max_upload_mb).map(|mb| mb * 1024 * 1024);
        self.limits.lock().unwrap().insert(server.to_string(), (v, Instant::now()));
        v
    }

    fn remember(&self, server: &str, me: &DeviceMe) {
        self.mins.lock().unwrap().insert(server.to_string(), me.desktop_min_version.clone());
    }

    /// The oldest app version this Docs expects, as it said last (None: any, or not asked yet).
    pub fn min_version(&self, server: &str) -> Option<String> {
        self.mins.lock().unwrap().get(server).cloned().flatten()
    }

    fn url(server: &str, path: &str) -> String {
        format!("{}/api/v1/device/{path}", server.trim_end_matches('/'))
    }

    fn auth(req: reqwest::blocking::RequestBuilder, token: Option<&str>) -> reqwest::blocking::RequestBuilder {
        match token {
            Some(t) => req.bearer_auth(t),
            None => req,
        }
    }

    /// Is this a Docs at all, and does it need a pairing?
    pub fn probe(&self, server: &str) -> Result<Probe, String> {
        let r = self.http.get(Self::url(server, "me")).send().map_err(|e| e.to_string())?;
        match r.status().as_u16() {
            200 => {
                let me = r.json::<DeviceMe>().map_err(|e| e.to_string())?;
                self.remember(server, &me);
                Ok(Probe::Open(me))
            }
            401 => Ok(Probe::NeedsPairing),
            s => Err(format!("HTTP {s}: this does not look like Docs (0.1 or newer)")),
        }
    }

    pub fn me(&self, server: &str, token: Option<&str>) -> Result<DeviceMe, Failure> {
        let r = Self::auth(self.http.get(Self::url(server, "me")), token).send().map_err(|e| Failure::Offline(e.to_string()))?;
        match r.status().as_u16() {
            200 => {
                let me: DeviceMe = r.json().map_err(|e| Failure::Offline(e.to_string()))?;
                self.remember(server, &me);
                Ok(me)
            }
            401 | 403 => Err(Failure::NotConnected),
            s => Err(Failure::Offline(format!("HTTP {s}"))),
        }
    }

    /// The token, once the person approved (None: not yet).
    pub fn claim(&self, server: &str, secret: &str) -> Result<Option<Claimed>, Failure> {
        let r = self
            .http
            .post(Self::url(server, "claim"))
            .json(&serde_json::json!({ "secret": secret }))
            .send()
            .map_err(|e| Failure::Offline(e.to_string()))?;
        match r.status().as_u16() {
            200 => r.json().map(Some).map_err(|e| Failure::Offline(e.to_string())),
            404 => Ok(None),
            s => Err(Failure::Offline(format!("HTTP {s}"))),
        }
    }

    /// Ends the token in Docs (removing a profile, connecting again). Ok also when Docs has ended it already (401);
    /// an error means: try again later (the app keeps the token until then, fourth review).
    pub fn disconnect(&self, server: &str, token: &str) -> Result<(), Failure> {
        let r = self.http.post(Self::url(server, "disconnect")).bearer_auth(token).send().map_err(|e| Failure::Offline(e.to_string()))?;
        match r.status().as_u16() {
            200..=299 | 401 | 403 => Ok(()),
            s => Err(Failure::Offline(format!("HTTP {s}"))),
        }
    }

    /// Which of these checksums Docs holds among the documents the person can see (checksum → document id). A Docs
    /// before 0.2 has no such route: then nothing is known and Docs' own duplicate check answers at the upload.
    pub fn has_files(&self, server: &str, token: Option<&str>, hashes: &[String]) -> Result<HashMap<String, String>, Failure> {
        #[derive(Deserialize)]
        struct Known {
            #[serde(default)]
            known: HashMap<String, String>,
        }
        let mut out = HashMap::new();
        for chunk in hashes.chunks(HAS_FILES_CHUNK) {
            let r = Self::auth(self.http.post(Self::url(server, "has-files")), token)
                .json(&serde_json::json!({ "sha256": chunk }))
                .send()
                .map_err(|e| Failure::Offline(e.to_string()))?;
            match r.status().as_u16() {
                200 => out.extend(r.json::<Known>().map_err(|e| Failure::Offline(e.to_string()))?.known),
                401 | 403 => return Err(Failure::NotConnected),
                404 | 405 => return Ok(HashMap::new()),
                s => return Err(Failure::Offline(format!("HTTP {s}"))),
            }
        }
        Ok(out)
    }

    /// Streams the file (never the whole file in memory), after checking its size against Docs' limit (D3d).
    pub fn upload(&self, server: &str, token: Option<&str>, path: &Path, u: &Upload) -> Result<Outcome, Failure> {
        let name = u.name.as_str();
        let file = std::fs::File::open(path).map_err(|e| Failure::Unreadable(format!("cannot read the file: {e}")))?;
        let len = file.metadata().map_err(|e| Failure::Unreadable(format!("cannot read the file: {e}")))?.len();
        if let Some(max) = self.limit(server, token)
            && len > max
        {
            return Ok(Outcome::Refused(format!(
                "too large: {} MB, Docs takes at most {} MB",
                len.div_ceil(1024 * 1024),
                max / 1024 / 1024
            )));
        }
        let part = reqwest::blocking::multipart::Part::reader_with_length(file, len)
            .file_name(name.to_string())
            .mime_str(mime_of(name))
            .map_err(|e| Failure::Offline(e.to_string()))?;
        let form = form_of(u, reqwest::blocking::multipart::Form::new().part("files", part));
        let r = Self::auth(self.http.post(Self::url(server, "upload")), token)
            .timeout(upload_timeout(len))
            .multipart(form)
            .send()
            .map_err(|e| Failure::Offline(e.to_string()))?;
        let status = r.status().as_u16();
        let body = r.text().unwrap_or_default();
        classify(status, &body)
    }
}

/// Checksums per device.has_files request (the server takes at most 1000).
pub const HAS_FILES_CHUNK: usize = 500;

/// The form fields of an upload besides the file.
pub fn fields_of(u: &Upload) -> Vec<(&'static str, String)> {
    let mut out: Vec<(&'static str, String)> = u.tags.iter().map(|t| ("tags", t.clone())).collect();
    let one = [
        ("folder", &u.folder),
        ("levels", &u.levels),
        ("correspondent", &u.correspondent),
        ("doctype", &u.doctype),
        ("version_of", &u.version_of),
    ];
    out.extend(one.into_iter().filter_map(|(k, v)| v.as_ref().filter(|v| !v.trim().is_empty()).map(|v| (k, v.clone()))));
    out.extend(u.fields.iter().map(|f| ("field", f.clone())));
    out
}

fn form_of(u: &Upload, mut form: reqwest::blocking::multipart::Form) -> reqwest::blocking::multipart::Form {
    for (k, v) in fields_of(u) {
        form = form.text(k, v);
    }
    form
}

impl Default for Client {
    fn default() -> Self {
        Self::new()
    }
}

/// The type Docs is told; it checks the content itself anyway.
pub fn mime_of(name: &str) -> &'static str {
    let ext = name.rsplit('.').next().unwrap_or("").to_lowercase();
    match ext.as_str() {
        "pdf" => "application/pdf",
        "jpg" | "jpeg" => "image/jpeg",
        "png" => "image/png",
        "tif" | "tiff" => "image/tiff",
        "webp" => "image/webp",
        "txt" => "text/plain",
        "eml" => "message/rfc822",
        "docx" => "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "xlsx" => "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "odt" => "application/vnd.oasis.opendocument.text",
        _ => "application/octet-stream",
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn answers_of_docs() {
        assert_eq!(classify(200, r#"{"added":[{"id":"1"}],"errors":[]}"#), Ok(Outcome::Stored(Some("1".into()))));
        assert_eq!(classify(200, r#"{"added":[],"errors":[{"status":409,"message":"already"}]}"#), Ok(Outcome::Duplicate(None)));
        assert_eq!(
            classify(200, r#"{"added":[],"errors":[{"status":409,"message":"already","document_id":"d7"}]}"#),
            Ok(Outcome::Duplicate(Some("d7".into())))
        );
        assert_eq!(classify(200, r#"{"added":[],"errors":[{"status":202,"message":"quarantine"}]}"#), Ok(Outcome::Stored(None)));
        // a new version: the document in `added`, the version number besides
        assert_eq!(
            classify(200, r#"{"warnings":[],"errors":[],"version":2,"added":[{"id":"d7"}]}"#),
            Ok(Outcome::Stored(Some("d7".into())))
        );
        assert_eq!(classify(200, r#"{"added":[],"errors":[{"status":415,"message":"type"}]}"#), Ok(Outcome::Refused("type".into())));
        assert_eq!(classify(401, ""), Err(Failure::NotConnected));
        assert_eq!(classify(403, r#"{"detail":"x"}"#), Err(Failure::NotConnected));
        assert_eq!(classify(422, r#"{"detail":"bad"}"#), Ok(Outcome::Refused("bad".into())));
        assert!(matches!(classify(502, ""), Err(Failure::Offline(_))));
        assert!(matches!(classify(429, ""), Err(Failure::Offline(_))));
        assert!(matches!(classify(200, "<html>"), Err(Failure::Offline(_))));
    }

    #[test]
    fn only_docs_itself_refuses_a_file() {
        // Docs' own refusals (fourth review D3a): 413, 415, 422 with its JSON error
        assert_eq!(
            classify(413, r#"{"detail":"The file is larger than 100 MB.","code":"too_large"}"#),
            Ok(Outcome::Refused("The file is larger than 100 MB.".into()))
        );
        assert_eq!(classify(415, r#"{"detail":"Not accepted.","code":"type"}"#), Ok(Outcome::Refused("Not accepted.".into())));
        assert_eq!(
            classify(422, r#"{"detail":[{"loc":["body","files"],"msg":"Field required"}]}"#),
            Ok(Outcome::Refused("Field required".into()))
        );
        assert_eq!(classify(415, r#"{"code":"type"}"#), Ok(Outcome::Refused("type".into())));
        // a proxy in front, or a wrong address: the file keeps waiting, it is never moved to "Docs-abgelehnt"
        for (status, body) in [
            (404, r#"{"detail":"Not Found"}"#),
            (421, ""),
            (400, "<html>Bad request</html>"),
            (413, "<html><body>413 Request Entity Too Large</body></html>"),
            (415, ""),
            (422, "[1,2]"),
            (405, r#"{"detail":"Method Not Allowed"}"#),
            (409, r#"{"detail":"x"}"#),
        ] {
            assert!(matches!(classify(status, body), Err(Failure::Offline(_))), "{status} {body}");
        }
    }

    #[test]
    fn time_per_upload_grows_with_the_file() {
        assert_eq!(upload_timeout(0), Duration::from_secs(120));
        assert!(upload_timeout(1024 * 1024 * 1024) > Duration::from_secs(8000));
        // 1 GB never hits a fixed 300 s
    }

    #[test]
    fn device_me_with_and_without_a_minimum_version() {
        let base = r#""login":"p1","name":"P1","device":null,"space":"P1","version":"0.2.0""#;
        let old: DeviceMe = serde_json::from_str(&format!("{{{base}}}")).unwrap(); // Docs before the setting
        assert_eq!(old.desktop_min_version, None);
        let new: DeviceMe = serde_json::from_str(&format!("{{{base},\"max_upload_mb\":100,\"desktop_min_version\":\"0.2.0\"}}")).unwrap();
        assert_eq!(new.desktop_min_version.as_deref(), Some("0.2.0"));
    }

    #[test]
    fn form_fields_of_an_upload() {
        let u = Upload {
            name: "a.pdf".into(),
            tags: vec!["Steuer".into()],
            folder: Some("Stadtwerke/2026".into()),
            levels: Some("korrespondent,feld:Jahr".into()),
            correspondent: Some(" ".into()), // empty: not sent
            doctype: Some("Rechnung".into()),
            fields: vec!["Projekt=Nord".into()],
            version_of: Some("d1".into()),
        };
        let f = fields_of(&u);
        assert_eq!(
            f,
            vec![
                ("tags", "Steuer".to_string()),
                ("folder", "Stadtwerke/2026".into()),
                ("levels", "korrespondent,feld:Jahr".into()),
                ("doctype", "Rechnung".into()),
                ("version_of", "d1".into()),
                ("field", "Projekt=Nord".into()),
            ]
        );
        assert!(fields_of(&Upload { name: "x".into(), ..Default::default() }).is_empty());
    }

    #[test]
    fn types() {
        assert_eq!(mime_of("Scan.PDF"), "application/pdf");
        assert_eq!(mime_of("x"), "application/octet-stream");
    }
}
