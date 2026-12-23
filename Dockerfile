# Images voor Docker Compose (compose.yaml): "app" (API, worker en syslog-ontvanger, Python) en "web" (nginx met
# de gebouwde frontend, dezelfde nginx-configuratie als install.sh). De GitHub Action bouwt ze naar GHCR.
# De basisimages staan vast op hun digest; Dependabot stelt elke week de nieuwe voor.
#   docker build --target app -t homepage .      docker build --target web -t homepage-web .

FROM node:22-alpine@sha256:83d923b3c7447fd998cbada9d918d67f64efc7375a104f4ce681f0e8cd496400 AS frontend
WORKDIR /src/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund --loglevel=error
COPY frontend/ ./
RUN npm run build --silent

FROM python:3.13-slim-trixie@sha256:608ead88b4be5e5f73e861b3fc7cc07076c9565a907051140a252e4d7be36534 AS app
ARG VERSION=dev
ARG COMMIT=""
ARG BUILD_DATE=""
# owner/repo voor Over & updates: het image heeft geen .git, dus geen origin om de releases te vinden. De workflow
# geeft de eigen repository mee (een fork vindt zo zijn eigen releases); in .env te overschrijven.
ARG REPO=""
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    HOMEPAGE_VERSION_FILE=/app/versie HOMEPAGE_BEHEERD_DOOR=docker HOMEPAGE_API_URL=http://api:8000 \
    HOMEPAGE_RELEASE_REPO=$REPO
# ping-checks en pg_dump voor de back-up van het dashboard. ping zonder setuid of capability (een kopie heeft die niet):
# compose.yaml geeft die niet, en Docker laat ICMP-sockets toe voor gewone gebruikers.
RUN apt-get update -q && apt-get install -y -q --no-install-recommends iputils-ping postgresql-client \
    && rm -rf /var/lib/apt/lists/* \
    && cp /usr/bin/ping /usr/bin/ping.new && mv /usr/bin/ping.new /usr/bin/ping \
    && useradd --uid 1000 --create-home --shell /usr/sbin/nologin homepage \
    && install -d -o homepage -g homepage -m 750 /etc/homepage /var/backups/homepage /var/lib/homepage-syslog
WORKDIR /app/backend
COPY backend/requirements.lock ./
# pip is only needed to install: removing it (and the wheels ensurepip keeps) takes its vendored libraries, such as
# urllib3 and msgpack, and their CVEs out of the image. Nothing at runtime uses pip.
RUN pip install --no-cache-dir --require-hashes --no-deps -r requirements.lock \
    && python -m pip uninstall -y -q pip \
    && rm -rf /usr/local/lib/python3.*/ensurepip/_bundled
COPY backend/ ./
# De vertaalbestanden: de backend leest er de lijst van talen uit (routers/taal.py).
COPY frontend/src/lib/i18n/ /app/frontend/src/lib/i18n/
COPY --from=frontend /src/frontend/dist/index.html /app/frontend/dist/index.html
COPY deploy/docker/app-entrypoint.sh /usr/local/bin/homepage-entrypoint
# De nachtelijke back-up: de worker voert hetzelfde script uit als systemd op Debian (app/health/dockerbackup.py).
# De maandelijkse test ervan ook, met zijn hulpscripts.
COPY deploy/homepage-backup.sh deploy/homepage-backuptest.sh deploy/herstelfouten.sh deploy/dumpinfo.sh /app/deploy/
RUN printf 'versie=%s\ncommit=%s\nkanaal=docker\ndatum=%s\n' "$VERSION" "$COMMIT" "$BUILD_DATE" > /app/versie
USER homepage
EXPOSE 8000 5514/udp 5514/tcp
# De API antwoordt pas na de migratie van de database; op een trage schijf kan die lang duren. Tot dan is de container
# "starting" en wachten de andere; zodra hij antwoordt is hij gezond.
HEALTHCHECK --interval=30s --timeout=5s --start-period=900s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/ping', timeout=4)" || exit 1
ENTRYPOINT ["homepage-entrypoint"]
CMD ["api"]

FROM nginx:1.31-alpine@sha256:25a0ee122bb000ec1286aa01f6dd34c8e01fb1a2c730e723398c513093cdc2c8 AS web
# Security fixes from Alpine that are newer than the nginx base image (busybox, openssl, ...).
RUN apk upgrade --no-cache
COPY --from=frontend /src/frontend/dist /opt/homepage/frontend/dist
COPY deploy/nginx.conf deploy/nginx-map.conf deploy/nginx-headers.conf deploy/nginx-tls.conf deploy/npm-ips.sh /opt/homepage/deploy/
COPY deploy/docker/web-entrypoint.sh /docker-entrypoint.d/40-homepage.sh
RUN chmod 755 /docker-entrypoint.d/40-homepage.sh && rm -f /etc/nginx/conf.d/default.conf
EXPOSE 80 443
