#!/usr/bin/env python3
"""Decrypt the files Docs keeps on the disk, without Docs.

Needs Python 3.9 or newer and the package `cryptography` (pip install cryptography), and the key: the value of
DOCS_FILES_KEY in .env, or the file files.key in Docs' data folder.

    python docs-decrypt.py --key-file files.key --out readable files/
    python docs-decrypt.py --key-file files.key --out readable --database docs.sqlite3 files/

The first form names every file by its number in the storage. With --database (SQLite installations) the originals get
their date and title; the previews and other files Docs made itself are left out. Nothing is changed or deleted in the
storage; files that are not encrypted are copied as they are.

The format, for writing this again in another language: 16 bytes 93 "DOCS-ENC" 0D 0A 1A 0A 00 00 01, 8 bytes key id (the
first 8 bytes of SHA-256("docs-files-key" + key)), 12 bytes nonce, then AES-256-GCM ciphertext with its 16-byte tag at the
end; additional authenticated data are the first 24 bytes. The key is 32 bytes in Base64 or hexadecimal.
"""
import argparse
import base64
import hashlib
import os
import re
import sqlite3
import sys
from pathlib import Path

MAGIC = b"\x93DOCS-ENC\r\n\x1a\n\x00\x00\x01"
KINDS = [(b"%PDF", ".pdf"), (b"\x89PNG", ".png"), (b"\xff\xd8\xff", ".jpg"), (b"GIF8", ".gif"), (b"II*\x00", ".tif"),
         (b"MM\x00*", ".tif"), (b"PK\x03\x04", ".zip"), (b"<?xml", ".xml")]


def read_keys(text):
    keys = {}
    lines = [x for x in text.splitlines() if not x.lstrip().startswith("#")]
    for word in " ".join(lines).replace(",", " ").split():
        try:
            raw = bytes.fromhex(word) if len(word) == 64 else base64.b64decode(word.replace("-", "+").replace("_", "/") + "=" * (-len(word) % 4), validate=True)
        except ValueError:
            raw = b""
        if len(raw) != 32:
            sys.exit("This is not a key: 32 bytes in Base64 or hexadecimal are expected.")
        keys[hashlib.sha256(b"docs-files-key" + raw).digest()[:8]] = raw
    return keys


def decrypt(data, keys):
    if not data.startswith(MAGIC):
        return data
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    key = keys.get(data[16:24])
    if key is None:
        raise ValueError(f"needs another key ({data[16:24].hex()})")
    try:
        return AESGCM(key).decrypt(data[24:36], data[36:], data[:24])
    except InvalidTag:
        raise ValueError("is damaged") from None


def extension(data):
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return next((ext for start, ext in KINDS if data.startswith(start)), "")


def names_from(database):
    """Readable names of the originals by storage key, and their checksums."""
    uri = Path(database).resolve().as_uri() + "?mode=ro"
    query = ("SELECT f.storage_key, f.sha256, f.filename, f.role, f.version, f.id, d.title, COALESCE(d.doc_date, substr(d.created_at, 1, 10)) "
                       "FROM stored_file f JOIN document d ON d.id = f.document_id WHERE f.role <> 'derived'")
    try:
        rows = sqlite3.connect(uri, uri=True).execute(query).fetchall()
    except sqlite3.OperationalError:  # a copy on a read-only disk
        rows = sqlite3.connect(uri + "&immutable=1", uri=True).execute(query).fetchall()
    out = {}
    for key, sha, filename, role, version, fid, title, day in rows:
        title = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", title or filename).strip(" .")[:80] or "document"
        what = f"v{version}" if role == "main" else role
        ext = re.sub(r"[^\w.]", "", Path(filename).suffix)[:10]
        out[key] = (f"{str(day)[:4]}/{str(day)[:10]}_{title}_{what}_{fid[:8]}{ext}", sha)
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("source", type=Path, help="the storage folder (…/files) or a single file in it")
    p.add_argument("--key-file", type=Path, help="files.key, or any text file with the key; without it: DOCS_FILES_KEY from the environment")
    p.add_argument("--out", type=Path, required=True, help="folder for the readable files (made if missing)")
    p.add_argument("--database", type=Path, help="docs.sqlite3 (a copy, or with Docs stopped): readable names")
    a = p.parse_args()
    keys = read_keys(a.key_file.read_text(encoding="utf-8-sig") if a.key_file else os.environ.get("DOCS_FILES_KEY", ""))
    if a.source.is_file():
        files = [(a.source, a.source.name)]
    else:
        files = sorted((f, f.relative_to(a.source).as_posix()) for f in a.source.rglob("*") if f.is_file() and f.suffix != ".turn")
    names = names_from(a.database) if a.database else None
    if names is not None and a.source.is_file():
        names = {Path(k).name: v for k, v in names.items()}
    if not files:
        sys.exit(f"No files in {a.source}.")
    done, bad = 0, 0
    for path, key in files:
        if names is not None and key not in names:
            continue
        try:
            data = decrypt(path.read_bytes(), keys)
            if names is not None and hashlib.sha256(data).hexdigest() != names[key][1]:
                raise ValueError("does not match its checksum")
            target = a.out / (names[key][0] if names is not None else key + extension(data))
            target.parent.mkdir(parents=True, exist_ok=True)
            with open(target, "xb") as fh:
                fh.write(data)
        except (OSError, ValueError) as exc:
            print(f"{key}: {exc}", file=sys.stderr)
            bad += 1
            continue
        done += 1
    print(f"{done} files written to {a.out}" + (f", {bad} could not be read" if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
