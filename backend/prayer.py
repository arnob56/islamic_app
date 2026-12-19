"""Prayer-time API integration and Islamic calendar helpers."""

from copy import deepcopy
from datetime import datetime, timedelta
import re
from threading import Lock
from time import monotonic, sleep
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import requests
from fastapi import APIRouter, HTTPException, Query

router = APIRouter(prefix="/api", tags=["Prayer Times"])
ALADHAN_BASE_URL = "https://api.aladhan.com/v1"
REQUEST_TIMEOUT = (3.05, 8)
CACHE_TTL_SECONDS = 300
_cache = {}
_cache_lock = Lock()
_CLOCK_RE = re.compile(r"^(\d{1,2}):(\d{2})(?:\s*(AM|PM))?", re.IGNORECASE)


def _get_aladhan(path, params=None):
    last_error = None
    for attempt in range(3):
        try:
            response = requests.get(
                f"{ALADHAN_BASE_URL}/{path.lstrip('/')}", params=params,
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
            if isinstance(exc, requests.HTTPError) and exc.response is not None and exc.response.status_code < 500:
                break
            if attempt < 2:
                sleep(0.2 * (attempt + 1))
    raise HTTPException(status_code=503, detail="Prayer service is temporarily unavailable") from last_error


def _timings_for(city, country, method, school=0):
    key = ("city", city.casefold(), country.casefold(), method, school)
    now = monotonic()
    with _cache_lock:
        cached = _cache.get(key)
        if cached and now - cached[0] < CACHE_TTL_SECONDS:
            return deepcopy(cached[1])
    payload = _get_aladhan(
        "timingsByCity",
        params={"city": city, "country": country, "method": method, "school": school},
    )
    data = payload.get("data")
    if not isinstance(data, dict) or not isinstance(data.get("timings"), dict):
        raise HTTPException(status_code=502, detail="Prayer service returned incomplete timing data")
    with _cache_lock:
        _cache[key] = (now, deepcopy(payload))
        if len(_cache) > 500:
            _cache.pop(min(_cache, key=lambda item: _cache[item][0]), None)
    return deepcopy(payload)


def _timings_for_coordinates(latitude, longitude, method, school=0):
    key = ("coords", round(latitude, 2), round(longitude, 2), method, school)
    now = monotonic()
    with _cache_lock:
        cached = _cache.get(key)
        if cached and now - cached[0] < CACHE_TTL_SECONDS:
            return deepcopy(cached[1])
    payload = _get_aladhan(
        "timings",
        params={"latitude": latitude, "longitude": longitude, "method": method, "school": school},
    )
    data = payload.get("data")
    if not isinstance(data, dict) or not isinstance(data.get("timings"), dict):
        raise HTTPException(status_code=502, detail="Prayer service returned incomplete timing data")
    with _cache_lock:
        _cache[key] = (now, deepcopy(payload))
        if len(_cache) > 500:
            _cache.pop(min(_cache, key=lambda item: _cache[item][0]), None)
    return deepcopy(payload)


def _parse_clock(value):
    """Parse either upstream 24-hour clocks or explicit AM/PM clocks."""
    match = _CLOCK_RE.match(str(value).strip())
    if not match:
        return None
    hour, minute = int(match.group(1)), int(match.group(2))
    suffix = (match.group(3) or "").upper()
    if minute > 59:
        return None
    if suffix:
        if not 1 <= hour <= 12:
            return None
        hour = (hour % 12) + (12 if suffix == "PM" else 0)
    elif hour > 23:
        return None
    return datetime.strptime(f"{hour:02d}:{minute:02d}", "%H:%M").time()


def _format_clock(value):
    parsed = _parse_clock(value)
    return parsed.strftime("%I:%M %p").lstrip("0") if parsed else str(value)


def _prayer_status(timings, timezone_name):
    try:
        zone = ZoneInfo(timezone_name)
    except (ZoneInfoNotFoundError, TypeError):
        zone = datetime.now().astimezone().tzinfo
    now = datetime.now(zone)
    today = now.date()
    prayer_names = ("Fajr", "Sunrise", "Dhuhr", "Asr", "Maghrib", "Isha")
    clock_times = {name: _parse_clock(timings.get(name)) for name in prayer_names}

    def at(day, name):
        clock = clock_times.get(name)
        return datetime.combine(day, clock, tzinfo=zone) if clock else None

    intervals = (
        ("Isha", at(today - timedelta(days=1), "Isha"), at(today, "Fajr")),
        ("Fajr", at(today, "Fajr"), at(today, "Sunrise")),
        ("Dhuhr", at(today, "Dhuhr"), at(today, "Asr")),
        ("Asr", at(today, "Asr"), at(today, "Maghrib")),
        ("Maghrib", at(today, "Maghrib"), at(today, "Isha")),
        ("Isha", at(today, "Isha"), at(today + timedelta(days=1), "Fajr")),
    )
    active = None
    for name, start, end in intervals:
        if start is not None and end is not None and start <= now < end:
            active = name
            break

    upcoming = []
    for day in (today, today + timedelta(days=1)):
        for name in ("Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"):
            moment = at(day, name)
            if moment and moment > now:
                upcoming.append((moment, name))
    upcoming.sort()
    next_prayer = None
    if upcoming:
        moment, name = upcoming[0]
        next_prayer = {"name": name, "time": _format_clock(moment.strftime("%H:%M")),
                       "minutes": max(0, int((moment - now).total_seconds() // 60))}

    prohibited = []
    windows = (
        ("Sunrise", "Sunrise", timedelta(0), timedelta(minutes=15)),
        ("Solar noon (Zawal)", "Dhuhr", -timedelta(minutes=5), timedelta(minutes=5)),
        ("Sunset", "Maghrib", -timedelta(minutes=15), timedelta(0)),
    )
    for label, anchor_name, before, after in windows:
        anchor = at(today, anchor_name)
        if anchor:
            start, end = anchor + before, anchor + after
            prohibited.append({"name": label, "start": _format_clock(start.strftime("%H:%M")),
                               "end": _format_clock(end.strftime("%H:%M")),
                               "active": start <= now < end})
    offset = now.strftime("%z")
    gmt = f"GMT{offset[:3]}:{offset[3:]}" if offset else "GMT"
    return ({"name": active} if active else None), next_prayer, prohibited, \
           now.strftime("%I:%M %p").lstrip("0"), gmt


def _enrich_prayer_payload(payload, location):
    result = deepcopy(payload)
    data = result["data"]
    meta = data.get("meta") or {}
    current, following, prohibited, local_time, gmt_offset = _prayer_status(
        data["timings"], meta.get("timezone", "UTC")
    )
    data["timings"] = {name: _format_clock(value) for name, value in data["timings"].items()}
    data["currentPrayer"] = current
    data["nextPrayer"] = following
    data["prohibitedPrayerTimes"] = prohibited
    data["currentLocalTime"] = local_time
    data["gmtOffset"] = gmt_offset
    data["location"] = location
    return result


@router.get("/prayer-times")
def get_prayer_times(city: str = Query(..., min_length=1, max_length=100),
                     country: str = Query(..., min_length=1, max_length=100),
                     method: int = Query(2, ge=0, le=23),
                     school: int = Query(0, ge=0, le=1)):
    city, country = city.strip(), country.strip()
    if not city or not country:
        raise HTTPException(status_code=422, detail="City and country must not be blank")
    payload = _timings_for(city, country, method, school)
    if not isinstance(payload["data"].get("timings"), dict):
        raise HTTPException(status_code=502, detail="Prayer service returned incomplete timing data")
    return _enrich_prayer_payload(payload, {"city": city, "country": country})


@router.get("/prayer-times/coordinates")
def get_prayer_times_by_coordinates(latitude: float = Query(..., ge=-90, le=90),
                                    longitude: float = Query(..., ge=-180, le=180),
                                    method: int = Query(2, ge=0, le=23),
                                    school: int = Query(0, ge=0, le=1)):
    payload = _timings_for_coordinates(latitude, longitude, method, school)
    data = payload.get("data")
    if not isinstance(data, dict) or not isinstance(data.get("timings"), dict):
        raise HTTPException(status_code=502, detail="Prayer service returned incomplete timing data")
    return _enrich_prayer_payload(payload, {"latitude": latitude, "longitude": longitude})


@router.get("/qibla")
def get_qibla(latitude: float = Query(..., ge=-90, le=90),
               longitude: float = Query(..., ge=-180, le=180)):
    return _get_aladhan(f"qibla/{latitude}/{longitude}")
