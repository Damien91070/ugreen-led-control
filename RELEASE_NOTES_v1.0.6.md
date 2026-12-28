# UGREEN LED Control v1.0.6 — Network LED monitor locking fix

**Status:** [Stable GitHub Release v1.0.6](https://github.com/Damien91070/ugreen-led-control/releases/tag/v1.0.6) published on 28 December 2026 with Debian .deb asset attached. The stable package contains the same installed payload as the hardware-tested v1.0.6~rc1; only its Debian version metadata differs.

**Tested platform:** UGREEN NASync DXP6800 Pro, Debian 13 / OpenMediaVault 8, `enp89s0`.

## Fixed

The network LED monitor sometimes failed to restart at 07:00 after the scheduled midnight stop, with:

```text
ugreen-netdevmon already running!
ugreen-netdevmon@enp89s0.service: Failed with result 'exit-code'.
```

The previous script used the *presence of a file* (`/run/ugreen-netdevmon.lock`) as a lock check. Its EXIT trap could also remove another running process's lock.

The corrected `/usr/bin/ugreen-netdevmon` uses **`flock`** with kernel-managed exclusive locking, `-n -E 75 -o`:

- A pre-existing but unlocked file no longer prevents startup.
- An attempt to launch a second instance is rejected without stopping the first.
- Child `sleep` and `ping` processes do not keep the lock descriptor open after service shutdown.
- The lock path may remain present; **do not remove it simply because it exists**.

No changes to Power LED RGB, DAY/NIGHT/OFF, DKMS or systemd units. The `util-linux` dependency already provides `flock`.

## Validation

- Local offline regression tests cover a stale file, a concurrent launch, normal termination, SIGTERM, SIGKILL and reacquiring the lock.
- The v1.0.6~rc1 test package was installed and tested on the physical DXP6800 Pro on 28 December 2026.
- After `ugreen-led-control restart`, **all five LED services** reported active and `ugreen-netdevmon@enp89s0.service` was `active (running)`.
- Live duplicate-start test: `ugreen-netdevmon already running!`, exit code `1`, while the existing service remained `active`.
- The stable Debian package has an **identical installed payload** to the tested RC1; only its Debian version metadata changes.
- **Remaining limitation:** the automatic scheduled 00:00 stop / 07:00 restart has **not yet been verified** with the corrected build. The maintainer chose to proceed with a stable release accepting this risk.

## Installation / upgrade

Download the [published Debian package](https://github.com/Damien91070/ugreen-led-control/releases/download/v1.0.6/ugreen-led-complete_1.0.6_amd64.deb), then check its hash:

```bash
sha256sum ugreen-led-complete_1.0.6_amd64.deb
# 0a9530e8076e7171c88c76da2365b9542ea9b9f7ac71210185971edcaa4e3011
apt -s install ./ugreen-led-complete_1.0.6_amd64.deb
apt install ./ugreen-led-complete_1.0.6_amd64.deb
ugreen-led-control restart
ugreen-led-control status
dpkg-query -W ugreen-led-complete
```

Do not run `apt autoremove` simply because APT flags old kernel packages as removable; first check the currently running kernel and DKMS state.

### After the next scheduled restart

```bash
systemctl is-active ugreen-netdevmon@enp89s0.service
journalctl -u ugreen-netdevmon@enp89s0.service --since "today 06:55" --no-pager
```

Review service startup at 07:00 and verify that no `already running!` error occurs.

## Release artifact

**File:** `ugreen-led-complete_1.0.6_amd64.deb`  
**SHA-256:** `0a9530e8076e7171c88c76da2365b9542ea9b9f7ac71210185971edcaa4e3011`  
**Checksum file:** [SHA256SUMS_v1.0.6.txt](SHA256SUMS_v1.0.6.txt)

## Credits

Based on [miskcoo/ugreen_leds_controller](https://github.com/miskcoo/ugreen_leds_controller), MIT licensed. Power LED RGB feature (introduced in v1.0.5) credits [@lordbeniel](https://github.com/lordbeniel).
