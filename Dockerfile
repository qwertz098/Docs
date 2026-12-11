# One image for the whole app: API, MCP, web UI (PWA) and background jobs. Multi-stage (Konventionen, section 3):
# build tools stay in the build stages, the runtime image holds only what runs. amd64 and arm64 (NAS, Raspberry Pi).

FROM node:lts-alpine AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend ./
RUN npm run build

FROM python:3-slim AS build
WORKDIR /src
COPY backend/requirements.txt ./
RUN python -m venv /opt/venv \
 && /opt/venv/bin/pip install --no-cache-dir -r requirements.txt

# Licences (Konventionen): every Python package the server needs has an allowed licence, and THIRD_PARTY_NOTICES
# matches the packages this image ships (Python from the build venv, web packages from the web stage). A failure here
# stops the build; run scripts/third_party_notices.py and commit the file.
FROM python:3-slim AS licences
WORKDIR /src
COPY --from=build /opt/venv /opt/venv
COPY --from=web /web /src/frontend
COPY scripts ./scripts
COPY backend/requirements.txt ./backend/requirements.txt
COPY THIRD_PARTY_NOTICES ./
RUN /opt/venv/bin/python scripts/check_licenses.py /opt/venv/bin/python \
 && /opt/venv/bin/python scripts/third_party_notices.py --check --python /opt/venv/bin/python \
 && touch /licences-checked

FROM python:3-slim AS runtime
# Tesseract (Apache-2.0) for light OCR on small machines; German and English data. rclone (MIT) for backups to
# WebDAV, OneDrive/SharePoint, S3, SFTP and encrypted remotes.
RUN apt-get update \
 && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-deu tesseract-ocr-eng rclone \
 && rm -rf /var/lib/apt/lists/* \
 && useradd --system --uid 10001 --home /data docs \
 && mkdir -p /data /backups /import && chown docs /data /backups
COPY --from=build /opt/venv /opt/venv
# Licence of Docs and the notices of every third-party component (scripts/third_party_notices.py)
COPY LICENSE NOTICE THIRD_PARTY_NOTICES /usr/share/doc/docs/
# (also makes the build wait for the licence check above)
COPY --from=licences /licences-checked /usr/share/doc/docs/
COPY backend/app /app/app
COPY --from=web /web/dist /app/web
ENV PATH=/opt/venv/bin:$PATH PYTHONUNBUFFERED=1 DOCS_DATA_DIR=/data DOCS_WEB_DIR=/app/web
WORKDIR /app
USER docs
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s CMD ["python", "-c", "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8080/health', timeout=4).status == 200 else 1)"]
# Forwarded headers are trusted only from FORWARDED_ALLOW_IPS (Compose: DOCS_TRUSTED_PROXIES, default 127.0.0.1)
CMD ["uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8080", "--proxy-headers"]

# Variant with Node.js for the agent (subscription): Settings › AI installs Claude Code, Codex or OpenCode into
# /data/agent at the owner's request; the agent packages themselves are never part of this image.
# Build: docker compose build with DOCS_BUILD_TARGET=agent (tag suffix -agent).
FROM runtime AS agent
USER root
COPY --from=node:lts-slim /usr/local/bin/node /usr/local/bin/node
COPY --from=node:lts-slim /usr/local/lib/node_modules/npm /usr/local/lib/node_modules/npm
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
 && ln -s ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx \
 && node --version && npm --version
USER docs

FROM runtime
