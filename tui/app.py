"""Local Home Assistant monitor; no controls are exposed."""
import os
from datetime import datetime, timedelta, timezone
import httpx
from textual.app import App, ComposeResult
from textual.containers import Grid
from textual.widgets import Footer, Header, Sparkline, Static

HA_URL = os.getenv("HA_URL", "http://127.0.0.1:8123").rstrip("/")
HA_TOKEN = os.getenv("HA_TOKEN", "")
ENTITIES = {
 "pm": ("sensor.xiaomi_smart_air_purifier_4_compact_pm2_5", "sensor.xiaomi_smart_air_purifier_4_compact_pm25"),
 "rpm": ("sensor.xiaomi_smart_air_purifier_4_compact_motor_speed",),
 "filter": ("sensor.xiaomi_smart_air_purifier_4_compact_filter_life",),
 "hours": ("sensor.xiaomi_smart_air_purifier_4_compact_filter_used_time",),
 "days": ("sensor.xiaomi_smart_air_purifier_4_compact_filter_time_left",),
 "fault": ("sensor.xiaomi_smart_air_purifier_4_compact_fault",),
 "fan": ("fan.xiaomi_smart_air_purifier_4_compact",),
 "mode": ("select.xiaomi_smart_air_purifier_4_compact_mode",),
 "level": ("number.xiaomi_smart_air_purifier_4_compact_favorite_level",),
}

class CleanTaminator(App):
    CSS = "Screen {background:#101820;color:#d5e6e2} #title {color:#6de0b5;text-style:bold} .card {border:round #315b58;padding:1;height:7} #hero {height:9;border:double #6de0b5} #chart {height:8;border:round #315b58} #stats {height:5}"
    BINDINGS = [("r", "refresh_data", "Refresh"), ("q", "quit", "Quit")]
    def compose(self) -> ComposeResult:
        yield Header()
        yield Static("CLEANTAMINATOR  /  LOCAL AIR SYSTEM", id="title")
        with Grid(id="cards"):
            for ident, title in [("hero","PM2.5"),("rpm","MOTOR RPM"),("filter","FILTER LIFE"),("hours","FILTER USED"),("days","FILTER LEFT"),("mode","FAN / MODE"),("level","FAN LEVEL"),("fault","FAULT"),("connection","CONNECTION")]:
                yield Static(f"{title}\nUnavailable", id=ident, classes="card")
        yield Sparkline([], id="chart")
        yield Static("PM2.5 min / avg / max (µg/m³)\n1h: unavailable  24h: unavailable  7d: unavailable", id="stats")
        yield Footer()
    async def on_mount(self):
        self.set_interval(15, self.refresh_data)
        await self.refresh_data()
    async def api(self, path):
        async with httpx.AsyncClient(timeout=8, headers={"Authorization":f"Bearer {HA_TOKEN}"}) as c:
            r=await c.get(f"{HA_URL}/api/{path}"); r.raise_for_status(); return r.json()
    async def refresh_data(self):
        if not HA_TOKEN:
            self.query_one("#connection",Static).update("CONNECTION\nUnavailable: set HA_TOKEN in .env"); return
        try:
            states=await self.api("states"); by_id={s["entity_id"]:s for s in states}
            def get(key):
                return next((by_id[x] for x in ENTITIES[key] if x in by_id),None)
            def val(key):
                s=get(key); return s["state"] if s and s["state"] not in ("unknown","unavailable") else "Unavailable"
            self.query_one("#hero",Static).update(f"PM2.5\n{val('pm')} µg/m³")
            for key,title,unit in [("rpm","MOTOR RPM","rpm"),("filter","FILTER LIFE","%"),("hours","FILTER USED","h"),("days","FILTER LEFT","days"),("level","FAN LEVEL","") ,("fault","FAULT","")]:
                self.query_one(f"#{key}",Static).update(f"{title}\n{val(key)} {unit}")
            mode=get("mode") or get("fan"); self.query_one("#mode",Static).update(f"FAN / MODE\n{mode['state'] if mode else 'Unavailable'}")
            self.query_one("#connection",Static).update("CONNECTION\nOnline")
            pm=get("pm")
            if pm:
                since=(datetime.now(timezone.utc)-timedelta(days=7)).isoformat()
                hist=await self.api(f"history/period/{since}?filter_entity_id={pm['entity_id']}&minimal_response")
                rows=hist[0] if hist else []
                vals=[float(x['state']) for x in rows if x.get('state','').replace('.','',1).isdigit()]
                self.query_one("#chart",Sparkline).data=vals[-100:]
                summaries=[]
                for hrs in (1,24,168):
                    cutoff=datetime.now(timezone.utc)-timedelta(hours=hrs)
                    xs=[float(x['state']) for x in rows if x.get('state','').replace('.','',1).isdigit() and datetime.fromisoformat(x['last_changed'].replace('Z','+00:00'))>=cutoff]
                    summaries.append(f"{hrs}h {min(xs):.1f}/{sum(xs)/len(xs):.1f}/{max(xs):.1f}" if xs else f"{hrs}h unavailable")
                self.query_one("#stats",Static).update("PM2.5 min / avg / max (µg/m³)\n"+"   ".join(summaries))
        except Exception as exc:
            self.query_one("#connection",Static).update(f"CONNECTION\nUnavailable ({type(exc).__name__})")
if __name__ == "__main__": CleanTaminator().run()
