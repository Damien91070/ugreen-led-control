#!/usr/bin/env python3
"""Offline dry-run of LED control using temporary sysfs and systemctl fixtures."""
import os, pathlib, subprocess, tempfile

PKG=pathlib.Path(__file__).resolve().parents[1]/'package'
CONTROL=(PKG/'usr/sbin/ugreen-led-control').read_text()
HELPER=(PKG/'usr/libexec/ugreen-led-enabled').read_text()
PWR_COND=(PKG/'usr/libexec/ugreen-led-power-enabled').read_text()
PWR=(PKG/'usr/libexec/ugreen-led-set-power').read_text()

with tempfile.TemporaryDirectory() as d:
    root=pathlib.Path(d)
    state=root/'state'; state.mkdir()
    sysfs=root/'sysfs'; sysfs.mkdir()
    for name in ['power','netdev','disk1','disk2','disk3','disk4']:
        led=sysfs/name; led.mkdir()
        for f in ['trigger','blink_type','brightness','color']:
            (led/f).write_text('0\n')
    bindir=root/'bin'; bindir.mkdir()
    shim=bindir/'systemctl'
    shim.write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "'+str(root/'calls')+'"\nif [ "$1" = is-active ]; then echo active; fi\n')
    shim.chmod(0o755)
    rewrite=lambda s:s.replace('/var/lib/ugreen-led-complete',str(state)).replace('/sys/class/leds',str(sysfs)).replace('/etc/ugreen-leds.conf',str(root/'ugreen-leds.conf'))
    ctl=root/'control'; ctl.write_text(rewrite(CONTROL));ctl.chmod(0o755)
    cond=root/'cond';cond.write_text(rewrite(HELPER));cond.chmod(0o755)
    pcond=root/'pcond';pcond.write_text(rewrite(PWR_COND));pcond.chmod(0o755)
    power=root/'power';power.write_text(rewrite(PWR));power.chmod(0o755)
    env=os.environ.copy();env['PATH']=str(bindir)+':'+env['PATH']
    def run(path,*args):
        return subprocess.run([str(path),*args],text=True,capture_output=True,env=env)
    def mode(action,expected,brightness,monitors):
        x=run(ctl,action)
        assert x.returncode==0,(action,x.stdout,x.stderr)
        assert expected in x.stdout,(action,x.stdout)
        assert run(cond).returncode==(0 if monitors else 1)
        assert run(pcond).returncode==(1 if expected=='OFF' else 0)
        if expected!='OFF':
            y=run(power);assert y.returncode==0,y.stderr
        assert (sysfs/'power/brightness').read_text().strip()==str(brightness)
        if not monitors:
            assert (sysfs/'disk1/brightness').read_text().strip()=='0'
    mode('day','DAY',50,True)
    mode('night','NIGHT',10,False)
    assert (state/'night').exists()
    mode('restart','NIGHT',10,False)
    mode('off','OFF',0,False)
    mode('restart','OFF',0,False)
    mode('on','DAY',50,True)
    mode('night','NIGHT',10,False)
    mode('day','DAY',50,True)
    status=run(ctl,'status')
    assert 'Mode: DAY' in status.stdout
    actions=(root/'calls').read_text()
    assert 'restart ugreen-led-manager-power.service' in actions
    assert 'stop ugreen-led-manager-hotplug.service' in actions
    assert 'restart ugreen-led-manager-hotplug.service' in actions
    # Contributor feature: Power LED RGB configuration with safe fallback.
    config=root/'ugreen-leds.conf'
    power_color=sysfs/'power/color'
    assert power_color.read_text().strip()=='255 0 255'
    test_cases=[
        ('COLOR_POWER="0 0 255"\n','0 0 255'),
        ("  COLOR_POWER = '12 34 56'  # blue-ish\n",'12 34 56'),
        ('COLOR_POWER="255 255 255"\n','255 255 255'),
        ('COLOR_POWER="999 0 0"\n','255 0 255'),
        ('COLOR_POWER="-1 0 0"\n','255 0 255'),
        ('COLOR_POWER="a b c"\n','255 0 255'),
        ('COLOR_POWER="1 2 3 4"\n','255 0 255'),
        ('COLOR_POWER="$(touch '+str(root/'injection')+')"\n','255 0 255'),
    ]
    for config_text,expected_color in test_cases:
        config.write_text(config_text)
        result=run(power)
        assert result.returncode==0,(config_text,result.stderr)
        assert power_color.read_text().strip()==expected_color,(config_text,power_color.read_text())
    assert not (root/'injection').exists()
    config.write_text('COLOR_POWER="1 2 3"\n')
    assert run(ctl,'night').returncode==0
    assert run(power).returncode==0
    assert power_color.read_text().strip()=='1 2 3'
    assert (sysfs/'power/brightness').read_text().strip()=='10'
    assert run(ctl,'off').returncode==0
    assert run(power).returncode==0
    assert (sysfs/'power/brightness').read_text().strip()=='0'
    print('PASS: configurable Power RGB, invalid RGB fallback, no config execution, DAY/NIGHT/OFF compatibility')
    print('PASS: modes DAY/NIGHT/OFF, restart persistence, mode gates, power LED brightness, systemctl actions')
