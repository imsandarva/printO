# The shop wifi. The Python process never touches this. Start-shop is the only caller.
# Anything that needs root goes through the helper installed by scripts/setup-shop, so
# opening the shop does not ask for a password. The helper rewrites the hotspot every
# time; a profile edited by hand on one computer is not relied on.

export PATH="/usr/sbin:/sbin:${PATH:-/usr/bin}"

# Keep these in step with printo.shopnet. tests/test_shop_setup.py locks them.
_CUSTOMER_IP="10.42.0.1"
_CUSTOMER_URL="http://10.42.0.1/"
_PRIV="/usr/lib/printo/printo-priv"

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
  command -v iw >/dev/null || return 1
  raw="$(iw dev "$iface" info 2>/dev/null | awk '$1=="wiphy"{print $2; exit}')"
  phy="$(phy_name "$raw")" || return 1
  iw phy "$phy" info 2>/dev/null | phy_info_has_ap
}

as_root() {
  [[ -x "$_PRIV" ]] || return 1
  sudo -n "$_PRIV" "$@"
}

read_wifi() {
  local file="${DATA:-$ROOT/data}/wifi" line key val
  mkdir -p "${DATA:-$ROOT/data}"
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
  if [[ -z "$SSID" || ${#SSID} -gt 32 || ${#PASS} -lt 8 || ${#PASS} -gt 63 ]]; then
    printf '%s\n' "The wifi name or password saved for the shop isn't usable. The name can be up to 32 characters, and the password needs 8 to 63."
    exit 1
  fi
}

note_address() {
  local address="$1" file="${DATA:-$ROOT/data}/wifi" tmp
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

device_has_address() {
  local iface="$1" want="$2" ip
  while read -r ip; do
    if [[ "$ip" == "$want" ]]; then return 0; fi
  done < <(ip -4 -o addr show dev "$iface" 2>/dev/null | awk '{ split($4, a, "/"); print a[1] }')
  return 1
}

wait_for_address() {
  local tries=0
  while [[ "$tries" -lt 15 ]]; do
    device_has_address "$IFACE" "$_CUSTOMER_IP" && return 0
    tries=$((tries + 1))
    sleep 0.3
  done
  return 1
}

require_shop_tools() {
  command -v nmcli >/dev/null || { printf '%s\n' "This computer needs NetworkManager before it can run the shop wifi."; exit 1; }
  command -v iw >/dev/null || { printf '%s\n' "This computer needs the iw command so the shop can tell whether the wifi can be a hotspot."; exit 1; }
  command -v dnsmasq >/dev/null || { printf '%s\n' "This computer needs dnsmasq-base so phones can get an address on the shop wifi. Install dnsmasq-base, not the dnsmasq service."; exit 1; }
  command -v iptables >/dev/null || { printf '%s\n' "This computer needs iptables so the customer page can stay at ${_CUSTOMER_URL}"; exit 1; }
  if command -v systemctl >/dev/null && systemctl is-active --quiet dnsmasq; then
    printf '%s\n' "A separate dnsmasq service is running, and it will fight the shop wifi. Turn that service off, then open the shop again."
    exit 1
  fi
}

bring_hotspot() {
  require_shop_tools
  IFACE="$(wifi_iface)"
  [[ -n "$IFACE" ]] || { printf '%s\n' "This computer doesn't have a wifi device that can be a hotspot."; exit 1; }
  if ! wifi_supports_ap "$IFACE"; then
    printf '%s\n' "This computer's wifi (${IFACE}) can't run as a hotspot, so the shop can't share wifi with phones."
    printf '%s\n' "You may need a USB wifi adapter that supports access-point mode on Linux, or a small router wired to this laptop."
    exit 1
  fi
  if ! as_root ensure-dns; then
    printf '%s\n' "The shop wifi couldn't be prepared. Run the shop setup once, then try again."
    exit 1
  fi
  nmcli radio wifi on >/dev/null 2>&1 || { printf '%s\n' "Wifi is switched off on this computer, so the shop can't share it."; exit 1; }
  remember_previous
  if ! printf '%s\n%s\n' "$SSID" "$PASS" | as_root apply-profile "$IFACE"; then
    printf '%s\n' "The shop wifi couldn't be saved. Run the shop setup once, then try again."
    exit 1
  fi
  if ! as_root note-port "$PORT"; then
    printf '%s\n' "The shop wifi couldn't be saved. Run the shop setup once, then try again."
    exit 1
  fi
  if ! nmcli connection up printO >/dev/null 2>&1; then
    printf '%s\n' "The shop wifi didn't start. Check that nothing else is using the wifi, then try again."
    exit 1
  fi
  HOT=1
  # Some NetworkManager versions ignore a pinned address until the connection is started again.
  if ! wait_for_address; then
    printf '%s\n%s\n' "$SSID" "$PASS" | as_root apply-profile "$IFACE" || true
    nmcli connection up printO >/dev/null 2>&1 || true
    if ! wait_for_address; then
      printf '%s\n' "The shop wifi did not come up at ${_CUSTOMER_IP}, so the customer page would not stay put. The shop didn't open."
      exit 1
    fi
  fi
  if ! as_root redirect-add "$IFACE" "$PORT"; then
    printf '%s\n' "Phones would not be able to open ${_CUSTOMER_URL} from this wifi. The shop didn't open."
    exit 1
  fi
}

close_hotspot() {
  if [[ -n "${IFACE:-}" && -n "${PORT:-}" ]]; then as_root redirect-del "$IFACE" "$PORT" >/dev/null 2>&1 || true; fi
  nmcli connection down printO >/dev/null 2>&1 || true
  if [[ -n "${PREVIOUS:-}" ]]; then sleep 0.4; nmcli connection up "$PREVIOUS" >/dev/null 2>&1 || true; fi
}
