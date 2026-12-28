//! The archive as a drive against a running Docs (Linux, FUSE): mount, drill down, read a file, a refused delete, a
//! file dropped into "Eingang". Not part of the normal tests:
//!
//!     DOCS_DRIVE_URL=http://127.0.0.1:9001 DOCS_DRIVE_TOKEN=dsk_… DOCS_DRIVE_PATH="Schlagworte/A/B" \
//!         cargo test --test drive_live -- --ignored --nocapture
//!
//! DOCS_DRIVE_TOKEN may be left out for a Docs without sign-in. DOCS_DRIVE_PATH: a folder that holds at least one file.

#[cfg(target_os = "linux")]
#[test]
#[ignore]
fn live_mount() {
    use docs_desktop_lib::drive::{HttpSource, Refused, Tree, Upload};
    use docs_desktop_lib::drive_fuse::{DriveFs, mount};
    use std::path::Path;
    use std::sync::Arc;

    let url = std::env::var("DOCS_DRIVE_URL").expect("DOCS_DRIVE_URL");
    let token = std::env::var("DOCS_DRIVE_TOKEN").ok().filter(|t| !t.is_empty());
    let path = std::env::var("DOCS_DRIVE_PATH").unwrap_or_else(|_| "Schlagworte".into());
    let base = std::env::temp_dir().join(format!("docs-drive-live-{}", std::process::id()));
    let mnt = base.join("Docs (Test)");
    let queued = base.join("queued");
    std::fs::create_dir_all(&queued).unwrap();
    let tree = Arc::new(Tree::new(Box::new(HttpSource::new(&url, token, "de")), Some("Eingang".into())));
    tree.poll().expect("change token");
    let q = queued.clone();
    let upload: Upload = Arc::new(move |p: &Path, n: &str| std::fs::copy(p, q.join(n)).map(|_| ()).map_err(|e| e.to_string()));
    let refused: Refused = Arc::new(|| eprintln!("(the app would say: the drive is read only)"));
    let session = mount(DriveFs::new(tree, base.join("staging"), upload, refused), &mnt, "Test").expect("mount");
    let show = |p: &Path| {
        let mut v: Vec<String> = std::fs::read_dir(p).unwrap().flatten().map(|e| e.file_name().to_string_lossy().to_string()).collect();
        v.sort();
        println!("ls {:?}\n  {}", p.strip_prefix(&base).unwrap_or(p), v.join("\n  "));
        v
    };
    show(&mnt);
    fn walk(p: &Path, depth: usize, out: &mut Vec<String>, base: &Path) {
        let Ok(rd) = std::fs::read_dir(p) else { return };
        let mut kids: Vec<_> = rd.flatten().map(|e| e.path()).collect();
        kids.sort();
        for k in kids {
            out.push(format!("{}{}", "  ".repeat(depth), k.strip_prefix(base).unwrap().display()));
            if k.is_dir() && depth < 3 {
                walk(&k, depth + 1, out, base);
            }
        }
    }
    let mut tree_lines = Vec::new();
    walk(&mnt, 0, &mut tree_lines, &mnt);
    println!("tree (3 levels):\n{}", tree_lines.join("\n"));
    let dir = mnt.join(&path);
    let names = show(&dir);
    let file = names.iter().map(|n| dir.join(n)).find(|p| p.is_file()).expect("a file in DOCS_DRIVE_PATH");
    let data = std::fs::read(&file).unwrap();
    println!(
        "cat {:?}: {} bytes, starts {:?}",
        file.file_name().unwrap(),
        data.len(),
        String::from_utf8_lossy(&data[..data.len().min(40)])
    );
    assert_eq!(data.len() as u64, std::fs::metadata(&file).unwrap().len());
    let err = std::fs::remove_file(&file).unwrap_err();
    println!("rm: {err}");
    assert_eq!(err.raw_os_error(), Some(30)); // EROFS
    std::fs::write(mnt.join("Eingang/eingeworfen.txt"), b"in den Eingang gelegt").unwrap();
    for _ in 0..50 {
        if queued.join("eingeworfen.txt").is_file() {
            break;
        }
        std::thread::sleep(std::time::Duration::from_millis(40));
    }
    assert!(queued.join("eingeworfen.txt").is_file());
    println!("Eingang: queued for upload, folder now {:?}", show(&mnt.join("Eingang")));
    drop(session);
    let _ = std::fs::remove_dir_all(&base);
}
