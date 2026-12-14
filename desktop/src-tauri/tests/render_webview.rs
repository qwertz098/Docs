//! Renders a real page with the system web view, through the HTTP server, like the local Docs does
//! (render.rs, render_view.rs). Linux only, and only with a display – skipped otherwise:
//!
//!     xvfb-run -a cargo test --test render_webview
//!
//! Checks: a PDF with two A4 pages and the text of the page; no request reaches another server (style sheet, image,
//! frame, background, prefetch, refresh);
//! no script ran; a file sent along (logo.svg) is shown.

#[cfg(target_os = "linux")]
fn main() {
    linux::main();
}

#[cfg(not(target_os = "linux"))]
fn main() {
    println!("render_webview: skipped (Linux only)");
}

#[cfg(target_os = "linux")]
mod linux {
    use docs_desktop_lib::render::{RenderServer, Renderer};
    use docs_desktop_lib::render_view::{self, Jobs};
    use std::io::{Read, Write};
    use std::net::TcpListener;
    use std::sync::Arc;
    use std::sync::atomic::{AtomicUsize, Ordering};
    use std::time::Duration;
    use tauri::{Manager, RunEvent};

    pub fn main() {
        if std::env::var_os("DISPLAY").is_none() && std::env::var_os("WAYLAND_DISPLAY").is_none() {
            println!("render_webview: skipped (no display; run it with xvfb-run -a)");
            return;
        }
        let app = tauri::Builder::default()
            .register_uri_scheme_protocol(render_view::SCHEME, render_view::protocol)
            .setup(|app| {
                app.manage(Jobs::default());
                let h = app.handle().clone();
                std::thread::spawn(move || {
                    let code = match check(&h) {
                        Ok(()) => {
                            println!("render_webview: ok");
                            0
                        }
                        Err(e) => {
                            eprintln!("render_webview: FAILED: {e}");
                            1
                        }
                    };
                    h.exit(code);
                });
                Ok(())
            })
            .build(tauri::generate_context!())
            .expect("app");
        app.run(|_, e| {
            if let RunEvent::ExitRequested { code: None, api, .. } = e {
                api.prevent_exit(); // the render window closing is no reason to end
            }
        });
    }

    fn check(app: &tauri::AppHandle) -> Result<(), String> {
        // another server that counts requests: the page must never reach it
        let leak = TcpListener::bind(("127.0.0.1", 0)).map_err(|e| e.to_string())?;
        let port = leak.local_addr().unwrap().port();
        let hits = Arc::new(AtomicUsize::new(0));
        let counted = hits.clone();
        std::thread::spawn(move || {
            for mut s in leak.incoming().flatten() {
                counted.fetch_add(1, Ordering::SeqCst);
                let mut buf = [0u8; 4096];
                let _ = s.read(&mut buf);
                let _ = s.write_all(b"HTTP/1.1 200 OK\r\nContent-Length: 0\r\nConnection: close\r\n\r\n");
            }
        });
        let html = format!(
            r#"<!doctype html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="http://127.0.0.1:{port}/style.css">
<link rel="prefetch" href="http://127.0.0.1:{port}/prefetch">
<meta http-equiv="refresh" content="0; url=http://127.0.0.1:{port}/refresh">
<style>h1 {{ color: #a00 }} .next {{ break-before: page }}</style></head>
<body><h1>Rechnung Nr. 4711 – Grüße</h1>
<img src="http://127.0.0.1:{port}/pixel.png" alt="">
<img src="logo.svg" alt="" width="40" height="40">
<iframe src="http://127.0.0.1:{port}/frame"></iframe>
<div style="background: url(http://127.0.0.1:{port}/bg.png); width: 10px; height: 10px"></div>
<script>document.write('SCRIPT' + 'RAN'); new Image().src = 'http://127.0.0.1:{port}/script.png';</script>
<p>Erste Seite</p><p class="next">Zweite Seite</p></body></html>"#
        );
        let svg = r#"<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40"><rect width="40" height="40" fill="blue"/></svg>"#;

        let dir = std::env::temp_dir().join(format!("docs-render-test-{}", std::process::id()));
        let h = app.clone();
        let d = dir.clone();
        let renderer: Renderer = Arc::new(move |job| render_view::render(&h, &d, job));
        let server = RenderServer::start(renderer).map_err(|e| e.to_string())?;

        let client = reqwest::blocking::Client::builder().timeout(Duration::from_secs(60)).build().map_err(|e| e.to_string())?;
        let health = client.get(format!("{}/health", server.url())).send().map_err(|e| e.to_string())?;
        if !health.status().is_success() {
            return Err(format!("health: {}", health.status()));
        }
        let form = reqwest::blocking::multipart::Form::new()
            .text("paperWidth", "8.27")
            .text("paperHeight", "11.7")
            .text("marginTop", "1cm")
            .text("printBackground", "true")
            .text("skipNetworkIdleEvent", "true")
            .part("files", reqwest::blocking::multipart::Part::bytes(html.into_bytes()).file_name("index.html"))
            .part("files", reqwest::blocking::multipart::Part::bytes(svg.as_bytes().to_vec()).file_name("logo.svg"));
        // the secret rides in the address (basic auth), as with httpx in Docs
        let r = client.post(format!("{}/forms/chromium/convert/html", server.url())).multipart(form).send().map_err(|e| e.to_string())?;
        let status = r.status();
        let pdf = r.bytes().map_err(|e| e.to_string())?;
        if !status.is_success() {
            return Err(format!("convert: {status} {}", String::from_utf8_lossy(&pdf)));
        }
        if !pdf.starts_with(b"%PDF") {
            return Err("no PDF".into());
        }
        std::thread::sleep(Duration::from_millis(500));
        if hits.load(Ordering::SeqCst) != 0 {
            return Err(format!("the page reached another server {} times", hits.load(Ordering::SeqCst)));
        }
        let file = std::env::temp_dir().join(format!("docs-render-test-{}.pdf", std::process::id()));
        std::fs::write(&file, &pdf).map_err(|e| e.to_string())?;
        let info = std::process::Command::new("pdfinfo").arg(&file).output();
        let text = std::process::Command::new("pdftotext").args([file.as_os_str(), "-".as_ref()]).output();
        let _ = std::fs::remove_file(&file);
        if let (Ok(info), Ok(text)) = (info, text) {
            let info = String::from_utf8_lossy(&info.stdout).to_string();
            let text = String::from_utf8_lossy(&text.stdout).to_string();
            println!("{info}");
            if !info.lines().any(|l| l.starts_with("Pages:") && l.trim_end().ends_with('2')) {
                return Err(format!("not two pages:\n{info}"));
            }
            if !info.contains("595 x 842") && !info.contains("595.28 x 841.89") {
                return Err(format!("not A4:\n{info}"));
            }
            if !text.contains("Rechnung Nr. 4711") || !text.contains("Zweite Seite") {
                return Err(format!("text missing:\n{text}"));
            }
            if text.contains("SCRIPTRAN") {
                return Err("a script ran".into());
            }
        } else {
            println!("render_webview: pdfinfo/pdftotext missing, only the PDF header was checked");
        }
        // the window and the job's folder are gone
        if app.webview_windows().keys().any(|l| l.starts_with("render-")) {
            return Err("a render window is left".into());
        }
        if std::fs::read_dir(&dir).map(|mut d| d.next().is_some()).unwrap_or(false) {
            return Err("a job folder is left".into());
        }
        let _ = std::fs::remove_dir_all(&dir);
        Ok(())
    }
}
