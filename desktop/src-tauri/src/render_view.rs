//! The web view that turns a page into a PDF for render.rs (owner 2026-12-14): the system's own web view – WebView2
//! on Windows, WKWebView on macOS, WebKitGTK on Linux –, so the app ships no browser.
//!
//! Per page: a window that is never shown (not in the taskbar, no focus), JavaScript off, private (nothing stored).
//! The page and the files sent with it come from the app's own scheme (`docsrender://localhost/<job>/index.html`,
//! on Windows `http://docsrender.localhost/…`), which answers only that window and only with that job's files, with a
//! Content-Security-Policy that allows nothing but these files and inline styles and `data:` images and fonts: no
//! request leaves the computer, no `file://`. The window may not navigate anywhere else, opens no windows and
//! downloads nothing. On Windows, in addition, every request that is not to the own scheme is answered with 403
//! (WebResourceRequested on "*"). One page at a time, 30 seconds at most; the window and its files are removed in
//! every case.
//!
//! Printing: Windows ICoreWebView2_7::PrintToPdf; Linux WebKitPrintOperation to a PDF file ("Print to File");
//! macOS NSPrintOperation of the WKWebView, saved to a file (paginated pages, unlike WKWebView.createPDF, which makes
//! one long page) – the macOS part could only be type-checked when it was written, not run.

use crate::render::{Job, PdfOptions, RenderError, TIMEOUT};
use std::collections::HashMap;
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::mpsc;
use std::sync::{Arc, Mutex};
use std::time::Instant;
use tauri::http::{Request, Response};
use tauri::webview::{NewWindowResponse, PageLoadEvent};
use tauri::{AppHandle, Manager, UriSchemeContext, Url, WebviewUrl, WebviewWindowBuilder, Wry};

pub const SCHEME: &str = "docsrender";
const LABEL: &str = "render-";
const CSP: &str = "default-src 'none'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; font-src 'self' data:; \
                   script-src 'none'; object-src 'none'; frame-src 'none'; child-src 'none'; worker-src 'none'; connect-src 'none'; \
                   media-src 'none'; manifest-src 'none'; form-action 'none'; base-uri 'none'";

/// The pages being rendered, by job id (the scheme handler reads them).
#[derive(Clone, Default)]
pub struct Jobs(Arc<Mutex<HashMap<String, Arc<Job>>>>);

impl Jobs {
    fn insert(&self, id: &str, job: Job) {
        self.0.lock().unwrap().insert(id.to_string(), Arc::new(job));
    }

    fn remove(&self, id: &str) {
        self.0.lock().unwrap().remove(id);
    }

    /// A file of a job for the window `label` (`/<id>/<file>`): only the job's own window gets it.
    fn get(&self, label: &str, path: &str) -> Option<(Vec<u8>, &'static str)> {
        let rest = path.strip_prefix('/')?;
        let (id, name) = rest.split_once('/')?;
        if label.strip_prefix(LABEL) != Some(id) {
            return None;
        }
        let name = percent_decode(name)?;
        let job = self.0.lock().unwrap().get(id)?.clone();
        job.file(&name).map(|b| (b.to_vec(), mime(&name)))
    }
}

fn percent_decode(s: &str) -> Option<String> {
    let b = s.as_bytes();
    let mut out = Vec::with_capacity(b.len());
    let mut i = 0;
    while i < b.len() {
        if b[i] == b'%' {
            let hex = std::str::from_utf8(b.get(i + 1..i + 3)?).ok()?;
            out.push(u8::from_str_radix(hex, 16).ok()?);
            i += 3;
        } else {
            out.push(b[i]);
            i += 1;
        }
    }
    String::from_utf8(out).ok()
}

fn mime(name: &str) -> &'static str {
    let ext = name.rsplit('.').next().unwrap_or("").to_ascii_lowercase();
    match ext.as_str() {
        "html" | "htm" => "text/html",
        "css" => "text/css",
        "png" => "image/png",
        "jpg" | "jpeg" => "image/jpeg",
        "gif" => "image/gif",
        "webp" => "image/webp",
        "svg" => "image/svg+xml",
        "bmp" => "image/bmp",
        "ico" => "image/x-icon",
        "woff" => "font/woff",
        "woff2" => "font/woff2",
        "ttf" => "font/ttf",
        "otf" => "font/otf",
        _ => "application/octet-stream",
    }
}

/// The handler of the own scheme (registered in lib.rs for every window; answers only render windows).
pub fn protocol(ctx: UriSchemeContext<'_, Wry>, req: Request<Vec<u8>>) -> Response<Vec<u8>> {
    let found = if req.method() == "GET" { ctx.app_handle().state::<Jobs>().get(ctx.webview_label(), req.uri().path()) } else { None };
    let (status, body, ctype) = match found {
        Some((body, ctype)) => (200, body, ctype),
        None => (404, Vec::new(), "text/plain"),
    };
    Response::builder()
        .status(status)
        .header("Content-Type", ctype)
        .header("Content-Security-Policy", CSP)
        .header("X-Content-Type-Options", "nosniff")
        .header("Referrer-Policy", "no-referrer")
        .header("Cache-Control", "no-store")
        .body(body)
        .unwrap_or_default()
}

fn page_url(id: &str) -> Url {
    let s =
        if cfg!(windows) { format!("http://{SCHEME}.localhost/{id}/index.html") } else { format!("{SCHEME}://localhost/{id}/index.html") };
    Url::parse(&s).expect("page address")
}

fn same_page(a: &Url, b: &Url) -> bool {
    a.scheme() == b.scheme() && a.host_str() == b.host_str() && a.path() == b.path()
}

fn fail(e: impl std::fmt::Display) -> RenderError {
    RenderError::Failed(e.to_string())
}

enum Step {
    Ready(Result<(), String>),
    Loaded,
    Printed(Result<(), String>),
}

/// Removes the window, the job and its folder – also after a timeout or an error.
struct Cleanup {
    app: AppHandle,
    label: String,
    id: String,
    work: PathBuf,
}

impl Drop for Cleanup {
    fn drop(&mut self) {
        self.app.state::<Jobs>().remove(&self.id);
        if let Some(w) = self.app.get_webview_window(&self.label) {
            let _ = w.destroy();
        }
        let _ = fs::remove_dir_all(&self.work);
    }
}

/// The folder for the PDFs while they are made (`<app data>/render`); left-overs of a crash are removed.
pub fn work_dir(data_dir: &Path) -> PathBuf {
    let dir = data_dir.join("render");
    let _ = fs::remove_dir_all(&dir);
    dir
}

/// Renders one page (called by render.rs, one at a time, never on the main thread).
pub fn render(app: &AppHandle, dir: &Path, job: Job) -> Result<Vec<u8>, RenderError> {
    let until = Instant::now() + TIMEOUT;
    let id = crate::config::random_hex(16);
    let label = format!("{LABEL}{id}");
    let work = dir.join(&id);
    fs::create_dir_all(&work).map_err(fail)?;
    let pdf = work.join("page.pdf");
    let options = job.options.clone();
    app.state::<Jobs>().insert(&id, job);
    let _cleanup = Cleanup { app: app.clone(), label: label.clone(), id, work: work.clone() };
    let page = page_url(&_cleanup.id);

    let (tx, rx) = mpsc::channel::<Step>();
    let (allowed, loaded_page, loaded) = (page.clone(), page.clone(), tx.clone());
    let w = WebviewWindowBuilder::new(app, &label, WebviewUrl::External(Url::parse("about:blank").expect("blank")))
        .title("Docs PDF")
        .visible(false)
        .focused(false)
        .focusable(false)
        .skip_taskbar(true)
        .inner_size(816.0, 1056.0)
        .disable_javascript()
        .incognito(true)
        .devtools(false)
        .on_navigation(move |u| u.as_str() == "about:blank" || same_page(u, &allowed))
        .on_new_window(|_, _| NewWindowResponse::Deny)
        .on_download(|_, _| false)
        .on_page_load(move |_, p| {
            if p.event() == PageLoadEvent::Finished && same_page(p.url(), &loaded_page) {
                let _ = loaded.send(Step::Loaded);
            }
        })
        .build()
        .map_err(fail)?;

    // what the platform blocks on top, before the page loads
    let ready = tx.clone();
    w.with_webview(move |pw| {
        let _ = ready.send(Step::Ready(platform::prepare(&pw)));
    })
    .map_err(fail)?;
    wait(&rx, until, |s| matches!(s, Step::Ready(_)))?;
    w.navigate(page).map_err(fail)?;
    wait(&rx, until, |s| matches!(s, Step::Loaded))?;

    let printed = tx.clone();
    let file = pdf.clone();
    w.with_webview(move |pw| {
        let done = printed.clone();
        if let Err(e) = platform::print(&pw, &options, &file, Box::new(move |r| drop(done.send(Step::Printed(r))))) {
            let _ = printed.send(Step::Printed(Err(e)));
        }
    })
    .map_err(fail)?;
    wait(&rx, until, |s| matches!(s, Step::Printed(_)))?;

    let bytes = fs::read(&pdf).map_err(fail)?;
    if !bytes.starts_with(b"%PDF") {
        return Err(fail("the web view wrote no PDF"));
    }
    Ok(bytes)
}

/// Waits for the step `want` (until the time is up); a failed step ends the job.
fn wait(rx: &mpsc::Receiver<Step>, until: Instant, want: impl Fn(&Step) -> bool) -> Result<(), RenderError> {
    loop {
        let left = until.saturating_duration_since(Instant::now());
        let step = rx.recv_timeout(left).map_err(|_| RenderError::Timeout)?;
        if !want(&step) {
            continue;
        }
        return match step {
            Step::Ready(Err(e)) | Step::Printed(Err(e)) => Err(RenderError::Failed(e)),
            _ => Ok(()),
        };
    }
}

type Done = Box<dyn FnOnce(Result<(), String>) + Send>;

#[cfg(target_os = "linux")]
mod platform {
    //! WebKitGTK: WebKitPrintOperation without a dialog, to a PDF file.
    use super::{Done, PdfOptions};
    use std::cell::RefCell;
    use std::path::Path;
    use std::rc::Rc;
    use tauri::webview::PlatformWebview;
    use webkit2gtk::{PrintOperationExt, SettingsExt, WebViewExt};

    thread_local! {
        /// The running print operation (kept until the next one; one page at a time).
        static RUNNING: RefCell<Option<webkit2gtk::PrintOperation>> = const { RefCell::new(None) };
    }

    pub fn prepare(_pw: &PlatformWebview) -> Result<(), String> {
        Ok(())
    }

    pub fn print(pw: &PlatformWebview, o: &PdfOptions, pdf: &Path, done: Done) -> Result<(), String> {
        let view = pw.inner();
        if let Some(s) = WebViewExt::settings(&view) {
            s.set_print_backgrounds(o.print_background);
        }
        let uri = gtk::glib::filename_to_uri(pdf, None).map_err(|e| e.to_string())?;
        let orientation = if o.landscape { gtk::PageOrientation::Landscape } else { gtk::PageOrientation::Portrait };
        let paper = gtk::PaperSize::new_custom("docs", "Docs", o.paper_width * 25.4, o.paper_height * 25.4, gtk::Unit::Mm);
        let settings = gtk::PrintSettings::new();
        settings.set_printer("Print to File");
        settings.set(gtk::PRINT_SETTINGS_OUTPUT_FILE_FORMAT, Some("pdf"));
        settings.set(gtk::PRINT_SETTINGS_OUTPUT_URI, Some(uri.as_str()));
        settings.set_paper_size(&paper);
        settings.set_orientation(orientation);
        settings.set_scale(o.scale * 100.0);
        let setup = gtk::PageSetup::new();
        setup.set_paper_size(&paper);
        setup.set_orientation(orientation);
        setup.set_top_margin(o.margin_top * 25.4, gtk::Unit::Mm);
        setup.set_bottom_margin(o.margin_bottom * 25.4, gtk::Unit::Mm);
        setup.set_left_margin(o.margin_left * 25.4, gtk::Unit::Mm);
        setup.set_right_margin(o.margin_right * 25.4, gtk::Unit::Mm);
        let op = webkit2gtk::PrintOperation::new(&view);
        op.set_print_settings(&settings);
        op.set_page_setup(&setup);
        let done = Rc::new(RefCell::new(Some(done)));
        let on_fail = done.clone();
        op.connect_finished(move |_| {
            if let Some(d) = done.borrow_mut().take() {
                d(Ok(()));
            }
        });
        op.connect_failed(move |_, e| {
            if let Some(d) = on_fail.borrow_mut().take() {
                d(Err(e.to_string()));
            }
        });
        op.print();
        RUNNING.with(|r| *r.borrow_mut() = Some(op));
        Ok(())
    }
}

#[cfg(windows)]
mod platform {
    //! WebView2: every request that is not to the own scheme gets 403; ICoreWebView2_7::PrintToPdf.
    use super::{Done, PdfOptions, SCHEME};
    use std::path::Path;
    use tauri::webview::PlatformWebview;
    use webview2_com::Microsoft::Web::WebView2::Win32::*;
    use webview2_com::{PrintToPdfCompletedHandler, WebResourceRequestedEventHandler, take_pwstr};
    use windows_core::{HSTRING, Interface, PWSTR};

    fn err(e: windows_core::Error) -> String {
        e.message().to_string()
    }

    pub fn prepare(pw: &PlatformWebview) -> Result<(), String> {
        let prefix = format!("http://{SCHEME}.localhost/");
        unsafe {
            let core = pw.controller().CoreWebView2().map_err(err)?;
            let env = pw.environment();
            let all = HSTRING::from("*");
            match core.cast::<ICoreWebView2_22>() {
                Ok(c22) => c22.AddWebResourceRequestedFilterWithRequestSourceKinds(
                    &all,
                    COREWEBVIEW2_WEB_RESOURCE_CONTEXT_ALL,
                    COREWEBVIEW2_WEB_RESOURCE_REQUEST_SOURCE_KINDS_ALL,
                ),
                Err(_) => core.AddWebResourceRequestedFilter(&all, COREWEBVIEW2_WEB_RESOURCE_CONTEXT_ALL),
            }
            .map_err(err)?;
            let mut token = Default::default();
            core.add_WebResourceRequested(
                &WebResourceRequestedEventHandler::create(Box::new(move |_, args| {
                    let Some(args) = args else { return Ok(()) };
                    let mut uri = PWSTR::null();
                    args.Request()?.Uri(&mut uri)?;
                    if !take_pwstr(uri).starts_with(&prefix) {
                        let blocked = env.CreateWebResourceResponse(None, 403, &HSTRING::from("Forbidden"), &HSTRING::new())?;
                        args.SetResponse(&blocked)?;
                    }
                    Ok(())
                })),
                &mut token,
            )
            .map_err(err)?;
        }
        Ok(())
    }

    pub fn print(pw: &PlatformWebview, o: &PdfOptions, pdf: &Path, done: Done) -> Result<(), String> {
        unsafe {
            let core = pw.controller().CoreWebView2().map_err(err)?;
            let core7: ICoreWebView2_7 = core.cast().map_err(err)?;
            let env6: ICoreWebView2Environment6 = pw.environment().cast().map_err(err)?;
            let s = env6.CreatePrintSettings().map_err(err)?;
            s.SetOrientation(if o.landscape { COREWEBVIEW2_PRINT_ORIENTATION_LANDSCAPE } else { COREWEBVIEW2_PRINT_ORIENTATION_PORTRAIT })
                .map_err(err)?;
            s.SetPageWidth(o.paper_width).map_err(err)?;
            s.SetPageHeight(o.paper_height).map_err(err)?;
            s.SetMarginTop(o.margin_top).map_err(err)?;
            s.SetMarginBottom(o.margin_bottom).map_err(err)?;
            s.SetMarginLeft(o.margin_left).map_err(err)?;
            s.SetMarginRight(o.margin_right).map_err(err)?;
            s.SetScaleFactor(o.scale).map_err(err)?;
            s.SetShouldPrintBackgrounds(o.print_background).map_err(err)?;
            s.SetShouldPrintHeaderAndFooter(false).map_err(err)?;
            let handler = PrintToPdfCompletedHandler::create(Box::new(move |result, ok| {
                done(match result {
                    Ok(()) if ok => Ok(()),
                    Ok(()) => Err("PrintToPdf failed".into()),
                    Err(e) => Err(err(e)),
                });
                Ok(())
            }));
            core7.PrintToPdf(&HSTRING::from(pdf), &s, &handler).map_err(err)?;
        }
        Ok(())
    }
}

#[cfg(target_os = "macos")]
mod platform {
    //! WKWebView: NSPrintOperation without panels, saved to the PDF file (NSPrintSaveJob); the delegate reports the end.
    use super::{Done, PdfOptions};
    use objc2::rc::Retained;
    use objc2::runtime::{AnyObject, Bool, NSObject};
    use objc2::{DefinedClass, MainThreadMarker, MainThreadOnly, define_class, msg_send, sel};
    use objc2_app_kit::{
        NSPaperOrientation, NSPrintInfo, NSPrintJobSavingURL, NSPrintOperation, NSPrintSaveJob, NSPrintingPaginationMode, NSWindow,
    };
    use objc2_foundation::{NSObjectProtocol, NSSize, NSString, NSURL};
    use objc2_web_kit::WKWebView;
    use std::cell::{Cell, RefCell};
    use std::path::Path;
    use tauri::webview::PlatformWebview;

    pub struct Ivars {
        done: Cell<Option<Done>>,
    }

    define_class!(
        #[unsafe(super(NSObject))]
        #[thread_kind = MainThreadOnly]
        #[name = "DocsDesktopPrintDone"]
        #[ivars = Ivars]
        pub struct PrintDone;

        impl PrintDone {
            #[unsafe(method(printOperationDidRun:success:contextInfo:))]
            fn did_run(&self, _op: &NSPrintOperation, success: Bool, _info: *mut std::ffi::c_void) {
                if let Some(d) = self.ivars().done.take() {
                    d(if success.as_bool() { Ok(()) } else { Err("the print operation failed".into()) });
                }
            }
        }
    );

    impl PrintDone {
        fn new(mtm: MainThreadMarker, done: Done) -> Retained<Self> {
            let this = Self::alloc(mtm).set_ivars(Ivars { done: Cell::new(Some(done)) });
            unsafe { msg_send![super(this), init] }
        }
    }

    thread_local! {
        /// The delegate of the running operation (NSPrintOperation does not keep it).
        static RUNNING: RefCell<Option<Retained<PrintDone>>> = const { RefCell::new(None) };
    }

    pub fn prepare(_pw: &PlatformWebview) -> Result<(), String> {
        Ok(())
    }

    pub fn print(pw: &PlatformWebview, o: &PdfOptions, pdf: &Path, done: Done) -> Result<(), String> {
        let mtm = MainThreadMarker::new().ok_or("not on the main thread")?;
        let path = pdf.to_str().ok_or("the folder's path is not UTF-8")?;
        // SAFETY: Tauri hands the WKWebView and its NSWindow of this window, on the main thread (with_webview).
        let (view, window) = unsafe { (&*(pw.inner() as *const WKWebView), &*(pw.ns_window() as *const NSWindow)) };
        unsafe {
            let prefs = view.configuration().preferences();
            // macOS 13.3+
            if prefs.respondsToSelector(sel!(setShouldPrintBackgrounds:)) {
                prefs.setShouldPrintBackgrounds(o.print_background);
            }
        }
        let info = NSPrintInfo::new();
        info.setPaperSize(NSSize::new(o.paper_width * 72.0, o.paper_height * 72.0));
        info.setOrientation(if o.landscape { NSPaperOrientation::Landscape } else { NSPaperOrientation::Portrait });
        info.setTopMargin(o.margin_top * 72.0);
        info.setBottomMargin(o.margin_bottom * 72.0);
        info.setLeftMargin(o.margin_left * 72.0);
        info.setRightMargin(o.margin_right * 72.0);
        info.setScalingFactor(o.scale);
        info.setHorizontalPagination(NSPrintingPaginationMode::Automatic);
        info.setVerticalPagination(NSPrintingPaginationMode::Automatic);
        info.setHorizontallyCentered(false);
        info.setVerticallyCentered(false);
        unsafe {
            info.setJobDisposition(NSPrintSaveJob);
            let url = NSURL::fileURLWithPath(&NSString::from_str(path));
            let url: &AnyObject = &url;
            info.dictionary().setObject_forKey(url, objc2::runtime::ProtocolObject::from_ref(NSPrintJobSavingURL));
        }
        let op = unsafe { view.printOperationWithPrintInfo(&info) };
        op.setShowsPrintPanel(false);
        op.setShowsProgressPanel(false);
        // the operation lays the page out in its own view, which needs a size
        if let Some(v) = op.view() {
            v.setFrame(view.bounds());
        }
        let delegate = PrintDone::new(mtm, done);
        unsafe {
            op.runOperationModalForWindow_delegate_didRunSelector_contextInfo(
                window,
                Some(&delegate),
                Some(sel!(printOperationDidRun:success:contextInfo:)),
                std::ptr::null_mut(),
            );
        }
        RUNNING.with(|r| *r.borrow_mut() = Some(delegate));
        Ok(())
    }
}

#[cfg(not(any(target_os = "linux", windows, target_os = "macos")))]
mod platform {
    use super::{Done, PdfOptions};
    use std::path::Path;
    use tauri::webview::PlatformWebview;

    pub fn prepare(_pw: &PlatformWebview) -> Result<(), String> {
        Err("no PDF printing on this system".into())
    }

    pub fn print(_pw: &PlatformWebview, _o: &PdfOptions, _pdf: &Path, _done: Done) -> Result<(), String> {
        Err("no PDF printing on this system".into())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_scheme_serves_only_the_job_of_its_own_window() {
        let jobs = Jobs::default();
        let job =
            Job { files: vec![("index.html".into(), b"<p>x</p>".to_vec()), ("my logo.png".into(), b"png".to_vec())], ..Default::default() };
        jobs.insert("abc", job);
        assert_eq!(jobs.get("render-abc", "/abc/index.html"), Some((b"<p>x</p>".to_vec(), "text/html")));
        assert_eq!(jobs.get("render-abc", "/abc/my%20logo.png"), Some((b"png".to_vec(), "image/png")));
        // another window (a Docs window, the settings), another job, an unknown file, a path outside the job
        assert_eq!(jobs.get("docs-anna", "/abc/index.html"), None);
        assert_eq!(jobs.get("render-xyz", "/abc/index.html"), None);
        assert_eq!(jobs.get("render-abc", "/abc/other.css"), None);
        assert_eq!(jobs.get("render-abc", "/abc/../abc/index.html"), None);
        assert_eq!(jobs.get("render-abc", "/abc"), None);
        jobs.remove("abc");
        assert_eq!(jobs.get("render-abc", "/abc/index.html"), None);
    }

    #[test]
    fn page_address_and_policy() {
        let u = page_url("abc");
        assert!(same_page(&u, &Url::parse(&format!("{}#x", u)).unwrap()));
        assert!(!same_page(&u, &Url::parse("https://example.com/abc/index.html").unwrap()));
        assert!(CSP.starts_with("default-src 'none'") && CSP.contains("script-src 'none'") && !CSP.contains("http"));
        assert_eq!(percent_decode("a%2Fb%20c"), Some("a/b c".into()));
        assert_eq!(percent_decode("%zz"), None);
    }
}
