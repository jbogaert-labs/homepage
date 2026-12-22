# shellcheck shell=sh
# HOMEPAGE_NPM_IP voor nginx: één adres, of een lijst van adressen en netwerken gescheiden door komma's (een reverse
# proxy op meerdere nodes, die van elkaar overnemen): "192.168.1.5", "192.168.1.5,192.168.1.6" of
# "192.168.1.5, 192.168.1.8/30". Gebruikt door deploy/install.sh, deploy/docker/web-entrypoint.sh en de CI.
#
# npm_ips "<waarde>" zet drie variabelen:
#   NPM_REALIP  set_real_ip_from per geldig adres of netwerk (voor __NPM_IP__ in nginx.conf)
#   NPM_IP_RE   de losse adressen als regex (voor __NPM_IP_RE__ in nginx-map.conf)
#   NPM_GEO     "adres 1; netwerk 1; " (voor "# __NPM_NETS__" in nginx-map.conf: daar tellen ook de netwerken)
#   NPM_FOUT    de overgeslagen delen, gescheiden door spaties (leeg als alles klopte)
# Een deel dat geen geldig adres of netwerk is, of een netwerk ruimer dan /16 (IPv4) of /64 (IPv6), wordt
# overgeslagen: het maakt de toegang nooit ruimer. Blijft er niets over (of is de waarde leeg), dan vertrouwt nginx
# niemand (192.0.2.1, een adres dat nooit bestaat).

npm_ip_ok() {
  _a=$1 _p=""
  case "$_a" in */*) _p=${_a#*/}; _a=${_a%/*} ;; esac
  case "$_p" in *[!0-9]*) return 1 ;; esac
  case "$_a" in
    *:*)
      case "$_a" in *[!0-9a-fA-F:]*|*:::*) return 1 ;; esac
      [ -z "$_p" ] || { [ "$_p" -ge 64 ] && [ "$_p" -le 128 ]; } || return 1 ;;
    *)
      case "$_a" in *[!0-9.]*|.*|*.|*..*) return 1 ;; esac
      _old_ifs=$IFS; IFS=.
      # shellcheck disable=SC2086 # bewust gesplitst op de punten
      set -- $_a
      IFS=$_old_ifs
      [ $# -eq 4 ] || return 1
      for _o in "$@"; do [ ${#_o} -le 3 ] && [ "$_o" -le 255 ] || return 1; done
      [ -z "$_p" ] || { [ "$_p" -ge 16 ] && [ "$_p" -le 32 ]; } || return 1 ;;
  esac
  return 0
}

npm_ips() {
  NPM_REALIP="" NPM_IP_RE="" NPM_GEO="" NPM_FOUT=""
  _ips=""
  for _e in $(printf '%s' "$1" | tr ',' ' '); do
    if ! npm_ip_ok "$_e"; then
      NPM_FOUT="${NPM_FOUT:+$NPM_FOUT }$_e"
      continue
    fi
    NPM_REALIP="${NPM_REALIP}set_real_ip_from $_e; "
    NPM_GEO="${NPM_GEO}$_e 1; "
    case "$_e" in */*) ;; *) _ips="${_ips:+$_ips|}$(printf '%s' "$_e" | sed 's/\./\\\\./g')" ;; esac
  done
  [ -n "$NPM_REALIP" ] || NPM_REALIP="set_real_ip_from 192.0.2.1; "
  NPM_REALIP=${NPM_REALIP% }
  NPM_IP_RE="(?:${_ips:-192\\\\.0\\\\.2\\\\.1})"
}
