# CleanTaminator

Local Home Assistant → InfluxDB 2 → Grafana monitoring for the Xiaomi Smart
Air Purifier 4 Compact (`xiaomi.airp.cpa4m`). Home Assistant owns device
connectivity and entity state; the stack does not change purifier settings.

## Current installation

The Compose stack is running locally. Web interfaces bind to loopback:

- Home Assistant: <http://localhost:8123>
- Grafana: <http://localhost:3000>
- InfluxDB: <http://localhost:8086>

Home Assistant configuration and its SQLite recorder database remain in
`./homeassistant`; InfluxDB and Grafana use dedicated Docker volumes. The
InfluxDB integration runs alongside Home Assistant's recorder and does not
replace it.

Run `./home.sh` to start the stack and open the CleanTaminator Grafana
dashboard. Use `./home.sh --no-browser` to start it without opening a browser.
To stop containers while retaining their data volumes, run `docker compose down`.

## Purifier entity allowlist

InfluxDB exports only these observed purifier entities:

| Entity | Meaning / unit |
|---|---|
| `sensor.my_room_cleantaminator_pm2_5` | PM2.5, µg/m³ |
| `sensor.my_room_cleantaminator_filter_life` | Filter life, % |
| `sensor.my_room_cleantaminator_filter_time_left` | Estimated days remaining, days |
| `sensor.my_room_cleantaminator_filter_used_time` | Filter usage, hours |
| `sensor.my_room_cleantaminator_motor_speed` | Motor speed, RPM |
| `sensor.my_room_cleantaminator_fault` | Fault enum |
| `fan.my_room_cleantaminator` | Power/availability state |
| `select.my_room_cleantaminator_mode` | Operating mode |
| `number.my_room_cleantaminator_favorite_level` | Favorite fan level |
| `select.my_room_cleantaminator_screen_brightness` | Screen brightness |
| `switch.my_room_cleantaminator_button_beep` | Button beep |
| `switch.my_room_cleantaminator_child_lock` | Child lock |

Measurements use `entity_id` as the Influx measurement and store each
Home Assistant state with its event timestamp. Numeric states use field
`value`; string states such as mode and fault use field `state`. Grafana
queries those fields separately. The include list is exact to avoid exporting
unrelated Home Assistant data.

## Grafana dashboard

The `CleanTaminator` dashboard is file-provisioned from
`grafana/dashboards/purifier.json`. Its 20 panels include latest PM2.5, five
fixed history windows (1h, 6h, 24h, 7d, 30d), selected-range minimum/maximum/average,
daily averages, filter metrics, RPM, mode/favorite level, fault and fan state.
Dashboard refresh is one minute. Historical panels will fill only as real samples accumulate;
there is no backfill or generated data. The PM2.5 gauge colors are visual bands
(green ≤12, yellow ≤35, red >35 µg/m³), not a health standard.

## Configuration and maintenance

Secrets are stored in ignored local files `.env` and
`homeassistant/secrets.yaml`, mode 600. Do not commit or share them. Use
`./init-local.sh` only for a fresh setup; it refuses to overwrite existing
files. The purifier's IP/token are entered directly in the integration setup
form; `./setup-device.sh` can store them privately at `secrets/device.env` but
does not authenticate with or configure the device.

After changing `homeassistant/configuration.yaml`, validate and restart:

```bash
docker compose exec -T homeassistant python -m homeassistant --script check_config --config /config
docker compose restart homeassistant
```

The Textual TUI is in `tui/app.py`; its entity aliases now use the IDs above.
It needs a local Home Assistant long-lived token in `HA_TOKEN` to call the HA
API. Never put that token in logs or Git.

## Grafana controls

The dashboard embeds the local control panel at `http://localhost:8090`. The
bridge is restricted to an allowlist of purifier power, mode, fan level,
brightness, child lock, and button beep actions. It never logs the Home
Assistant token; the token stays in the mode-600 `.env` and the browser only
receives purifier state. No action runs until you press its button.

To enable controls, create a long-lived access token in your own Home Assistant
profile, then run `./setup-controls.sh` in a terminal and enter it at the hidden
prompt. Restart with `./home.sh`; the panel then loads current state and lets
you change the supported settings without leaving Grafana. Revoke the token in
Home Assistant if you no longer want Grafana controls.

Grafana HTML sanitization is disabled so its text panel can host the local
control iframe. Keep Grafana bound to localhost as configured and only import
trusted dashboards into this instance.

### Variable PM target mode

The dashboard controls include an adjustable target (default 15 µg/m³),
deadband (default 3 µg/m³), and low/high Favorite fan levels (defaults 2 and
8). The mode is **paused by default** and its on/off choice and helper values
are restored after Home Assistant restarts. When enabled, if PM2.5 stays above the
upper edge for 2 minutes the purifier moves to the high level; if it stays
below the lower edge for 5 minutes it moves to the low level. Between those
edges it holds its current speed. It only adjusts an already-on purifier and
never powers it on. The target is approximate; the sensor and discrete fan
levels cannot hold an exact concentration.
