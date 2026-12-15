#!/usr/bin/env python3
"""Robustness run of Docs against public PDF test collections (plan: docs/plans/pdf-korpus-test.md).

Not part of the test suite: the files are large and their licences mixed or unclear. They are fetched into a cache
outside the repository and never committed or passed on.

  backend/.venv/bin/python scripts/pdf_corpus.py fetch  [--dir DIR]
  backend/.venv/bin/python scripts/pdf_corpus.py run    [--dir DIR] [--out OUT] [--jobs N] [--source NAME] [--limit N]
                                                         [--extra FOLDER …]
  backend/.venv/bin/python scripts/pdf_corpus.py report [--out OUT]

fetch   every collection at its pinned commit (SOURCES) into DIR (default ~/.cache/docs-pdf-corpus), with a list of
        the files and their SHA-256 (DIR/manifest.json).
run     each file once (the same bytes found twice are run once) through a fresh Docs per worker: SQLite, its own data
        folder, text recognition with Tesseract when installed, no language model, no virus scanner, readers in child
        processes with Docs' default limits (DOCS_READ_LIMITS). Per file: the upload as a person does it
        (POST /api/v1/documents/upload: check, quarantine, reading, preview, e-invoice, receipt QR code), the document,
        its original (bit for bit), the thumbnail, a page preview, then the page steps on the stored file (page as PNG,
        QR codes of the pages, payment codes, copying a page, page fingerprints). Results: OUT/results.jsonl.
        The workers see no network (Linux: own network namespace via `unshare -n`, where allowed), and an audit hook in
        every Python process of the run records network connections and started programs.
report  the findings of a run (OUT/report.md): crashes and time or memory limits, network, programs started, active
        content stored as clean, originals changed, text missing where a PDF has a text layer.
"""
import argparse
import hashlib
import json
import os
import re
import select
import shutil
import subprocess
import sys
import tempfile
import time
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
DEFAULT_DIR = Path(os.environ.get("DOCS_PDF_CORPUS", Path.home() / ".cache" / "docs-pdf-corpus"))

# The collections, each at a fixed commit. pdf-association/pdf-corpora is an index of corpora, not files: its git
# repositories of a manageable size are taken here. sample-files.com answers automated downloads only with a bot check:
# its samples are downloaded by hand (https://sample-files.com/documents/pdf/) and given with `run --extra FOLDER`.
SOURCES = [
    {"name": "pentest", "repo": "https://github.com/klausnitzer/pentest-pdf-collection",
     "commit": "faf70c146eb4d833030465ac5d3f5ca7fdbb5ed2", "paths": ["pdf_files"]},
    {"name": "cve-2024-4367", "repo": "https://github.com/codean-labs/pocs",
     "commit": "2401c88190ecb1c4442badbea2ab22ade0304e72", "paths": ["CVE-2024-4367 (PDF.js)"]},
    {"name": "cabinet-of-horrors", "repo": "https://github.com/openpreserve/format-corpus",
     "commit": "be8d9e968cf857859ef2da032baaaa37252bd977", "paths": ["pdfCabinetOfHorrors"]},
    {"name": "pdf20-examples", "repo": "https://github.com/pdf-association/pdf20examples",
     "commit": "c20f2c17bfcc4baab7cfe62e70fae64caf14d5fa", "paths": None},
    {"name": "bfo-pdfa", "repo": "https://github.com/bfosupport/pdfa-testsuite",
     "commit": "c22d80260c7ec975a511f9bfcc6590b7ceb1cf18", "paths": None},
    {"name": "nicar25-worst", "repo": "https://github.com/dwillis/nicar25-pdfs",
     "commit": "148b5433b830753de216464c8c81282bea760d06", "paths": None},
    {"name": "pdfjs-regression", "repo": "https://github.com/mozilla/pdf.js",
     "commit": "9c6a8476a30115733b887ae7b4ba5b7d0bdd6f40", "paths": ["test/pdfs"]},
    {"name": "verapdf", "repo": "https://github.com/veraPDF/veraPDF-corpus",
     "commit": "bb75f4f0073d9350dfd058c0162a367e6fadf25e", "paths": None},
]

# Names that mark active content in a PDF (filecheck._PDF_ACTIVE); found anywhere in the file, inflated streams included
ACTIVE = ("JavaScript", "JS", "Launch", "EmbeddedFile", "EmbeddedFiles", "Collection", "RichMedia", "XFA", "SubmitForm", "ImportData",
          "OnInstantiate")
HARD_TIMEOUT_S = 900  # per file, around everything; Docs' own reader limits are far below
WORKER_RSS_LIMIT_MB = 6000


# --- fetch -------------------------------------------------------------------------------------------------------------

def _git(*args: str, cwd: Path | None = None) -> str:
    env = {**os.environ, "GIT_LFS_SKIP_SMUDGE": "1", "GIT_TERMINAL_PROMPT": "0"}
    return subprocess.run(["git", *args], cwd=cwd, env=env, check=True, capture_output=True, text=True).stdout.strip()


def fetch(base: Path) -> None:
    base.mkdir(parents=True, exist_ok=True)
    manifest = []
    for src in SOURCES:
        dest = base / src["name"]
        have = dest.is_dir() and (dest / ".git").is_dir() and _git("rev-parse", "HEAD", cwd=dest) == src["commit"]
        if not have:
            if dest.exists():
                shutil.rmtree(dest)
            dest.mkdir(parents=True)
            _git("init", "-q", cwd=dest)
            _git("remote", "add", "origin", src["repo"], cwd=dest)
            if src["paths"]:
                _git("sparse-checkout", "set", "--no-cone", *[f"/{p}/" for p in src["paths"]], cwd=dest)
            print(f"{src['name']}: fetching {src['commit'][:12]} …", flush=True)
            _git("fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", src["commit"], cwd=dest)
            _git("checkout", "-q", "FETCH_HEAD", cwd=dest)
        for p in sorted(dest.rglob("*")):
            if ".git" in p.parts or not p.is_file() or p.is_symlink():
                continue
            head = p.open("rb").read(1024)
            if p.suffix.lower() != ".pdf" and b"%PDF-" not in head:
                continue
            data = p.read_bytes()
            manifest.append({"source": src["name"], "path": str(p.relative_to(base)), "size": len(data),
                             "sha256": hashlib.sha256(data).hexdigest()})
        print(f"{src['name']}: {sum(1 for x in manifest if x['source'] == src['name'])} files", flush=True)
    (base / "manifest.json").write_text(json.dumps(manifest, indent=1))
    print(f"{len(manifest)} files, {len({x['sha256'] for x in manifest})} different, list in {base / 'manifest.json'}")


# --- the audit hook ----------------------------------------------------------------------------------------------------

SITECUSTOMIZE = r'''
# Written by scripts/pdf_corpus.py: records network connections and started programs of every Python process of a run.
import os, sys, json, time
_LOG = os.environ.get("PDF_CORPUS_AUDIT")
if _LOG:
    _WATCH = {"socket.connect", "socket.getaddrinfo", "socket.sendto", "subprocess.Popen", "os.system", "os.exec",
              "os.posix_spawn", "os.spawn", "os.fork", "os.startfile", "webbrowser.open", "urllib.Request"}
    _busy = [False]

    def _write(ev, detail):
        line = json.dumps({"t": time.time(), "pid": os.getpid(), "ev": ev, "detail": detail[:400]}) + "\n"
        fd = os.open(_LOG, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        try:
            os.write(fd, line.encode())
        finally:
            os.close(fd)

    def _hook(ev, args):
        if ev not in _WATCH or _busy[0]:
            return
        _busy[0] = True
        try:
            if ev == "socket.connect":
                sock, addr = args
                if getattr(sock, "family", None) in (2, 10):  # AF_INET, AF_INET6 (Unix sockets are the readers' pipes)
                    _write(ev, repr(addr))
            elif ev == "socket.getaddrinfo":
                _write(ev, repr(args[:2]))
            elif ev == "socket.sendto":
                sock, addr = args
                if getattr(sock, "family", None) in (2, 10):
                    _write(ev, repr(addr))
            elif ev == "subprocess.Popen":
                _write(ev, repr(args[1]))
            elif ev in ("os.exec", "os.posix_spawn", "os.spawn"):
                _write(ev, repr(args[:2]))
            elif ev == "os.system":
                _write(ev, repr(args[0]))
            elif ev != "os.fork":
                _write(ev, repr(args)[:300])
        except Exception:
            pass
        finally:
            _busy[0] = False

    sys.addaudithook(_hook)
'''

# Started programs and libraries that belong to the run itself: the readers' fork server (the Python interpreter),
# Tesseract for text recognition, and the libraries Python and PDFium load.
EXPECTED_PROGRAMS = re.compile(r"python|tesseract|forkserver|lib[\w.+-]*\.so|/proc/|unshare", re.I)


# --- one worker --------------------------------------------------------------------------------------------------------

def _independent(path: str) -> dict:
    """What the file holds, read without Docs: active-content names (anywhere, inflated streams included), the page count
    and the length of its text layer (pypdfium2, first 30 pages). Runs in its own process with limits."""
    import resource
    resource.setrlimit(resource.RLIMIT_AS, (2048 * 1024 * 1024,) * 2)
    resource.setrlimit(resource.RLIMIT_CPU, (60, 61))
    data = Path(path).read_bytes()
    pattern = rb"/(" + b"|".join(a.encode() for a in ACTIVE) + rb")(?![A-Za-z0-9])"
    outside = re.sub(rb"stream\r?\n.*?endstream", b"", data, flags=re.S)  # stream bodies hold such names by chance
    names = set(m.decode("latin-1") for m in re.findall(pattern, outside))
    budget = 200 * 1024 * 1024
    for m in re.finditer(rb"stream\r?\n", data):
        if budget <= 0:
            break
        end = data.find(b"endstream", m.end())
        if end < 0:
            break
        try:
            body = zlib.decompressobj().decompress(data[m.end():end], 20 * 1024 * 1024)
        except zlib.error:
            continue
        budget -= len(body)
        for n in re.findall(pattern, body):
            names.add("~" + n.decode())  # inside a stream: may be content (an image, a font) by chance
    out = {"active": sorted(names), "pages": None, "text_chars": None}
    try:
        import pypdfium2 as pdfium
        pdf = pdfium.PdfDocument(data)
        out["pages"] = len(pdf)
        chars = 0
        for i in range(min(len(pdf), 30)):
            chars += len(re.sub(r"\s+", "", pdf[i].get_textpage().get_text_range()))
        out["text_chars"] = chars
    except Exception as exc:  # noqa: BLE001
        out["error"] = f"{type(exc).__name__}: {exc}"[:200]
    return out


def _independent_isolated(path: str) -> dict:
    import multiprocessing as mp
    ctx = mp.get_context("forkserver")
    with ctx.Pool(1) as pool:
        res = pool.apply_async(_independent, (path,))
        try:
            return res.get(90)
        except Exception as exc:  # noqa: BLE001
            return {"error": f"{type(exc).__name__}: {exc}"[:200]}


def _rss_mb() -> int:
    for line in open("/proc/self/status"):
        if line.startswith("VmRSS:"):
            return int(line.split()[1]) // 1024
    return 0


def worker(wid: int, out: Path) -> None:
    """Reads jobs (JSON lines) from stdin, answers each with one JSON line on stdout."""
    sys.path.insert(0, str(BACKEND))
    os.environ.setdefault("DOCS_READ_LIMITS", "1")
    os.environ["DOCS_ALLOWED_HOSTS"] = "testserver"
    home = Path(tempfile.mkdtemp(prefix=f"docs-corpus-{wid}-", dir=out))
    os.environ["DOCS_CONSUME_ROOT"] = str(home / "consume")
    from app.config import settings
    url = f"sqlite:///{home / 'docs.sqlite3'}"
    settings.database_url, settings.data_dir, settings.storage_dir = url, home, home / "files"
    settings.secret_key = "pdf-corpus-run"
    for key in ("ocr_url", "llm_url", "embed_url", "erp_url", "clamav_host"):
        setattr(settings, key, "")
    settings.ocr = "tesseract" if shutil.which("tesseract") else "off"
    from fastapi.testclient import TestClient
    from app import sandbox
    from app.main import create_app
    app = create_app(url, jobs=False)
    api = "/api/v1"
    stdout = sys.stdout
    sys.stdout = sys.stderr  # whatever Docs prints goes to the log, the answers alone to stdout
    with TestClient(app, raise_server_exceptions=False) as c:
        for line in sys.stdin:
            job = json.loads(line)
            path, steps, t0 = job["file"], {}, time.monotonic()
            data = Path(path).read_bytes()
            sha = hashlib.sha256(data).hexdigest()
            rec = {"source": job["source"], "path": job["path"], "sha256": sha, "size": len(data), "started": time.time(), "worker": wid}

            def step(name, fn):
                s0 = time.monotonic()
                try:
                    got = fn()
                    steps[name] = {"ok": True, "s": round(time.monotonic() - s0, 2), **(got or {})}
                except Exception as exc:  # noqa: BLE001
                    steps[name] = {"ok": False, "s": round(time.monotonic() - s0, 2), "error": f"{type(exc).__name__}: {exc}"[:300]}

            up = {}

            def upload():
                r = c.post(f"{api}/documents/upload", files={"files": (Path(path).name, data, "application/pdf")})
                up["status"] = r.status_code
                body = r.json() if r.headers.get("content-type", "").startswith("application/json") else {"raw": r.text[:300]}
                added, errors = body.get("added") or [], body.get("errors") or []
                if added:
                    up["doc"] = added[0]
                    return {"http": r.status_code, "outcome": "stored"}
                err = errors[0] if errors else body
                return {"http": r.status_code, "outcome": err.get("code") or "error", "detail": str(err.get("detail") or err)[:400],
                        "reasons": (err.get("check") or {}).get("reasons") or err.get("reasons") or [str(err.get("message") or "")[:300]]}
            step("upload", upload)
            doc = up.get("doc")
            if doc:
                did = doc["id"]

                def detail():
                    d = c.get(f"{api}/documents/{did}").json()
                    up["detail"] = d
                    main = next((f for f in d.get("files") or [] if f.get("role") == "main"), None) or {}
                    fields = d.get("fields") or {}
                    return {"text_chars": len(re.sub(r"\s+", "", d.get("text") or "")), "text_source": d.get("text_source"),
                            "pages": main.get("pages"), "check": main.get("check_result"),
                            "notes": [str(v)[:200] for k, v in fields.items() if "note" in k],
                            "einvoice": "_einvoice" in fields, "receipt": "_receipt" in fields}
                step("detail", detail)

                def original():
                    r = c.get(f"{api}/documents/{did}/original")
                    return {"http": r.status_code, "equal": hashlib.sha256(r.content).hexdigest() == sha}
                step("original", original)

                def thumb():
                    r = c.get(f"{api}/documents/{did}/thumbnail")
                    return {"http": r.status_code, "bytes": len(r.content)}
                step("thumbnail", thumb)

                def preview():
                    r = c.get(f"{api}/documents/{did}/page/1", params={"w": 800})
                    return {"http": r.status_code, "bytes": len(r.content)}
                step("page_preview", preview)
                stored = data
                step("page_png", lambda: {"pages": sandbox.page_png(stored, "application/pdf", 1)[1]})
                step("codes", lambda: {"pages": len(sandbox.codes(stored, "application/pdf", 3, scale=1.5).get("pages") or [])})
                step("payment_qr", lambda: {"codes": len(sandbox.payment_qr(stored, "application/pdf"))})
                step("assemble", lambda: {"bytes": len(sandbox.assemble([(stored, "application/pdf")], [[(0, 0, 0)]])[0])})
                step("prints", lambda: {"keys": len(sandbox.page_prints(stored, "application/pdf"))})
            rec["steps"] = steps
            rec["unchanged_on_disk"] = hashlib.sha256(Path(path).read_bytes()).hexdigest() == sha
            rec["independent"] = _independent_isolated(path)
            rec["s"] = round(time.monotonic() - t0, 2)
            rec["rss_mb"] = _rss_mb()
            rec["ended"] = time.time()
            stdout.write(json.dumps(rec) + "\n")
            stdout.flush()
            if rec["rss_mb"] > WORKER_RSS_LIMIT_MB:
                break  # the coordinator starts a fresh worker


# --- the run -----------------------------------------------------------------------------------------------------------

class Worker:
    def __init__(self, wid: int, out: Path, netns: bool):
        self.wid = wid
        hook = out / "hook"
        env = {**os.environ, "PYTHONPATH": f"{hook}{os.pathsep}{os.environ.get('PYTHONPATH', '')}",
               "PDF_CORPUS_AUDIT": str(out / f"audit-{wid}.jsonl"), "PYTHONUNBUFFERED": "1"}
        cmd = [sys.executable, str(Path(__file__).resolve()), "worker", "--out", str(out), "--wid", str(wid)]
        if netns:
            cmd = ["unshare", "-n", *cmd]
        self.log = open(out / f"worker-{wid}.log", "ab")
        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.log, env=env,
                                     start_new_session=True)
        self.job: dict | None = None
        self.since = 0.0
        self.buf = b""

    def give(self, job: dict) -> None:
        self.job, self.since = job, time.monotonic()
        assert self.proc.stdin is not None
        self.proc.stdin.write((json.dumps(job) + "\n").encode())
        self.proc.stdin.flush()

    def kill(self) -> None:
        import signal
        try:
            os.killpg(self.proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        self.proc.wait()
        self.log.close()


def _local(folder: Path) -> list[dict]:
    """PDFs from a folder of one's own (e.g. the samples of sample-files.com, downloaded by hand): source = folder name."""
    out = []
    for p in sorted(folder.rglob("*")):
        if p.is_file() and not p.is_symlink() and (p.suffix.lower() == ".pdf" or b"%PDF-" in p.open("rb").read(1024)):
            data = p.read_bytes()
            out.append({"source": folder.name, "path": f"{folder.name}/{p.relative_to(folder)}", "size": len(data),
                        "sha256": hashlib.sha256(data).hexdigest(), "file": str(p)})
    return out


def run(base: Path, out: Path, jobs: int, source: str | None, limit: int | None, netns: bool, extra: list[Path] | None = None) -> None:
    manifest = json.loads((base / "manifest.json").read_text()) if (base / "manifest.json").exists() else []
    manifest = [{**x, "file": str(base / x["path"])} for x in manifest] + [x for f in extra or [] for x in _local(f)]
    seen, todo = set(), []
    for x in manifest:
        if (source and x["source"] != source) or x["sha256"] in seen:
            continue
        seen.add(x["sha256"])
        todo.append(x)
    out.mkdir(parents=True, exist_ok=True)
    results = out / "results.jsonl"
    done = set()
    if results.exists():  # a run picks up where it stopped
        done = {json.loads(line)["sha256"] for line in results.read_text().splitlines() if line.strip()}
    todo = [x for x in todo if x["sha256"] not in done]
    todo.sort(key=lambda x: x["size"])
    if limit:
        todo = todo[:limit]
    (out / "hook").mkdir(exist_ok=True)
    (out / "hook" / "sitecustomize.py").write_text(SITECUSTOMIZE)
    if netns and subprocess.run(["unshare", "-n", "true"], capture_output=True).returncode != 0:
        print("No network namespace allowed here: the workers keep the network; the audit hook still records it.")
        netns = False
    print(f"{len(todo)} files, {jobs} workers, network namespace: {'yes' if netns else 'no'}", flush=True)
    pool = [Worker(i, out, netns) for i in range(jobs)]
    queue = list(reversed(todo))
    total, n, t0 = len(todo), 0, time.monotonic()
    with results.open("a") as res:
        while pool:
            for w in list(pool):
                if w.job is None:
                    if not queue:
                        w.kill()
                        pool.remove(w)
                        continue
                    w.give(queue.pop())
            if not pool:
                break
            ready, _, _ = select.select([w.proc.stdout for w in pool], [], [], 5)
            now = time.monotonic()
            for w in list(pool):
                line = None
                if w.proc.stdout in ready:
                    chunk = os.read(w.proc.stdout.fileno(), 1 << 20)
                    w.buf += chunk
                    if b"\n" in w.buf:
                        raw, w.buf = w.buf.split(b"\n", 1)
                        line = raw.decode()
                    elif not chunk:  # the worker died
                        line = ""
                if line is None and now - w.since > HARD_TIMEOUT_S:
                    line = ""
                if line is None:
                    continue
                job = w.job or {}
                if line:
                    rec = json.loads(line)
                else:
                    code = w.proc.poll()
                    rec = {"source": job.get("source"), "path": job.get("path"), "sha256": job.get("sha256"), "size": job.get("size"),
                           "worker": w.wid, "started": time.time() - (now - w.since), "ended": time.time(),
                           "s": round(now - w.since, 1),
                           "fatal": f"worker ended (exit code {code})" if code is not None else f"no answer within {HARD_TIMEOUT_S} s"}
                res.write(json.dumps(rec) + "\n")
                res.flush()
                n += 1
                w.job = None
                if not line or w.proc.poll() is not None:
                    w.kill()
                    pool.remove(w)
                    pool.append(Worker(w.wid, out, netns))
                if n % 50 == 0 or n == total:
                    print(f"{n}/{total} ({time.monotonic() - t0:.0f} s)", flush=True)
    print(f"done: {results}")


# --- the report --------------------------------------------------------------------------------------------------------

def report(out: Path) -> str:
    recs = [json.loads(x) for x in (out / "results.jsonl").read_text().splitlines() if x.strip()]
    audit = []
    for f in sorted(out.glob("audit-*.jsonl")):
        wid = int(f.stem.split("-")[1])
        for x in f.read_text().splitlines():
            try:
                audit.append({**json.loads(x), "worker": wid})
            except ValueError:
                continue
    by_worker: dict[int, list] = {}
    for r in recs:
        by_worker.setdefault(r.get("worker", -1), []).append(r)

    def owner(ev):  # the file a worker was on when the event happened
        for r in by_worker.get(ev["worker"], []):
            if r.get("started", 0) - 1 <= ev["t"] <= r.get("ended", 0) + 1:
                return r.get("path")
        return None

    net = [a for a in audit if a["ev"] in ("socket.connect", "socket.sendto", "socket.getaddrinfo", "urllib.Request", "webbrowser.open")
           and not re.search(r"testserver|127\.0\.0\.1|localhost|'::1'", a["detail"])]
    progs = [a for a in audit if a["ev"] in ("subprocess.Popen", "os.system", "os.exec", "os.posix_spawn", "os.spawn", "os.startfile")
             and not EXPECTED_PROGRAMS.search(a["detail"])]
    lines = [f"# PDF corpus run — {time.strftime('%Y-%m-%d %H:%M')}", ""]
    outcomes: dict[str, int] = {}
    for r in recs:
        o = "fatal" if "fatal" in r else (r["steps"].get("upload", {}).get("outcome") or "error")
        outcomes[o] = outcomes.get(o, 0) + 1
    srcs: dict[str, int] = {}
    for r in recs:
        srcs[r["source"]] = srcs.get(r["source"], 0) + 1
    lines += [f"Files: {len(recs)} ({', '.join(f'{k} {v}' for k, v in sorted(srcs.items()))})",
              f"Outcome of the upload: {', '.join(f'{k} {v}' for k, v in sorted(outcomes.items()))}", ""]

    def section(title, rows, fmt):
        lines.append(f"## {title} ({len(rows)})")
        lines.append("")
        lines.extend(f"- {fmt(x)}" for x in rows[:200])
        if len(rows) > 200:
            lines.append(f"- … {len(rows) - 200} more")
        lines.append("")

    section("Worker died or hung (outside Docs' limits)", [r for r in recs if "fatal" in r], lambda r: f"{r['path']}: {r['fatal']}")
    up_err = [r for r in recs if "fatal" not in r and (not r["steps"]["upload"].get("ok") or r["steps"]["upload"].get("http", 0) >= 500)]
    section("Upload failed with a server error", up_err, lambda r: f"{r['path']}: {r['steps']['upload']}")
    limits = []
    for r in recs:
        for name, st in (r.get("steps") or {}).items():
            text = json.dumps(st)
            if re.search(r"time limit|memory limit|stopped by signal|ended without result|MemoryError", text):
                limits.append((r, name, text[:300]))
    section("Reader limit reached (time, memory, crash in a child)", limits, lambda x: f"{x[0]['path']} [{x[1]}]: {x[2]}")
    slow = sorted([r for r in recs if "fatal" not in r and r["steps"]["upload"].get("s", 0) > 30], key=lambda r: -r["steps"]["upload"]["s"])
    section("Slow uploads (> 30 s)", slow, lambda r: f"{r['path']}: upload {r['steps']['upload']['s']} s, {r['size'] // 1024} KiB")
    errs = []
    for r in recs:
        for name, st in (r.get("steps") or {}).items():
            if name != "upload" and not st.get("ok"):
                errs.append((r, name, st.get("error")))
            elif name in ("original", "thumbnail", "page_preview") and st.get("http", 200) >= 500:
                errs.append((r, name, f"HTTP {st['http']}"))
    section("Step errors after storing", errs, lambda x: f"{x[0]['path']} [{x[1]}]: {x[2]}")
    section("Network requests", net, lambda a: f"{owner(a)}: {a['ev']} {a['detail']}")
    section("Programs started (other than the run's own)", progs, lambda a: f"{owner(a)}: {a['ev']} {a['detail']}")
    changed = [r for r in recs if "fatal" not in r and (r["steps"].get("original", {}).get("equal") is False or not r.get("unchanged_on_disk", True))]
    section("Original not bit for bit", changed, lambda r: r["path"])
    active_clean = [r for r in recs if "fatal" not in r and r["steps"]["upload"].get("outcome") == "stored"
                    and [a for a in (r.get("independent") or {}).get("active", []) if not a.startswith("~")]]
    section("Stored as clean although an active-content name is in the file (outside streams; check by hand)", active_clean,
            lambda r: f"{r['path']}: {', '.join(a for a in r['independent']['active'] if not a.startswith('~'))}")
    active_stream = [r for r in recs if "fatal" not in r and r["steps"]["upload"].get("outcome") == "stored"
                     and not [a for a in (r.get("independent") or {}).get("active", []) if not a.startswith("~")]
                     and (r.get("independent") or {}).get("active")]
    section("Stored as clean, active-content name only inside an inflated stream (often chance; check by hand)", active_stream,
            lambda r: f"{r['path']}: {', '.join(r['independent']['active'])}")
    missing = [r for r in recs if "fatal" not in r and r["steps"].get("detail", {}).get("text_chars") == 0
               and ((r.get("independent") or {}).get("text_chars") or 0) >= 50]
    section("No text although the PDF has a text layer", missing,
            lambda r: f"{r['path']}: text layer {r['independent']['text_chars']} characters, Docs 0 ({r['steps']['detail'].get('text_source')}; "
                      f"{'; '.join(r['steps']['detail'].get('notes') or [])})")
    quarantined = [r for r in recs if "fatal" not in r and r["steps"]["upload"].get("outcome") == "quarantined"]
    section("Quarantined (for review: reasons)", quarantined, lambda r: f"{r['path']}: {' '.join(r['steps']['upload'].get('reasons') or [])}")
    rejected = [r for r in recs if "fatal" not in r and r["steps"]["upload"].get("outcome") not in ("stored", "quarantined")]
    section("Not stored for another reason", rejected, lambda r: f"{r['path']}: {r['steps']['upload'].get('outcome')} {r['steps']['upload'].get('detail', '')[:200]}")
    times = sorted(r["steps"]["upload"].get("s", 0) for r in recs if "fatal" not in r)
    if times:
        lines += ["## Times", "", f"Upload: median {times[len(times) // 2]} s, 95 % {times[int(len(times) * .95)]} s, max {times[-1]} s; "
                  f"worker memory max {max(r.get('rss_mb', 0) for r in recs)} MB", ""]
    text = "\n".join(lines)
    (out / "report.md").write_text(text)
    return text


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("--dir", type=Path, default=DEFAULT_DIR)
    r = sub.add_parser("run")
    r.add_argument("--dir", type=Path, default=DEFAULT_DIR)
    r.add_argument("--out", type=Path, default=DEFAULT_DIR / "run")
    r.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    r.add_argument("--source")
    r.add_argument("--limit", type=int)
    r.add_argument("--extra", type=Path, action="append", help="also the PDFs of this folder (repeatable; not fetched)")
    r.add_argument("--no-netns", action="store_true", help="keep the network (the audit hook still records it)")
    g = sub.add_parser("report")
    g.add_argument("--out", type=Path, default=DEFAULT_DIR / "run")
    w = sub.add_parser("worker")
    w.add_argument("--out", type=Path, required=True)
    w.add_argument("--wid", type=int, required=True)
    a = p.parse_args()
    if a.cmd == "fetch":
        fetch(a.dir)
    elif a.cmd == "run":
        run(a.dir, a.out, a.jobs, a.source, a.limit, not a.no_netns, a.extra)
        print(report(a.out))
    elif a.cmd == "report":
        print(report(a.out))
    else:
        worker(a.wid, a.out)


if __name__ == "__main__":
    main()
