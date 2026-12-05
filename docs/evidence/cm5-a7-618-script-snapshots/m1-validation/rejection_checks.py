from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
RUN = OUT / 'run-02'
NEGATIVE = RUN / 'rejection-checks'
NEGATIVE.mkdir(exist_ok=True)
DTB = RUN / 'rk3576-100ask-dshanpi-a1-cm5-newbeepi-a7.dtb'
CONFIG = RUN / 'build/.config'
TOOL = ROOT / 'tools/check-cm5-mainline618-dtb.py'
env = os.environ.copy()
env.update(PYTHONPATH=str(ROOT / 'cache/pip/base/lib/python3.10/site-packages'), PYTHONDONTWRITEBYTECODE='1')
result = {'started_at': datetime.now().astimezone().isoformat(), 'source_dtb_sha256': hashlib.sha256(DTB.read_bytes()).hexdigest(),
          'checker_sha256': hashlib.sha256(TOOL.read_bytes()).hexdigest(), 'cases': []}


def fdtget(node, name, kind):
    return subprocess.check_output(['fdtget', '-t', kind, str(DTB), node, name], text=True).strip()


s0_path = fdtget('/__symbols__', 'vcc_1v8_s0', 's')
s0_handle = fdtget(s0_path, 'phandle', 'x')
gpio0_handle = fdtget('/pinctrl/gpio@27320000', 'phandle', 'x')
cases = [
    ('disabled-fan', 'fan-pwm-v4', ['fdtput', '-t', 's', 'DTB', '/pwm-fan', 'status', 'disabled']),
    ('lost-package-critical', 'thermal-protection', ['fdtput', '-r', 'DTB', '/thermal-zones/package-thermal/trips/package-crit']),
    ('emmc-wrong-s0-supply', 'storage-supplies-detect', ['fdtput', '-t', 'x', 'DTB', '/soc/mmc@2a330000', 'vqmmc-supply', s0_handle]),
    ('usb-phy-irq-conflict', 'usb-vbus-resource-exclusion', ['fdtput', '-t', 'x', 'DTB', '/regulator-vcc5v0-host', 'gpio', gpio0_handle, '17', '0']),
    ('missing-pwm-driver', 'required-driver-config', None),
]
for name, expected, mutation in cases:
    begin = time.monotonic()
    dtb = NEGATIVE / (name + '.dtb')
    shutil.copyfile(DTB, dtb)
    config = CONFIG
    mutation_result = None
    if mutation:
        args = [str(dtb) if arg == 'DTB' else arg for arg in mutation]
        changed = subprocess.run(args, text=True, capture_output=True)
        mutation_result = {'argv': args, 'exit_code': changed.returncode, 'stdout': changed.stdout, 'stderr': changed.stderr}
        if changed.returncode:
            raise SystemExit('Fixture mutation failed: ' + name)
    else:
        config = NEGATIVE / 'missing-pwm-driver.config'
        data = CONFIG.read_text()
        if 'CONFIG_PWM_ROCKCHIP_V4=y' not in data:
            raise SystemExit('Expected PWM v4 to be enabled in the actual local config')
        config.write_text(data.replace('CONFIG_PWM_ROCKCHIP_V4=y', '# CONFIG_PWM_ROCKCHIP_V4 is not set'))
    output = NEGATIVE / (name + '.json')
    args = ['python3', str(TOOL), str(dtb), '--config', str(config), '--json-output', str(output)]
    p = subprocess.run(args, cwd=ROOT, env=env, capture_output=True, text=True)
    (NEGATIVE / (name + '.stdout.log')).write_text(p.stdout)
    (NEGATIVE / (name + '.stderr.log')).write_text(p.stderr)
    checks = json.loads(output.read_text())['checks'] if output.exists() else []
    failures = [check['check'] for check in checks if check['status'] == 'FAIL']
    passed = p.returncode == 1 and expected in failures
    row = {'case': name, 'expected_rejected_check': expected, 'mutation': mutation_result, 'argv': args,
           'exit_code': p.returncode, 'failed_checks': failures, 'status': 'PASS' if passed else 'FAIL',
           'duration_seconds': round(time.monotonic() - begin, 3)}
    result['cases'].append(row)
    print(json.dumps(row), flush=True)
result['finished_at'] = datetime.now().astimezone().isoformat()
result['original_dtb_unchanged'] = hashlib.sha256(DTB.read_bytes()).hexdigest() == result['source_dtb_sha256']
(NEGATIVE / 'results.json').write_text(json.dumps(result, indent=2) + '\n')
raise SystemExit(0 if result['original_dtb_unchanged'] and all(case['status'] == 'PASS' for case in result['cases']) else 1)
