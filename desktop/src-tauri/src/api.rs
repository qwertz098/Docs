//! The Docs routes the desktop app uses (backend api_devices.py): who the token belongs to, fetching the token once
//! after the person approved the pairing, uploading into the person's own space, and disconnecting.

use serde::Deserialize;
use std::path::Path;
use std::time::Duration;

#[derive(Debug, Clone, PartialEq)]
pub enum Outcome {
    /// Stored as a new document (or held in Docs' quarantine: Docs has it).
    Stored,
    /// Docs has the same file already: counts as sent.
    Duplicate,
    /// Docs refused the file (type, size, virus …): it goes to "Docs-abgelehnt".
    Refused(String),
}

#[derive(Debug, Clone, PartialEq)]
pub enum Failure {
    /// No answer, or the server is unwell: try again later (the offline queue).
    Offline(String),
    /// The token was removed in Docs (or never given): the profile must be connected again.
    NotConnected,
}

#[derive(Deserialize)]
struct UploadBody {
    #[serde(default)]
    added: Vec<serde_json::Value>,
    #[serde(default)]
    errors: Vec<UploadError>,
}

#[derive(Deserialize)]
struct UploadError {
    #[serde(default)]
    message: String,
    #[serde(default)]
    status: Option<u16>,
}

#[derive(Deserialize)]
struct Detail {
    #[serde(default)]
    detail: String,
}

/// What an answer of /device/upload means for the file.
pub fn classify(status: u16, body: &str) -> Result<Outcome, Failure> {
    match status {
        200 => {
            let b: UploadBody = serde_json::from_str(body).map_err(|e| Failure::Offline(format!("unexpected answer: {e}")))?;
            if !b.added.is_empty() {
                return Ok(Outcome::Stored);
            }
            match b.errors.first() {
                Some(e) if e.status == Some(409) => Ok(Outcome::Duplicate),
                Some(e) if e.status == Some(202) => Ok(Outcome::Stored),
                Some(e) => Ok(Outcome::Refused(e.message.clone())),
                None => Err(Failure::Offline("empty answer".into())),
            }
        }
        401 | 403 => Err(Failure::NotConnected),
        413 => Ok(Outcome::Refused("too large".into())),
        400..=499 if status != 408 && status != 429 => {
            Ok(Outcome::Refused(serde_json::from_str::<Detail>(body).map(|d| d.detail).unwrap_or_else(|_| format!("HTTP {status}"))))
        }
        _ => Err(Failure::Offline(format!("HTTP {status}"))),
    }
}

#[derive(Deserialize, Debug, Clone)]
pub struct DeviceMe {
    pub login: String,
    pub name: String,
    pub device: Option<String>,
    pub space: String,
    pub version: String,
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
}

impl Client {
    pub fn new() -> Client {
        let http = reqwest::blocking::Client::builder()
            .user_agent(concat!("docs-desktop/", env!("CARGO_PKG_VERSION")))
            .connect_timeout(Duration::from_secs(10))
            .timeout(Duration::from_secs(300))
            .build()
            .expect("HTTP client");
        Client { http }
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
            200 => r.json::<DeviceMe>().map(Probe::Open).map_err(|e| e.to_string()),
            401 => Ok(Probe::NeedsPairing),
            s => Err(format!("HTTP {s}: this does not look like Docs (0.1 or newer)")),
        }
    }

    pub fn me(&self, server: &str, token: Option<&str>) -> Result<DeviceMe, Failure> {
        let r = Self::auth(self.http.get(Self::url(server, "me")), token).send().map_err(|e| Failure::Offline(e.to_string()))?;
        match r.status().as_u16() {
            200 => r.json().map_err(|e| Failure::Offline(e.to_string())),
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

    /// Ends the token in Docs (removing a profile).
    pub fn disconnect(&self, server: &str, token: &str) {
        let _ = self.http.post(Self::url(server, "disconnect")).bearer_auth(token).send();
    }

    pub fn upload(&self, server: &str, token: Option<&str>, path: &Path, name: &str, tags: &[String]) -> Result<Outcome, Failure> {
        let data = std::fs::read(path).map_err(|e| Failure::Offline(format!("cannot read the file: {e}")))?;
        let part = reqwest::blocking::multipart::Part::bytes(data)
            .file_name(name.to_string())
            .mime_str(mime_of(name))
            .map_err(|e| Failure::Offline(e.to_string()))?;
        let mut form = reqwest::blocking::multipart::Form::new().part("files", part);
        for t in tags {
            form = form.text("tags", t.clone());
        }
        let r = Self::auth(self.http.post(Self::url(server, "upload")), token)
            .multipart(form)
            .send()
            .map_err(|e| Failure::Offline(e.to_string()))?;
        let status = r.status().as_u16();
        let body = r.text().unwrap_or_default();
        classify(status, &body)
    }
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
        assert_eq!(classify(200, r#"{"added":[{"id":"1"}],"errors":[]}"#), Ok(Outcome::Stored));
        assert_eq!(classify(200, r#"{"added":[],"errors":[{"status":409,"message":"already"}]}"#), Ok(Outcome::Duplicate));
        assert_eq!(classify(200, r#"{"added":[],"errors":[{"status":202,"message":"quarantine"}]}"#), Ok(Outcome::Stored));
        assert_eq!(classify(200, r#"{"added":[],"errors":[{"status":415,"message":"type"}]}"#), Ok(Outcome::Refused("type".into())));
        assert_eq!(classify(401, ""), Err(Failure::NotConnected));
        assert_eq!(classify(403, r#"{"detail":"x"}"#), Err(Failure::NotConnected));
        assert_eq!(classify(413, ""), Ok(Outcome::Refused("too large".into())));
        assert_eq!(classify(422, r#"{"detail":"bad"}"#), Ok(Outcome::Refused("bad".into())));
        assert!(matches!(classify(502, ""), Err(Failure::Offline(_))));
        assert!(matches!(classify(429, ""), Err(Failure::Offline(_))));
        assert!(matches!(classify(200, "<html>"), Err(Failure::Offline(_))));
    }

    #[test]
    fn types() {
        assert_eq!(mime_of("Scan.PDF"), "application/pdf");
        assert_eq!(mime_of("x"), "application/octet-stream");
    }
}
