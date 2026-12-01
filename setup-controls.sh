#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
if [[ ! -f .env ]]; then
  echo 'Missing .env. Run ./init-local.sh first.' >&2
  exit 1
fi
read -r -s -p 'Home Assistant long-lived access token: ' ha_token
echo
if [[ -z "$ha_token" || "$ha_token" == *$'\n'* ]]; then
  unset ha_token
  echo 'Token must not be empty or contain a newline.' >&2
  exit 1
fi
export CLEANTAMINATOR_HA_TOKEN="$ha_token"
unset ha_token
python3 - <<'PY'
from pathlib import Path
import os, tempfile

path = Path('.env')
token = os.environ.pop('CLEANTAMINATOR_HA_TOKEN')
lines = path.read_text().splitlines()
out = []
found = False
for line in lines:
    if line.startswith('HA_TOKEN='):
        out.append('HA_TOKEN=' + token)
        found = True
    else:
        out.append(line)
if not found:
    out.append('HA_TOKEN=' + token)
fd, tmp = tempfile.mkstemp(prefix='.env.', dir='.')
try:
    os.fchmod(fd, 0o600)
    with os.fdopen(fd, 'w') as f:
        f.write('\n'.join(out) + '\n')
    os.replace(tmp, path)
except Exception:
    try: os.unlink(tmp)
    except FileNotFoundError: pass
    raise
PY
unset CLEANTAMINATOR_HA_TOKEN
echo 'Home Assistant token saved privately in .env (mode 600). Restart the local stack with ./home.sh.'
