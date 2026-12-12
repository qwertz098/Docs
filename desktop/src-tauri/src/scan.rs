//! Scanning: pages from a scanner as image files, made into one PDF by pdf.rs.
//!
//! - Windows: WIA 2.0 (built into Windows; nearly every scanner brings a WIA driver) through its own dialog, which
//!   also handles the document feeder (several pages at once). TWAIN is not used: the only Rust crate (twain 0.1,
//!   MIT, unmaintained since 2020) loads a bundled TWAINDSM.dll and Qt DLLs, which are LGPL – outside the allowed
//!   licences – and WIA covers the same scanners.
//! - Linux and macOS: SANE is LGPL/GPL and is never linked. When the separate program `scanimage` (sane-utils) is
//!   installed, the app runs it as its own process for one page per click; without it scanning is off.

use std::path::{Path, PathBuf};

/// Resolution the pages are scanned at where the app chooses it (scanimage).
pub const DPI: f64 = 300.0;

pub fn available() -> bool {
    if cfg!(windows) {
        return true;
    }
    which("scanimage").is_some()
}

/// Which scanning this computer offers: "wia", "scanimage" or "none".
pub fn kind() -> &'static str {
    if cfg!(windows) {
        "wia"
    } else if available() {
        "scanimage"
    } else {
        "none"
    }
}

pub fn which(program: &str) -> Option<PathBuf> {
    std::env::split_paths(&std::env::var_os("PATH")?).map(|d| d.join(program)).find(|p| p.is_file())
}

/// Scans into `dir`; the page files in order. Empty: cancelled.
pub fn acquire(dir: &Path, first_page: usize) -> Result<Vec<PathBuf>, String> {
    std::fs::create_dir_all(dir).map_err(|e| e.to_string())?;
    #[cfg(windows)]
    {
        let _ = first_page;
        wia::acquire(dir)
    }
    #[cfg(not(windows))]
    {
        scanimage(dir, first_page)
    }
}

/// How long one page may take (fourth review: a scanner that hangs must not block the app for ever).
#[cfg(not(windows))]
pub const SCAN_LIMIT: std::time::Duration = std::time::Duration::from_secs(180);

#[cfg(not(windows))]
fn scanimage(dir: &Path, n: usize) -> Result<Vec<PathBuf>, String> {
    let mut cmd = std::process::Command::new("scanimage");
    cmd.args(["--format=pnm", "--resolution", "300", "--mode", "Color"]);
    let (status, stdout, stderr) = run_with_limit(cmd, SCAN_LIMIT).map_err(|e| format!("scanimage: {e}"))?;
    if !status || stdout.is_empty() {
        let err = String::from_utf8_lossy(&stderr).trim().to_string();
        return Err(if err.is_empty() { "scanimage found no scanner".into() } else { err });
    }
    let page = dir.join(format!("page-{n:03}.pnm"));
    std::fs::write(&page, stdout).map_err(|e| e.to_string())?;
    Ok(vec![page])
}

/// Runs a program, collects its output, and ends it when it takes longer than `limit`.
#[cfg(not(windows))]
pub fn run_with_limit(mut cmd: std::process::Command, limit: std::time::Duration) -> std::io::Result<(bool, Vec<u8>, Vec<u8>)> {
    use std::io::Read;
    use std::process::Stdio;
    use std::time::Instant;
    let mut child = cmd.stdin(Stdio::null()).stdout(Stdio::piped()).stderr(Stdio::piped()).spawn()?;
    let mut out = child.stdout.take().expect("piped");
    let mut err = child.stderr.take().expect("piped");
    let reader = std::thread::spawn(move || {
        let mut b = Vec::new();
        let _ = out.read_to_end(&mut b);
        b
    });
    let ereader = std::thread::spawn(move || {
        let mut b = Vec::new();
        let _ = err.read_to_end(&mut b);
        b
    });
    let start = Instant::now();
    let status = loop {
        if let Some(st) = child.try_wait()? {
            break st;
        }
        if start.elapsed() > limit {
            let _ = child.kill();
            let _ = child.wait();
            let _ = reader.join();
            let _ = ereader.join();
            return Err(std::io::Error::new(std::io::ErrorKind::TimedOut, format!("no page after {} seconds; ended", limit.as_secs())));
        }
        std::thread::sleep(std::time::Duration::from_millis(100));
    };
    Ok((status.success(), reader.join().unwrap_or_default(), ereader.join().unwrap_or_default()))
}

#[cfg(all(test, not(windows)))]
mod tests {
    use super::*;
    use std::time::{Duration, Instant};

    #[test]
    fn a_hanging_scanner_is_ended() {
        let mut c = std::process::Command::new("sleep");
        c.arg("30");
        let t = Instant::now();
        let e = run_with_limit(c, Duration::from_millis(300)).unwrap_err();
        assert_eq!(e.kind(), std::io::ErrorKind::TimedOut);
        assert!(t.elapsed() < Duration::from_secs(5));
        let mut c = std::process::Command::new("sh");
        c.args(["-c", "printf P6; echo oops >&2"]);
        let (ok, out, err) = run_with_limit(c, Duration::from_secs(10)).unwrap();
        assert!(ok && out == b"P6" && err == b"oops\n");
    }
}

#[cfg(windows)]
mod wia {
    use std::ffi::OsString;
    use std::os::windows::ffi::OsStringExt;
    use std::path::{Path, PathBuf};
    use windows::Win32::Devices::ImageAcquisition::{IWiaDevMgr2, IWiaItem2, WiaDevMgr2};
    use windows::Win32::Foundation::HWND;
    use windows::Win32::System::Com::{
        CLSCTX_LOCAL_SERVER, COINIT_APARTMENTTHREADED, CoCreateInstance, CoInitializeEx, CoTaskMemFree, CoUninitialize,
    };
    use windows::core::BSTR;

    const SCANNER: i32 = 1; // StiDeviceTypeScanner

    /// The WIA dialogs on their own COM thread: choose the scanner, then scan (flatbed or feeder); WIA writes the
    /// pages as files into `dir` and returns their paths.
    pub fn acquire(dir: &Path) -> Result<Vec<PathBuf>, String> {
        let dir = dir.to_path_buf();
        std::thread::spawn(move || unsafe {
            CoInitializeEx(None, COINIT_APARTMENTTHREADED).ok().map_err(|e| e.to_string())?;
            let result = (|| -> Result<Vec<PathBuf>, String> {
                let mgr: IWiaDevMgr2 = CoCreateInstance(&WiaDevMgr2, None, CLSCTX_LOCAL_SERVER).map_err(|e| e.to_string())?;
                let mut id = BSTR::new();
                mgr.SelectDeviceDlgID(HWND::default(), SCANNER, 0, &mut id).map_err(|e| e.to_string())?;
                if id.is_empty() {
                    return Ok(Vec::new()); // cancelled, or no scanner
                }
                let mut count = 0i32;
                let mut paths: *mut BSTR = std::ptr::null_mut();
                let mut item: Option<IWiaItem2> = None;
                mgr.GetImageDlg(
                    0,
                    &id,
                    HWND::default(),
                    &BSTR::from(dir.to_string_lossy().as_ref()),
                    &BSTR::from("page"),
                    &mut count,
                    &mut paths,
                    &mut item,
                )
                .map_err(|e| e.to_string())?;
                let mut out = Vec::new();
                if !paths.is_null() {
                    for i in 0..count.max(0) as usize {
                        let b: BSTR = std::ptr::read(paths.add(i)); // takes ownership: freed when dropped
                        out.push(PathBuf::from(OsString::from_wide(&b))); // UTF-16 as is, no lossy conversion
                    }
                    CoTaskMemFree(Some(paths as *const _));
                }
                Ok(out)
            })();
            CoUninitialize();
            result
        })
        .join()
        .map_err(|_| "the scanner dialog ended unexpectedly".to_string())?
    }
}
