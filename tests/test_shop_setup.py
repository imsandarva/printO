"""The shop wifi is created by the program, and the customer page never grows a port."""

import subprocess
from pathlib import Path

from printo.doctor import ShopFacts, checks, judge_profile, parse_profile
from printo.shopnet import BAND, CHANNEL, CONNECTION, CUSTOMER_CIDR, CUSTOMER_IP, CUSTOMER_URL, GROUP, PAIRWISE, PMF, PROTO

_ROOT = Path(__file__).resolve().parents[1]


def test_one_customer_address_everywhere():
    hotspot = (_ROOT / "scripts" / "hotspot.sh").read_text()
    helper = (_ROOT / "deploy" / "printo-priv").read_text()
    start = (_ROOT / "scripts" / "start-shop").read_text()
    dns = (_ROOT / "deploy" / "dnsmasq-connectivity.conf").read_text()
    assert f'_CUSTOMER_IP="{CUSTOMER_IP}"' in hotspot
    assert f'_CUSTOMER_URL="{CUSTOMER_URL}"' in hotspot
    assert f'_CIDR="{CUSTOMER_CIDR}"' in helper
    assert f'_BAND="{BAND}"' in helper
    assert f'_CHANNEL="{CHANNEL}"' in helper
    assert f'_PROTO="{PROTO}"' in helper
    assert f'_PAIRWISE="{PAIRWISE}"' in helper
    assert f'_GROUP="{GROUP}"' in helper
    assert f'_PMF="{PMF}"' in helper
    assert f'_CONN="{CONNECTION}"' in helper
    assert CUSTOMER_IP in dns
    assert ":8088" not in start
    assert 'sudo -n "$_PRIV"' in hotspot
    assert "stop printo.service" in (_ROOT / "scripts" / "setup-shop").read_text()
    assert hotspot.count("sudo ") == 1
    assert "iptables -" not in hotspot
    assert "wlo1" not in hotspot and "wlan0" not in hotspot


def test_the_helper_refuses_a_tricky_interface_and_owns_one_rule():
    script = f'source "{_ROOT}/deploy/printo-priv"'
    bad = subprocess.run(["bash", "-c", script + ' && valid_iface "$1"', "p", "-F"], text=True)
    assert bad.returncode != 0
    good = subprocess.run(["bash", "-c", script + ' && valid_iface "$1"', "p", "wlp2s0"], text=True)
    assert good.returncode == 0
    shown = subprocess.run(["bash", "-c", script + ' && redirect_args "$1" "$2"', "p", "wlp2s0", "8088"], text=True, capture_output=True, check=True)
    words = shown.stdout.split()
    assert words[:4] == ["-t", "nat", "-A", "PREROUTING"]
    assert "wlp2s0" in words and "8088" in words and "printo" in words
    assert "-F" not in words
    helper = (_ROOT / "deploy" / "printo-priv").read_text()
    assert "iptables -F" not in helper and "nft flush" not in helper


def test_a_pinned_profile_is_recognised():
    text = "\n".join(["ap", "bg", "6", "Sandipa Stationery Print Service", "wpa-psk", "rsn", "ccmp", "ccmp", "1", "shared", "10.42.0.1/24", "wlp2s0", "no"])
    fields = parse_profile(text)
    assert judge_profile(fields, "Sandipa Stationery Print Service", "wlp2s0") == "ok"
    assert judge_profile(fields, "Other", "wlp2s0") == "wrong"
    named = parse_profile("\n".join(["ap", "bg", "6", "Sandipa Stationery Print Service", "wpa-psk", "rsn", "ccmp", "ccmp", "disable", "shared", "10.42.0.1/24", "wlp2s0", "no"]))
    assert judge_profile(named, "Sandipa Stationery Print Service", "wlp2s0") == "ok"
    drifted = parse_profile("\n".join(["ap", "bg", "11", "Sandipa Stationery Print Service", "wpa-psk", "rsn", "ccmp", "ccmp", "1", "shared", "10.42.0.1/24", "", "no"]))
    assert judge_profile(drifted, "Sandipa Stationery Print Service", "wlp2s0") == "wrong"
    loose = parse_profile("\n".join(["ap", "bg", "6", "Sandipa Stationery Print Service", "wpa-psk", "", "", "", "0", "shared", "10.42.0.1/24", "wlp2s0", "no"]))
    assert judge_profile(loose, "Sandipa Stationery Print Service", "wlp2s0") == "wrong"


def test_doctor_says_what_a_fresh_computer_still_needs():
    rows = checks(_facts(profile="absent", dns_file="missing", helper=False, dispatcher=False, printer_state="missing", office=False))
    failed = [sentence for ok, sentence in rows if not ok]
    assert failed
    assert any("setup-shop" in sentence for sentence in failed)
    assert any("FrontDesk" in sentence for sentence in failed)
    assert any("LibreOffice" in sentence for sentence in failed)
    assert all(":8088" not in sentence for _, sentence in rows)
    assert rows[0] == (True, "Customers always open http://10.42.0.1/")


def test_doctor_passes_a_ready_computer():
    assert all(ok for ok, _ in checks(_facts()))


def test_doctor_names_a_wifi_card_that_cannot_be_a_hotspot():
    failed = [sentence for ok, sentence in checks(_facts(ap=False)) if not ok]
    assert any("wlp2s0" in sentence and "hotspot" in sentence for sentence in failed)


def test_shop_code_has_no_personal_paths():
    roots = (_ROOT / "src", _ROOT / "scripts", _ROOT / "deploy")
    for root in roots:
        for path in root.rglob("*"):
            if not path.is_file() or "__pycache__" in path.parts or path.suffix in {".pyc", ".woff2", ".mjs", ".svg"}:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            assert "/home/" not in text and "~/Desktop" not in text and "/Desktop/" not in text, path


def _facts(**over: object) -> ShopFacts:
    base: dict[str, object] = dict(
        customer_url="http://10.42.0.1/",
        network_manager=True,
        dnsmasq=True,
        dnsmasq_daemon=False,
        iptables=True,
        iw=True,
        devices=("wlp2s0",),
        requested="",
        ap=True,
        profile="ok",
        dns_file="match",
        helper=True,
        dispatcher=True,
        printer_state="ready",
        printer_name="FrontDesk",
        office=True,
        data_dir="/var/lib/printo",
        data_ok=True,
        ssid="Sandipa Stationery Print Service",
        wifi_saved=True,
    )
    base.update(over)
    return ShopFacts(**base)  # type: ignore[arg-type]
