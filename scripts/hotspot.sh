# The shop wifi. The Python process never touches this. Start-shop is the only caller.
# It expects ROOT and PORT, and it fills IFACE, PREVIOUS, HOT, SSID, and PASS.

_HOTSPOT_BAND="bg"
_HOTSPOT_CHANNEL="6"

wifi_iface() {
  if [[ -n "${PRINTO_WIFI_IFACE:-}" ]]; then printf '%s\n' "$PRINTO_WIFI_IFACE"; return; fi
  nmcli -t -f DEVICE,TYPE device | awk -F: '$2=="wifi" { print $1; exit }'
}

# iw dev prints "wiphy 1". The phy name is phy1; "iw phy 1" does not exist.
phy_name() {
  local raw="$1"
  [[ -n "$raw" ]] || return 1
  case "$raw" in phy*) printf '%s\n' "$raw" ;; *) printf 'phy%s\n' "$raw" ;; esac
}

# AP/VLAN is not AP. Only a line whose mode is exactly AP counts.
phy_info_has_ap() {
  awk '
    /Supported interface modes/ { modes = 1; next }
    modes && /^[^ \t]/ { exit }
    modes && $1 == "*" && $2 == "AP" { found = 1; exit }
    END { exit found ? 0 : 1 }
  '
}

wifi_supports_ap() {
  local iface="$1" raw phy
  command -v iw >/dev/null || return 0
  raw="$(iw dev "$iface" info 2>/dev/null | awk '$1=="wiphy"{print $2; exit}')"
  phy="$(phy_name "$raw")" || return 1
  iw phy "$phy" info 2>/dev/null | phy_info_has_ap
}

apply_hotspot_profile() {
  nmcli connection modify printO connection.interface-name "$IFACE" 802-11-wireless.mode ap \
    802-11-wireless.ssid "$SSID" 802-11-wireless.band "$_HOTSPOT_BAND" 802-11-wireless.channel "$_HOTSPOT_CHANNEL" \
    802-11-wireless-security.key-mgmt wpa-psk 802-11-wireless-security.psk "$PASS" ipv4.method shared \
    ipv4.addresses 10.42.0.1/24 ipv6.method disabled connection.autoconnect no
}

read_wifi() {
  local file="$ROOT/data/wifi" line key val
  mkdir -p "$ROOT/data"
  if [[ ! -f "$file" ]]; then
    printf 'ssid=Sandipa Stationery Print Service\npassword=12345678\n' > "$file"
    chmod 600 "$file"
  fi
  SSID="Sandipa Stationery Print Service"
  PASS="12345678"
  while IFS= read -r line || [[ -n "$line" ]]; do
    key="${line%%=*}"
    val="${line#*=}"
    case "$key" in
      ssid) SSID="$val" ;;
      password) PASS="$val" ;;
    esac
  done < "$file"
  if [[ -z "$SSID" || ${#PASS} -lt 8 ]]; then
    printf '%s\n' "The wifi name or password in data/wifi isn't usable. WPA wifi needs a password of at least 8 characters."
    exit 1
  fi
}

note_address() {
  local address="$1" file="$ROOT/data/wifi" tmp
  [[ -f "$file" ]] || return 0
  tmp="$(mktemp)"
  awk -F= -v addr="$address" 'BEGIN { OFS = "=" } $1 == "address" { next } NF { print } END { print "address=" addr }' "$file" > "$tmp"
  mv "$tmp" "$file"
  chmod 600 "$file"
}

remember_previous() {
  PREVIOUS="$(nmcli -t -f NAME,TYPE,DEVICE connection show --active | python3 -c '
import sys
iface = sys.argv[1]
for line in sys.stdin:
    parts = line.rstrip("\n").split(":")
    if len(parts) < 3:
        continue
    device, kind, name = parts[-1], parts[-2], ":".join(parts[:-2])
    if kind == "802-11-wireless" and device == iface and name != "printO":
        print(name)
        break
' "$IFACE")"
}

have_hotspot() {
  nmcli -t -f NAME connection show | grep -Fxq 'printO'
}

shop_address() {
  local ip="" tries=0
  while [[ "$tries" -lt 10 ]]; do
    ip="$(nmcli -g IP4.ADDRESS device show "$IFACE" 2>/dev/null | head -n 1 | cut -d/ -f1 || true)"
    if [[ -n "$ip" ]]; then printf '%s\n' "$ip"; return; fi
    tries=$((tries + 1))
    sleep 0.3
  done
  printf '%s\n' "10.42.0.1"
}

_LEGACY_DNS="/etc/NetworkManager/dnsmasq-shared.d/printo.conf"
_CONNECTIVITY_DNS="/etc/NetworkManager/dnsmasq-shared.d/printo-connectivity.conf"
_DNSMASQ_SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/deploy/dnsmasq-connectivity.conf"

# An older shop hijacked every website and opened a sign-in page. Remove leftovers from that era.
remove_legacy_portal() {
  if [[ -f "$_LEGACY_DNS" ]] && ! sudo -n rm -f "$_LEGACY_DNS" 2>/dev/null; then OLD_PORTAL=1; fi
  sudo -n nft delete table ip printo >/dev/null 2>&1 || true
}

teardown_connectivity() {
  remove_legacy_portal
  sudo -n rm -f "$_CONNECTIVITY_DNS" >/dev/null 2>&1 || true
  if [[ -n "${IFACE:-}" && -n "${PORT:-}" ]]; then
    sudo -n iptables -t nat -D PREROUTING -i "$IFACE" -p tcp --dport 80 -j REDIRECT --to-ports "$PORT" >/dev/null 2>&1 || true
  fi
}

install_connectivity_dns() {
  CONNECTIVITY_WARN=0
  remove_legacy_portal
  [[ -f "$_DNSMASQ_SRC" ]] || { CONNECTIVITY_WARN=1; return; }
  if ! sudo -n install -m 644 "$_DNSMASQ_SRC" "$_CONNECTIVITY_DNS" 2>/dev/null; then CONNECTIVITY_WARN=1; fi
}

redirect_probe_port() {
  [[ -n "${IFACE:-}" && -n "${PORT:-}" && "$PORT" != "80" ]] || return 0
  if ! sudo -n iptables -t nat -C PREROUTING -i "$IFACE" -p tcp --dport 80 -j REDIRECT --to-ports "$PORT" >/dev/null 2>&1; then
    sudo -n iptables -t nat -A PREROUTING -i "$IFACE" -p tcp --dport 80 -j REDIRECT --to-ports "$PORT" >/dev/null 2>&1 || CONNECTIVITY_WARN=1
  fi
}

bring_hotspot() {
  command -v nmcli >/dev/null || { printf '%s\n' "This computer can't share a wifi hotspot."; exit 1; }
  IFACE="$(wifi_iface)"
  [[ -n "$IFACE" ]] || { printf '%s\n' "This computer doesn't have a wifi device that can be a hotspot."; exit 1; }
  if ! wifi_supports_ap "$IFACE"; then
    printf '%s\n' "This computer's wifi (${IFACE}) can't run as a hotspot, so the shop can't share wifi with phones."
    printf '%s\n' "You may need a USB wifi adapter that supports access-point mode on Linux, or a small router wired to this laptop."
    exit 1
  fi
  teardown_connectivity
  install_connectivity_dns
  nmcli radio wifi on >/dev/null
  remember_previous
  if have_hotspot; then
    apply_hotspot_profile
  else
    if ! nmcli device wifi hotspot ifname "$IFACE" con-name printO ssid "$SSID" password "$PASS" band "$_HOTSPOT_BAND" >/dev/null 2>&1; then
      printf '%s\n' "This computer couldn't turn on the shop wifi. If this keeps happening, the wifi card may not support hotspot mode."
      exit 1
    fi
    apply_hotspot_profile
  fi
  if ! nmcli connection up printO >/dev/null 2>&1; then
    printf '%s\n' "The shop wifi didn't start. Check that nothing else is using the wifi, then try again."
    exit 1
  fi
  redirect_probe_port
  HOT=1
}

close_hotspot() {
  teardown_connectivity
  nmcli connection down printO >/dev/null 2>&1 || true
  if [[ -n "${PREVIOUS:-}" ]]; then sleep 0.4; nmcli connection up "$PREVIOUS" >/dev/null 2>&1 || true; fi
}
