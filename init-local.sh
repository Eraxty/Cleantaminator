#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077

if [[ -e .env || -e homeassistant/secrets.yaml ]]; then
  echo 'Refusing to overwrite .env or homeassistant/secrets.yaml.' >&2
  echo 'Back up or remove existing local configuration yourself, then rerun.' >&2
  exit 1
fi

python3 - <<'PY'
from pathlib import Path
import secrets

env = Path('.env.example').read_text()
values = {
    'INFLUXDB_USERNAME': 'cleantaminator',
    'INFLUXDB_PASSWORD': secrets.token_urlsafe(36),
    'INFLUXDB_ORG': 'cleantaminator',
    'INFLUXDB_BUCKET': 'purifier',
    'INFLUXDB_TOKEN': secrets.token_hex(32),
    'GRAFANA_ADMIN_USER': 'admin',
    'GRAFANA_ADMIN_PASSWORD': secrets.token_urlsafe(36),
}
for key, value in values.items():
    import re
    env = re.sub(rf'(?m)^{key}=.*$', f'{key}={value}', env)
Path('.env').write_text(env)
Path('homeassistant/secrets.yaml').write_text(
    f"influxdb_token: {values['INFLUXDB_TOKEN']}\n"
    f"influxdb_org: {values['INFLUXDB_ORG']}\n"
    f"influxdb_bucket: {values['INFLUXDB_BUCKET']}\n"
)
PY
chmod 600 .env homeassistant/secrets.yaml
echo 'Created .env and homeassistant/secrets.yaml with private random credentials (mode 600).'
echo 'Review .env.example for optional settings, then run: docker compose up -d'
