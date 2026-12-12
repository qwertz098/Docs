//! Device tokens the app ends in Docs (fourth review D7): when a profile is removed, and when a profile is connected
//! again (the old token must not keep working). When Docs cannot be reached, the token waits in the keychain (under
//! its own key, never in the settings file) and the worker tries again every round until Docs answers.

use crate::config::{random_hex, Config, Revocation};
use crate::keychain::TokenStore;

/// Ends `token` at `server`; if Docs cannot be reached now it is kept for later. Returns true when `cfg` changed (save
/// it).
pub fn revoke(cfg: &mut Config, tokens: &dyn TokenStore, server: &str, token: &str, disconnect: &dyn Fn(&str, &str) -> bool) -> bool {
    if disconnect(server, token) {
        return false;
    }
    let key = format!("revoke{}", random_hex(8));
    if tokens.set(&key, token).is_err() {
        return false; // nowhere to keep it: Docs ends it after a year without use (devices.py) or by hand
    }
    cfg.revoke.push(Revocation { key, server: server.to_string() });
    true
}

/// Tries every waiting revocation once; returns true when `cfg` changed (save it).
pub fn retry(cfg: &mut Config, tokens: &dyn TokenStore, disconnect: &dyn Fn(&str, &str) -> bool) -> bool {
    let before = cfg.revoke.len();
    cfg.revoke.retain(|r| match tokens.get(&r.key) {
        None => false, // the token is gone from the keychain: nothing left to end
        Some(token) => {
            if disconnect(&r.server, &token) {
                tokens.remove(&r.key);
                false
            } else {
                true
            }
        }
    });
    cfg.revoke.len() != before
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::keychain::MemoryTokens;
    use std::cell::RefCell;

    #[test]
    fn a_removed_profiles_token_is_ended_now_or_later() {
        let tokens = MemoryTokens::default();
        let mut cfg = Config::default();
        let ended = RefCell::new(Vec::<String>::new());
        let online = |_: &str, t: &str| {
            ended.borrow_mut().push(t.to_string());
            true
        };
        let offline = |_: &str, _: &str| false;
        // online: ended at once, nothing kept
        assert!(!revoke(&mut cfg, &tokens, "https://docs.example", "dsk_one", &online));
        assert_eq!(*ended.borrow(), vec!["dsk_one".to_string()]);
        assert!(cfg.revoke.is_empty() && tokens.0.lock().unwrap().is_empty());
        // offline: kept in the keychain, only its key and server in the settings
        assert!(revoke(&mut cfg, &tokens, "https://docs.example", "dsk_two", &offline));
        assert_eq!(cfg.revoke.len(), 1);
        let json = serde_json::to_string(&cfg).unwrap();
        assert!(!json.contains("dsk_two"), "the token never goes into the settings file");
        assert!(!retry(&mut cfg, &tokens, &offline)); // still offline: kept
        assert_eq!(cfg.revoke.len(), 1);
        assert!(retry(&mut cfg, &tokens, &online)); // back online: ended and forgotten
        assert!(cfg.revoke.is_empty() && tokens.0.lock().unwrap().is_empty());
        assert_eq!(ended.borrow().last().map(String::as_str), Some("dsk_two"));
    }
}
