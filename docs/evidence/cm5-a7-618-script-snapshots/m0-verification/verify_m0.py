#!/usr/bin/env python3
"""Read-only identity checks against the historical M0 lock; write test evidence only."""
from datetime import datetime
import gzip
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
LOCK = ROOT / 'docs/evidence/cm5-a7-618-m0-input-lock-2026-12-04.json'
START = time.monotonic()
result = {'started_at': datetime.now().astimezone().isoformat(), 'cwd': str(ROOT),
          'script': str(Path(__file__).relative_to(ROOT)), 'lock': str(LOCK.relative_to(ROOT)),
          'commands': [], 'checks': []}
data = json.loads(LOCK.read_text())
log = (OUT / 'verification.log').open('w')


def note(line):
    print(line, flush=True)
    print(line, file=log, flush=True)


def check(name, passed, **details):
    row = {'check': name, 'status': 'PASS' if passed else 'FAIL', **details}
    result['checks'].append(row)
    return row


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(4 * 1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def file_check(group, path, expected_hash, expected_bytes=None):
    begin = time.monotonic()
    if not path.is_file():
        return check(group, False, path=str(path), error='missing file')
    actual_hash = sha(path)
    actual_bytes = path.stat().st_size
    return check(group, actual_hash == expected_hash and
                 (expected_bytes is None or actual_bytes == expected_bytes),
                 path=str(path), sha256=actual_hash, expected_sha256=expected_hash,
                 bytes=actual_bytes, expected_bytes=expected_bytes,
                 duration_seconds=round(time.monotonic() - begin, 3))


def command(args, cwd=ROOT):
    started = datetime.now().astimezone().isoformat()
    begin = time.monotonic()
    proc = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    row = {'argv': args, 'command': shlex.join(args), 'cwd': str(cwd),
           'started_at': started, 'exit_code': proc.returncode,
           'duration_seconds': round(time.monotonic() - begin, 3),
           'stdout': proc.stdout, 'stderr': proc.stderr}
    result['commands'].append(row)
    return proc


def deb_check(path, expected):
    fields = ['Package', 'Version', 'Architecture', 'Installed-Size']
    proc = command(['dpkg-deb', '--field', str(path), *fields])
    actual = {}
    for line in proc.stdout.splitlines():
        key, separator, value = line.partition(': ')
        if separator:
            actual[key] = value
    return check('deb_identity', proc.returncode == 0 and
                 all(actual.get(key) == expected[key] for key in fields),
                 path=str(path), actual=actual,
                 expected={key: expected[key] for key in fields})


note('M0 identity verification started: ' + result['started_at'])
policy = command(['python3', 'tools/check-delivery-policy.py'])
check('delivery_policy', policy.returncode == 0)
command(['git', 'status', '--short', '--branch'])
command(['git', 'rev-parse', 'HEAD'])
command(['git', 'branch', '--list'])
command(['git', 'status', '--short', '--branch'], ROOT.parent / 'linux-6.18')
command(['git', 'rev-parse', 'HEAD'], ROOT.parent / 'linux-6.18')

for item in data['source_file_manifest']:
    file_check('source_identity', ROOT / item['path'], item['sha256'], item['bytes'])
note('Source files checked: ' + str(len(data['source_file_manifest'])))
for item in data['immutable_reference_files']:
    p = ROOT / item['repository_file']
    file_check('reference_stored_identity', p, item['stored_sha256'], item['stored_bytes'])
    if p.is_file():
        raw = gzip.decompress(p.read_bytes()) if item['storage'] == 'gzip' else p.read_bytes()
        check('reference_original_identity', hashlib.sha256(raw).hexdigest() == item['source_sha256']
              and len(raw) == item['source_bytes'], path=str(p),
              raw_sha256=hashlib.sha256(raw).hexdigest(), raw_bytes=len(raw))
note('Immutable references checked: ' + str(len(data['immutable_reference_files'])))

previous = data['previous_vendor_artifacts']
image = previous['image']
file_check('original_image_identity', ROOT / image['path'], image['sha256'], image['bytes'])
note('Original image SHA-256 checked')
for item in previous['packages']:
    p = ROOT / item['path']
    file_check('original_deb_hash', p, item['sha256'], item['bytes'])
    deb_check(p, item)
note('Original DEBs checked: ' + str(len(previous['packages'])))
archive_root = (ROOT / previous['artifact_archive']).parent
package_by_name = {Path(item['path']).name: item for item in previous['packages']}
for item in previous['archived_files']:
    p = archive_root / item['path']
    file_check('archived_identity', p, item['sha256'], item['bytes'])
    if p.name in package_by_name:
        deb_check(p, package_by_name[p.name])
    note('Archive checked: ' + p.name)
file_check('artifact_manifest_identity', archive_root / 'artifact-manifest.json',
           previous['archive_manifest_sha256'])
file_check('artifact_checksums_identity', archive_root / 'artifacts.sha256',
           previous['archive_checksums_sha256'])
generated = data['git_sources']['uboot']['generated_config_observation']
file_check('generated_uboot_config_identity', ROOT / generated['path'], generated['sha256'])

packages = data['toolchain']['packages']
for item in packages:
    proc = command(['dpkg-query', '-W', '-f', '${Version}\t${Architecture}\n', item['package']])
    values = proc.stdout.strip().split('\t')
    check('tool_package_identity', proc.returncode == 0 and values ==
          [item['version'], item['architecture']], package=item['package'],
          actual=values, expected=[item['version'], item['architecture']])
for item in data['toolchain']['binaries']:
    file_check('tool_binary_identity', Path(item['path']), item['sha256'], item['bytes'])
gcc = command(['aarch64-linux-gnu-gcc', '-dumpfullversion', '-dumpversion'])
check('cross_gcc_version', gcc.returncode == 0 and
      gcc.stdout.strip() == data['toolchain']['cross_gcc_version'], actual=gcc.stdout.strip())
ld = command(['aarch64-linux-gnu-ld', '--version'])
check('cross_ld_version', ld.returncode == 0 and
      ld.stdout.splitlines()[0] == data['toolchain']['cross_binutils_version'],
      actual=ld.stdout.splitlines()[0] if ld.stdout else '')
probe_source = OUT / 'aarch64_probe.c'
probe_object = OUT / 'aarch64_probe.o'
probe_source.write_text('unsigned long bsp_m0_probe(unsigned long value) { return value + 1; }\n')
probe = command(['aarch64-linux-gnu-gcc', '-ffreestanding', '-fno-stack-protector',
                 '-c', str(probe_source), '-o', str(probe_object)])
check('cross_compile_probe', probe.returncode == 0)
if probe.returncode == 0:
    elf = command(['readelf', '-h', str(probe_object)])
    check('probe_elf_machine', elf.returncode == 0 and 'AArch64' in elf.stdout,
          object=str(probe_object), sha256=sha(probe_object))
revision = data['candidate_parameters']['REVISION']
syntax = command(['dpkg', '--validate-version', revision])
check('revision_syntax', syntax.returncode == 0, revision=revision)
old_versions = sorted({p['Version'] for p in previous['packages']} | {'25.11.0-trunk'})
for old in old_versions:
    order = command(['dpkg', '--compare-versions', revision, 'gt', old])
    check('revision_order', order.returncode == 0, revision=revision, older=old)
note('Toolchain packages/binaries and candidate revision checked')

all_files = [str(p.relative_to(archive_root)) for p in sorted(archive_root.rglob('*')) if p.is_file()]
bundle = [p for p in all_files if p.endswith('.bundle')]
source_archive = [p for p in all_files if any(p.endswith(suffix) for suffix in
                  ('.tar', '.tar.gz', '.tar.xz', '.tar.zst', '.tgz'))]
result['source_backup_observation'] = {
    'files': all_files, 'git_bundles': bundle, 'source_archives': source_archive,
    'status': 'PASS' if bundle and source_archive else 'MISSING_AT_VERIFICATION',
    'note': 'M0 report claims these backups; lead notified and will add supplementary archives after the documentation commit.'}
result['summary'] = {state: sum(item['status'] == state for item in result['checks'])
                     for state in ('PASS', 'FAIL')}
result['finished_at'] = datetime.now().astimezone().isoformat()
result['duration_seconds'] = round(time.monotonic() - START, 3)
result['exit_code'] = 1 if result['summary']['FAIL'] else 0
(OUT / 'results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
note('Summary: ' + json.dumps(result['summary']) + '; duration_seconds=' + str(result['duration_seconds']))
note('Supplementary backup status: ' + result['source_backup_observation']['status'])
log.close()
sys.exit(result['exit_code'])
