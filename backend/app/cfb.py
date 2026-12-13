"""A small read-only reader for Compound File Binary files (the container of Outlook .msg files and old Office files),
written from Microsoft's open specification [MS-CFB]. Only the standard library; every chain and the directory tree
are followed with limits and loop checks, so a damaged or hostile file ends in ValueError, never in a hang.

Used for Outlook messages (mailtext.py); it runs where files from outside are read (the sandbox, if set up).
"""
import struct

SIGNATURE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
FREESECT, ENDOFCHAIN, FATSECT, DIFSECT = 0xFFFFFFFF, 0xFFFFFFFE, 0xFFFFFFFD, 0xFFFFFFFC
NOSTREAM = 0xFFFFFFFF
MAX_ENTRIES = 50_000
MAX_STREAM = 64 * 1024 * 1024


class CompoundFile:
    """The streams of a compound file by path ("__substg1.0_0037001F", "__attach_version1.0_#00000000/…")."""

    def __init__(self, data: bytes):
        if len(data) < 512 or data[:8] != SIGNATURE:
            raise ValueError("not a compound file")
        self.data = data
        (minor, major, order, sshift, mshift) = struct.unpack_from("<HHHHH", data, 0x18)
        if order != 0xFFFE or major not in (3, 4) or sshift not in (9, 12) or mshift != 6:
            raise ValueError("unsupported compound file header")
        self.ssize, self.msize = 1 << sshift, 1 << mshift
        (n_fat, first_dir, _, self.cutoff, first_mfat, n_mfat, first_difat, n_difat) = struct.unpack_from("<IIIIIIII", data, 0x2C)
        self.major = major
        fat_sectors = list(struct.unpack_from("<109I", data, 0x4C))
        sect, seen = first_difat, set[int]()
        per = self.ssize // 4 - 1
        while sect not in (ENDOFCHAIN, FREESECT) and len(seen) < n_difat + 1:
            if sect in seen:
                raise ValueError("loop in the DIFAT")
            seen.add(sect)
            vals = struct.unpack_from(f"<{per + 1}I", self._sector(sect))
            fat_sectors.extend(vals[:per])
            sect = vals[per]
        fat_sectors = [s for s in fat_sectors if s not in (FREESECT, ENDOFCHAIN)][:n_fat or None]
        self.fat: list[int] = []
        for s in fat_sectors:
            self.fat.extend(struct.unpack_from(f"<{self.ssize // 4}I", self._sector(s)))
        self.minifat: list[int] = []
        if n_mfat and first_mfat not in (ENDOFCHAIN, FREESECT):
            raw = self._chain_bytes(first_mfat, self.fat, self.ssize, self._sector)
            self.minifat = list(struct.unpack_from(f"<{len(raw) // 4}I", raw))
        dir_raw = self._chain_bytes(first_dir, self.fat, self.ssize, self._sector)
        self.entries = [self._entry(dir_raw, i) for i in range(min(len(dir_raw) // 128, MAX_ENTRIES))]
        if not self.entries or self.entries[0]["type"] != 5:
            raise ValueError("no root entry")
        root = self.entries[0]
        self.ministream = self._chain_bytes(root["start"], self.fat, self.ssize, self._sector, root["size"]) if root["size"] else b""
        self.paths: dict[str, int] = {}
        self._walk(root["child"], "", set())

    def _sector(self, n: int) -> bytes:
        off = (n + 1) * self.ssize
        if n >= 0xFFFFFFFA or off + self.ssize > len(self.data) + self.ssize:
            raise ValueError("sector outside the file")
        return self.data[off:off + self.ssize].ljust(self.ssize, b"\0")

    def _mini(self, n: int) -> bytes:
        off = n * self.msize
        if off >= len(self.ministream):
            raise ValueError("mini sector outside the mini stream")
        return self.ministream[off:off + self.msize]

    @staticmethod
    def _chain_bytes(start: int, table: list[int], size: int, read, limit: int | None = None) -> bytes:
        out, sect, seen = bytearray(), start, set()
        want = MAX_STREAM if limit is None else min(limit, MAX_STREAM)
        while sect not in (ENDOFCHAIN, FREESECT) and len(out) < want:
            if sect in seen or sect >= len(table):
                raise ValueError("broken sector chain")
            seen.add(sect)
            out += read(sect)
            sect = table[sect]
        if limit is not None and len(out) < min(limit, MAX_STREAM):
            raise ValueError("stream shorter than its size")
        return bytes(out[:want])

    def _entry(self, raw: bytes, i: int) -> dict:
        b = raw[i * 128:(i + 1) * 128]
        name_len = struct.unpack_from("<H", b, 64)[0]
        name = b[:max(0, min(name_len, 64) - 2)].decode("utf-16-le", errors="replace")
        left, right, child = struct.unpack_from("<III", b, 68)
        start = struct.unpack_from("<I", b, 116)[0]
        size = struct.unpack_from("<Q", b, 120)[0]
        if self.major == 3:
            size &= 0xFFFFFFFF
        return {"name": name, "type": b[66], "left": left, "right": right, "child": child, "start": start, "size": size}

    def _walk(self, i: int, prefix: str, seen: set[int]) -> None:
        stack = [(i, prefix)]
        while stack:
            i, prefix = stack.pop()
            if i == NOSTREAM or i >= len(self.entries):
                continue
            if i in seen:
                raise ValueError("loop in the directory")
            seen.add(i)
            e = self.entries[i]
            stack.append((e["left"], prefix))
            stack.append((e["right"], prefix))
            path = prefix + e["name"]
            if e["type"] == 2:
                self.paths[path] = i
            elif e["type"] == 1:
                self.paths.setdefault(path + "/", i)
                stack.append((e["child"], path + "/"))

    def exists(self, path: str) -> bool:
        return path in self.paths

    def size(self, path: str) -> int:
        return int(self.entries[self.paths[path]]["size"])

    def start(self, path: str) -> tuple[bool, int]:
        """Where a stream's data starts: (in the mini stream, first sector); two streams that start alike share data."""
        e = self.entries[self.paths[path]]
        return e["size"] < self.cutoff, int(e["start"])

    def read(self, path: str) -> bytes:
        """A stream's bytes; KeyError when there is none."""
        e = self.entries[self.paths[path]]
        if e["type"] != 2:
            raise KeyError(path)
        if e["size"] > MAX_STREAM:
            raise ValueError("stream too large")
        if e["size"] < self.cutoff:
            return self._chain_bytes(e["start"], self.minifat, self.msize, self._mini, e["size"])
        return self._chain_bytes(e["start"], self.fat, self.ssize, self._sector, e["size"])

    def storages(self, prefix: str = "") -> list[str]:
        """The storages directly below `prefix` (paths ending in "/")."""
        return sorted(p for p in self.paths if p.endswith("/") and p.startswith(prefix) and "/" not in p[len(prefix):-1])
