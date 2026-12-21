# UGREEN LED Control v1.0.5 — Release notes

**Status (21 December 2026):** [v1.0.5 stable GitHub Release published](https://github.com/Damien91070/ugreen-led-control/releases/tag/v1.0.5) with the Debian .deb asset attached. Debian package built, offline-tested, and upgraded successfully from 1.0.4 to 1.0.5 on the DXP6800 Pro.

## New in 1.0.5

- Optional RGB Power LED colour via **COLOR_POWER** in **/etc/ugreen-leds.conf** (e.g. `COLOR_POWER="0 0 255"`).
- Purple default (`255 0 255`) if missing or invalid; all RGB channels checked against 0–255.
- DAY brightness 50, NIGHT brightness 10, OFF brightness 0, unchanged.
- Restart reapplies the configured colour using the existing **ugreen-led-manager-power.service**; no new systemd service.
- Configuration treated as data, not executed.

## Community credit

Thanks to **[@lordbeniel](https://github.com/lordbeniel)** for suggesting configurable Power LED colours in [his fork](https://github.com/lordbeniel/ugreen-led-control), with commits [36fd245](https://github.com/lordbeniel/ugreen-led-control/commit/36fd245b540649cc7eafe291d65d26d3baa3cfdd) and [36f0493](https://github.com/lordbeniel/ugreen-led-control/commit/36f0493e2c952835a998be30e0e639feb0ed38df). Our integration adds bounds checking and automated tests.

Original upstream by [@miskcoo](https://github.com/miskcoo/ugreen_leds_controller), under the MIT license.

## Local validation

**Hardware (DXP6800 Pro, Debian 13 / OMV 8):** blue Power LED in DAY (50) and NIGHT (10), OFF brightness 0, default purple restored with setting removed, and reboot reported successful.

**Package build:** offline tests for LED modes and HDD standby passed. Debian package metadata shows version 1.0.5 amd64. Payload comparison against the archived v1.0.4 .deb showed **only two modified files**: the Power LED script and the example configuration. No files added or removed.

**Installed-package validation (21 December 2026):** APT upgraded the NAS from 1.0.4 to 1.0.5 without removing other packages; `ugreen-led-control restart` restored DAY; all five LED services reported active, `dpkg-query` confirmed version 1.0.5, and the Power LED remained purple `255 0 255` at brightness 50. A full NAS reboot with the installed 1.0.5 package was **not separately reported**. Other NAS models remain untested.

## Setup

~~~bash
# Optional custom RGB; omit COLOR_POWER to use purple
COLOR_POWER="0 0 255"
ugreen-led-control restart
cat /sys/class/leds/power/color
~~~

Existing local configuration is retained during upgrade. A new example setting is provided in **/etc/ugreen-leds.example.conf**.

## Upgrade / install

~~~bash
apt -s install ./ugreen-led-complete_1.0.5_amd64.deb
apt install ./ugreen-led-complete_1.0.5_amd64.deb
ugreen-led-control restart
ugreen-led-control status
~~~

Download the [official v1.0.5 Debian asset](https://github.com/Damien91070/ugreen-led-control/releases/download/v1.0.5/ugreen-led-complete_1.0.5_amd64.deb) and check its SHA-256 against the value below. The v1.0.4 checksum does not apply to v1.0.5.

## Verified build SHA-256

`6440e5a8f5b373bdcf7b9f9809380b63254a47604bc59c0bd52c8fe699088091` — `ugreen-led-complete_1.0.5_amd64.deb` (verified local build; compare against downloaded GitHub Release asset). See [SHA256SUMS_v1.0.5.txt](SHA256SUMS_v1.0.5.txt).
