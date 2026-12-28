# UGREEN LED Control 1.0.6~rc1 — Test candidate (NOT a GitHub Release)

**Status:** development test package. The latest published stable version remains [v1.0.5](https://github.com/Damien91070/ugreen-led-control/releases/tag/v1.0.5). Do not treat 1.0.6~rc1 as a production-stable release until the NAS passes its scheduled midnight and 07:00 stop/start cycle.

## Fix

The network LED monitor could exit with `ugreen-netdevmon already running!` at 07:00 after a successful midnight stop, leaving `ugreen-netdevmon@enp89s0.service` in the failed state. The original implementation checked only for the existence of `/run/ugreen-netdevmon.lock`, and its EXIT trap could delete a lock owned by another instance.

The corrected script delegates the exclusive lock to `flock`, using `-n -E 75 -o`:
- Locks are kernel-managed, not decided by file existence.
- Rejected competing instances do not interfere with the current owner.
- Subprocesses do not retain the locking descriptor when the parent is stopped.
- The lock file is deliberately left in `/run`; **do not delete it** merely because it exists.

Only `/usr/bin/ugreen-netdevmon` changes inside the Debian package. Power LED RGB, DAY/NIGHT/OFF, DKMS and systemd service files remain unchanged.

## Offline regression tests

Run `python3 tests/test_netdevmon_lock.py`. Tests use simulated sysfs and verify an abandoned lock file, two concurrent instances, stop, SIGTERM, SIGKILL and reacquiring the lock, including with a 30-second monitor sleep.

## Real NAS verification (pending)

After copying the matching local test package to the NAS, simulate and install:

```bash
sha256sum 'ugreen-led-complete_1.0.6~rc1_amd64.deb'
apt -s install './ugreen-led-complete_1.0.6~rc1_amd64.deb'
apt install './ugreen-led-complete_1.0.6~rc1_amd64.deb'
ugreen-led-control restart
ugreen-led-control status
dpkg-query -W ugreen-led-complete
```

If the network monitor is still failed, stop it before testing. Check live processes with `pgrep -af ugreen-netdevmon` and logs with `journalctl -b -u ugreen-netdevmon@enp89s0.service -n 50 --no-pager`. Verify the nightly scheduled stop at 00:00 and restart at 07:00; do not conclude the issue is fixed based solely on a successful manual restart.

**Kernel requirement:** `flock` is part of the already required `util-linux` dependency.

## Local build SHA-256

`c7a571c9ab3e48e5a191c85f371acd61192536f05dec56b12a94399aecba3e3f` — `ugreen-led-complete_1.0.6~rc1_amd64.deb`.

## Credits

Based on [miskcoo/ugreen_leds_controller](https://github.com/miskcoo/ugreen_leds_controller) (MIT). RGB Power LED feature introduced in 1.0.5 credits [@lordbeniel](https://github.com/lordbeniel).
