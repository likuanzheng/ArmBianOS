from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

root = Path(__file__).resolve().parents[3]
output = Path(__file__).resolve().parent
kernel = root.parent / 'linux-6.18'
env = os.environ.copy()
env['PYTHONDONTWRITEBYTECODE'] = '1'
env['PYTHONPATH'] = str(root / 'cache/pip/base/lib/python3.10/site-packages')
command = ['python3', str(root / 'cache/pip/base/bin/dt-mk-schema'), '-j', '-o',
           str(output / 'baseline-processed-schema.json'), str(kernel / 'Documentation/devicetree/bindings')]
started = datetime.now().astimezone().isoformat()
begin = time.monotonic()
with (output / 'baseline-schema.stdout.log').open('w') as stdout:
    with (output / 'baseline-schema.stderr.log').open('w') as stderr:
        completed = subprocess.run(command, cwd=root, env=env, stdout=stdout, stderr=stderr)
result = {'argv': command, 'cwd': str(root), 'started_at': started,
          'finished_at': datetime.now().astimezone().isoformat(),
          'duration_seconds': round(time.monotonic() - begin, 3), 'exit_code': completed.returncode,
          'schema_tools': {'dtschema': '2025.8', 'pylibfdt': '1.7.2.post2'},
          'kernel_commit': subprocess.check_output(['git', '-C', str(kernel), 'rev-parse', 'HEAD'], text=True).strip()}
for name in ('baseline-processed-schema.json', 'baseline-schema.stdout.log', 'baseline-schema.stderr.log'):
    path = output / name
    if path.exists():
        result[name] = {'bytes': path.stat().st_size, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
(output / 'baseline-schema-result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(result, ensure_ascii=False, indent=2))
raise SystemExit(completed.returncode)
