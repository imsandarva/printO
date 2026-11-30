"""The hotspot check must see AP on the phy that belongs to the wifi device, not assume phy0."""

import subprocess
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_SAMPLE = """\
	Supported interface modes:
		 * IBSS
		 * managed
		 * AP
		 * AP/VLAN
		 * monitor
		 * P2P-client
		 * P2P-GO
		 * P2P-device
	Band 1:
		Capabilities: 0x19ef
"""
_NO_AP = """\
	Supported interface modes:
		 * IBSS
		 * managed
		 * AP/VLAN
		 * monitor
	Band 1:
"""


def _has_ap(text: str) -> int:
    script = f'source "{_ROOT}/scripts/hotspot.sh" && phy_info_has_ap'
    return subprocess.run(["bash", "-c", script], input=text, text=True, check=False).returncode


def test_shop_card_output_counts_as_ap():
    assert _has_ap(_SAMPLE) == 0


def test_ap_vlan_alone_is_not_ap():
    assert _has_ap(_NO_AP) != 0


def test_wiphy_number_becomes_phy_name():
    script = f'source "{_ROOT}/scripts/hotspot.sh" && phy_name "$1"'
    assert subprocess.run(["bash", "-c", script, "phy", "1"], text=True, capture_output=True, check=True).stdout.strip() == "phy1"
    assert subprocess.run(["bash", "-c", script, "phy", "phy1"], text=True, capture_output=True, check=True).stdout.strip() == "phy1"
