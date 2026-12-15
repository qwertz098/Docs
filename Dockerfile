# One image for the whole app: API, MCP, web UI (PWA) and background jobs. Multi-stage (Konventionen, section 3):
# build tools stay in the build stages, the runtime image holds only what runs. amd64 and arm64 (NAS, Raspberry Pi).

FROM node:lts-alpine AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend ./
# the folder scripts the settings page offers for download (bundled from ../tools, lib/sendscript.ts)
COPY tools /tools
RUN npm run build

FROM python:3-slim AS build
WORKDIR /src
COPY backend/requirements.txt ./
# git only here, for the requirement from a git URL (werkbank-einvoice, the suite's shared e-invoice reader); the
# runtime stage takes the venv alone and has no git.
RUN apt-get update \
 && apt-get install -y --no-install-recommends git \
 && rm -rf /var/lib/apt/lists/* \
 && python -m venv /opt/venv \
 && /opt/venv/bin/pip install --no-cache-dir -r requirements.txt

# Licences (Konventionen): every Python package the server needs has an allowed licence (a failure stops the build),
# and THIRD_PARTY_NOTICES is generated for exactly the packages this image ships (Python from the build venv, web
# packages from the web stage), so a new package release never breaks the build (third review M5).
FROM python:3-slim AS licences
WORKDIR /src
COPY --from=build /opt/venv /opt/venv
COPY --from=web /web /src/frontend
COPY scripts ./scripts
COPY backend/requirements.txt ./backend/requirements.txt
RUN /opt/venv/bin/python scripts/check_licenses.py /opt/venv/bin/python \
 && /opt/venv/bin/python scripts/third_party_notices.py --python /opt/venv/bin/python --out /licences/THIRD_PARTY_NOTICES

FROM python:3-slim AS runtime
# Tesseract (Apache-2.0) for light OCR on small machines; German and English data. More languages are loaded at run
# time into /tessdata (DOCS_OCR_LANGS, Compose service tessdata-fetch, app/tessdata.py), not built in. rclone (MIT)
# for backups to WebDAV, OneDrive/SharePoint, S3, SFTP and encrypted remotes.
RUN apt-get update \
 && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-deu tesseract-ocr-eng rclone \
 && rm -rf /var/lib/apt/lists/* \
 && useradd --system --uid 10001 --home /data docs \
 && mkdir -p /data /backups /import /tessdata && chown docs /data /backups /tessdata
COPY --from=build /opt/venv /opt/venv
# Licence of Docs and the notices of every third-party component, generated above for this image (also makes the
# build wait for the licence check)
COPY LICENSE NOTICE /usr/share/doc/docs/
COPY --from=licences /licences/THIRD_PARTY_NOTICES /usr/share/doc/docs/
COPY backend/app /app/app
# The agent skill (skills/docs: SKILL.md and references), served over MCP and REST (app/skill.py)
COPY skills/docs /app/skills/docs
COPY --from=web /web/dist /app/web
ENV PATH=/opt/venv/bin:$PATH PYTHONUNBUFFERED=1 DOCS_DATA_DIR=/data DOCS_WEB_DIR=/app/web DOCS_TESSDATA_DIR=/tessdata
WORKDIR /app
USER docs
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s CMD ["python", "-c", "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8080/health', timeout=4).status == 200 else 1)"]
# Forwarded headers are trusted only from FORWARDED_ALLOW_IPS (Compose: DOCS_TRUSTED_PROXIES, default 127.0.0.1)
CMD ["uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8080", "--proxy-headers"]

# The agent container (Compose service `agent`, tag suffix -agent): Python for the small relay and Node.js/npm for the
# coding agents. Settings › AI installs Claude Code, Codex or OpenCode into /agent (its own volume) at the owner's
# request; the agent packages themselves are never part of this image. It holds none of Docs' code, data or
# libraries: only the relay (S4), which starts the fixed commands Docs asks for over a Unix socket, and the agent skill
# (text), which the relay lays down in the agents' home before every start (app.agent_proc.write_skill).
FROM python:3-slim AS agent
COPY --from=node:lts-slim /usr/local/bin/node /usr/local/bin/node
COPY --from=node:lts-slim /usr/local/lib/node_modules/npm /usr/local/lib/node_modules/npm
# Node.js needs libatomic, which python:3-slim does not have (the image build failed on 2026-12-14)
RUN apt-get update \
 && apt-get install -y --no-install-recommends libatomic1 \
 && rm -rf /var/lib/apt/lists/* \
 && ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
 && ln -s ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx \
 && node --version && npm --version \
 && groupadd --system --gid 10001 docs && useradd --system --uid 10001 --gid 10001 --home /nonexistent --no-create-home docs \
 && groupadd --system --gid 10002 agent && useradd --system --uid 10002 --gid 10002 --home /agent/home --no-create-home agent \
 && mkdir -p /agent/home /agent/npm && chown -R agent:agent /agent && chmod 2775 /agent /agent/home /agent/npm
COPY LICENSE NOTICE THIRD_PARTY_NOTICES /usr/share/doc/docs/
COPY backend/app/__init__.py backend/app/agent_proc.py backend/app/agent_relay.py backend/app/skill_files.py /app/app/
COPY skills/docs /app/skills/docs
# Codex's managed requirements (read-only mode only, no shell/web features; app.agent_proc.CODEX_REQUIREMENTS): root's
# and read-only, so neither the relay nor an agent can change them; Settings › AI checks the file.
RUN mkdir -p /etc/codex \
 && python -c "import sys; sys.path.insert(0, '/app'); from app.agent_proc import CODEX_REQUIREMENTS as r; open('/etc/codex/requirements.toml', 'w').write(r)" \
 && chown -R root:root /etc/codex && chmod 0755 /etc/codex && chmod 0444 /etc/codex/requirements.toml
# Two uids: the relay (10001, like Docs: the socket folder is only theirs) and the agents (10002, their home in /agent).
# The image starts as root only for that: the relay continues as 10001 with CAP_SETUID/CAP_SETGID alone and starts
# every agent command as 10002 (app.agent_relay.become_relay; Compose adds exactly these capabilities, plus CAP_CHOWN
# for handing over a home from before, dropped right after).
ENV PYTHONUNBUFFERED=1 DOCS_AGENT_HOME=/agent DOCS_AGENT_SOCKET=/run/docs-agent/relay.sock \
    DOCS_RELAY_UID=10001 DOCS_RELAY_GID=10001 DOCS_AGENT_RUN_UID=10002 DOCS_AGENT_RUN_GID=10002
WORKDIR /app
USER root
# The health check runs as root without capabilities and cannot enter the relay's socket folder: the relay leaves a
# ready file in /tmp once it serves.
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s CMD ["python", "-c", "import pathlib, sys; sys.exit(0 if pathlib.Path('/tmp/docs-agent-relay.ready').exists() else 1)"]
CMD ["python", "-m", "app.agent_relay"]

FROM runtime
