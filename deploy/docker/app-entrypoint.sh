#!/bin/sh
# Start van een container van het image "app": api (standaard), worker of syslog. Maakt de eerste keer secret.key en de
# setup-code in /etc/homepage (een volume: bewaar er een kopie van, zonder secret.key zijn sleutels onleesbaar).
set -eu
CONF=/etc/homepage
cd /app/backend
if [ ! -s "$CONF/secret.key" ]; then
  python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())" > "$CONF/secret.key"
  chmod 600 "$CONF/secret.key"
fi
[ -s "$CONF/setup-token" ] || python -c "import secrets; print(secrets.token_urlsafe(18))" > "$CONF/setup-token"

case "${1:-api}" in
  api)
    # Verandert de migratieversie (een nieuw image), dan eerst een volledige kopie in /var/backups/homepage
    # (voor-update-*.dump), zoals install.sh op Debian. Mislukt die, dan niet migreren: de container stopt met de
    # reden in docker compose logs api. Eenmalig zonder kopie: HOMEPAGE_MIGRATIE_ZONDER_KOPIE=1.
    python -m app.health.dockerbackup voor-migratie
    alembic upgrade head
    echo "Setup-code voor het eerste account (setup code for the first account): $(cat "$CONF/setup-token")"
    # Alleen bereikbaar in het netwerk van compose (de web-container zet X-Forwarded-For zelf).
    exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips '*' \
      --no-access-log --no-server-header --timeout-graceful-shutdown 10 ;;
  worker) exec python -m app.monitoring.worker ;;
  syslog) exec python -m app.syslog.server ;;
  *) exec "$@" ;;
esac
