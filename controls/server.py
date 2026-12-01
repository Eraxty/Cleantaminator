"""Loopback-only, allowlisted Home Assistant command bridge for Grafana."""
from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import secrets
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

HA_URL = os.environ.get("HA_URL", "http://homeassistant:8123").rstrip("/")
HA_TOKEN = os.environ.get("HA_TOKEN", "")
PORT = 8090
ORIGIN = f"http://localhost:{PORT}"

ENTITIES = {
    "fan": "fan.my_room_cleantaminator",
    "pm25": "sensor.my_room_cleantaminator_pm2_5",
    "filter_life": "sensor.my_room_cleantaminator_filter_life",
    "filter_days": "sensor.my_room_cleantaminator_filter_time_left",
    "filter_hours": "sensor.my_room_cleantaminator_filter_used_time",
    "rpm": "sensor.my_room_cleantaminator_motor_speed",
    "fault": "sensor.my_room_cleantaminator_fault",
    "mode": "select.my_room_cleantaminator_mode",
    "level": "number.my_room_cleantaminator_favorite_level",
    "brightness": "select.my_room_cleantaminator_screen_brightness",
    "beep": "switch.my_room_cleantaminator_button_beep",
    "lock": "switch.my_room_cleantaminator_child_lock",
    "pm_mode": "input_boolean.cleantaminator_pm_target_mode",
    "pm_target": "input_number.cleantaminator_pm_target",
    "deadband": "input_number.cleantaminator_pm_deadband",
    "low_level": "input_number.cleantaminator_low_fan_level",
    "high_level": "input_number.cleantaminator_high_fan_level",
}

PAGE = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Purifier controls</title>
<style>
:root{color-scheme:dark;--bg:#101820;--card:#17252e;--line:#2a4149;--ink:#e5f0ee;--muted:#9db2b3;--mint:#79e2bc;--orange:#ff9b55;--red:#ff7070}
*{box-sizing:border-box}body{margin:0;background:linear-gradient(120deg,#14242c,#101820 55%,#17221f);color:var(--ink);font:14px/1.4 system-ui,sans-serif;padding:14px}
.head{display:flex;align-items:center;justify-content:space-between;margin-bottom:12px}.eyebrow{color:var(--mint);font:700 11px/1.2 ui-monospace,monospace;letter-spacing:.14em;text-transform:uppercase}.state{color:var(--muted);font-size:12px}.state:before{content:"";display:inline-block;width:7px;height:7px;background:var(--mint);border-radius:50%;margin-right:7px}.state.offline:before{background:var(--red)}
.grid{display:grid;grid-template-columns:repeat(4,minmax(150px,1fr));gap:10px}.card{background:linear-gradient(145deg,rgba(28,48,56,.96),rgba(20,34,42,.96));border:1px solid var(--line);border-radius:12px;padding:12px;min-width:0}.label{display:block;color:var(--muted);font-size:11px;letter-spacing:.08em;text-transform:uppercase;margin-bottom:8px}.readout{font:600 20px/1.15 ui-monospace,monospace;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.readout small{font:12px system-ui;color:var(--muted)}
form{margin:0}.control{display:flex;gap:8px;align-items:center}select,input[type=number]{min-width:0;width:100%;background:#0f1a20;color:var(--ink);border:1px solid #38545b;border-radius:8px;padding:9px;font:inherit}button{border:0;border-radius:8px;padding:9px 12px;background:var(--mint);color:#09221d;font-weight:700;cursor:pointer;white-space:nowrap}button:hover{filter:brightness(1.08)}button:focus-visible,select:focus-visible,input:focus-visible{outline:2px solid var(--orange);outline-offset:2px}.secondary{background:#2d454d;color:var(--ink)}.power{display:flex;gap:8px}.power button{flex:1}.power .secondary{background:#693b34;color:#fff}.hint{color:var(--muted);font-size:11px;margin-top:7px}.notice{min-height:18px;color:var(--mint);font-size:12px;margin-top:9px}.notice.error{color:var(--red)}.level{display:flex;gap:8px;align-items:center}.level input{width:74px}.foot{color:var(--muted);font-size:10px;margin-top:9px}
@media(max-width:760px){.grid{grid-template-columns:repeat(2,minmax(130px,1fr))}}@media(max-width:420px){.grid{grid-template-columns:1fr}.head{align-items:flex-start;gap:8px;flex-direction:column}}
</style></head><body>
<header class="head"><div><div class="eyebrow">CleanTaminator · controls</div><div class="state" id="connection">Connecting to Home Assistant…</div></div><div class="readout" id="pm">— <small>µg/m³</small></div></header>
<main class="grid">
 <section class="card"><span class="label">Power</span><div class="power"><button data-action="power" data-value="on">Turn on</button><button class="secondary" data-action="power" data-value="off">Turn off</button></div></section>
 <section class="card"><form data-action="mode"><label class="label" for="mode">Operating mode</label><div class="control"><select id="mode" name="value"><option value="auto">Auto</option><option value="sleep">Sleep</option><option value="favorite">Favorite</option></select><button>Apply</button></div></form></section>
 <section class="card"><form data-action="speed"><label class="label" for="speed">Favorite fan level · 1–14</label><div class="level"><input id="speed" name="value" type="number" min="1" max="14" step="1" value="8" required><button>Set speed</button></div><div class="hint">Sets the fan to Favorite mode.</div></form></section>
 <section class="card"><form data-action="brightness"><label class="label" for="brightness">Screen brightness</label><div class="control"><select id="brightness" name="value"><option>off</option><option>dim</option><option>bright</option></select><button>Apply</button></div></form></section>
 <section class="card"><span class="label">Child lock</span><div class="power"><button class="secondary" data-action="lock" data-value="on">Lock</button><button class="secondary" data-action="lock" data-value="off">Unlock</button></div></section>
 <section class="card"><span class="label">Button beep</span><div class="power"><button class="secondary" data-action="beep" data-value="on">On</button><button class="secondary" data-action="beep" data-value="off">Off</button></div></section>
 <section class="card"><span class="label">Variable PM target mode</span><div class="power"><button data-action="pm_mode" data-value="on">Enable</button><button class="secondary" data-action="pm_mode" data-value="off">Pause</button></div><div class="hint" id="pm-mode-state">Paused by default</div></section>
 <section class="card"><form data-action="pm_target"><label class="label" for="pm-target">Target PM2.5 · µg/m³</label><div class="control"><input id="pm-target" name="value" type="number" min="5" max="100" step="1" value="15"><button>Save</button></div></form></section>
 <section class="card"><form data-action="deadband"><label class="label" for="deadband">Deadband · µg/m³</label><div class="control"><input id="deadband" name="value" type="number" min="1" max="20" step="1" value="3"><button>Save</button></div><div class="hint">Target 15, deadband 3 acts above 18 / below 12.</div></form></section>
 <section class="card"><form data-action="low_level"><label class="label" for="low-level">Low fan level · 1–14</label><div class="control"><input id="low-level" name="value" type="number" min="1" max="14" step="1" value="2"><button>Save</button></div></form></section>
 <section class="card"><form data-action="high_level"><label class="label" for="high-level">High fan level · 1–14</label><div class="control"><input id="high-level" name="value" type="number" min="1" max="14" step="1" value="8"><button>Save</button></div></form></section>
</main><div class="notice" id="notice" role="status" aria-live="polite"></div><div class="foot">PM target mode is paused by default. When enabled, it adjusts speed only while the purifier is already on; it holds speed inside the deadband.</div>
<script>
const $=s=>document.querySelector(s), cookie=(document.cookie.match(/(?:^|; )ct_csrf=([^;]+)/)||[])[1]||'';
async function call(action,value){const n=$('#notice');n.className='notice';n.textContent='Sending…';try{const r=await fetch('/api/control',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':decodeURIComponent(cookie)},body:JSON.stringify({action,value})});const d=await r.json();if(!r.ok)throw new Error(d.error||'Command failed');n.textContent='Applied · '+d.message;setTimeout(load,1200)}catch(e){n.className='notice error';n.textContent=e.message}}
document.querySelectorAll('[data-action]').forEach(el=>{if(el.tagName==='BUTTON')el.addEventListener('click',()=>call(el.dataset.action,el.dataset.value))});
document.querySelectorAll('form').forEach(f=>f.addEventListener('submit',e=>{e.preventDefault();call(f.dataset.action,new FormData(f).get('value'))}));
async function load(){try{const r=await fetch('/api/state',{cache:'no-store'}),d=await r.json();if(!r.ok)throw new Error(d.error||'Unavailable');$('#connection').textContent='Connected · '+(d.values.fan||'unknown');$('#connection').classList.toggle('offline',d.values.fan==='unavailable');$('#pm').innerHTML=(d.values.pm25??'—')+' <small>µg/m³</small>';if(d.values.mode)$('#mode').value=d.values.mode;if(d.values.brightness)$('#brightness').value=d.values.brightness;if(d.values.level)$('#speed').value=d.values.level;$('#pm-mode-state').textContent=d.values.pm_mode==='on'?'Active · adjusts while purifier is on':'Paused · no automatic changes';$('#pm-mode-state').style.color=d.values.pm_mode==='on'?'var(--mint)':'var(--muted)';for(const [input,key] of [['pm-target','pm_target'],['deadband','deadband'],['low-level','low_level'],['high-level','high_level']])if(d.values[key]!==undefined&&d.values[key]!==null)document.getElementById(input).value=d.values[key]}catch(e){$('#connection').textContent=e.message;$('#connection').classList.add('offline')}}
load();setInterval(load,10000);
</script></body></html>'''


def ha_request(path: str, method: str = "GET", payload: dict | None = None):
    if not HA_TOKEN:
        raise RuntimeError("Home Assistant token not configured. Run ./setup-controls.sh")
    data = None if payload is None else json.dumps(payload).encode()
    req = Request(
        f"{HA_URL}{path}", data=data, method=method,
        headers={"Authorization": f"Bearer {HA_TOKEN}", "Content-Type": "application/json"},
    )
    with urlopen(req, timeout=8) as response:
        body = response.read()
        return json.loads(body) if body else None


class Handler(BaseHTTPRequestHandler):
    server_version = "CleanTaminatorControls/1.0"

    def log_message(self, fmt, *args):
        # Request bodies and headers are never logged.
        print("CleanTaminator controls:", fmt % args)

    def send_json(self, status: int, obj: dict, headers: dict | None = None):
        body = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.send_common(headers)
        self.end_headers()
        self.wfile.write(body)

    def send_common(self, extra: dict | None = None):
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; frame-ancestors http://localhost:3000 http://127.0.0.1:3000")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        for k, v in (extra or {}).items():
            self.send_header(k, v)

    def do_GET(self):
        if self.path == "/":
            body = PAGE.encode()
            token = secrets.token_urlsafe(24)
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.send_common({"Set-Cookie": f"ct_csrf={token}; SameSite=Strict; Path=/; Max-Age=3600"})
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/api/state":
            try:
                states = {x["entity_id"]: x["state"] for x in ha_request("/api/states")}
                values = {key: states.get(entity) for key, entity in ENTITIES.items()}
                self.send_json(200, {"values": values})
            except RuntimeError as e:
                self.send_json(503, {"error": "Token missing. Create a Home Assistant long-lived token, then run ./setup-controls.sh in the project folder."})
            except (HTTPError, URLError, TimeoutError, ValueError):
                self.send_json(503, {"error": "Home Assistant is unavailable. Check that it is running and the local token is set."})
        else:
            self.send_json(404, {"error": "Not found"})

    def do_POST(self):
        if self.path != "/api/control":
            self.send_json(404, {"error": "Not found"}); return
        origin = self.headers.get("Origin", "")
        cookie = self.headers.get("Cookie", "")
        csrf_cookie = next((part.split("=", 1)[1] for part in cookie.split("; ") if part.startswith("ct_csrf=")), "")
        csrf_header = self.headers.get("X-CSRF-Token", "")
        if origin != ORIGIN or not csrf_cookie or not secrets.compare_digest(csrf_cookie, csrf_header):
            self.send_json(403, {"error": "Request origin check failed. Reload the dashboard and try again."}); return
        try:
            length = min(int(self.headers.get("Content-Length", "0")), 2048)
            payload = json.loads(self.rfile.read(length))
            action, value = payload.get("action"), payload.get("value")
            if action == "power" and value in ("on", "off"):
                domain, service, data = "fan", "turn_on" if value == "on" else "turn_off", {"entity_id": ENTITIES["fan"]}
            elif action == "mode" and value in ("auto", "sleep", "favorite"):
                domain, service, data = "select", "select_option", {"entity_id": ENTITIES["mode"], "option": value}
            elif action == "speed":
                level = int(value)
                if not 1 <= level <= 14: raise ValueError("Fan level must be between 1 and 14.")
                percentage = max(1, round((level - 1) * 100 / 13))
                domain, service, data = "fan", "set_percentage", {"entity_id": ENTITIES["fan"], "percentage": percentage}
            elif action == "brightness" and value in ("off", "dim", "bright"):
                domain, service, data = "select", "select_option", {"entity_id": ENTITIES["brightness"], "option": value}
            elif action in ("lock", "beep") and value in ("on", "off"):
                domain, service, data = "switch", "turn_on" if value == "on" else "turn_off", {"entity_id": ENTITIES[action]}
            elif action == "pm_mode" and value in ("on", "off"):
                domain, service, data = "input_boolean", "turn_on" if value == "on" else "turn_off", {"entity_id": ENTITIES["pm_mode"]}
            elif action in ("pm_target", "deadband", "low_level", "high_level"):
                number = float(value)
                bounds = {"pm_target": (5, 100), "deadband": (1, 20), "low_level": (1, 14), "high_level": (1, 14)}
                low, high = bounds[action]
                if not number.is_integer() or not low <= number <= high:
                    raise ValueError(f"Value must be a whole number from {low} to {high}.")
                domain, service, data = "input_number", "set_value", {"entity_id": ENTITIES[action], "value": int(number)}
            else:
                self.send_json(400, {"error": "Unsupported control or value."}); return
            ha_request(f"/api/services/{domain}/{service}", "POST", data)
            self.send_json(200, {"message": "Command sent to Home Assistant."})
        except RuntimeError as e:
            self.send_json(503, {"error": str(e)})
        except ValueError as e:
            self.send_json(400, {"error": str(e)})
        except (HTTPError, URLError, TimeoutError):
            self.send_json(502, {"error": "Home Assistant rejected the command or is unavailable."})
        except Exception:
            self.send_json(400, {"error": "Invalid request."})


if __name__ == "__main__":
    print(f"CleanTaminator controls listening on 0.0.0.0:{PORT}; HA token configured: {bool(HA_TOKEN)}")
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
