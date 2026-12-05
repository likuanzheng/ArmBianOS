#!/usr/bin/env python3
"""Independently replay and validate the CM5/A7 configuration-source correction."""

from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
SOURCE = ROOT.parent / 'linux-6.18'
COMMIT = '2c7bb1d0212c23234a9f85123eb7a36eecc76776'
LAYER = ROOT / 'patch/kernel/rk3576-dshanpi-a1-cm5-mainline-6.18'
RUN = OUT / (sys.argv[1] if len(sys.argv) > 1 else 'run-01')
RUN.mkdir()
TREE = RUN / 'kernel'
TREE.mkdir()
SNAPSHOT = RUN / 'input-snapshot'
shutil.copytree(LAYER, SNAPSHOT)
CHECKER = RUN / 'check-cm5-mainline618-dtb.py'
shutil.copyfile(ROOT / 'tools/check-cm5-mainline618-dtb.py', CHECKER)
CONFIG = RUN / 'reused-local-test.config'
PREVIOUS = ROOT / 'output/bsp-0005/m1-validation/run-02'
shutil.copyfile(PREVIOUS / 'build/.config', CONFIG)
env = os.environ.copy()
env.update(PYTHONPATH=str(ROOT / 'cache/pip/base/lib/python3.10/site-packages'),
           PYTHONDONTWRITEBYTECODE='1', GIT_CEILING_DIRECTORIES=str(RUN))
result = {'requirement': 'REQ-CM5-RT618-011', 'started_at': datetime.now().astimezone().isoformat(),
          'source_commit': COMMIT, 'armbian_start_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
          'source_layer': str(LAYER.relative_to(ROOT)), 'run_directory': str(RUN.relative_to(ROOT)),
          'git_ceiling_directories': str(RUN), 'commands': [], 'input_manifest': [],
          'reused_config': {'original_path': str((PREVIOUS / 'build/.config').relative_to(ROOT)),
                            'copied_path': str(CONFIG.relative_to(ROOT)),
                            'sha256': hashlib.sha256(CONFIG.read_bytes()).hexdigest(),
                            'meaning': 'Previously verified local test Kconfig, not a new Armbian route or production configuration'},
          'checker': {'original_path': 'tools/check-cm5-mainline618-dtb.py',
                      'snapshot_path': str(CHECKER.relative_to(ROOT)),
                      'sha256': hashlib.sha256(CHECKER.read_bytes()).hexdigest()}}
start = time.monotonic()


def save():
    result['duration_seconds'] = round(time.monotonic() - start, 3)
    (RUN / 'results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')


def run(label, argv, cwd=ROOT, stop=True):
    begin = time.monotonic()
    started = datetime.now().astimezone().isoformat()
    with (RUN / (label + '.stdout.log')).open('w') as stdout, (RUN / (label + '.stderr.log')).open('w') as stderr:
        p = subprocess.run([str(a) for a in argv], cwd=cwd, env=env, stdout=stdout, stderr=stderr)
    row = {'label': label, 'argv': [str(a) for a in argv], 'cwd': str(cwd),
           'started_at': started, 'duration_seconds': round(time.monotonic() - begin, 3),
           'exit_code': p.returncode,
           'stdout_bytes': (RUN / (label + '.stdout.log')).stat().st_size,
           'stderr_bytes': (RUN / (label + '.stderr.log')).stat().st_size,
           'stderr_lines': len((RUN / (label + '.stderr.log')).read_text().splitlines())}
    result['commands'].append(row)
    save()
    print(json.dumps(row), flush=True)
    if stop and p.returncode:
        raise SystemExit(p.returncode)
    return p.returncode


for path in sorted(SNAPSHOT.rglob('*')):
    if path.is_file():
        relative = path.relative_to(SNAPSHOT)
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        if hashlib.sha256((LAYER / relative).read_bytes()).hexdigest() != sha:
            raise SystemExit('Source inputs changed during snapshot: ' + str(relative))
        result['input_manifest'].append({'path': str(relative), 'bytes': path.stat().st_size, 'sha256': sha})
for name in ['docs/cm5-a7-config-sources.md',
             'docs/change-records/CR-2026-12-05-config-source-selection.md',
             'docs/hardware/cm5-a7-mainline618-mapping.md',
             'docs/reference/newbeepi-a7/linux-6.18-reference.dts',
             'patch/kernel/rk3576-dshanpi-a1-cm5-vendor-6.1/dt/rk3576-100ask-a1-cm5-common.dtsi']:
    path = ROOT / name
    result.setdefault('reference_manifest', []).append({'path': name, 'bytes': path.stat().st_size,
                                                      'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
save()

archive_start = time.monotonic()
archive_argv = ['git', '-C', str(SOURCE), 'archive', COMMIT]
tar_argv = ['tar', '-x', '-C', str(TREE)]
with (RUN / 'source-archive.stderr.log').open('w') as archive_stderr:
    with (RUN / 'source-extract.stderr.log').open('w') as tar_stderr:
        p = subprocess.Popen(archive_argv, stdout=subprocess.PIPE, stderr=archive_stderr)
        q = subprocess.Popen(tar_argv, stdin=p.stdout, stdout=subprocess.DEVNULL, stderr=tar_stderr)
        p.stdout.close()
        qcode = q.wait()
        pcode = p.wait()
result['source_archive'] = {'argv': archive_argv, 'exit_code': pcode, 'extract_argv': tar_argv,
                            'extract_exit_code': qcode, 'duration_seconds': round(time.monotonic() - archive_start, 3)}
save()
print(json.dumps(result['source_archive']), flush=True)
if pcode or qcode:
    raise SystemExit(pcode or qcode)

strict_git = ['git', '-c', 'core.attributesFile=/dev/null',
              '-c', 'core.whitespace=blank-at-eol,blank-at-eof,space-before-tab']
for index, patch in enumerate(sorted(SNAPSHOT.glob('*.patch')), 1):
    run(f'patch-{index}-check', strict_git + ['apply', '--check', '--whitespace=error-all', patch], cwd=TREE)
    run(f'patch-{index}-apply', ['git', 'apply', patch], cwd=TREE)
if not (TREE / 'drivers/pwm/pwm-rockchip-v4.c').is_file():
    raise SystemExit('Patch replay did not create the required PWM v4 driver')
dt_dir = TREE / 'arch/arm64/boot/dts/rockchip'
for path in sorted((SNAPSHOT / 'dt').iterdir()):
    shutil.copy2(path, dt_dir / path.name)
dts = dt_dir / 'rk3576-100ask-dshanpi-a1-cm5-newbeepi-a7.dts'
dtb = RUN / 'rk3576-100ask-dshanpi-a1-cm5-newbeepi-a7.dtb'
run('target-cpp', ['cpp', '-nostdinc', '-undef', '-D__DTS__', '-x', 'assembler-with-cpp',
                   '-I', TREE / 'scripts/dtc/include-prefixes', '-I', dt_dir, dts])
pp = RUN / 'target.pp.dts'
shutil.copyfile(RUN / 'target-cpp.stdout.log', pp)
run('target-dtc', ['dtc', '-I', 'dts', '-O', 'dtb', '-@', '-o', dtb, pp])
run('target-decompile', ['dtc', '-I', 'dtb', '-O', 'dts', '-o', RUN / 'target.decompiled.dts', dtb])
run('target-properties', ['python3', CHECKER, dtb, '--config', CONFIG,
                          '--json-output', RUN / 'properties.json'])
bindings = TREE / 'Documentation/devicetree/bindings'
schema_bin = ROOT / 'cache/pip/base/bin'
run('new-binding-docs', ['python3', schema_bin / 'dt-doc-validate', '-u', bindings,
                        bindings / 'pwm/rockchip,rk3576-pwm.yaml', bindings / 'arm/rockchip.yaml',
                        bindings / 'vendor-prefixes.yaml'])
run('target-schema-prepare', ['python3', schema_bin / 'dt-mk-schema', '-j', '-o',
                              RUN / 'processed-schema.json', bindings])
run('target-schema-all', ['python3', schema_bin / 'dt-validate', '-s', RUN / 'processed-schema.json', dtb])
run('documented-compatibles', ['python3', schema_bin / 'dt-check-compatible', '-s', RUN / 'processed-schema.json',
                              'dshanpi,dshanpi-a1-cm5-newbeepi-a7', 'dshanpi,dshanpi-a1-cm5', 'rockchip,rk3576-pwm'])
result['dtb'] = {'path': str(dtb.relative_to(ROOT)), 'bytes': dtb.stat().st_size,
                 'sha256': hashlib.sha256(dtb.read_bytes()).hexdigest()}
result['unchanged_driver_inputs'] = []
for path in sorted(SNAPSHOT.glob('*.patch')):
    previous = PREVIOUS / 'input-snapshot' / path.name
    same = previous.is_file() and previous.read_bytes() == path.read_bytes()
    result['unchanged_driver_inputs'].append({'path': path.name, 'same_as_previous_m1': same})
    if not same:
        raise SystemExit('Driver or schema patch changed; earlier object checks cannot be reused')
result['finished_at'] = datetime.now().astimezone().isoformat()
save()
print('Independent configuration-source replay complete: ' + str(RUN), flush=True)
