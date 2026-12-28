# Ugreen LED Control for Debian 13 / OpenMediaVault 8

Unofficial integration of the UGREEN front-panel LED driver, monitoring tools, and systemd management into one Debian package, **`ugreen-led-complete`**.

> **Credits:** This project is based on [miskcoo/ugreen_leds_controller](https://github.com/miskcoo/ugreen_leds_controller), which provides the original UGREEN LED driver and monitoring utilities. Original copyright and MIT license are preserved in [LICENSE](LICENSE). Unofficial community packaging; not affiliated with UGREEN.

## Table of contents

- [Hardware-tested configuration](#hardware-tested-configuration)
- [Features](#features)
- [Install / upgrade](#install--upgrade)
- [Repository files and reproducibility](#repository-files-and-reproducibility)
- [License](#license)
- [Quick reference — LED control and troubleshooting](#quick-reference--led-control-and-troubleshooting)

## Hardware-tested configuration

| Component | Environment |
|---|---|
| NAS | **UGREEN DXP6800 Pro** |
| OS | Debian 13 (Trixie) |
| NAS administration | OpenMediaVault 8 |
| Tested kernel history | `7.2.12+deb13-amd64`; DKMS also rebuilt successfully for `7.3.4+deb13-amd64` |
| Driver | `led-ugreen/0.3`, built with DKMS |
| Latest installed and tested package | **v1.0.6~rc1** (same installed payload as stable v1.0.6; stable package installation not separately confirmed) |
| Latest published GitHub Release | **[v1.0.6](https://github.com/Damien91070/ugreen-led-control/releases/tag/v1.0.6)** |

v1.0.2 was tested for upgrade, driver setup, systemd services, LED controls, reboot persistence, and SATA hotplug. **v1.0.3, v1.0.4 and v1.0.5 were installed and hardware-tested** on the same NAS. v1.0.4 added persistent DAY/NIGHT/OFF modes and restart; v1.0.5 adds an optional configurable Power LED RGB colour.

### Tested disk standby / wake sequence (v1.0.3)

The new `/usr/bin/ugreen-check-standby` runs under `ugreen-diskiomon.service` and uses `smartctl -n standby -i` to check disk power state without an intentional wakeup.

A real SATA HDD mapped **`/dev/sde → disk6`** was tested:

| State | Observed LED RGB |
|---|---|
| Healthy / active | **Green `0 255 0`** |
| Standby (verified by SMART `exit(2)`) | **Blue `0 0 255`** |
| Awake again | **Green `0 255 0`** |
| SMART / unavailable disk | Red `255 0 0` configured; the new helper does not override alert colors |

These are the **tested host's configuration values**: `COLOR_DISK_HEALTH="0 255 0"`, `COLOR_DISK_STANDBY="0 0 255"`. Other systems or the bundled example configuration may have different normal colors.

The polling interval is **at least 30 seconds**, even if a legacy config sets `STANDBY_CHECK_INTERVAL=1`. The helper does **not** command drives to sleep and never overrides unknown/alert LED colors.

## LED modes (v1.0.4)

| Command | Result |
|---|---|
| `ugreen-led-control day` / `on` | Power purple 50; disk/network LEDs and monitors enabled |
| `ugreen-led-control night` | Power purple 10; other LEDs and monitors off |
| `ugreen-led-control off` | All LEDs off |
| `ugreen-led-control restart` | Reapply persisted mode and required services |
| `ugreen-led-control status` | Print mode and systemd service states |

**Validated on DXP6800 Pro:** DAY/NIGHT transitions, OFF→DAY, restart in DAY/NIGHT, NIGHT persistence across reboot. OFF persistence across reboot and post-upgrade SATA hotplug not separately validated. See [1.0.4 release notes](RELEASE_NOTES_v1.0.4.md).

### v1.0.5 — configurable Power LED colour (released and hardware-tested)

Thanks to [@lordbeniel](https://github.com/lordbeniel) for proposing configurable Power LED colours in [his fork](https://github.com/lordbeniel/ugreen-led-control). The source code now supports an optional `COLOR_POWER` setting in `/etc/ugreen-leds.conf`:

```bash
COLOR_POWER="0 0 255"  # blue Power LED, for example
ugreen-led-control restart
```

Only three RGB integers in the range 0–255 are accepted; missing or invalid values fall back to purple (`255 0 255`). DAY/NIGHT brightness and OFF behaviour are unchanged. The configuration is read without executing shell code from the config file.

**v1.0.5 [published on GitHub](https://github.com/Damien91070/ugreen-led-control/releases/tag/v1.0.5), built and successfully upgraded on the physical DXP6800 Pro (21 December 2026).** The new Power script was verified in DAY (blue 50), NIGHT (blue 10), OFF (0), and DAY without the option (purple 50). A reboot succeeded with the improved script before the package upgrade. After the package upgrade, all five services reported active, `dpkg-query` confirmed 1.0.5, and the Power LED showed the default purple (`255 0 255`, brightness 50). A separate reboot with the v1.0.5 package installed is not documented. Offline regression tests and package build passed. The v1.0.4 release binary does not include this feature. See [v1.0.5 release notes](RELEASE_NOTES_v1.0.5.md).

See also the [French v1.0.5 technical dossier](docs/DOSSIER_TECHNIQUE_UGREEN_LED_COMPLETE_v1.0.5.md) and [configuration guide](docs/GUIDE_V1.0.5_FR.md).

## v1.0.6 — Network-monitor flock fix (published)

**Latest stable GitHub Release: [v1.0.6](https://github.com/Damien91070/ugreen-led-control/releases/tag/v1.0.6)** (published 28 December 2026). Download the official [v1.0.6 Debian package](https://github.com/Damien91070/ugreen-led-control/releases/download/v1.0.6/ugreen-led-complete_1.0.6_amd64.deb) and check the SHA-256.

The network LED monitor sometimes failed to restart at 07:00 with `ugreen-netdevmon already running!` following the midnight scheduled stop. The old script checked for the presence of a lock file rather than an active owner and could delete another instance's lock. The v1.0.6 package changes **only** `usr/bin/ugreen-netdevmon` in the Debian payload: a `flock` wrapper holds a kernel lock; child processes cannot retain it after shutdown. The lock file is deliberately left present and must not be deleted on sight.

Offline tests: `python3 tests/test_netdevmon_lock.py`. The v1.0.6~rc1 package was installed and the running service / duplicate-instance handling verified on the DXP6800 Pro. The final v1.0.6 archive has an identical installed payload to the tested RC. See [v1.0.6 release notes](RELEASE_NOTES_v1.0.6.md) and [SHA-256](SHA256SUMS_v1.0.6.txt). The midnight stop / 07:00 automatic restart has not yet been observed after the fix; this limitation is explicitly accepted by the maintainer. Power LED RGB settings and DAY/NIGHT/OFF are unchanged.

## Features

- Consolidates three older packages: `led-ugreen-dkms 0.3`, `led-ugreen-utils 0.3`, and `ugreen-led-manager 1.0.0`.
- DKMS kernel driver, disk activity and SMART indication, network activity LEDs.
- SATA hotplug detection and disk LED monitor refresh.
- Power LED policy: DAY brightness 50, NIGHT brightness 10, OFF all LED channels off; violet default, optional configurable RGB in the v1.0.5 package. Control `on|day|night|off|restart|status`.
- New v1.0.3 disk standby / wake LED indicator.
- APT dependencies including `i2c-tools`, migration/setup, diagnostic scripts.

The original three `.deb` archives are not nested inside this package; their functions are integrated in one Debian archive.

### Updating to v1.0.6

The v1.0.6 stable package is [published on GitHub](https://github.com/Damien91070/ugreen-led-control/releases/tag/v1.0.6) with its Debian archive attached. Verify the SHA-256 `0a9530e8076e7171c88c76da2365b9542ea9b9f7ac71210185971edcaa4e3011` before installing. [Release notes](RELEASE_NOTES_v1.0.6.md).

```bash
apt -s install ./ugreen-led-complete_1.0.6_amd64.deb
apt install ./ugreen-led-complete_1.0.6_amd64.deb
ugreen-led-control restart
ugreen-led-control status
```

## Install / upgrade

**Package 1.0.5:** successfully installed and verified on the DXP6800 Pro, and **[published as a stable GitHub Release](https://github.com/Damien91070/ugreen-led-control/releases/tag/v1.0.5)** on 21 December 2026. Download the [v1.0.5 Debian package](https://github.com/Damien91070/ugreen-led-control/releases/download/v1.0.5/ugreen-led-complete_1.0.5_amd64.deb) and check its SHA-256 against [SHA256SUMS_v1.0.5.txt](SHA256SUMS_v1.0.5.txt) before installing.

After obtaining and verifying `ugreen-led-complete_1.0.5_amd64.deb` (see [SHA256SUMS_v1.0.5.txt](SHA256SUMS_v1.0.5.txt)), upgrade using:

```bash
apt -s install ./ugreen-led-complete_1.0.5_amd64.deb
apt install ./ugreen-led-complete_1.0.5_amd64.deb
ugreen-led-control restart
ugreen-led-control status
dpkg-query -W ugreen-led-complete
cat /sys/class/leds/power/color
cat /sys/class/leds/power/brightness
```

For a first installation or migration from older packages, follow the [full installation documentation](docs/Documentation%20UGREEN%20LED%20Complete%201.0.4.md) and [v1.0.5 addendum](docs/GUIDE_V1.0.5_FR.md), particularly the DKMS setup and kernel-header checks. Do not automatically rerun migration/setup on a working upgraded NAS unless required.

Matching Linux **kernel headers and build tools** are required for DKMS and may not be installed automatically. Verify `/lib/modules/$(uname -r)/build` exists.

```bash
ugreen-led-control on
ugreen-led-control night
ugreen-led-control off
ugreen-led-control restart
ugreen-led-control status
pgrep -af ugreen-check-standby
journalctl -u ugreen-diskiomon.service -n 50 --no-pager
```

**Limitations:** Not verified on completely fresh OMV 8 installs or other UGREEN models; `ugreen-led-complete-setup` still selects network interface `enp89s0` on the tested installation, so verify and adapt it on other machines. Verify SATA device-to-LED mapping; `/dev/sdX` names can change.

Never force a disk in an active RAID array into standby just to test its LED. For an independent, unused test drive, a manual standby test can use `hdparm -y /dev/sdX` after confirming its use and mounting status.

## Repository files and reproducibility

`package/` contains the extracted Debian payload and maintainer scripts. `scripts/build-deb.sh` rebuilds the package from the payload after restoring executable permissions sometimes lost by ZIP/GitHub web uploads. [the French 1.0.4 Trilium reference](docs/Documentation%20UGREEN%20LED%20Complete%201.0.4.md) and [v1.0.5 French guide](docs/GUIDE_V1.0.5_FR.md) document installation and the new RGB feature.

The v1.0.5 source tree includes the v1.0.4 standby/hotplug logic and updates `package/usr/libexec/ugreen-led-set-power` plus `package/etc/ugreen-leds.example.conf`. Check that the release tag matches the package sources and verify the checksum of any uploaded release asset.

The package contains precompiled upstream userspace utilities. Rebuilding the Debian archive is **not** the same as compiling all upstream userspace binaries from their original sources. The DKMS kernel module is built at installation time.

## License

Original source: [miskcoo/ugreen_leds_controller](https://github.com/miskcoo/ugreen_leds_controller) — MIT, copyright © 2024 miskcoo@gmail.com, with the original notice retained. Additional packaging/integration is shared on compatible MIT terms. No warranty or official UGREEN support.

## Quick reference — LED control and troubleshooting

Run these commands as `root` (or with `sudo`). These examples apply to the tested DXP6800 Pro under Debian 13 / OMV 8.

```bash
# Global LED power / state
ugreen-led-control on
ugreen-led-control night
ugreen-led-control off
ugreen-led-control restart
ugreen-led-control status

# Full system diagnostics and DKMS
ugreen-led-complete-check
dkms status

# Display the current RGB color of every available disk, network and power LED
for led in /sys/class/leds/{disk*,netdev,power}; do
    [ -f "$led/color" ] && echo "$(basename "$led"): $(cat "$led/color")"
done

# Individual LED color (example: tested SATA drive /dev/sde -> disk6)
cat /sys/class/leds/disk6/color

# Standby detector and non-waking drive-state query
pgrep -af ugreen-check-standby
smartctl -n standby -i /dev/sde

# Disk/network monitoring services (change the interface if needed)
systemctl status ugreen-diskiomon.service
systemctl status ugreen-netdevmon@enp89s0.service
systemctl status ugreen-led-manager-hotplug.service
systemctl status ugreen-led-manager-power.service
systemctl status ugreen-probe-leds.service

# Follow disk and SATA hotplug logs
journalctl -u ugreen-diskiomon.service -f
journalctl -u ugreen-led-manager-hotplug.service -f
```

### Troubleshooting: LEDs stopped working after a kernel upgrade (DKMS / missing headers)

**Symptom:** after a kernel update or cold boot, `ugreen-led-control status` reports `ugreen-probe-leds.service: failed`, with disk/network/Power LED monitoring inactive. The systemd log may contain:

```text
modprobe: FATAL: Module led-ugreen not found in directory /lib/modules/<new-kernel>
```

**Confirmed cause on the tested DXP6800 Pro:** the NAS booted into Debian Backports kernel `7.3.4+deb13-amd64`, while `led-ugreen/0.3` had only been built for the previous `7.2.12+deb13-amd64` kernel. The matching kernel headers were missing, so DKMS could not rebuild the driver. This is **not** necessarily a problem with the LED controller itself.

**1. Diagnose before changing anything:**

```bash
uname -r
dkms status -m led-ugreen -v 0.3
ls -ld "/lib/modules/$(uname -r)/build"
systemctl status ugreen-probe-leds.service --no-pager -l
journalctl -b -u ugreen-probe-leds.service -n 50 --no-pager
apt-cache policy linux-image-amd64 linux-headers-amd64
```

**2. Install matching headers for the running kernel** if `/lib/modules/$(uname -r)/build` does not exist. First review the APT simulation and ensure there are no unexpected removals:

```bash
apt update
apt -s install "linux-headers-$(uname -r)" build-essential dkms
apt install "linux-headers-$(uname -r)" build-essential dkms
```

When the exact headers are available, Debian's headers post-install hook normally triggers DKMS automatically. If `dkms status` still does **not** show `installed` for the *running* kernel, build it explicitly:

```bash
dkms install -m led-ugreen -v 0.3 -k "$(uname -r)"
```

If this fails, inspect the DKMS build log before proceeding (`find /var/lib/dkms/led-ugreen/0.3 -name make.log -print`). Never substitute headers from a different kernel version.

**3. Restore LED services:**

```bash
modprobe led-ugreen
systemctl reset-failed ugreen-probe-leds.service
systemctl restart ugreen-probe-leds.service
ugreen-led-control restart
ugreen-led-control status
dkms status -m led-ugreen -v 0.3
```

**4. Prevent missing headers on subsequent kernel updates (Debian 13 / OMV 8 Backports):**

On the tested NAS, OMV already provided `trixie-backports` and the APT preference file `/etc/apt/preferences.d/openmediavault-kernel-backports.pref`. The `linux-image-amd64` metapackage was installed, but **`linux-headers-amd64` was not**, so kernel upgrades did not automatically bring matching headers.

Check that both metapackages resolve to the **same kernel series/source**, and that Backports is configured as intended on *your* system:

```bash
apt-cache policy linux-image-amd64 linux-headers-amd64
apt -s install linux-headers-amd64
```

If the simulation selects the matching version and shows no unexpected removals, install the headers metapackage:

```bash
apt install linux-headers-amd64
dpkg-query -W linux-image-amd64 linux-headers-amd64
```

**Real-world fix tested:** both metapackages resolved to `7.3.4-1~bpo13+1`; DKMS successfully rebuilt `led-ugreen/0.3` for kernel `7.3.4+deb13-amd64`, and all five LED services returned to active in DAY mode. No changes to the RAID or Docker stack were required.

**Caution:** do **not** run `dkms remove --all` or `apt autoremove` as part of this fix. Kernel ABI compatibility is still not guaranteed for future versions; check DKMS results after each upgrade. Other distributions or UGREEN models may use different kernel packages and repositories.

**Observed disk LEDs on the tested host:** green `0 255 0` = healthy/awake; blue `0 0 255` = standby; red `255 0 0` = SMART failure or unavailable (depending on monitoring/configuration). The helper never forces drives to sleep. Disk/LED slot mapping and network-interface names can differ on other machines. Do not force active RAID member drives into standby for testing.

## Acknowledgement

ChatGPT, [@miskcoo](https://github.com/miskcoo)
