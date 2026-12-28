# Changelog

## 1.0.6 — Network LED monitoring lock reliability (published 28 December 2026)

- Promote the hardware-tested **1.0.6~rc1** network lock fix to **1.0.6** without changing the installed file payload.
- Replace `ugreen-netdevmon` lockfile-existence logic and unsafe EXIT trap with `flock` kernel locking and `-o` (close lock descriptor for subprocesses).
- Offline regressions verified: stale file, competing instance, normal stop, SIGTERM, SIGKILL, successful reacquisition.
- DXP6800 Pro live tests (28 December 2026): RC1 installed, network service running after restart, duplicate command rejected with exit 1, original service remained active.
- **Limit:** the scheduled midnight stop / 07:00 restart has not yet been observed after this correction. The stable release is proceeding on maintainer acceptance of this remaining verification risk.
- No changes to LED Power RGB, DAY/NIGHT/OFF, DKMS or systemd units.
- Built artifact `ugreen-led-complete_1.0.6_amd64.deb`; SHA-256 `0a9530e8076e7171c88c76da2365b9542ea9b9f7ac71210185971edcaa4e3011`. See [v1.0.6 release notes](RELEASE_NOTES_v1.0.6.md).
- The [v1.0.6 stable GitHub Release](https://github.com/Damien91070/ugreen-led-control/releases/tag/v1.0.6) is published with the Debian .deb asset attached.

## 1.0.6~rc1 — Network monitoring lock fix (tested candidate; superseded by v1.0.6)

- Replace the fragile `ugreen-netdevmon` lockfile-existence check and unsafe EXIT trap with a kernel-managed `flock` guard.
- Run the monitor via `flock -n -E 75 -o`, preventing child processes (`sleep`, `ping`) from inheriting the locking descriptor and delaying an immediate restart.
- Keep the lock file on disk: a stale path is harmless when no kernel lock is held; a competing instance is rejected without deleting the first instance's lock.
- Add offline tests for stale lock files, concurrent starts, graceful stop, SIGKILL and reacquisition.
- Diagnosis on DXP6800 Pro: failure at 07:00 on 21 and 28 December 2026 after the 00:00 NIGHT/OFF transition; `ugreen-netdevmon already running!`, service failed, then no process or lock remained.
- No changes to the Power LED RGB code, LED modes, DKMS or systemd units.
- **Release candidate only:** test on the NAS through midnight and 07:00 transitions before tagging or publishing a stable v1.0.6 release.

## 1.0.5 — Configurable Power LED RGB (published 21 December 2026; tested on DXP6800 Pro)

- Inspired by [@lordbeniel](https://github.com/lordbeniel/ugreen-led-control): optional `COLOR_POWER="R G B"` in `/etc/ugreen-leds.conf`.
- Hardened input validation: each channel must be an integer in the 0–255 range; invalid or absent configuration defaults to purple `255 0 255`.
- Preserve DAY brightness 50, NIGHT brightness 10, and existing OFF behaviour; apply changes with `ugreen-led-control restart`.
- Validated on DXP6800 Pro: blue Power RGB in DAY/NIGHT, OFF brightness 0, return to default purple when unset, and NAS reboot reported successful. Malformed RGB fallback is covered by offline regression tests. The v1.0.5 Debian archive was built and its payload checked against v1.0.4 (only the Power LED script and example configuration changed). The 1.0.4 → 1.0.5 APT upgrade was successful on the DXP6800 Pro (21 Dec 2026); after `ugreen-led-control restart`, five LED services were active, package version was 1.0.5, and the Power LED was purple `255 0 255` at brightness 50. A full reboot specifically after installation of the v1.0.5 package has not been separately validated. The [v1.0.5 stable GitHub Release](https://github.com/Damien91070/ugreen-led-control/releases/tag/v1.0.5) was published on 21 December 2026 with the Debian package attached.


## 1.0.4 — LED day/night/off and restart (validated on DXP6800 Pro)

- Add `ugreen-led-control day`, `night`, `restart`; keep `on` as alias for `day`, plus `off` and `status`.
- DAY: Power purple brightness 50, disk and network monitors enabled.
- NIGHT: Power purple brightness 10, disk/network LEDs off, monitor services stopped.
- OFF: all LEDs off, including Power.
- Persist mode via `/var/lib/ugreen-led-complete/night` or `/var/lib/ugreen-led-complete/disabled`; defaults to DAY.
- systemd Power unit uses mode-aware ExecCondition; disks/network/hotplug are skipped in NIGHT and OFF.
- Preserve SATA udev hotplug monitor, suppress updates outside DAY.
- Restart reapplies the persisted mode. Setup now respects the selected mode instead of forcing DAY.
- Upgrade 1.0.3 → 1.0.4 tested on DXP6800 Pro with Debian 13 / OMV 8.
- Hardware validated: DAY↔NIGHT, NIGHT→OFF→DAY, RESTART in DAY and NIGHT, NIGHT survives NAS reboot, RAID 10 intact.
- Not yet individually verified: OFF persists after a reboot; actual hotplug after upgrading to 1.0.4.

Previous versions: see GitHub history and previous releases.
