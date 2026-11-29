# CleanTaminator

Local monitoring for the Xiaomi Smart Air Purifier 4 Compact (`xiaomi.airp.cpa4`).
Home Assistant talks to the purifier locally using the community integration;
InfluxDB stores Home Assistant state history, Grafana reads that history, and
the Textual TUI reads live state and history from Home Assistant.

## Current status

This directory is a configuration scaffold. It does not include device data,
credentials, or fabricated measurements. Docker is installed on the host, but
the current Linux account cannot access `/var/run/docker.sock`, so the stack
has not been started. The integration's entity IDs must be confirmed after
adding the device in Home Assistant.

## Setup

1. Run `./init-local.sh` once. It generates random InfluxDB and Grafana
   credentials, creates both `.env` and the matching
   `homeassistant/secrets.yaml`, and sets both to mode 600. It refuses to
   overwrite either file. These files are ignored by Git.
2. Start only this project with `docker compose up -d` from this directory.
   Home Assistant is at `http://localhost:8123`; InfluxDB and Grafana bind only
   to localhost (`:8086` and `:3000`).
3. Complete Home Assistant onboarding. Install the custom integration through
   HACS, or copy its `custom_components/xiaomi_air_purifier_4_compact` folder
   into `homeassistant/custom_components/` and restart Home Assistant.
4. Add **Xiaomi Smart Air Purifier 4 Compact** in Settings → Devices & services.
   Enter the purifier's LAN IP and 32-character token in the integration's
   setup form. Do not put the token in YAML or logs. Disable other integrations
   polling this purifier to avoid miIO message ID conflicts.
5. Check Developer Tools → States for the entities actually created. Adjust
   the `entity_globs` in `homeassistant/configuration.yaml` if Home Assistant
   chose another entity ID prefix. Restart Home Assistant to apply the filter.
6. Create a long-lived Home Assistant token for the TUI and set `HA_TOKEN` in
   `.env`. Install the TUI dependencies in a local virtual environment with
   `python -m venv .venv && .venv/bin/pip install -r requirements.txt`.

The integration documents PM2.5, filter life, filter time left and used time,
motor RPM, fault, child lock, button beep, favorite level, screen brightness,
mode/fan, and filter reset. Entity availability varies with device responses;
the dashboard must report missing readings as unavailable. Firmware tested by
the integration author: `2.2.10_0021`; local polling uses `python-miio>=0.5.12`.

## Data and limitations

Home Assistant's InfluxDB integration writes timestamped state changes. No
measurements exist until the purifier integration is connected. Preserve the
InfluxDB token privately. Changing `entity_globs` later does not backfill old
measurements. Exact entity IDs and units must be checked in Home Assistant.

All three web interfaces bind to loopback only. Persistent application state
uses dedicated Docker volumes for InfluxDB and Grafana, and a dedicated
`./homeassistant` configuration bind mount.

## Device credential helper

Run `./setup-device.sh` in a terminal. It validates the LAN IPv4 and token
format, accepts the token without echo, and writes `secrets/device.env` with
mode 600. It does not authenticate with or change the purifier. Enter those
credentials in the integration's Home Assistant setup form when you are ready;
the integration requires the 32-character token. Never paste it into chat.

## TUI

Load `HA_TOKEN` from `.env` into your shell, then run
`.venv/bin/python tui/app.py`. It polls Home Assistant every 15 seconds and
uses the Home Assistant history API for PM2.5 history and 1h/24h/7d
min/average/max. Unavailable entities are labelled unavailable. Confirm the
integration-generated entity IDs against the Grafana dashboard variables and
TUI aliases; IDs can be renamed by Home Assistant.
