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
    # Eerst een dump als de migraties iets gaan veranderen; mislukt die, dan stopt het hier.
    python -m app.dockerstart backup
    alembic upgrade head
    # Alleen zolang er nog geen account is (security review 20/12): daarna hoort de code niet meer in de log.
    python -m app.dockerstart setupcode || true
    # X-Forwarded-For en -Proto alleen van de web-container (app/viaweb.py zoekt zijn adres op), niet van de andere
    # containers op het netwerk of van de host zelf. HOMEPAGE_FORWARDED_ALLOW_IPS overschrijft dat (komma-gescheiden
    # adressen of netwerken).
    if [ -n "${HOMEPAGE_FORWARDED_ALLOW_IPS:-}" ]; then
      set -- app.main:app --proxy-headers --forwarded-allow-ips "$HOMEPAGE_FORWARDED_ALLOW_IPS"
    else
      set -- app.viaweb:app --no-proxy-headers
    fi
    exec uvicorn "$@" --host 0.0.0.0 --port 8000 \
      --no-access-log --no-server-header --timeout-graceful-shutdown 10 ;;
  worker) exec python -m app.monitoring.worker ;;
  syslog) exec python -m app.syslog.server ;;
  *) exec "$@" ;;
esac
