"""Prayer-time API integration and Islamic calendar helpers."""

from datetime import datetime, timedelta
from threading import Lock
from time import monotonic
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import requests
from fastapi import APIRouter, HTTPException, Query

router = APIRouter(prefix="/api", tags=["Prayer Times"])
ALADHAN_BASE_URL = "https://api.aladhan.com/v1"
REQUEST_TIMEOUT = (3.05, 8)
CACHE_TTL_SECONDS = 300
_cache = {}
_cache_lock = Lock()


def _get_aladhan(path, params=None):
    """Fetch from Aladhan with bounded retries and a strict timeout."""
    last_error = None
    for attempt in range(3):
        try:
            response = requests.get(
                f"{ALADHAN_BASE_URL}/{path.lstrip('/')}",
                params=params,
                timeout=REQUEST_TIMEOUT,
                headers={"Accept": "application/json", "User-Agent": "IslamicCompanion/1.0"},
            )
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict) or payload.get("code") != 200:
                raise ValueError("Prayer service returned an invalid response")
            return payload
        except (requests.RequestException, ValueError) as exc:
            last_error = exc
            if attempt < 2:
                # Small bounded backoff; avoid retrying client errors.
                if isinstance(exc, requests.HTTPError) and exc.response is not None and exc.response.status_code < 500:
                    break
                import time
                time.sleep(0.2 * (attempt + 1))
    raise HTTPException(status_code=503, detail="Prayer service is temporarily unavailable") from last_error


def _timings_for(city, country, method):
    key = (city.casefold(), country.casefold(), method)
    now = monotonic()
    with _cache_lock:
        cached = _cache.get(key)
        if cached and now - cached[0] < CACHE_TTL_SECONDS:
            return cached[1]

    payload = _get_aladhan(
        "timingsByCity",
        params={"city": city, "country": country, "method": method},
    )
    data = payload.get("data")
    if not isinstance(data, dict) or not isinstance(data.get("timings"), dict):
        raise HTTPException(status_code=502, detail="Prayer service returned incomplete timing data")

    with _cache_lock:
        _cache[key] = (now, payload)
        # Keep this simple process-local cache bounded.
        if len(_cache) > 500:
            oldest_key = min(_cache, key=lambda item: _cache[item][0])
            _cache.pop(oldest_key, None)
    return payload


def _parse_clock(value):
    """Parse Aladhan's HH:MM value, ignoring optional timezone annotations."""
    try:
        return datetime.strptime(str(value).split()[0], "%H:%M").time()
    except (ValueError, IndexError, TypeError):
        return None


def _format_clock(value):
    parsed = _parse_clock(value)
    return parsed.strftime("%I:%M %p").lstrip("0") if parsed else str(value)


def _prayer_status(timings, timezone_name):
    names = ("Fajr", "Dhuhr", "Asr", "Maghrib", "Isha")
    schedule = [(name, _parse_clock(timings.get(name))) for name in names]
    schedule = [(name, clock) for name, clock in schedule if clock is not None]
    if not schedule:
        return None, None

    try:
        local_now = datetime.now(ZoneInfo(timezone_name))
    except (ZoneInfoNotFoundError, TypeError):
        local_now = datetime.now().astimezone()

    now_clock = local_now.time().replace(tzinfo=None)
    current_index = -1
    next_item = schedule[0]
    for index, (name, clock) in enumerate(schedule):
        if clock <= now_clock:
            current_index = index
        elif next_item == schedule[0] and current_index == -1:
            next_item = (name, clock)
            break
        else:
            next_item = (name, clock)
            break

    current_name = schedule[current_index][0] if current_index >= 0 else schedule[-1][0]
    next_name, next_clock = next_item
    next_date = local_now.date()
    if next_clock <= now_clock:
        next_date += timedelta(days=1)
    next_datetime = datetime.combine(next_date, next_clock, tzinfo=local_now.tzinfo)
    minutes = max(0, int((next_datetime - local_now).total_seconds() // 60))
    return {"name": current_name}, {"name": next_name, "time": _format_clock(next_clock.strftime("%H:%M")), "minutes": minutes}


@router.get("/prayer-times")
def get_prayer_times(
    city: str = Query(..., min_length=1, max_length=100),
    country: str = Query(..., min_length=1, max_length=100),
    method: int = Query(2, ge=0, le=23),
):
    city, country = city.strip(), country.strip()
    if not city or not country:
        raise HTTPException(status_code=422, detail="City and country must not be blank")

    payload = _timings_for(city, country, method)
    data = payload["data"]
    meta = data.get("meta") or {}
    timezone_name = meta.get("timezone", "UTC")
    current, following = _prayer_status(data["timings"], timezone_name)
    # Keep Aladhan's response shape intact for existing API clients.
    data["timings"] = {name: _format_clock(value) for name, value in data["timings"].items()}
    data["currentPrayer"] = current
    data["nextPrayer"] = following
    return payload


@router.get("/qibla")
def get_qibla(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
):
    return _get_aladhan(f" qibla/{latitude}/{longitude}")
