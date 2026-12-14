"""Sharing from the phone (Web Share Target): shared text or a link becomes a small note document (a .txt file that
goes the normal upload path, so it is checked, searchable and deduplicated like any file). Used by the main app's
`/share` and the intake port's `/i/<code>/share`; the service workers of both apps build the same note in the browser
(frontend/public/share-sw.js) – keep the two in step. No imports from the rest of Docs: the intake port uses it too."""
import re

_UNSAFE = re.compile(r'[\x00-\x1f\x7f/\\:*?"<>|]+')


def note_name(title: str | None, text: str | None = None, url: str | None = None, fallback: str = "Note") -> str:
    """File name of the note: the shared title, else the first line of the text, else the link; at most 80 characters;
    `fallback` (the person's word for a note) when none of them leaves a usable name."""
    first = next((line for line in (text or "").splitlines() if line.strip()), "")
    base = _UNSAFE.sub(" ", (title or "").strip() or first.strip() or (url or "").strip()).strip(" .")[:80].strip(" .")
    return f"{base or fallback}.txt"


def note(title: str | None, text: str | None, url: str | None, fallback: str = "Note") -> tuple[str, bytes] | None:
    """The note for shared text and link, or None when nothing was shared. A link that is already in the text (as
    browsers share it) is not repeated."""
    text, url = (text or "").strip(), (url or "").strip()
    parts = [p for p in (text, url if url and url not in text else "") if p]
    if not parts:
        return None
    return note_name(title, text, url, fallback), ("\n\n".join(parts) + "\n").encode("utf-8")
