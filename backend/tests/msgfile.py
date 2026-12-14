"""Test helper: writes small Compound File Binary files and Outlook messages after [MS-CFB] and [MS-OXMSG], so the
reader (app/cfb.py, app/mailtext.py) is tested against files laid out like Outlook's: 512-byte sectors, streams under
4096 bytes in the mini stream, storages for recipients and attachments, fixed-length properties in their own stream."""
import struct
from datetime import datetime, timezone

END, FREE, FATSECT = 0xFFFFFFFE, 0xFFFFFFFF, 0xFFFFFFFD
SS, MS, CUTOFF = 512, 64, 4096


def compound(streams: dict[str, bytes]) -> bytes:
    """A compound file from {"path/inside": bytes}; storages are made from the paths."""
    # directory: index 0 is the root; storages and streams after it
    entries = [{"name": "Root Entry", "type": 5, "children": [], "data": b""}]
    index = {"": 0}
    for path in sorted(streams):
        parts = path.split("/")
        for i in range(1, len(parts)):
            key = "/".join(parts[:i])
            if key not in index:
                index[key] = len(entries)
                entries.append({"name": parts[i - 1], "type": 1, "children": [], "data": b""})
                entries[index["/".join(parts[:i - 1])]]["children"].append(index[key])
        index[path] = len(entries)
        entries.append({"name": parts[-1], "type": 2, "children": [], "data": streams[path]})
        entries[index["/".join(parts[:-1])]]["children"].append(index[path])
    # small streams into the mini stream
    mini, minifat = bytearray(), []
    for e in entries:
        if e["type"] == 2 and len(e["data"]) < CUTOFF:
            n = (len(e["data"]) + MS - 1) // MS
            e["start"] = len(minifat) if n else END
            minifat += [len(minifat) + k + 1 for k in range(n)]
            if n:
                minifat[-1] = END
            mini += e["data"].ljust(n * MS, b"\0")
    entries[0]["data"] = bytes(mini)
    # sectors: big streams, the mini stream, the mini FAT, the directory, then the FAT
    sectors: list[bytes] = []
    fat: list[int] = []

    def put(data: bytes) -> int:
        n = max(1, (len(data) + SS - 1) // SS)
        start = len(sectors)
        for k in range(n):
            sectors.append(data[k * SS:(k + 1) * SS].ljust(SS, b"\0"))
            fat.append(start + k + 1)
        fat[-1] = END
        return start
    for e in entries:
        if (e["type"] == 2 and len(e["data"]) >= CUTOFF) or (e["type"] == 5 and e["data"]):
            e["start"] = put(e["data"])
    mfat_start = put(struct.pack(f"<{len(minifat)}I", *minifat)) if minifat else END
    n_mfat = (len(minifat) * 4 + SS - 1) // SS
    for e in entries:  # the children of a storage as a chain of right siblings (a valid, if unbalanced, tree)
        for a, b in zip(e["children"], e["children"][1:]):
            entries[a]["right"] = b
    dir_raw = bytearray()
    for e in entries:
        name = e["name"].encode("utf-16-le") + b"\0\0"
        child = e["children"][0] if e["children"] else FREE
        start = e.get("start", END if e["type"] != 1 else 0)
        size = len(e["data"]) if e["type"] in (2, 5) else 0
        dir_raw += (name.ljust(64, b"\0") + struct.pack("<HBB", len(name), e["type"], 1) +
                    struct.pack("<III", FREE, e.get("right", FREE), child) + b"\0" * 16 + b"\0" * 4 + b"\0" * 16 +
                    struct.pack("<IQ", start, size))
    dir_start = put(bytes(dir_raw).ljust(((len(dir_raw) + SS - 1) // SS) * SS, b"\0"))
    # FAT sectors (they describe themselves too)
    n_fat = 1
    while (len(sectors) + n_fat) > n_fat * (SS // 4):
        n_fat += 1
    fat_start = len(sectors)
    fat += [FATSECT] * n_fat
    fat += [FREE] * (n_fat * (SS // 4) - len(fat))
    for k in range(n_fat):
        sectors.append(struct.pack(f"<{SS // 4}I", *fat[k * (SS // 4):(k + 1) * (SS // 4)]))
    difat = [fat_start + k for k in range(n_fat)] + [FREE] * (109 - n_fat)
    header = (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 16 + struct.pack("<HHHHH", 0x3E, 3, 0xFFFE, 9, 6) + b"\0" * 6 +
              struct.pack("<IIIIIIIII", 0, n_fat, dir_start, 0, CUTOFF, mfat_start, n_mfat, END, 0) + struct.pack("<109I", *difat))
    return header + b"".join(sectors)


def _filetime(d: datetime) -> int:
    return int((d - datetime(1601, 1, 1, tzinfo=timezone.utc)).total_seconds() * 10_000_000)


def _props(fixed: dict[int, tuple[int, bytes]], header: int) -> bytes:
    out = b"\0" * header
    for pid, (kind, value) in fixed.items():
        out += struct.pack("<II", (pid << 16) | kind, 6) + value.ljust(8, b"\0")
    return out


def _u(s: str) -> bytes:
    return s.encode("utf-16-le")


def outlook(subject: str, sender: str, sender_addr: str, body: str | None = None, html: str | None = None, rtf: bytes | None = None,
            to: list[tuple[str, str]] = (), cc: list[tuple[str, str]] = (), sent: datetime | None = None,
            attachments: list[tuple[str, bytes]] = (), headers: str | None = None) -> bytes:
    """An Outlook message (.msg) with the given properties."""
    s: dict[str, bytes] = {"__substg1.0_0037001F": _u(subject), "__substg1.0_0C1A001F": _u(sender), "__substg1.0_5D01001F": _u(sender_addr),
                           "__substg1.0_0E04001F": _u("; ".join(n for n, _ in to))}
    if body is not None:
        s["__substg1.0_1000001F"] = _u(body)
    if html is not None:
        s["__substg1.0_10130102"] = html.encode("utf-8")
    if rtf is not None:
        s["__substg1.0_10090102"] = rtf
    if headers is not None:
        s["__substg1.0_007D001F"] = _u(headers)
    fixed: dict[int, tuple[int, bytes]] = {0x3FDE: (0x0003, struct.pack("<i", 65001))}
    if sent is not None:
        fixed[0x0039] = (0x0040, struct.pack("<Q", _filetime(sent)))
    s["__properties_version1.0"] = _props(fixed, 32)
    for i, (kind, people) in enumerate([(1, to), (2, cc)]):
        for k, (name, addr) in enumerate(people):
            p = f"__recip_version1.0_#{i * 100 + k:08X}/"
            s[p + "__substg1.0_3001001F"] = _u(name)
            s[p + "__substg1.0_39FE001F"] = _u(addr)
            s[p + "__properties_version1.0"] = _props({0x0C15: (0x0003, struct.pack("<i", kind))}, 8)
    for k, (name, data) in enumerate(attachments):
        p = f"__attach_version1.0_#{k:08X}/"
        s[p + "__substg1.0_3707001F"] = _u(name)
        s[p + "__substg1.0_37010102"] = data
        s[p + "__properties_version1.0"] = _props({}, 8)
    return compound(s)


def lzfu(rtf: bytes) -> bytes:
    """RTF as compressed RTF without real compression (only literals), which the reader must read the same way."""
    body = bytearray()
    for k in range(0, len(rtf), 8):
        chunk = rtf[k:k + 8]
        body += b"\0" + chunk
    # end marker: a reference to the current write position
    pos = (207 + len(rtf)) % 4096
    body += b"\x01" + struct.pack(">H", pos << 4)
    return struct.pack("<IIII", len(body) + 12, len(rtf), 0x75465A4C, 0) + bytes(body)
