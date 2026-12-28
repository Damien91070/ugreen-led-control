#!/usr/bin/env python3
"""Offline integration tests for ugreen-netdevmon flock; no real sysfs touched."""
import os
import signal
import subprocess
import tempfile
import time
from pathlib import Path

SOURCE = Path(__file__).parent.parent / "package/usr/bin/ugreen-netdevmon"

with tempfile.TemporaryDirectory() as td:
    root = Path(td)
    led = root / "sys/class/leds/netdev"
    led.mkdir(parents=True)
    for name in "trigger device_name link tx rx interval color brightness".split():
        (led / name).write_text("")
    iface = root / "sys/class/net/testnet"
    iface.mkdir(parents=True)
    (iface / "speed").write_text("1000\n")
    tools = root / "bin"
    tools.mkdir()
    fake_lsmod = tools / "lsmod"
    fake_lsmod.write_text("#!/bin/sh\necho ledtrig_netdev\n")
    fake_lsmod.chmod(0o755)
    script = SOURCE.read_text()
    script = script.replace("/sys/class/leds/", str(root / "sys/class/leds") + "/")
    script = script.replace("/sys/class/net/", str(root / "sys/class/net") + "/")
    script = script.replace("/etc/ugreen-leds.conf", str(root / "config"))
    script = script.replace("/run/ugreen-netdevmon.lock", str(root / "netdevmon.lock"))
    mock_script = root / "netdevmon"
    mock_script.write_text(script)
    mock_script.chmod(0o755)
    (root / "config").write_text(
        "CHECK_LINK_SPEED=true\nCHECK_GATEWAY_CONNECTIVITY=false\n"
        "CHECK_NETDEV_INTERVAL=30\n"
    )
    env = dict(os.environ)
    env["PATH"] = str(tools) + ":" + env["PATH"]

    def launch():
        return subprocess.Popen(
            ["/usr/bin/bash", str(mock_script), "testnet"],
            env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            start_new_session=True,
        )

    # A left-behind lock file is harmless without a held kernel lock.
    (root / "netdevmon.lock").touch()
    owner = launch()
    time.sleep(0.35)
    assert owner.poll() is None, "A stale lock file blocked startup"

    duplicate = subprocess.run(
        ["/usr/bin/bash", str(mock_script), "testnet"],
        env=env, capture_output=True, timeout=4,
    )
    assert duplicate.returncode == 1
    assert b"already running" in duplicate.stderr
    assert owner.poll() is None, "The duplicate stopped the owner"

    # systemd's default KillMode=control-group kills the whole service group.
    os.killpg(owner.pid, signal.SIGTERM)
    owner.wait(timeout=4)
    assert (root / "netdevmon.lock").exists(), "Do not unlink flock files"

    next_owner = launch()
    time.sleep(0.35)
    assert next_owner.poll() is None, "Lock lingered after SIGTERM"
    os.killpg(next_owner.pid, signal.SIGKILL)
    next_owner.wait(timeout=4)

    final_owner = launch()
    time.sleep(0.35)
    assert final_owner.poll() is None, "Lock lingered after SIGKILL"
    os.killpg(final_owner.pid, signal.SIGTERM)
    final_owner.wait(timeout=4)

print("Network-monitor flock regression tests: PASS")
