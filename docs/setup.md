# Setup

Needs Python 3.11 or newer, NetworkManager, dnsmasq-base (not the separate dnsmasq service), iptables, iw, and CUPS. The printer queue defaults to `MF3010`; set `printer` in `printo.toml` or `PRINTO_PRINTER` for a different queue. Word files also need LibreOffice (`soffice` on `PATH`). Photos from iPhones need the HEIC library, which is installed with the app. Page pictures for the counter are made with PyMuPDF, which is installed with the app. The 1.26 line is used on purpose: later releases pull in a much larger set of libraries this laptop does not need.

## Shop computer

The shop computer gets one package, not this folder. Build it here, where the libraries can be downloaded. The package is made for Ubuntu 26 on a 64-bit PC, because that is the shop computer and its Python is 3.14.

```bash
packaging/build
```

That writes `dist/printo_<version>_amd64.deb`. Copy that file to the shop computer while it still has a normal internet connection, then install it:

```bash
sudo apt install ./printo_<version>_amd64.deb
```

apt installs Python, NetworkManager, CUPS, LibreOffice, and the clipboard tool. The package already contains the printO program and its Python libraries, so the shop computer does not need this source folder and does not need to reach the Python library site. It does need the internet once, for apt.

The person who runs the install is the person the shop runs as. Files are kept in `/var/lib/printo`. Settings are `/etc/printo/printo.toml`. The server starts when the computer starts. It does not turn on the shop wifi, and it does not open the counter.

Open **printO** from the menu when the shop should open. That window is the shop. Type off to close it. The wifi name and password are shown there. From a terminal that is already open, `printo-shop` does the same thing, and `printo-counter` opens the counter again. `printo doctor` checks the computer and changes nothing.

Pasting a file at the counter uses the desktop clipboard. The package installs the Wayland clipboard tool for that. It only works in the shop window opened from the menu, because that window is on the screen someone is using.

The printer is not part of the package. Plug it in, add it in the printer settings, and name the queue `MF3010`, unless the settings file uses another name.

`sudo apt remove printo` takes the program off and leaves the files customers already sent. `sudo apt purge printo` deletes those files too.


From this directory:

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/printo --check
.venv/bin/printo
```

`--check` prints one line about the printer and does not start the server. `doctor` prints PASS or FAIL for each thing this computer needs before it can be the shop, and changes nothing.

```bash
.venv/bin/printo doctor
```

The server listens on port **8088**. Customers never type that port. Their page is always `http://10.42.0.1/`. The counter uses `http://127.0.0.1:8088/admin/`.

## Open the shop

From this folder, one command. It stays in that window: it starts the shop wifi, printO, and the counter, and it shows a code for the customer page. If this checkout already has a shop or counter open elsewhere, the command closes it first and starts a fresh shop in this window. A phone joins that wifi, then scans the code or types the address under it. Type off to close the shop. The shop finishes, turns the shop wifi off, and tries to put the previous wifi back. The usual close key does this same stop, so the computer does not offer to send a crash report.

```bash
./scripts/start-shop
```

If the counter window was closed, this only opens it again. It does not start another copy.

```bash
./scripts/open-counter
```

To look at the counter while changing it, without starting the shop and without touching wifi:

```bash
./shopkeeperpanel
```

That opens the same counter the shopkeeper would see, with the real files already in the shop. It does not turn on the hotspot. Like `start-shop`, it closes an earlier shop or counter from this checkout before opening a fresh counter in the terminal where you ran it. Saving the counter page on disk updates the open window. Type off when you are done. It listens on a port just above the shop's.

The wifi name and password are saved in the data folder, as `wifi`, the first time (`Sandipa Stationery Print Service` / `12345678` until you change them). The name can be up to 32 characters, and the password needs 8 to 63. They are shown when the shop starts. Write them where customers can see them too. The address of the page is saved there as well, once the shop has started.

The first time the shop opens on a computer, it runs `scripts/setup-shop`. That asks for your password once, installs the phone connection check, and allows later opens to prepare the wifi without asking again. Run it on its own if you want that done before opening day. It is safe to run again, and a later package install should call the same script. It does not restart the network.

`start-shop` then creates or corrects the NetworkManager connection `printO`: access-point mode, 2.4 GHz channel 6, WPA2 with AES only (older WPA and WPA3 are not offered), and the address `10.42.0.1`. The wifi device is chosen automatically. Set `PRINTO_WIFI_IFACE` if the shop PC has more than one. Port 80 on that wifi is forwarded to the shop, so the code and the printed address are `http://10.42.0.1/`. If the wifi card cannot run as a hotspot, the script stops with a plain message before the shop opens. That check reads the phy attached to the chosen device and looks for a real AP mode, so a card that can share wifi is not turned away. If the printer queue is missing, the window says which name it expected, and the shop still opens.

`.venv/bin/printo` still starts the server alone, without touching wifi.

Files, the database, the LibreOffice profile, and the log live in `./data` (or `PRINTO_DATA_DIR`). Nothing points at a particular home folder. The package keeps them in `/var/lib/printo`, set in `/etc/printo/printo.toml`. The log rotates at about 1 MB, three old files kept.

## Settings

A `printo.toml` in the working directory overrides the defaults. Environment variables override the file. Useful ones:

| Variable | Default | Meaning |
| --- | --- | --- |
| `PRINTO_HOST` | `0.0.0.0` | Bind address |
| `PRINTO_PORT` | `8088` | Port the shop listens on. Customers still use `http://10.42.0.1/` |
| `PRINTO_DATA_DIR` | `./data` | Queue and files |
| `PRINTO_PRINTER` | `MF3010` | CUPS queue name |
| `PRINTO_MAX_UPLOAD_BYTES` | 67108864 | Largest upload |
| `PRINTO_MIN_FREE_BYTES` | 536870912 | Refuse uploads below this free space, plus the max upload |
| `PRINTO_MAX_SHEETS` | 400 | Most pages in one file, and most sheets in one print (pages × copies) |
| `PRINTO_MAX_COPIES` | 100 | Most copies for one print request; pages × copies still cannot exceed `PRINTO_MAX_SHEETS` |
| `PRINTO_OFFICE_TIMEOUT` | 120 | Seconds before LibreOffice is killed |

Example `printo.toml`:

```toml
printer = "MF3010"
port = 8088
```

Do not put a reverse proxy in front of this port. Admin access is decided by the real client address, and a proxy would make every phone look like the laptop.

## Boot

On the shop computer the package installs `printo.service`. It restarts the process if it crashes. It does not open the counter, and it does not start the shop wifi. Opening the shop is still **printO** in the menu (`printo-shop`), which creates the hotspot itself. Do not add a second hotspot by hand; that address would not stay `http://10.42.0.1/`. The account is written when the package is installed, into `/etc/systemd/system/printo.service.d/account.conf`.

## Fonts

PDF files keep the fonts inside them. Word files are drawn by LibreOffice, so a document in Nepali looks right only if that font is installed for the shop account. If a Word file comes out with the wrong letters, install the font and send the file again. Don't convert by rewriting PDFs to "fix" this; that path is deliberately not used.

## Tests

```bash
.venv/bin/pytest
```

The tests do not submit anything to the real printer. They use a stand-in for CUPS.
