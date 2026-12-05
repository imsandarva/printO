"""Is this computer ready to be the shop? Each line is PASS or FAIL. Nothing is changed."""

import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from printo.config import Settings, load_settings
from printo.messages import printer_down, printer_missing
from printo.printing.cups import Cups, PrinterStatus
from printo.shopnet import BAND, CHANNEL, CONNECTION, CUSTOMER_CIDR, CUSTOMER_URL, GROUP, PAIRWISE, PMF, PROTO

_PROFILE_FIELDS = (
    "mode", "band", "channel", "ssid", "key", "proto", "pairwise", "group", "pmf",
    "method", "addresses", "iface", "autoconnect",
)
# nmcli prints the stored number. The word is what we write.
_PMF_OFF = frozenset({PMF, "1"})
_DNS_INSTALLED = Path("/etc/NetworkManager/dnsmasq-shared.d/printo-connectivity.conf")
_HELPER = Path("/usr/lib/printo/printo-priv")
_DISPATCHER = Path("/etc/NetworkManager/dispatcher.d/90-printo")
_BINS = ("/usr/sbin", "/usr/bin", "/sbin", "/bin")


@dataclass(frozen=True, slots=True)
class ShopFacts:
    customer_url: str
    network_manager: bool
    dnsmasq: bool
    dnsmasq_daemon: bool
    iptables: bool
    iw: bool
    devices: tuple[str, ...]
    requested: str
    ap: bool | None
    profile: str
    dns_file: str
    helper: bool
    dispatcher: bool
    printer_state: str
    printer_name: str
    office: bool
    data_dir: str
    data_ok: bool
    ssid: str
    wifi_saved: bool


def main() -> int:
    rows = list(checks(read_facts(load_settings([]))))
    sys.stdout.write("".join(f"{'PASS' if ok else 'FAIL'}  {sentence}\n" for ok, sentence in rows))
    return 0 if all(ok for ok, _ in rows) else 1


def checks(facts: ShopFacts) -> list[tuple[bool, str]]:
    return [
        (facts.customer_url == CUSTOMER_URL, f"Customers always open {facts.customer_url}"),
        _network(facts),
        _addresses(facts),
        _forwarding(facts),
        _wifi(facts),
        _profile(facts),
        _phone_checks(facts),
        _setup(facts),
        _dispatcher(facts),
        _printer(facts),
        _office(facts),
        _files(facts),
        _saved_wifi(facts),
    ]


def parse_profile(text: str) -> dict[str, str]:
    lines = text.splitlines()
    padded = lines + [""] * len(_PROFILE_FIELDS)
    return {name: padded[index].strip() for index, name in enumerate(_PROFILE_FIELDS)}


def judge_profile(fields: dict[str, str], ssid: str, iface: str) -> str:
    address = fields["addresses"].replace(",", " ").split()
    address = address[0] if address else ""
    channel = fields["channel"].split()[0] if fields["channel"] else ""
    iface_ok = not fields["iface"] or not iface or fields["iface"] == iface
    ok = (
        fields["mode"] == "ap" and fields["band"] == BAND and channel == CHANNEL and fields["ssid"] == ssid
        and fields["key"] == "wpa-psk" and fields["proto"] == PROTO and fields["pairwise"] == PAIRWISE
        and fields["group"] == GROUP and fields["pmf"] in _PMF_OFF and fields["method"] == "shared"
        and address == CUSTOMER_CIDR and fields["autoconnect"] == "no" and iface_ok
    )
    return "ok" if ok else "wrong"


def read_facts(settings: Settings) -> ShopFacts:
    devices = _devices()
    requested = os.environ.get("PRINTO_WIFI_IFACE", "").strip()
    iface = requested if requested in devices else (devices[0] if devices and not requested else "")
    ssid, saved = _read_wifi_file(settings.data_dir / "wifi")
    return ShopFacts(
        customer_url=CUSTOMER_URL,
        network_manager=_network_manager(),
        dnsmasq=_have("dnsmasq"),
        dnsmasq_daemon=_daemon_active("dnsmasq"),
        iptables=_have("iptables"),
        iw=_have("iw"),
        devices=tuple(devices),
        requested=requested,
        ap=_ap(iface) if iface else None,
        profile=_read_profile(ssid, iface),
        dns_file=_dns_file(),
        helper=_helper_ready(),
        dispatcher=_DISPATCHER.is_file() and os.access(_DISPATCHER, os.X_OK),
        printer_state=_printer_status(settings).state,
        printer_name=settings.printer,
        office=_office_ready(settings.soffice_bin),
        data_dir=str(settings.data_dir),
        data_ok=_writable(settings.data_dir),
        ssid=ssid,
        wifi_saved=saved,
    )


def _network(facts: ShopFacts) -> tuple[bool, str]:
    if facts.network_manager:
        return True, "This computer can run the shop wifi."
    return False, "This computer needs NetworkManager before it can run the shop wifi."


def _addresses(facts: ShopFacts) -> tuple[bool, str]:
    if facts.dnsmasq_daemon:
        return False, "A separate dnsmasq service is running, and it will fight the shop wifi. Turn that service off and leave dnsmasq-base installed."
    if not facts.dnsmasq:
        return False, "This computer needs dnsmasq-base so phones can get an address on the shop wifi. Install dnsmasq-base, not the dnsmasq service."
    return True, "Phones can get an address on the shop wifi."


def _forwarding(facts: ShopFacts) -> tuple[bool, str]:
    if facts.iptables:
        return True, f"The customer page can stay at {CUSTOMER_URL}"
    return False, f"This computer needs iptables so the customer page can stay at {CUSTOMER_URL}"


def _wifi(facts: ShopFacts) -> tuple[bool, str]:
    if facts.requested and facts.requested not in facts.devices:
        return False, f"The wifi device {facts.requested} isn't on this computer."
    if not facts.devices:
        return False, "This computer doesn't have a wifi device that can be a hotspot."
    if not facts.iw:
        return False, "This computer needs the iw command so the shop can tell whether the wifi can be a hotspot."
    iface = facts.requested or facts.devices[0]
    if facts.ap is not True:
        return False, f"This computer's wifi ({iface}) can't run as a hotspot. A USB wifi adapter that supports access-point mode would."
    extra = " This is the one the shop will use." if len(facts.devices) > 1 else ""
    return True, f"The wifi device {iface} can be a hotspot.{extra}"


def _profile(facts: ShopFacts) -> tuple[bool, str]:
    if facts.profile == "ok":
        return True, f"The shop wifi is pinned to {CUSTOMER_URL}"
    if facts.profile == "absent":
        return True, f"The shop wifi will be created the first time you open the shop, always at {CUSTOMER_URL}"
    if facts.profile == "wrong":
        return False, "The shop wifi settings are out of date. Open the shop and it will correct them."
    return False, "The shop wifi settings couldn't be read."


def _phone_checks(facts: ShopFacts) -> tuple[bool, str]:
    if facts.dns_file == "match":
        return True, "Phones are less likely to drop the shop wifi."
    if facts.dns_file == "differ":
        return False, "The shop wifi's connection check is out of date. Run scripts/setup-shop again."
    return False, "Phones may say this wifi has no internet, because the connection check isn't installed yet. Run scripts/setup-shop once."


def _setup(facts: ShopFacts) -> tuple[bool, str]:
    if facts.helper:
        return True, "Opening the shop won't ask for a password."
    return False, "This computer hasn't had the one-time shop setup. From the printO folder, run scripts/setup-shop. It asks for your password once."


def _dispatcher(facts: ShopFacts) -> tuple[bool, str]:
    if facts.dispatcher:
        return True, "Phones on the shop wifi are sent to the customer page."
    return False, "The shop wifi can't yet hand the customer page to phones. Run scripts/setup-shop once."


def _printer(facts: ShopFacts) -> tuple[bool, str]:
    name = facts.printer_name
    if facts.printer_state == "missing":
        return False, printer_missing(name)
    if facts.printer_state == "down":
        return False, "The printer service isn't responding."
    if facts.printer_state == "off":
        return True, f"The printer named {name} is set up. It's turned off or unplugged right now."
    if facts.printer_state == "busy":
        return True, f"The printer named {name} is set up and printing."
    return True, f"The printer named {name} is set up."


def _office(facts: ShopFacts) -> tuple[bool, str]:
    if facts.office:
        return True, "Word documents can be prepared on this computer."
    return False, "Word documents need LibreOffice on this computer. Photos and PDFs will still print."


def _files(facts: ShopFacts) -> tuple[bool, str]:
    if facts.data_ok:
        return True, f"Files will be kept in {facts.data_dir}."
    return False, f"printO can't save files in {facts.data_dir}."


def _saved_wifi(facts: ShopFacts) -> tuple[bool, str]:
    if facts.wifi_saved:
        return True, f"The shop wifi will be named {facts.ssid}."
    return False, "The wifi name or password saved for the shop isn't usable. The name can be up to 32 characters, and the password needs 8 to 63."


def _network_manager() -> bool:
    if not _have("nmcli"):
        return False
    proc = _run(["nmcli", "-t", "-f", "RUNNING", "general"])
    return proc.returncode == 0 and "running" in proc.stdout.lower()


def _devices() -> list[str]:
    if not _have("nmcli"):
        return []
    proc = _run(["nmcli", "-t", "-f", "DEVICE,TYPE", "device"])
    found = []
    for line in proc.stdout.splitlines():
        device, _, kind = line.partition(":")
        if kind == "wifi" and device:
            found.append(device)
    return found


def _ap(iface: str) -> bool | None:
    if not iface or not _have("iw"):
        return None
    hotspot = _root() / "scripts" / "hotspot.sh"
    if not hotspot.is_file():
        return None
    proc = _run(["bash", "-c", f'source "{hotspot}" && wifi_supports_ap "$1"', "ap", iface], timeout=8)
    return proc.returncode == 0


def _read_profile(ssid: str, iface: str) -> str:
    if not _network_manager():
        return "unknown"
    fields = ",".join((
        "802-11-wireless.mode", "802-11-wireless.band", "802-11-wireless.channel", "802-11-wireless.ssid",
        "802-11-wireless-security.key-mgmt", "802-11-wireless-security.proto",
        "802-11-wireless-security.pairwise", "802-11-wireless-security.group", "802-11-wireless-security.pmf",
        "ipv4.method", "ipv4.addresses", "connection.interface-name", "connection.autoconnect",
    ))
    proc = _run(["nmcli", "-g", fields, "connection", "show", CONNECTION])
    if proc.returncode != 0:
        return "absent" if "no such" in proc.stderr.lower() else "unknown"
    return judge_profile(parse_profile(proc.stdout), ssid, iface)


def _dns_file() -> str:
    if not _DNS_INSTALLED.is_file():
        return "missing"
    source = _dns_source()
    if source is None:
        return "match"
    try:
        return "match" if _DNS_INSTALLED.read_bytes() == source.read_bytes() else "differ"
    except OSError:
        return "missing"


def _dns_source() -> Path | None:
    repo = _root() / "deploy" / "dnsmasq-connectivity.conf"
    if repo.is_file():
        return repo
    installed = Path("/usr/lib/printo/dnsmasq-connectivity.conf")
    return installed if installed.is_file() else None


def _helper_ready() -> bool:
    if not _HELPER.is_file():
        return False
    proc = _run(["sudo", "-n", str(_HELPER), "ready"])
    return proc.returncode == 0


def _printer_status(settings: Settings) -> PrinterStatus:
    try:
        return Cups(settings.printer).status()
    except (OSError, subprocess.TimeoutExpired):
        return PrinterStatus(settings.printer, "down", printer_down())


def _office_ready(binary: str) -> bool:
    return shutil.which(binary) is not None or Path(binary).is_file()


def _read_wifi_file(path: Path) -> tuple[str, bool]:
    ssid, password = "Sandipa Stationery Print Service", "12345678"
    try:
        lines = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
    except OSError:
        return ssid, False
    for line in lines:
        if line.startswith("ssid="):
            ssid = line.split("=", 1)[1]
        elif line.startswith("password="):
            password = line.split("=", 1)[1]
    usable = bool(ssid) and len(ssid) <= 32 and 8 <= len(password) <= 63 and "\n" not in ssid
    return ssid, usable


def _writable(path: Path) -> bool:
    cursor = path if path.exists() else path.parent
    while not cursor.exists() and cursor != cursor.parent:
        cursor = cursor.parent
    return os.access(cursor, os.W_OK)


def _have(name: str) -> bool:
    if shutil.which(name):
        return True
    return any(Path(folder, name).is_file() for folder in _BINS)


def _daemon_active(name: str) -> bool:
    if not _have("systemctl"):
        return False
    return _run(["systemctl", "is-active", "--quiet", name]).returncode == 0


def _run(args: list[str], timeout: float = 5) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return subprocess.CompletedProcess(args, 1, "", "")


def _root() -> Path:
    # A checkout keeps the scripts beside the source. The package keeps them under /usr/lib/printo.
    dev = Path(__file__).resolve().parents[2]
    packaged = Path("/usr/lib/printo")
    if (dev / "scripts" / "hotspot.sh").is_file():
        return dev
    if (packaged / "scripts" / "hotspot.sh").is_file():
        return packaged
    return dev
