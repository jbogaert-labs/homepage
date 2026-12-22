#!/bin/sh
# nginx van het image "web": dezelfde configuratie als install.sh (deploy/nginx.conf en nginx-map.conf), met de API in
# de container "api". HOMEPAGE_NPM_IP: het IP van je reverse proxy; zonder blijft het LAN open (zoals install.sh).
set -eu
D=/opt/homepage/deploy
NPM_IP=${HOMEPAGE_NPM_IP:-}
LAN_DICHT=1
if [ -z "$NPM_IP" ]; then NPM_IP=192.0.2.1; LAN_DICHT=0; fi
case "${HOMEPAGE_LAN_OPEN:-}" in 1|true|yes|ja|aan) LAN_DICHT=0 ;; esac
LAN_GEO=""
for n in $(echo "${HOMEPAGE_LAN_NETS:-}" | tr ',' ' '); do
  case "$n" in *[!0-9a-fA-F.:/]*) echo "HOMEPAGE_LAN_NETS: $n overgeslagen" ;; */*) LAN_GEO="$LAN_GEO$n lan; " ;; esac
done
UPSTREAM=${HOMEPAGE_API_UPSTREAM:-api:8000}
# Een lijst mag: adressen en netwerken gescheiden door komma's (een reverse proxy op meerdere nodes); zie npm-ips.sh.
. "$D/npm-ips.sh"
npm_ips "$NPM_IP"
[ -z "$NPM_FOUT" ] || echo "HOMEPAGE_NPM_IP: overgeslagen (geen geldig adres of netwerk, of ruimer dan /16): $NPM_FOUT" >&2
REALIP="$NPM_REALIP"
mkdir -p /etc/nginx/snippets
sed "s/__NPM_IP_RE__/$NPM_IP_RE/; s|# __NPM_NETS__|$NPM_GEO|; s/__LAN_DICHT__/$LAN_DICHT/; s#__LAN_NETS__#$LAN_GEO#" \
  "$D/nginx-map.conf" \
  > /etc/nginx/conf.d/homepage-map.conf
cp "$D/nginx-headers.conf" /etc/nginx/snippets/homepage-headers.conf
# HTTPS (install.sh met --https, compose.override.yaml): een certificaat in /etc/homepage-tls, dan ook poort 443.
if [ -s /etc/homepage-tls/homepage.crt ] && [ -s /etc/homepage-tls/homepage.key ]; then
  sed 's#/etc/ssl/homepage/#/etc/homepage-tls/#g' "$D/nginx-tls.conf" > /etc/nginx/snippets/homepage-tls.conf
else
  : > /etc/nginx/snippets/homepage-tls.conf
fi
sed "s#set_real_ip_from __NPM_IP__;#$REALIP#; s#http://127.0.0.1:8000#http://$UPSTREAM#g" "$D/nginx.conf" > /etc/nginx/conf.d/homepage.conf
[ -e /proc/net/if_inet6 ] || sed -i '/listen \[::\]/d' /etc/nginx/conf.d/homepage.conf /etc/nginx/snippets/homepage-tls.conf
# De API telkens opnieuw opzoeken via de DNS van Docker, niet één keer bij de start: krijgt de container api na een
# herstart een ander adres, dan gaf nginx anders 502 tot ook web herstartte. Een vast IP-adres blijft zoals het is.
case "$UPSTREAM" in
  [0-9]*|\[*) ;;
  *)
    awk -v r="${HOMEPAGE_RESOLVER:-127.0.0.11}" -v u="$UPSTREAM" '
      /^server \{/ { print; print "    resolver " r " valid=10s ipv6=off;"; print "    set $homepage_api " u ";"; next }
      { gsub("proxy_pass http://" u, "proxy_pass http://$homepage_api"); print }
    ' /etc/nginx/conf.d/homepage.conf > /etc/nginx/conf.d/homepage.conf.tmp
    mv /etc/nginx/conf.d/homepage.conf.tmp /etc/nginx/conf.d/homepage.conf
    ;;
esac
