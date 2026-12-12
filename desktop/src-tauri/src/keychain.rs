//! Device tokens, one per profile, in the OS keychain (Windows Credential Manager, the Secret Service on Linux) via
//! the keyring crate. Where no keychain answers (a Linux session without a Secret Service, e.g. a minimal desktop or
//! a server without a session bus), the token goes into a file in the app's config folder that only the OS user can
//! read; the window says so. The token never goes into the settings file and is never shown.

use crate::config::{safe_id, write_private};
use std::collections::HashMap;
use std::fs;
use std::path::PathBuf;
use std::sync::Mutex;

const SERVICE: &str = "Docs desktop";

pub trait TokenStore: Send + Sync {
    fn get(&self, profile: &str) -> Option<String>;
    fn set(&self, profile: &str, token: &str) -> Result<(), String>;
    fn remove(&self, profile: &str);
    /// Where the tokens are kept, for the settings window: "keychain" or "file".
    fn kind(&self) -> &'static str;
}

/// The OS keychain, with the private file as the fallback when the keychain cannot be reached.
pub struct Keychain {
    file: FileTokens,
    available: bool,
}

impl Keychain {
    pub fn new(config_dir: PathBuf) -> Keychain {
        let available = keyring::Entry::store_status().is_ok();
        Keychain { file: FileTokens { dir: config_dir }, available }
    }

    fn entry(profile: &str) -> Option<keyring::Entry> {
        keyring::Entry::new(SERVICE, &format!("profile-{}", safe_id(profile))).ok()
    }
}

impl TokenStore for Keychain {
    fn get(&self, profile: &str) -> Option<String> {
        if self.available {
            if let Some(t) = Self::entry(profile).and_then(|e| e.get_password().ok()) {
                return Some(t);
            }
        }
        self.file.get(profile)
    }

    fn set(&self, profile: &str, token: &str) -> Result<(), String> {
        if self.available {
            if let Some(e) = Self::entry(profile) {
                if e.set_password(token).is_ok() {
                    self.file.remove(profile); // never two copies
                    return Ok(());
                }
            }
        }
        self.file.set(profile, token)
    }

    fn remove(&self, profile: &str) {
        if self.available {
            if let Some(e) = Self::entry(profile) {
                let _ = e.delete_credential();
            }
        }
        self.file.remove(profile);
    }

    fn kind(&self) -> &'static str {
        if self.available {
            "keychain"
        } else {
            "file"
        }
    }
}

/// Fallback: one file per profile under <config>/tokens, readable only by the OS user.
pub struct FileTokens {
    pub dir: PathBuf,
}

impl FileTokens {
    fn path(&self, profile: &str) -> PathBuf {
        self.dir.join("tokens").join(safe_id(profile))
    }
}

impl TokenStore for FileTokens {
    fn get(&self, profile: &str) -> Option<String> {
        let t = fs::read_to_string(self.path(profile)).ok()?;
        let t = t.trim();
        (!t.is_empty()).then(|| t.to_string())
    }
    fn set(&self, profile: &str, token: &str) -> Result<(), String> {
        write_private(&self.path(profile), token.as_bytes()).map_err(|e| e.to_string())
    }
    fn remove(&self, profile: &str) {
        let _ = fs::remove_file(self.path(profile));
    }
    fn kind(&self) -> &'static str {
        "file"
    }
}

/// For tests.
#[derive(Default)]
pub struct MemoryTokens(pub Mutex<HashMap<String, String>>);

impl TokenStore for MemoryTokens {
    fn get(&self, profile: &str) -> Option<String> {
        self.0.lock().unwrap().get(profile).cloned()
    }
    fn set(&self, profile: &str, token: &str) -> Result<(), String> {
        self.0.lock().unwrap().insert(profile.into(), token.into());
        Ok(())
    }
    fn remove(&self, profile: &str) {
        self.0.lock().unwrap().remove(profile);
    }
    fn kind(&self) -> &'static str {
        "memory"
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::config::random_hex;

    #[test]
    fn file_tokens_per_profile_and_private() {
        let dir = std::env::temp_dir().join(format!("docs-tok-{}", random_hex(6)));
        let t = FileTokens { dir: dir.clone() };
        t.set("aa11", "dsk_one").unwrap();
        t.set("bb22", "dsk_two").unwrap();
        assert_eq!(t.get("aa11").as_deref(), Some("dsk_one"));
        assert_eq!(t.get("bb22").as_deref(), Some("dsk_two"));
        assert_eq!(t.get("../aa11").as_deref(), Some("dsk_one")); // no way out of the token folder
        #[cfg(unix)]
        {
            use std::os::unix::fs::PermissionsExt;
            let mode = fs::metadata(dir.join("tokens").join("aa11")).unwrap().permissions().mode();
            assert_eq!(mode & 0o077, 0);
        }
        t.remove("aa11");
        assert_eq!(t.get("aa11"), None);
        fs::remove_dir_all(dir).unwrap();
    }
}
