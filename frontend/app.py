"""Flask web frontend for the Islamic Companion."""

import logging
import os

import requests
from dotenv import load_dotenv
from flask import Flask, render_template, request

from backend.knowledge import get_ticker_items
from backend.prayer import (
    get_prayer_times,
    get_prayer_times_by_coordinates,
    get_qibla,
)

load_dotenv()
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO").upper())
logger = logging.getLogger(__name__)
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024

_ENV_API_URL = os.getenv("API_BASE_URL", "").strip().rstrip("/")
_IS_LOCAL_API = _ENV_API_URL.startswith(("http://127.0.0.1", "http://localhost"))
# Use relative /api in browser links unless an external API host is explicitly configured.
app.config["API_BASE_URL"] = _ENV_API_URL if (_ENV_API_URL and not _IS_LOCAL_API) else "/api"
REQUEST_TIMEOUT = (3.05, 10)

CALCULATION_METHODS = [
    (1, "Karachi (South Asia)", "করাচি (দক্ষিণ এশিয়া)"),
    (3, "Muslim World League", "মুসলিম ওয়ার্ল্ড লিগ"),
    (2, "ISNA (North America)", "ইসনা (উত্তর আমেরিকা)"),
    (4, "Umm Al-Qura (Makkah)", "উম্মুল কুরা (মক্কা)"),
    (5, "Egyptian General Authority", "মিশরীয় কর্তৃপক্ষ"),
]

TEXT = {
    "en": {
        "eyebrow": "A moment of stillness",
        "default_title": "Prayer times,",
        "wherever": "wherever you are.",
        "intro": "Find the rhythm of your day. Search any city or use your current location.",
        "location": "Your location",
        "city": "City",
        "country": "Country",
        "method": "Calculation",
        "school": "Asr Juristic",
        "shafi": "Standard (Shafi)",
        "hanafi": "Hanafi",
        "submit": "Find prayer times",
        "use_gps": "Use my GPS",
        "timings": "Today's timings",
        "peace": "May your day be filled with peace.",
        "current": "Current Waqt",
        "no_current": "Between prayer times",
        "local_time": "Current city time",
        "gmt": "Current GMT",
        "next": "Next prayer",
        "remaining": "remaining",
        "hijri": "Hijri date",
        "qibla": "Qibla direction",
        "north": "Clockwise from true north",
        "prohibited": "Prohibited Salat times",
        "prohibited_note": "Approximate windows when prayer is prohibited; verify with your local mosque.",
        "active": "In effect now",
        "remembrance": "Daily remembrance",
        "service": "Prayer times and Hijri date are provided by Aladhan.",
        "verify": "Please verify timings with your local mosque.",
        "qibla_note": "Qibla direction is an approximate bearing from true north.",
        "loading": "Finding times…",
        "error": "Unable to fetch prayer times right now. Please check the location and try again.",
        "invalid": "Enter a valid city and country (up to 100 characters each).",
        "language": "Language",
        "fajr": "Fajr",
        "sunrise": "Sunrise",
        "dhuhr": "Dhuhr",
        "asr": "Asr",
        "maghrib": "Maghrib",
        "isha": "Isha",
        "zawal": "Solar noon (Zawal)",
        "sunset": "Sunset",
        "ticker_title": "Islamic Knowledge",
    },
    "bn": {
        "eyebrow": "একটু প্রশান্তির মুহূর্ত",
        "default_title": "নামাজের সময়",
        "wherever": "যেখানেই থাকুন",
        "intro": "আপনার এলাকার আজকের নামাজের সময় জানতে শহর ও দেশের নাম লিখুন অথবা GPS ব্যবহার করুন।",
        "location": "আপনার অবস্থান",
        "city": "শহর",
        "country": "দেশ",
        "method": "হিসাব পদ্ধতি",
        "school": "আসর মাজহাব",
        "shafi": "শাফেয়ী / স্ট্যান্ডার্ড",
        "hanafi": "হানাফী",
        "submit": "নামাজের সময় দেখুন",
        "use_gps": "বর্তমান লোকেশন",
        "timings": "আজকের নামাজের সময়",
        "peace": "আপনার দিনটি শান্তিময় হোক।",
        "current": "বর্তমান ওয়াক্ত",
        "no_current": "এখন কোনো নামাজের ওয়াক্ত নয়",
        "local_time": "শহরের বর্তমান সময়",
        "gmt": "বর্তমান GMT",
        "next": "পরবর্তী নামাজ",
        "remaining": "বাকি",
        "hijri": "হিজরি তারিখ",
        "qibla": "কিবলার দিক",
        "north": "সত্য উত্তর থেকে ঘড়ির কাঁটার দিকে",
        "prohibited": "নামাজের নিষিদ্ধ সময়",
        "prohibited_note": "এই সময়গুলোতে নামাজ পড়া নিষিদ্ধ; স্থানীয় আলেম বা মসজিদের নির্দেশনা অনুসরণ করুন।",
        "active": "এখন চলছে",
        "remembrance": "আজকের যিকির",
        "service": "নামাজের সময় ও হিজরি তারিখ Aladhan থেকে নেওয়া হয়েছে।",
        "verify": "আপনার স্থানীয় মসজিদে সময় যাচাই করে নিন।",
        "qibla_note": "কিবলার দিক সত্য উত্তর থেকে আনুমানিক কোণ।",
        "loading": "সময় খোঁজা হচ্ছে…",
        "error": "এই মুহূর্তে নামাজের সময় পাওয়া যাচ্ছে না। অবস্থান যাচাই করে আবার চেষ্টা করুন।",
        "invalid": "সঠিক শহর ও দেশের নাম লিখুন (প্রতিটি সর্বোচ্চ ১০০ অক্ষর)।",
        "language": "ভাষা",
        "fajr": "ফজর",
        "sunrise": "সূর্যোদয়",
        "dhuhr": "যোহর",
        "asr": "আসর",
        "maghrib": "মাগরিব",
        "isha": "ইশা",
        "zawal": "সূর্য মধ্যগগনে (জাওয়াল)",
        "sunset": "সূর্যাস্ত",
        "ticker_title": "ইসলামিক জ্ঞান",
    },
}

PRAYER_LABELS = {
    "Fajr": "fajr",
    "Sunrise": "sunrise",
    "Dhuhr": "dhuhr",
    "Asr": "asr",
    "Maghrib": "maghrib",
    "Isha": "isha",
}


def _in_process_api(path, **params):
    """Call backend FastAPI route handlers directly in-process."""
    if path == "prayer-times":
        return get_prayer_times(
            city=params["city"],
            country=params["country"],
            method=int(params.get("method", 1)),
            school=int(params.get("school", 1)),
        )
    if path == "prayer-times/coordinates":
        return get_prayer_times_by_coordinates(
            latitude=float(params["latitude"]),
            longitude=float(params["longitude"]),
            method=int(params.get("method", 1)),
            school=int(params.get("school", 1)),
        )
    if path == "qibla":
        return get_qibla(
            latitude=float(params["latitude"]),
            longitude=float(params["longitude"]),
        )
    raise ValueError(f"Unsupported API path: {path}")


def _api_get(path, **params):
    """Fetch from external API_BASE_URL when configured, otherwise call backend directly."""
    if _ENV_API_URL and not _IS_LOCAL_API:
        response = requests.get(f"{_ENV_API_URL}/{path}", params=params, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        return response.json()
    return _in_process_api(path, **params)


def _safe_int(value, default, minimum, maximum):
    try:
        parsed = int(value)
        return parsed if minimum <= parsed <= maximum else default
    except (TypeError, ValueError):
        return default


@app.route("/", methods=["GET", "POST"])
def home():
    lang = request.values.get("lang", "bn")
    lang = lang if lang in TEXT else "bn"
    t = TEXT[lang]

    method = _safe_int(request.values.get("method"), 1, 0, 23)
    school = _safe_int(request.values.get("school"), 1, 0, 1)

    prayers = None
    city = request.values.get("city", "").strip()
    country = request.values.get("country", "").strip()
    lat = request.values.get("lat", "").strip()
    lon = request.values.get("lon", "").strip()

    hijri_date = current_prayer = next_prayer = qibla_direction = None
    prohibited = []
    local_time = gmt_offset = None
    timezone_name = ""
    latitude = longitude = None
    error = None

    use_coords = False
    if request.method == "GET" and lat and lon and not city:
        use_coords = True
    elif request.method == "GET" and not city and not country:
        # Show Dhaka by default on initial page load so the user sees live timings immediately.
        city, country = "Dhaka", "Bangladesh"

    if use_coords:
        try:
            lat_f, lon_f = float(lat), float(lon)
            if not (-90 <= lat_f <= 90 and -180 <= lon_f <= 180):
                raise ValueError("Coordinates out of range")
            data = _api_get(
                "prayer-times/coordinates",
                latitude=lat_f,
                longitude=lon_f,
                method=method,
                school=school,
            ).get("data", {})
            prayers = data.get("timings")
            if not isinstance(prayers, dict):
                raise ValueError("Prayer API returned no timings")
            city = f"{lat_f:.2f}, {lon_f:.2f}"
            country = (data.get("meta") or {}).get("timezone", "GPS")
            current_prayer = data.get("currentPrayer")
            next_prayer = data.get("nextPrayer")
            prohibited = data.get("prohibitedPrayerTimes", [])
            local_time, gmt_offset = data.get("currentLocalTime"), data.get("gmtOffset")
            hijri_date = (data.get("date") or {}).get("hijri")
            meta = data.get("meta") or {}
            timezone_name = meta.get("timezone", "")
            latitude, longitude = lat_f, lon_f
            try:
                qibla = _api_get("qibla", latitude=lat_f, longitude=lon_f)
                qibla_direction = (qibla.get("data") or {}).get("direction")
            except Exception:
                logger.warning("Qibla lookup failed for coordinates")
        except Exception as exc:
            logger.warning("Coordinate prayer lookup failed: %s", exc)
            error = t["error"]
    elif request.method == "POST" and (not city or not country or len(city) > 100 or len(country) > 100):
        error = t["invalid"]
    elif city and country:
        if len(city) > 100 or len(country) > 100:
            error = t["invalid"]
        else:
            try:
                data = _api_get(
                    "prayer-times",
                    city=city,
                    country=country,
                    method=method,
                    school=school,
                ).get("data", {})
                prayers = data.get("timings")
                if not isinstance(prayers, dict):
                    raise ValueError("Prayer API returned no timings")
                current_prayer = data.get("currentPrayer")
                next_prayer = data.get("nextPrayer")
                prohibited = data.get("prohibitedPrayerTimes", [])
                local_time, gmt_offset = data.get("currentLocalTime"), data.get("gmtOffset")
                hijri_date = (data.get("date") or {}).get("hijri")
                meta = data.get("meta") or {}
                timezone_name = meta.get("timezone", "")
                latitude, longitude = meta.get("latitude"), meta.get("longitude")
                if latitude is not None and longitude is not None:
                    try:
                        qibla = _api_get("qibla", latitude=latitude, longitude=longitude)
                        qibla_direction = (qibla.get("data") or {}).get("direction")
                    except Exception:
                        logger.warning("Qibla lookup failed for requested location")
            except Exception as exc:
                logger.warning("Prayer times lookup failed: %s", exc)
                error = t["error"]

    ticker_items = get_ticker_items()

    return render_template(
        "index.html",
        prayers=prayers,
        city=city,
        country=country,
        hijri_date=hijri_date,
        current_prayer=current_prayer,
        next_prayer=next_prayer,
        qibla_direction=qibla_direction,
        prohibited=prohibited,
        local_time=local_time,
        gmt_offset=gmt_offset,
        timezone_name=timezone_name,
        latitude=latitude,
        longitude=longitude,
        error=error,
        lang=lang,
        method=method,
        school=school,
        methods=CALCULATION_METHODS,
        t=t,
        prayer_labels=PRAYER_LABELS,
        ticker_items=ticker_items,
    )


@app.get("/health")
def health():
    return {"status": "healthy", "service": "islamic-companion-web"}


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", "5000")),
        debug=os.getenv("FLASK_DEBUG", "false").lower() == "true",
    )
