from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
RUN = OUT / 'run-02'
TREE = RUN / 'kernel'
BUILD = RUN / 'build'
env = os.environ.copy()
env.update(PYTHONPATH=str(ROOT / 'cache/pip/base/lib/python3.10/site-packages'),
           PYTHONDONTWRITEBYTECODE='1', GIT_CEILING_DIRECTORIES=str(RUN))
result = {'started_at': datetime.now().astimezone().isoformat(), 'commands': [],
          'scope': 'Local M1 Kconfig and four affected objects; no full kernel or image build'}
start = time.monotonic()


def run(label, argv):
    begin = time.monotonic()
    started = datetime.now().astimezone().isoformat()
    with (RUN / (label + '.stdout.log')).open('w') as stdout, (RUN / (label + '.stderr.log')).open('w') as stderr:
        p = subprocess.run([str(a) for a in argv], cwd=ROOT, env=env, stdout=stdout, stderr=stderr)
    row = {'label': label, 'argv': [str(a) for a in argv], 'cwd': str(ROOT),
           'started_at': started, 'duration_seconds': round(time.monotonic() - begin, 3),
           'exit_code': p.returncode,
           'stderr_lines': len((RUN / (label + '.stderr.log')).read_text().splitlines())}
    result['commands'].append(row)
    result['duration_seconds'] = round(time.monotonic() - start, 3)
    (RUN / 'compile-results.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(row), flush=True)
    if p.returncode:
        raise SystemExit(p.returncode)


base = ['make', '-C', TREE, 'O=' + str(BUILD), 'ARCH=arm64', 'CROSS_COMPILE=aarch64-linux-gnu-']
run('config-defconfig', base + ['defconfig'])
symbols = ['PWM_ROCKCHIP_V4', 'PWM_ROCKCHIP', 'SENSORS_PWM_FAN', 'ROCKCHIP_THERMAL',
           'MFD_RK8XX_I2C', 'REGULATOR_RK808', 'REGULATOR_FIXED_VOLTAGE',
           'MMC_DW_ROCKCHIP', 'MMC_SDHCI_OF_DWCMSHC', 'DWMAC_ROCKCHIP', 'MOTORCOMM_PHY',
           'USB_DWC3', 'PHY_ROCKCHIP_INNO_USB2', 'THERMAL_OF', 'CPU_FREQ_THERMAL']
config_args = [TREE / 'scripts/config', '--file', BUILD / '.config']
for symbol in symbols:
    config_args.extend(['--enable', symbol])
run('config-enable-drivers', config_args)
run('config-olddefconfig', base + ['olddefconfig'])
run('compile-affected-objects', base + ['W=1', '-j4', 'drivers/pwm/pwm-rockchip-v4.o',
                                      'drivers/pwm/pwm-rockchip.o', 'drivers/hwmon/pwm-fan.o',
                                      'drivers/thermal/rockchip_thermal.o'])
run('config-and-properties', ['python3', ROOT / 'tools/check-cm5-mainline618-dtb.py',
                              RUN / 'rk3576-100ask-dshanpi-a1-cm5-newbeepi-a7.dtb',
                              '--config', BUILD / '.config', '--json-output', RUN / 'properties-with-config.json'])
objects = ['drivers/pwm/pwm-rockchip-v4.o', 'drivers/pwm/pwm-rockchip.o',
           'drivers/hwmon/pwm-fan.o', 'drivers/thermal/rockchip_thermal.o']
result['outputs'] = []
for name in ['.config', *objects]:
    path = BUILD / name
    result['outputs'].append({'path': str(path.relative_to(ROOT)), 'bytes': path.stat().st_size,
                              'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
result['finished_at'] = datetime.now().astimezone().isoformat()
result['duration_seconds'] = round(time.monotonic() - start, 3)
(RUN / 'compile-results.json').write_text(json.dumps(result, indent=2) + '\n')
print('M1 local compilation complete', flush=True)
