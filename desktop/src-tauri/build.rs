// The app's commands are declared here, so the ACL applies to them: only windows with the capability "settings"
// (the local settings window) may call them; the Docs windows show remote pages and may call nothing.
const COMMANDS: &[&str] = &[
    "state",
    "set_lang",
    "add_server_profile",
    "add_local_profile",
    "remove_profile",
    "rename_profile",
    "pick_folder",
    "clear_folder",
    "connect",
    "open_docs",
    "set_active",
    "set_paused",
    "set_autostart",
    "scan_page",
    "scan_discard",
    "scan_send",
    "queue_send",
    "local_ai_token",
    "local_renew_ai_token",
    "local_set_port",
    "local_restart",
    "open_path",
    "set_update_check",
    "update_check_now",
    "update_install",
    "open_release",
];

fn main() {
    // the server bundle is optional in a development build (scripts/build_server.py fills it)
    std::fs::create_dir_all("server").expect("server folder");
    tauri_build::try_build(tauri_build::Attributes::new().app_manifest(tauri_build::AppManifest::new().commands(COMMANDS)))
        .expect("tauri build");
}
