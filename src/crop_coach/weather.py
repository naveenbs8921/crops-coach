"""Open-Meteo weather: geocoding, forecast, and plain-Python summaries.

The numbers are computed HERE (not by the LLM). The LLM only matches them to the guide's rules.
"""
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional

GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
FC_URL = "https://api.open-meteo.com/v1/forecast"


class WeatherError(Exception):
    pass


def geocode(name: str, count: int = 5) -> List[dict]:
    import requests
    try:
        r = requests.get(GEO_URL, params={"name": name, "count": count, "language": "en", "format": "json"}, timeout=10)
        r.raise_for_status()
    except Exception as e:
        raise WeatherError(f"Could not look up the place: {e}") from e
    out = []
    for x in r.json().get("results") or []:
        label = ", ".join(p for p in (x.get("name"), x.get("admin1"), x.get("country")) if p)
        out.append({"label": label, "lat": x["latitude"], "lon": x["longitude"]})
    return out


def fetch_forecast(lat: float, lon: float, days: int = 3) -> dict:
    import requests
    params = {
        "latitude": lat, "longitude": lon, "timezone": "auto", "forecast_days": days,
        "hourly": "temperature_2m,relative_humidity_2m,precipitation_probability,precipitation,wind_speed_10m",
        "daily": "precipitation_sum,temperature_2m_max,temperature_2m_min",
    }
    try:
        r = requests.get(FC_URL, params=params, timeout=12)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        raise WeatherError(f"Could not fetch the forecast: {e}") from e


def sample_forecast() -> dict:
    """Offline demo forecast: dry now, a shower starting ~7 hours from now."""
    now = datetime.now().replace(minute=0, second=0, microsecond=0)
    offset = int(datetime.now().astimezone().utcoffset().total_seconds())
    times = [now + timedelta(hours=i) for i in range(72)]
    prob, rain, wind, temp, hum = [], [], [], [], []
    for i, t in enumerate(times):
        shower = 7 <= i <= 11
        prob.append(75 if shower else (30 if 5 <= i < 7 else 10))
        rain.append(2.4 if shower else 0.0)
        wind.append(12 if shower else 8 + (i % 3))
        temp.append(round(22 + 6 * max(0.0, 1 - abs(t.hour - 14) / 8), 1))
        hum.append(80 if shower else 55)
    dates = [(now + timedelta(days=d)).date().isoformat() for d in range(3)]
    daily_rain = [round(sum(r for r, t in zip(rain, times) if t.date().isoformat() == d), 1) for d in dates]
    return {
        "utc_offset_seconds": offset,
        "hourly": {"time": [t.strftime("%Y-%m-%dT%H:%M") for t in times], "temperature_2m": temp,
                   "relative_humidity_2m": hum, "precipitation_probability": prob,
                   "precipitation": rain, "wind_speed_10m": wind},
        "daily": {"time": dates, "precipitation_sum": daily_rain,
                  "temperature_2m_max": [31.0] * 3, "temperature_2m_min": [19.0] * 3},
    }


def _clean(vals):
    return [v for v in vals if v is not None]


def _window(h: Dict[str, list], start: int, hours: int) -> Dict:
    sl = slice(start, start + hours)
    prob, rain = _clean(h["precipitation_probability"][sl]), _clean(h["precipitation"][sl])
    wind, temp, hum = _clean(h["wind_speed_10m"][sl]), _clean(h["temperature_2m"][sl]), _clean(h["relative_humidity_2m"][sl])
    return {
        "hours": len(h["time"][sl]),
        "rain_prob_max": round(max(prob)) if prob else None,
        "rain_mm": round(sum(rain), 1) if rain else 0.0,
        "wind_max": round(max(wind)) if wind else None,
        "temp_min": round(min(temp)) if temp else None,
        "temp_max": round(max(temp)) if temp else None,
        "humidity_avg": round(sum(hum) / len(hum)) if hum else None,
    }


def summarize(raw: dict, place: str = "", sample: bool = False, now_local: Optional[datetime] = None) -> dict:
    try:
        h = raw["hourly"]
        times = [datetime.fromisoformat(t) for t in h["time"]]
    except Exception as e:
        raise WeatherError(f"Unexpected forecast format: {e}") from e
    offset = raw.get("utc_offset_seconds", 0)
    now_local = now_local or (datetime.now(timezone.utc) + timedelta(seconds=offset)).replace(tzinfo=None)
    hour0 = now_local.replace(minute=0, second=0, microsecond=0)
    start = next((i for i, t in enumerate(times) if t >= hour0), None)
    if start is None:
        raise WeatherError("Forecast has no future hours.")

    windows = {w: _window(h, start, w) for w in (6, 12, 24)}
    until_rain = None
    for k in range(24):
        i = start + k
        if i >= len(times):
            break
        p, mm = h["precipitation_probability"][i], h["precipitation"][i]
        if (p is not None and p >= 50) or (mm is not None and mm >= 0.2):
            until_rain = k
            break

    def day(date_str: str):
        d = raw.get("daily", {})
        if date_str in d.get("time", []):
            i = d["time"].index(date_str)
            return {"rain_mm": d["precipitation_sum"][i], "tmax": d["temperature_2m_max"][i], "tmin": d["temperature_2m_min"][i]}
        return None

    return {
        "place": place, "sample": sample, "fetched_at": now_local.strftime("%Y-%m-%d %H:%M"),
        "windows": windows, "hours_until_rain": until_rain,
        "today": day(now_local.date().isoformat()),
        "tomorrow": day((now_local.date() + timedelta(days=1)).isoformat()),
    }


def _fmt(v, unit=""):
    return "no data" if v is None else f"{v}{unit}"


def to_text(s: dict) -> str:
    """The weather evidence block shown to the LLM (cited as [WX])."""
    head = "SAMPLE DATA, not a real forecast. " if s["sample"] else "Open-Meteo forecast. "
    lines = [f"{head}Place: {s['place'] or 'unknown'}. Time: {s['fetched_at']} (local). Values are computed from the hourly forecast."]
    for w, d in s["windows"].items():
        lines.append(
            f"Next {w} hours: maximum rain probability {_fmt(d['rain_prob_max'], '%')}; total rain {d['rain_mm']} mm; "
            f"maximum wind {_fmt(d['wind_max'], ' km/h')}; temperature {_fmt(d['temp_min'])} to {_fmt(d['temp_max'], ' °C')}; "
            f"average humidity {_fmt(d['humidity_avg'], '%')}."
        )
    u = s["hours_until_rain"]
    lines.append("Rain (probability 50% or more, or 0.2 mm or more) is " +
                 ("not expected in the next 24 hours." if u is None else f"expected in about {u} hours."))
    for label, d in (("Today", s["today"]), ("Tomorrow", s["tomorrow"])):
        if d:
            lines.append(f"{label}: total rain {d['rain_mm']} mm; maximum temperature {d['tmax']} °C; minimum temperature {d['tmin']} °C.")
    return "\n".join(lines)


def safe_spray_windows(raw: dict, now_local: Optional[datetime] = None) -> dict:
    """Scan up to 72 hourly slots against the guide's spraying thresholds (rain <=6h, wind<=15, temp<=35)."""
    try:
        h = raw["hourly"]
        times = [datetime.fromisoformat(t) for t in h["time"]]
    except Exception as e:
        raise WeatherError(f"Unexpected forecast format: {e}") from e
    offset = raw.get("utc_offset_seconds", 0)
    now_local = now_local or (datetime.now(timezone.utc) + timedelta(seconds=offset)).replace(tzinfo=None)
    hour0 = now_local.replace(minute=0, second=0, microsecond=0)
    start = next((i for i, t in enumerate(times) if t >= hour0), None)
    if start is None:
        raise WeatherError("Forecast has no future hours.")

    slots = []
    end_idx = min(len(times), start + 72)
    for i in range(start, end_idx):
        t = times[i]
        sl6 = slice(i, min(i + 6, len(times)))
        p6 = _clean(h["precipitation_probability"][sl6])
        r6 = _clean(h["precipitation"][sl6])
        wind = h["wind_speed_10m"][i]
        temp = h["temperature_2m"][i]
        prob = h["precipitation_probability"][i]

        if (p6 and max(p6) >= 50) or (r6 and sum(r6) >= 0.2):
            safe, reason = False, "Rain"
        elif wind is not None and wind > 15:
            safe, reason = False, "Wind"
        elif temp is not None and temp > 35:
            safe, reason = False, "Heat"
        else:
            safe, reason = True, "Safe"

        slots.append({
            "iso": t.isoformat(),
            "day": t.strftime("%a %d %b"),
            "hour": t.hour,
            "label": t.strftime("%H:%M"),
            "safe": safe,
            "reason": reason,
            "temp": round(temp, 1) if temp is not None else None,
            "wind": round(wind, 1) if wind is not None else None,
            "rain_prob": round(prob) if prob is not None else None,
        })

    def _find_runs(require_daytime: bool) -> List[tuple]:
        runs, run = [], []
        for idx, sl in enumerate(slots):
            ok = sl["safe"] and (not require_daytime or 6 <= sl["hour"] <= 19)
            if ok:
                run.append(idx)
            else:
                if len(run) >= 2:
                    runs.append((run[0], run[-1]))
                run = []
        if len(run) >= 2:
            runs.append((run[0], run[-1]))
        return runs

    runs = _find_runs(require_daytime=True) or _find_runs(require_daytime=False)
    next_window = None
    if runs:
        i0, i1 = runs[0]
        dt0 = datetime.fromisoformat(slots[i0]["iso"])
        dt1 = datetime.fromisoformat(slots[i1]["iso"]) + timedelta(hours=1)
        next_window = {
            "start": dt0.strftime("%d %b %H:%M"),
            "end": dt1.strftime("%d %b %H:%M"),
            "hours": i1 - i0 + 1,
        }

    return {
        "slots": slots,
        "next_window": next_window,
        "safe_hours": sum(1 for sl in slots if sl["safe"]),
        "total_hours": len(slots),
    }


def custom_forecast(rain_in_hours: int, rain_mm_24h: float, wind_kmh: float, temp_max: float, humidity_avg: float) -> dict:
    """Build a synthetic 72-hour Open-Meteo-shaped forecast from interactive What-If sliders."""
    now = datetime.now().replace(minute=0, second=0, microsecond=0)
    offset = int(datetime.now().astimezone().utcoffset().total_seconds())
    times = [now + timedelta(hours=i) for i in range(72)]
    prob, rain, wind, temp, hum = [], [], [], [], []
    tmin_val = max(5.0, round(temp_max - 8.0, 1))
    has_rain = rain_in_hours >= 0 and rain_mm_24h > 0
    per_hr_rain = round(rain_mm_24h / 4.0, 2) if has_rain else 0.0

    for i in range(72):
        in_band = has_rain and (rain_in_hours <= i < rain_in_hours + 4)
        prob.append(80 if in_band else 10)
        rain.append(per_hr_rain if in_band else 0.0)
        wind.append(float(wind_kmh))
        # Ensure both tmin_val and temp_max appear inside every 24h block
        temp.append(float(temp_max) if (i % 12) in (5, 6, 7) else (tmin_val if (i % 12) in (0, 1) else round((tmin_val + temp_max) / 2, 1)))
        hum.append(float(humidity_avg))

    dates = [(now + timedelta(days=d)).date().isoformat() for d in range(3)]
    daily_rain = [round(sum(r for r, t in zip(rain, times) if t.date().isoformat() == d), 1) for d in dates]
    return {
        "utc_offset_seconds": offset,
        "hourly": {
            "time": [t.strftime("%Y-%m-%dT%H:%M") for t in times],
            "temperature_2m": temp,
            "relative_humidity_2m": hum,
            "precipitation_probability": prob,
            "precipitation": rain,
            "wind_speed_10m": wind,
        },
        "daily": {
            "time": dates,
            "precipitation_sum": daily_rain,
            "temperature_2m_max": [float(temp_max)] * 3,
            "temperature_2m_min": [tmin_val] * 3,
        },
    }


def disease_risks(summary: dict, crop: str) -> List[dict]:
    """Proactive weather-triggered disease and crop-stress alerts grounded in guide thresholds."""
    w24 = summary["windows"][24]
    tmin = w24.get("temp_min")
    tmax = w24.get("temp_max")
    hum = w24.get("humidity_avg")
    rain_mm = w24.get("rain_mm") or 0.0
    rain_prob = w24.get("rain_prob_max") or 0
    wind = w24.get("wind_max") or 0
    rainy = rain_mm >= 0.5 or rain_prob >= 50
    alerts: List[dict] = []

    if crop == "wheat" and tmin is not None and tmax is not None and hum is not None:
        if tmin <= 20 and tmax >= 10 and hum >= 75:
            alerts.append({
                "title": "Yellow Rust Risk (Wheat)",
                "severity": "HIGH",
                "trigger": f"Cool, humid 24h window ({tmin}–{tmax} °C, {hum}% humidity)",
                "action": "Inspect wheat leaves for yellow powdery stripes; report spreading symptoms to your extension officer.",
            })

    if crop == "rice" and hum is not None and hum >= 85:
        alerts.append({
            "title": "Leaf Blast Risk (Rice)",
            "severity": "HIGH",
            "trigger": f"High 24h humidity ({hum}% >= 85%)",
            "action": "Watch for diamond-shaped spots on leaves, avoid excess nitrogen, and contact your extension officer if lesions spread.",
        })

    if crop in ("potato", "tomato") and tmin is not None and hum is not None:
        if tmin <= 20 and hum >= 80 and rainy:
            alerts.append({
                "title": f"Late Blight Risk ({crop.title()})",
                "severity": "HIGH",
                "trigger": f"Cool, wet, humid forecast ({tmin} °C min, {hum}% humidity, {rain_prob}% rain chance)",
                "action": "Late blight spreads rapidly in cool rainy weather. Avoid overhead watering and contact an extension officer if dark patches appear.",
            })

    if crop in ("tomato", "chilli") and tmax is not None and tmax >= 35:
        alerts.append({
            "title": f"Heat Stress & Flower Drop ({crop.title()})",
            "severity": "MEDIUM",
            "trigger": f"Forecast high {tmax} °C (>= 35 °C)",
            "action": "Give light evening irrigation to cool the canopy and avoid spraying chemicals during peak heat.",
        })

    if crop == "grapes" and hum is not None and hum >= 80 and rainy:
        alerts.append({
            "title": "Downy Mildew & Berry Splitting Risk (Grapes)",
            "severity": "HIGH",
            "trigger": f"Humid wet forecast ({hum}% humidity, {rain_prob}% rain chance)",
            "action": "Maintain canopy airflow and check undersides of leaves for white downy growth; seek expert help quickly if seen.",
        })

    if crop == "banana" and wind >= 25:
        alerts.append({
            "title": "Wind Snapping Risk (Banana)",
            "severity": "HIGH",
            "trigger": f"Strong wind forecast ({wind} km/h >= 25 km/h)",
            "action": "Prop bunch-bearing banana plants with bamboo or wooden poles before high winds arrive.",
        })

    if crop in ("onion", "brinjal", "okra", "banana", "citrus", "chilli", "potato", "tomato") and rain_mm >= 10:
        alerts.append({
            "title": "Waterlogging & Root Rot Risk",
            "severity": "MEDIUM",
            "trigger": f"Heavy 24h rainfall forecast ({rain_mm} mm >= 10 mm)",
            "action": "Skip scheduled irrigation and keep drainage furrows open so water does not stand around roots.",
        })

    return alerts
