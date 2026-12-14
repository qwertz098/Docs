#!/bin/sh
# docs-send.sh - send every file of the current folder (and its sub-folders) to Docs. Linux and macOS; needs curl.
#
#   docs-send.sh [URL] [-t tag1,tag2] [--levels list] [--move] [--dry-run]
#
# URL: your intake link (https://in.example.com/i/<code>, or http://host:8091/i/<code> in the home network; Docs ›
# Settings › Sources), or the plain Docs address (http://localhost:8080) when Docs runs without sign-in
# (DOCS_AUTH=none). Without URL on the command line: $DOCS_SEND_URL, else DOCS_URL below (the script downloaded in Docs
# has your link filled in there).
#
# Sub-folders: by default every folder level becomes a tag of the files in it (Rechnungen/Strom/a.pdf: tags Rechnungen
# and Strom). --levels (or DOCS_LEVELS below, or $DOCS_SEND_LEVELS) says per level, from this folder down, what the
# folder name is: tag (schlagwort), correspondent (korrespondent), type (dokumentart), field:<Name> (feld:<Name>, a
# custom field of Docs), skip (ignorieren). Deeper levels than the list are tags. Example:
#   docs-send.sh --levels korrespondent,feld:Jahr     Stadtwerke/2026/rechnung.pdf -> correspondent Stadtwerke, Jahr 2026
#
# One request per file. Taken files (accepted, already in Docs, or held for checking) stay where they are; with --move
# they go to the sub-folder "gesendet" (same sub-path). Skipped: hidden files and folders (.name), Thumbs.db,
# desktop.ini, .DS_Store, partial downloads (*.part, *.crdownload, *.tmp), the folder "gesendet" and this script.
# Exit code: 0 all taken, 1 something failed (or the address, sign-in or certificate stopped the run), 2 wrong call.
#
# Certificates are checked as usual (there is no option to switch that off). With Caddy's own certificate authority
# (a home-network name), put its root certificate into the system's certificate store first.

DOCS_URL=""
DOCS_LEVELS=""

set -u

case "${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}" in
  de*) DE=1 ;;
  *) DE= ;;
esac

# t EN DE: the text in the reader's language (German or English); never pass file names as the format of printf.
t() {
  if [ -n "$DE" ]; then printf '%s' "$2"; else printf '%s' "$1"; fi
}

usage() {
  if [ -n "$DE" ]; then
    cat <<'EOF'
docs-send.sh – schickt alle Dateien dieses Ordners (mit Unterordnern) an Docs.

  docs-send.sh [ADRESSE] [-t schlagwort1,schlagwort2] [--levels liste] [--move] [--dry-run]

ADRESSE   Dein Einwurf-Link (https://in.example.com/i/<code>; Docs › Einstellungen › Quellen) oder die Adresse von
          Docs selbst (http://localhost:8080), wenn Docs ohne Anmeldung läuft. Ohne Angabe: $DOCS_SEND_URL, sonst
          DOCS_URL oben im Skript.
-t        Schlagworte für alle Dateien, mit Komma getrennt.
--levels  Was jede Ordnerebene ist, mit Komma getrennt, von hier abwärts: schlagwort, korrespondent, dokumentart,
          feld:<Name>, ignorieren (oder tag, correspondent, type, field:<Name>, skip). Tiefere Ebenen werden
          Schlagworte. Ohne Angabe ist jede Ebene ein Schlagwort. Beispiel:
            --levels korrespondent,feld:Jahr   Stadtwerke/2026/rechnung.pdf -> Korrespondent Stadtwerke, Jahr 2026
--move    Gesendete Dateien in den Unterordner "gesendet" verschieben (sonst bleiben sie liegen; Docs erkennt
          doppelt Geschicktes).
--dry-run Nur anzeigen, was gesendet würde.

Übersprungen werden versteckte Dateien und Ordner, Thumbs.db, desktop.ini, .DS_Store, halbe Downloads (*.part,
*.crdownload, *.tmp), der Ordner "gesendet" und das Skript selbst. Zertifikate werden geprüft; bei einer eigenen
Zertifizierungsstelle (Caddy im Heimnetz) deren Stammzertifikat vorher im System hinterlegen.
EOF
  else
    cat <<'EOF'
docs-send.sh - sends every file of this folder (with its sub-folders) to Docs.

  docs-send.sh [URL] [-t tag1,tag2] [--levels list] [--move] [--dry-run]

URL       Your intake link (https://in.example.com/i/<code>; Docs › Settings › Sources) or the address of Docs
          itself (http://localhost:8080) when Docs runs without sign-in. Without it: $DOCS_SEND_URL, else DOCS_URL
          at the top of this script.
-t        Tags for all files, separated by commas.
--levels  What each folder level is, separated by commas, from here down: tag, correspondent, type, field:<Name>,
          skip (or schlagwort, korrespondent, dokumentart, feld:<Name>, ignorieren). Deeper levels become tags.
          Without it every level is a tag. Example:
            --levels correspondent,field:Year   Utility/2026/bill.pdf -> correspondent Utility, Year 2026
--move    Move sent files into the sub-folder "gesendet" (else they stay; Docs recognises files sent twice).
--dry-run Only show what would be sent.

Skipped: hidden files and folders, Thumbs.db, desktop.ini, .DS_Store, partial downloads (*.part, *.crdownload,
*.tmp), the folder "gesendet" and this script. Certificates are checked; with an own certificate authority (Caddy in
the home network) add its root certificate to the system's store first.
EOF
  fi
}

die() {  # die EN DE [detail]: wrong call or nothing to do
  printf '%s\n' "$(t "$1" "$2")${3:+: $3}" >&2
  exit 2
}

abort() {  # abort EN DE [detail]: no use going on (address, sign-in, certificate)
  printf '%s\n' "$(t "$1" "$2")${3:+: $3}" >&2
  exit 1
}

URL="" TAGS="" LEVELS="" LEVELS_SET="" MOVE="" DRY=""
while [ $# -gt 0 ]; do
  case $1 in
    -h|--help) usage; exit 0 ;;
    -t|--tags) [ $# -ge 2 ] || die "-t needs a list of tags" "-t braucht eine Liste von Schlagworten"; TAGS=$2; shift 2 ;;
    --tags=*) TAGS=${1#*=}; shift ;;
    -l|--levels) [ $# -ge 2 ] || die "--levels needs a list" "--levels braucht eine Liste"; LEVELS=$2; LEVELS_SET=1; shift 2 ;;
    --levels=*) LEVELS=${1#*=}; LEVELS_SET=1; shift ;;
    --move) MOVE=1; shift ;;
    -n|--dry-run) DRY=1; shift ;;
    --) shift; [ $# -gt 0 ] && { URL=$1; shift; } ;;
    -*) die "Unknown option (see --help)" "Unbekannte Option (siehe --help)" "$1" ;;
    *) [ -z "$URL" ] || die "Only one address" "Nur eine Adresse" "$1"; URL=$1; shift ;;
  esac
done
[ -n "$URL" ] || URL=${DOCS_SEND_URL:-$DOCS_URL}
[ -n "$LEVELS_SET" ] || LEVELS=${DOCS_SEND_LEVELS:-$DOCS_LEVELS}
[ -n "$URL" ] || { usage >&2; exit 2; }

URL=${URL%/}
case $URL in
  http://*|https://*) ;;
  *) die "The address starts with https:// or http://" "Die Adresse beginnt mit https:// oder http://" "$URL" ;;
esac
case $URL in
  */i/*) TARGET=$URL; KIND=intake ;;
  *) TARGET=$URL/api/v1/device/upload; KIND=docs ;;
esac

trim() { printf '%s' "$1" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//'; }
lower() { printf '%s' "$1" | tr '[:upper:]' '[:lower:]'; }

# level N: the Nth entry of LEVELS as "tag", "correspondent", "type", "field:<Name>" or "skip" (empty past the end)
level() {
  e=$(printf '%s\n' "$LEVELS" | awk -F, -v n="$1" '{ print $n }')
  e=$(trim "$e")
  [ -n "$e" ] || return 0
  k=$(lower "$(trim "${e%%:*}")")
  case $k in
    tag|tags|schlagwort) [ "$e" = "${e%%:*}" ] && echo tag ;;
    correspondent|korrespondent) [ "$e" = "${e%%:*}" ] && echo correspondent ;;
    type|doctype|dokumentart) [ "$e" = "${e%%:*}" ] && echo type ;;
    skip|ignorieren) [ "$e" = "${e%%:*}" ] && echo skip ;;
    field|feld) fname=$(trim "${e#*:}"); [ "$e" != "${e%%:*}" ] && [ -n "$fname" ] && printf 'field:%s\n' "$fname" ;;
  esac
  return 0
}

if [ -n "$(trim "$LEVELS")" ]; then
  count=$(printf '%s\n' "$LEVELS" | awk -F, '{ print NF }')
  i=1
  while [ "$i" -le "$count" ]; do
    [ -n "$(level "$i")" ] || die "Unknown entry in --levels (tag, correspondent, type, field:<Name>, skip)" \
      "Unbekannter Eintrag in --levels (schlagwort, korrespondent, dokumentart, feld:<Name>, ignorieren)" \
      "$(trim "$(printf '%s\n' "$LEVELS" | awk -F, -v n="$i" '{ print $n }')")"
    i=$((i + 1))
  done
fi

command -v curl >/dev/null 2>&1 || die "curl is missing (install it with the system's package manager)" \
  "curl fehlt (mit der Paketverwaltung des Systems installieren)"

# this script, if it lies in the folder: never sent
SELF=$(cd "$(dirname "$0")" 2>/dev/null && pwd -P)/$(basename "$0")
HERE=$(pwd -P)
WORK=$(mktemp -d "${TMPDIR:-/tmp}/docs-send.XXXXXX") || exit 2
trap 'rm -rf "$WORK"' EXIT
trap 'rm -rf "$WORK"; exit 130' INT TERM
LIST=$WORK/list BODY=$WORK/body ERR=$WORK/err
ACCEPT=en
[ -n "$DE" ] && ACCEPT=de

# what the folders mean for one file (dry run): "tags: A, B; correspondent: C; Jahr: 2026"
preview() {
  p_tags="" p_rest=""
  if [ -n "$1" ]; then
    old_ifs=$IFS
    IFS=/
    set -f
    # shellcheck disable=SC2086  # split at the slashes on purpose (globbing is off)
    set -- $1
    set +f
    IFS=$old_ifs
    i=0
    for part in "$@"; do
      i=$((i + 1))
      lv=$(level "$i")
      case $lv in
        ""|tag) p_tags="$p_tags${p_tags:+, }$part" ;;
        skip) ;;
        correspondent) p_rest="$p_rest; $(t correspondent Korrespondent): $part" ;;
        type) p_rest="$p_rest; $(t type Dokumentart): $part" ;;
        field:*) p_rest="$p_rest; ${lv#field:}: $part" ;;
      esac
    done
  fi
  [ -n "$TAGS" ] && p_tags="$p_tags${p_tags:+, }$(printf '%s' "$TAGS" | sed 's/[[:space:]]*,[[:space:]]*/, /g')"
  printf '%s%s' "${p_tags:+$(t tags Schlagworte): $p_tags}" "$p_rest"
}

# the "message" texts of one array of the answer ("warnings" or "errors"), one per line. The answer is
# {"accepted":N,"warnings":[...],"errors":[...]} (intake link) or {"warnings":[...],"errors":[...],"added":[...]}.
messages() {
  awk -v key="\"$1\":[" '
    { body = body $0 }
    END {
      i = index(body, key); if (!i) exit
      s = substr(body, i + length(key))
      e = index(s, "],\"errors\":"); if (key == "\"errors\":[") e = index(s, "],\"added\":")
      if (e) s = substr(s, 1, e)
      m = "\"message\":\""
      while ((j = index(s, m)) > 0) {
        s = substr(s, j + length(m)); out = ""
        while (length(s) > 0) {
          c = substr(s, 1, 1)
          if (c == "\\") { out = out substr(s, 2, 1); s = substr(s, 3); continue }
          if (c == "\"") break
          out = out c; s = substr(s, 2)
        }
        print out
      }
    }' "$BODY"
}

detail() { sed -n 's/.*"detail":"\([^"]*\)".*/\1/p' "$BODY" | head -n 1; }

# send FILE DIR: one request; sets CODE (HTTP status) and RC (curl's exit code)
send() {
  esc=$(printf '%s' "$1" | sed 's/\\/\\\\/g; s/"/\\"/g')  # curl -F reads the quoted name: \ and " escaped
  set -- -sS --connect-timeout 30 -o "$BODY" -w '%{http_code}' -H "Accept-Language: $ACCEPT" -F "files=@\"$esc\"" \
    ${2:+--form-string} ${2:+"folder=$2"}
  [ -n "$(trim "$LEVELS")" ] && set -- "$@" --form-string "levels=$LEVELS"
  if [ -n "$TAGS" ]; then
    old_ifs=$IFS
    IFS=,
    set -f
    for tag in $TAGS; do
      [ -n "$(trim "$tag")" ] && set -- "$@" --form-string "tags=$tag"
    done
    set +f
    IFS=$old_ifs
  fi
  : >"$BODY"
  CODE=$(curl "$@" "$TARGET" </dev/null 2>"$ERR")
  RC=$?
}

# move FILE DIR NAME into gesendet/DIR/, with " (2)" before the extension when that name is taken
move() {
  to=gesendet${2:+/$2}
  mkdir -p -- "$to" || return 1
  dest=$to/$3
  if [ -e "$dest" ]; then
    case $3 in
      ?*.*) stem=${3%.*} ext=.${3##*.} ;;
      *) stem=$3 ext= ;;
    esac
    i=2
    while [ -e "$to/$stem ($i)$ext" ]; do i=$((i + 1)); done
    dest="$to/$stem ($i)$ext"
  fi
  mv -- "$1" "$dest"
}

find . \( -name '.?*' -o -path ./gesendet \) -prune -o -type f -print 2>/dev/null | LC_ALL=C sort >"$LIST"
total=$(wc -l <"$LIST" | tr -d ' ')
n=0 ok=0 taken=0 failed=0 skipped=0

if [ -n "$DRY" ]; then
  printf '%s %s\n' "$(t "Dry run, nothing is sent. Target:" "Probelauf, nichts wird gesendet. Ziel:")" "$TARGET"
fi

while IFS= read -r f || [ -n "$f" ]; do
  n=$((n + 1))
  rel=${f#./}
  name=${rel##*/}
  case $rel in
    */*) dir=${rel%/*} ;;
    *) dir= ;;
  esac
  if [ ! -f "$f" ]; then  # e.g. a name with a line break: not sent
    printf '[%s/%s] %s: %s\n' "$n" "$total" "$rel" "$(t "skipped (name not readable)" "übersprungen (Name nicht lesbar)")"
    skipped=$((skipped + 1))
    continue
  fi
  if [ "$HERE/$rel" = "$SELF" ]; then
    continue
  fi
  case $(lower "$name") in
    thumbs.db|desktop.ini|docs-send.sh|docs-send.bat|*.part|*.crdownload|*.tmp) skipped=$((skipped + 1)); continue ;;
  esac
  if [ -n "$DRY" ]; then
    printf '[%s/%s] %s  %s\n' "$n" "$total" "$rel" "$(preview "$dir")"
    continue
  fi
  printf '[%s/%s] %s ... ' "$n" "$total" "$rel"
  tries=0
  while :; do
    send "$rel" "$dir"
    if [ "$RC" -ne 0 ] || [ "$CODE" != 429 ] || [ "$tries" -ge 3 ]; then
      break
    fi
    tries=$((tries + 1))
    printf '%s ' "$(t "(limit of the intake link: waiting a minute)" "(Grenze des Einwurf-Links: eine Minute warten)")"
    sleep 61
  done
  if [ "$RC" -ne 0 ]; then
    printf '%s\n' "$(t failed fehlgeschlagen)"
    sed 's/^/    /' "$ERR"
    case $RC in
      6|7|28) abort "Docs cannot be reached" "Docs ist nicht erreichbar" "$TARGET" ;;
      35) abort "The secure connection failed (right address and port? https:// or http://?)" \
        "Die sichere Verbindung kam nicht zustande (Adresse und Port richtig? https:// oder http://?)" "$TARGET" ;;
      51|58|59|60|77|83|90|91)
        abort "The server's certificate is not trusted (with an own certificate authority, add its root certificate to the system's store)" \
          "Dem Zertifikat des Servers wird nicht vertraut (bei eigener Zertifizierungsstelle deren Stammzertifikat im System hinterlegen)" ;;
    esac
    failed=$((failed + 1))
    continue
  fi
  result=""
  case $CODE in
    2??)
      if grep -q '"accepted": *[1-9]' "$BODY" || grep -q '"added": *\[ *{' "$BODY"; then
        result=ok
      elif grep -q '"status": *409' "$BODY"; then
        result=there
      elif grep -q '"status": *202' "$BODY"; then
        result=held
      fi ;;
    401|403)
      printf '%s\n' "$(t failed fehlgeschlagen)"
      if [ "$KIND" = docs ]; then
        abort "Docs asks for sign-in: its plain address works only without sign-in (DOCS_AUTH=none). Use your intake link (Settings › Sources)" \
          "Docs verlangt eine Anmeldung: die Adresse von Docs selbst geht nur ohne Anmeldung (DOCS_AUTH=none). Bitte den Einwurf-Link nehmen (Einstellungen › Quellen)"
      fi
      abort "Not allowed" "Nicht erlaubt" "$(detail)" ;;
    404)
      printf '%s\n' "$(t failed fehlgeschlagen)"
      abort "This intake link is not valid (any more); the current one is in Docs under Settings › Sources" \
        "Dieser Einwurf-Link gilt nicht (mehr); den aktuellen gibt es in Docs unter Einstellungen › Quellen" "$TARGET" ;;
  esac
  case $result in
    ok) printf '%s\n' "$(t ok ok)"; ok=$((ok + 1)) ;;
    there) printf '%s\n' "$(t "already in Docs" "schon in Docs")"; taken=$((taken + 1)) ;;
    held) printf '%s\n' "$(t "taken, held for checking" "angenommen, zur Prüfung zurückgehalten")"; taken=$((taken + 1)) ;;
    *)
      why=$(messages errors | head -n 1)
      [ -n "$why" ] || why=$(detail)
      printf '%s (HTTP %s)%s\n' "$(t failed fehlgeschlagen)" "$CODE" "${why:+: $why}"
      [ "$CODE" = 400 ] && abort "Docs refused the request" "Docs hat die Anfrage abgelehnt" "$why"
      failed=$((failed + 1))
      continue ;;
  esac
  messages warnings | while IFS= read -r w; do
    printf '    %s %s\n' "$(t "note:" "Hinweis:")" "$w"
  done
  if [ -n "$MOVE" ]; then
    move "$f" "$dir" "$name" || { printf '    %s\n' "$(t "could not be moved" "konnte nicht verschoben werden")"; failed=$((failed + 1)); }
  fi
done <"$LIST"

if [ -z "$DRY" ]; then
  printf '%s %s, %s %s, %s %s, %s %s\n' "$(t "Sent:" "Gesendet:")" "$ok" "$(t "already there or held:" "schon da oder zurückgehalten:")" \
    "$taken" "$(t "failed:" "fehlgeschlagen:")" "$failed" "$(t "skipped:" "übersprungen:")" "$skipped"
fi
[ "$failed" -eq 0 ]
