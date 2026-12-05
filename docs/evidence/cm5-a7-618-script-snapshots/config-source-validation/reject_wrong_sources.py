#!/usr/bin/env python3
"""Verify rejection when corrected parameters regress to an unintended source."""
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
RUN = OUT / 'run-01'
NEGATIVE = RUN / 'source-regression-checks'
NEGATIVE.mkdir()
DTB = RUN / 'rk3576-100ask-dshanpi-a1-cm5-newbeepi-a7.dtb'
CONFIG = RUN / 'reused-local-test.config'
TOOL = RUN / 'check-cm5-mainline618-dtb.py'
env = os.environ.copy()
env.update(PYTHONPATH=str(ROOT / 'cache/pip/base/lib/python3.10/site-packages'), PYTHONDONTWRITEBYTECODE='1')
result = {'requirement': 'REQ-CM5-RT618-011', 'started_at': datetime.now().astimezone().isoformat(),
          'source_dtb_sha256': hashlib.sha256(DTB.read_bytes()).hexdigest(),
          'checker_sha256': hashlib.sha256(TOOL.read_bytes()).hexdigest(), 'cases': []}
emmc = '/soc/mmc@2a330000'
sd = '/soc/mmc@2a310000'
pmic = '/soc/i2c@2ac40000/pmic@23'
sd_pin_values = subprocess.check_output(['fdtget', '-t', 'x', str(DTB), sd, 'pinctrl-0'], text=True).split()
sd_native_power_path = subprocess.check_output(['fdtget', '-t', 's', str(DTB), '/__symbols__', 'sdmmc0_pwren'], text=True).strip()
sd_native_power_handle = subprocess.check_output(['fdtget', '-t', 'x', str(DTB), sd_native_power_path, 'phandle'], text=True).strip()
gpio_power_pins = [value for value in sd_pin_values if int(value, 16) != int(sd_native_power_handle, 16)]
require_native_present = len(gpio_power_pins) + 1 == len(sd_pin_values)
if not require_native_present:
    raise SystemExit('The valid target fixture must contain the native PWREN phandle')
cases = [
    {'case': 'emmc-prior-conservative-hs200', 'expected': 'storage-supplies-detect',
     'reason': 'On-module eMMC must retain CM5 HS400/ES instead of the prior conservative HS200 policy.',
     'mutations': [['fdtput', '-d', 'DTB', emmc, 'mmc-hs400-1_8v', 'mmc-hs400-enhanced-strobe'],
                   ['fdtput', 'DTB', emmc, 'mmc-hs200-1_8v']]},
    {'case': 'pmic-ignored-vendor-reset-property', 'expected': 'pmic-i2c1-m0-irq',
     'reason': 'CM5 reset function cannot be retained merely by an untranslated vendor property ignored by the target driver.',
     'mutations': [['fdtput', '-d', 'DTB', pmic, 'rockchip,reset-mode'],
                   ['fdtput', '-t', 'i', 'DTB', pmic, 'pmic-reset-func', '1']]},
    {'case': 'sd-old-cm5-carrier-rate', 'expected': 'storage-supplies-detect',
     'reason': 'An off-module SD socket must use A7 target-DTS parameters, not the old CM5 carrier 150 MHz limit.',
     'mutations': [['fdtput', '-t', 'i', 'DTB', sd, 'max-frequency', '150000000']]},
    {'case': 'sd-prior-conservative-voltage-policy', 'expected': 'storage-supplies-detect',
     'reason': 'The old 1.8 V restriction and lack of SDR104 must not silently override the A7 reference.',
     'mutations': [['fdtput', '-d', 'DTB', sd, 'sd-uhs-sdr104'], ['fdtput', 'DTB', sd, 'no-1-8-v']]},
    {'case': 'sd-old-cm5-carrier-pwren-omission', 'expected': 'storage-supplies-detect',
     'reason': 'A7 target DTS requires native PWREN; the old CM5 carrier four-group pinctrl omits it.',
     'mutations': [['fdtput', '-t', 'x', 'DTB', sd, 'pinctrl-0', *gpio_power_pins]]},
]
for case in cases:
    begin = time.monotonic()
    name = case['case']
    dtb = NEGATIVE / (name + '.dtb')
    shutil.copyfile(DTB, dtb)
    mutations = []
    for argv in case['mutations']:
        args = [str(dtb) if arg == 'DTB' else arg for arg in argv]
        p = subprocess.run(args, capture_output=True, text=True)
        mutations.append({'argv': args, 'exit_code': p.returncode, 'stdout': p.stdout, 'stderr': p.stderr})
        if p.returncode:
            raise SystemExit('Fixture mutation failed for ' + name + ': ' + p.stderr)
    output = NEGATIVE / (name + '.json')
    args = ['python3', str(TOOL), str(dtb), '--config', str(CONFIG), '--json-output', str(output)]
    p = subprocess.run(args, cwd=ROOT, env=env, capture_output=True, text=True)
    (NEGATIVE / (name + '.stdout.log')).write_text(p.stdout)
    (NEGATIVE / (name + '.stderr.log')).write_text(p.stderr)
    checks = json.loads(output.read_text())['checks'] if output.exists() else []
    failures = [check['check'] for check in checks if check['status'] == 'FAIL']
    passed = p.returncode == 1 and failures == [case['expected']]
    row = {'case': name, 'reason': case['reason'], 'expected_rejected_check': case['expected'],
           'mutations': mutations, 'argv': args, 'cwd': str(ROOT), 'exit_code': p.returncode,
           'failed_checks': failures, 'status': 'PASS' if passed else 'FAIL',
           'duration_seconds': round(time.monotonic() - begin, 3)}
    result['cases'].append(row)
    print(json.dumps(row), flush=True)
result['finished_at'] = datetime.now().astimezone().isoformat()
result['original_dtb_unchanged'] = hashlib.sha256(DTB.read_bytes()).hexdigest() == result['source_dtb_sha256']
result['status'] = 'PASS' if result['original_dtb_unchanged'] and all(case['status'] == 'PASS' for case in result['cases']) else 'FAIL'
(NEGATIVE / 'results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
raise SystemExit(0 if result['status'] == 'PASS' else 1)
