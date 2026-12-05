#!/usr/bin/env python3
"""Read-only audit of BSP-0005 temporary sources against committed inputs."""

import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile


ROOT = Path('/home/lk/10-DShanPi')
ARMBIAN = ROOT / 'ArmBianOS'
KERNEL_GIT = ROOT / 'linux-6.18/.git'
BASE = '2c7bb1d0212c23234a9f85123eb7a36eecc76776'
OLD = 'fd68764f98aaad538839ff97295a4cd6b4a5e30d'
NEW = '3715d9279bb1864e059a2c4ec34a409f44556509'
LAYER = 'patch/kernel/rk3576-dshanpi-a1-cm5-mainline-6.18'
OUT = ARMBIAN / 'output/bsp-0005/tracking-audit'
ENV = dict(os.environ, GIT_OPTIONAL_LOCKS='0')
RESULT = {'started_at': datetime.datetime.now().astimezone().isoformat(),
          'kernel_base': BASE, 'commands': [], 'checks': [], 'trees': []}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run(argv, cwd=ROOT, env=None, binary_output=False):
    process = subprocess.run(argv, cwd=cwd, env=env or ENV,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    record = {'argv': [str(x) for x in argv], 'cwd': str(cwd),
              'exit_code': process.returncode,
              'stderr': process.stderr.decode(errors='replace')}
    if env:
        record['environment_overrides'] = {
            key: value for key, value in env.items()
            if key.startswith('GIT_') and ENV.get(key) != value}
    if binary_output:
        record['stdout_bytes'] = len(process.stdout)
        record['stdout_sha256'] = sha(process.stdout)
    else:
        record['stdout'] = process.stdout.decode(errors='replace')
    RESULT['commands'].append(record)
    if process.returncode:
        raise RuntimeError(json.dumps(record, ensure_ascii=False))
    return process.stdout


def check(name, passed, details=None):
    RESULT['checks'].append({'name': name, 'pass': passed, 'details': details})


def committed(revision, path):
    return run(['git', 'show', revision + ':' + path], cwd=ARMBIAN,
               binary_output=True)


OUT.mkdir(parents=True, exist_ok=True)
try:
    RESULT['armbian_head_at_start'] = run(
        ['git', 'rev-parse', 'HEAD'], cwd=ARMBIAN).decode().strip()
    RESULT['kernel_head_at_start'] = run(
        ['git', '--git-dir=' + str(KERNEL_GIT), 'rev-parse', 'HEAD']).decode().strip()
    check('original_kernel_head_is_fixed_base',
          RESULT['kernel_head_at_start'] == BASE)
    original_status = run(['git', '--git-dir=' + str(KERNEL_GIT),
                           '--work-tree=' + str(ROOT / 'linux-6.18'),
                           'status', '--short', '--untracked-files=all']).decode()
    check('original_kernel_checkout_clean', not original_status, original_status)

    input_paths = run(['git', 'ls-tree', '-r', '--name-only', NEW, LAYER],
                      cwd=ARMBIAN).decode().splitlines()
    committed_inputs = {
        rev: {path.removeprefix(LAYER + '/'): committed(rev, path)
              for path in input_paths}
        for rev in (OLD, NEW)}
    check('formal_layer_has_seven_inputs', len(input_paths) == 7, input_paths)
    formal_matches = {
        path: (ARMBIAN / path).read_bytes() == committed_inputs[NEW][
            path.removeprefix(LAYER + '/')] for path in input_paths}
    check('current_formal_layer_equals_new_commit', all(formal_matches.values()),
          formal_matches)

    patches = sorted(name for name in committed_inputs[OLD]
                     if name.endswith('.patch'))
    check('driver_and_board_patches_unchanged_between_commits',
          all(committed_inputs[OLD][name] == committed_inputs[NEW][name]
              for name in patches), patches)
    expected_modified = set()
    expected_new = set()
    for name in patches:
        for block in committed_inputs[OLD][name].decode().split('diff --git ')[1:]:
            match = re.match(r'a/(\S+) b/(\S+)\n', block)
            if not match or match.group(1) != match.group(2):
                raise ValueError('Unexpected patch header: ' + block[:160])
            path = match.group(2)
            (expected_new if '\nnew file mode ' in block else
             expected_modified).add(path)
    dt_names = sorted(name for name in committed_inputs[OLD]
                      if name.startswith('dt/'))
    imported_dts = {'arch/arm64/boot/dts/rockchip/' + Path(name).name: name
                    for name in dt_names}
    expected_new.update(imported_dts)
    RESULT['expected_modified_paths'] = sorted(expected_modified)
    RESULT['expected_new_paths'] = sorted(expected_new)
    RESULT['committed_input_sha256'] = {
        rev: {name: sha(data) for name, data in inputs.items()}
        for rev, inputs in committed_inputs.items()}

    with tempfile.TemporaryDirectory(prefix='bsp0005-tracking-audit-') as scratch:
        scratch = Path(scratch)
        replay = scratch / 'replay'
        replay.mkdir()
        for path in sorted(expected_modified):
            content = run(['git', '--git-dir=' + str(KERNEL_GIT),
                           'show', BASE + ':' + path], binary_output=True)
            destination = replay / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(content)
        replay_env = dict(ENV, GIT_CEILING_DIRECTORIES=str(scratch))
        for name in patches:
            patch = scratch / name
            patch.write_bytes(committed_inputs[OLD][name])
            run(['git', 'apply', '--check', str(patch)], cwd=replay,
                env=replay_env)
            run(['git', 'apply', str(patch)], cwd=replay, env=replay_env)
        patch_paths = sorted((expected_modified | expected_new) - set(imported_dts))
        reconstructed = {path: (replay / path).read_bytes() for path in patch_paths}
        RESULT['reconstructed_source_sha256'] = {
            path: sha(data) for path, data in reconstructed.items()}
        cases = [
            ('m1-development', 'm1-development/linux',
             'm1-development/development-results.json', OLD, None),
            ('m1-validation-run-02', 'm1-validation/run-02/kernel',
             'm1-validation/run-02/results.json', OLD,
             'm1-validation/run-02/input-snapshot'),
            ('config-source-run-01', 'config-source-validation/run-01/kernel',
             'config-source-validation/run-01/results.json', NEW,
             'config-source-validation/run-01/input-snapshot'),
        ]
        for number, (label, tree_rel, results_rel, revision, snapshot_rel) in enumerate(cases):
            tree = ARMBIAN / 'output/bsp-0005' / tree_rel
            recorded = json.loads((ARMBIAN / 'output/bsp-0005' / results_rel).read_text())
            item = {'name': label, 'path': str(tree), 'historical_input_commit': revision,
                    'recorded_results': results_rel,
                    'recorded_dtb': recorded.get('dtb'),
                    'kernel_directory_has_git_metadata': (tree / '.git').exists()}
            manifest = recorded.get('input_manifest', recorded.get('inputs'))
            input_check = {}
            for entry in manifest:
                name = entry['path'].removeprefix(LAYER + '/')
                data = committed_inputs[revision][name]
                input_check[name] = (entry['sha256'] == sha(data)
                                     and entry['bytes'] == len(data))
            item['recorded_source_manifest_matches_commit'] = input_check
            check(label + ': recorded inputs match commit', all(input_check.values()),
                  input_check)
            if snapshot_rel:
                snapshot = ARMBIAN / 'output/bsp-0005' / snapshot_rel
                snapshot_check = {entry['path']: (snapshot / entry['path']).read_bytes()
                                  == committed_inputs[revision][entry['path']]
                                  for entry in manifest}
                item['input_snapshot_matches_commit'] = snapshot_check
                check(label + ': input snapshot equals commit',
                      all(snapshot_check.values()), snapshot_check)
            source_check = {path: (tree / path).read_bytes() == data
                            for path, data in reconstructed.items()}
            dt_check = {path: (tree / path).read_bytes()
                        == committed_inputs[revision][name]
                        for path, name in imported_dts.items()}
            item['patched_sources_match_reconstruction'] = source_check
            item['imported_dts_match_commit'] = dt_check
            check(label + ': seven patched paths byte match replay',
                  all(source_check.values()), source_check)
            check(label + ': three imported DTs byte match commit',
                  all(dt_check.values()), dt_check)

            # A separate index reads the original repository objects without touching
            # any index belonging to the original, temporary, or ArmBian repository.
            index_env = dict(ENV, GIT_INDEX_FILE=str(scratch / ('index-' + str(number))))
            prefix = ['git', '--git-dir=' + str(KERNEL_GIT), '--work-tree=' + str(tree)]
            run(prefix + ['read-tree', BASE], env=index_env)
            changes = run(prefix + ['diff', '--no-ext-diff', '--no-textconv',
                                     '--name-status', BASE, '--'], env=index_env).decode().splitlines()
            others_visible = run(prefix + ['ls-files', '--others', '--exclude-standard'],
                                 env=index_env).decode().splitlines()
            others_all = run(prefix + ['ls-files', '--others'],
                             env=index_env).decode().splitlines()
            expected_changes = sorted('M\t' + path for path in expected_modified)
            item['all_tracked_changes_against_base'] = changes
            item['all_untracked_paths_including_ignored'] = others_all
            item['ignored_untracked_paths'] = sorted(set(others_all) - set(others_visible))
            check(label + ': no extra modified or deleted base files',
                  sorted(changes) == expected_changes, changes)
            check(label + ': no extra untracked or ignored files',
                  set(others_all) == expected_new, others_all)
            RESULT['trees'].append(item)
            print(label + ': source reconstruction and whole-tree inventory complete', flush=True)

    # Check the full userpatches directory, including normally ignored files.
    user_files = []
    user_links = []
    user_directories = 0
    userpatches = ARMBIAN / 'userpatches'
    for top, subdirs, files in os.walk(userpatches, followlinks=False):
        user_directories += 1
        for name in subdirs + files:
            path = Path(top) / name
            if path.is_symlink():
                user_links.append(str(path.relative_to(ARMBIAN)))
        user_files += [str((Path(top) / name).relative_to(ARMBIAN)) for name in files]
    template_matches = {
        name: (ARMBIAN / ('userpatches/' + name)).read_bytes()
        == (ARMBIAN / ('config/templates/' + name + '.template')).read_bytes()
        for name in ('config-example.conf', 'customize-image.sh')}
    RESULT['userpatches'] = {'files': sorted(user_files),
                             'directories': user_directories, 'symlinks': user_links,
                             'template_matches': template_matches}
    check('userpatches contains only two unmodified templates',
          sorted(user_files) == ['userpatches/config-example.conf',
                                 'userpatches/customize-image.sh']
          and not user_links and all(template_matches.values()), RESULT['userpatches'])
    probe_paths = user_files + [str((ARMBIAN / 'output/bsp-0005/m1-development/linux/drivers/pwm/pwm-rockchip-v4.c').relative_to(ARMBIAN))] + input_paths
    ignored_output = run(['git', 'check-ignore', '--no-index', '-v'] + probe_paths,
                         cwd=ARMBIAN).decode().splitlines()
    RESULT['ignore_probe'] = ignored_output
    check('formal seven inputs not ignored',
          not any('\t' + path in line for path in input_paths for line in ignored_output),
          ignored_output)
    tracked = run(['git', 'ls-files', '--'] + input_paths,
                  cwd=ARMBIAN).decode().splitlines()
    check('formal seven inputs tracked', sorted(tracked) == sorted(input_paths), tracked)
    check('git committed source selection changes only two dtsi files',
          sorted(run(['git', 'diff', '--name-only', OLD, NEW, '--', LAYER],
                     cwd=ARMBIAN).decode().splitlines()) == sorted(
                         [LAYER + '/' + name for name in dt_names if name.endswith('.dtsi')]))
    RESULT['status'] = 'PASS' if all(x['pass'] for x in RESULT['checks']) else 'FAIL'
except Exception as error:
    RESULT['status'] = 'ERROR'
    RESULT['error'] = str(error)
finally:
    RESULT['finished_at'] = datetime.datetime.now().astimezone().isoformat()
    (OUT / 'results.json').write_text(json.dumps(RESULT, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'status': RESULT['status'], 'checks': len(RESULT['checks']),
                      'failed': [x['name'] for x in RESULT['checks'] if not x['pass']],
                      'error': RESULT.get('error'), 'results': str(OUT / 'results.json')},
                     ensure_ascii=False), flush=True)
    if RESULT['status'] != 'PASS':
        raise SystemExit(1)
