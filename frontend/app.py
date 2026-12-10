"""Flask web frontend for the Islamic Companion."""

import logging
import os

import requests
from dotenv import load_dotenv
from flask import Flask, render_template, request

load_dotenv()
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO").upper())
logger = logging.getLogger(__name__)
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000/api").rstrip("/")
# Expose the backend URL to the template for the Ramadan calendar download link.
app.config["API_BASE_URL"] = API_BASE_URL
REQUEST_TIMEOUT = (3.05, 10)

TEXT = {
    "en": {
        "eyebrow": "A moment of stillness", "default_title": "Prayer times,", "wherever": "wherever you are.",
        "intro": "Find the rhythm of your day. Enter a city and country to see today's prayer times.",
        "location": "Your location", "city": "City", "country": "Country", "submit": "Find prayer times",
        "timings": "Today's timings", "peace": "May your day be filled with peace.", "current": "Current Waqt",
        "no_current": "Between prayer times", "local_time": "Current city time", "gmt": "Current GMT",
        "next": "Next prayer", "remaining": "remaining", "hijri": "Hijri date", "qibla": "Qibla direction",
        "north": "Clockwise from true north", "prohibited": "Prohibited Salat times",
        "prohibited_note": "Approximate local windows; follow your local scholar or mosque.",
        "active": "In effect now", "remembrance": "Daily remembrance",
        "service": "Prayer times and Hijri date are provided by Aladhan.",
        "verify": "Please verify timings with your local mosque.",
        "qibla_note": "Qibla direction is an approximate bearing from true north.",
        "loading": "Finding times…", "error": "Unable to fetch prayer times right now. Please check the location and try again.",
        "invalid": "Enter a valid city and country (up to 100 characters each).", "language": "Language",
        "fajr": "Fajr", "sunrise": "Sunrise", "dhuhr": "Dhuhr", "asr": "Asr", "maghrib": "Maghrib", "isha": "Isha",
        "zawal": "Solar noon (Zawal)", "sunset": "Sunset",
    },
    "bn": {
        "eyebrow": "একটু প্রশান্তির মুহূর্ত", "default_title": "নামাজের সময়", "wherever": "যেখানেই থাকুন",
        "intro": "আপনার এলাকার আজকের নামাজের সময় জানতে শহর ও দেশের নাম লিখুন।",
        "location": "আপনার অবস্থান", "city": "শহর", "country": "দেশ", "submit": "নামাজের সময় দেখুন",
        "timings": "আজকের নামাজের সময়", "peace": "আপনার দিনটি শান্তিময় হোক।", "current": "বর্তমান ওয়াক্ত",
        "no_current": "এখন কোনো নামাজের ওয়াক্ত নয়", "local_time": "শহরের বর্তমান সময়", "gmt": "বর্তমান GMT",
        "next": "পরবর্তী নামাজ", "remaining": "বাকি", "hijri": "হিজরি তারিখ", "qibla": "কিবলার দিক",
        "north": "সত্য উত্তর থেকে ঘড়ির কাঁটার দিকে", "prohibited": "নামাজের নিষিদ্ধ সময়",
        "prohibited_note": "সময়গুলো আনুমানিক; স্থানীয় আলেম বা মসজিদের নির্দেশনা অনুসরণ করুন।",
        "active": "এখন চলছে", "remembrance": "আজকের যিকির",
        "service": "নামাজের সময় ও হিজরি তারিখ Aladhan থেকে নেওয়া হয়েছে।",
        "verify": "আপনার স্থানীয় মসজিদে সময় যাচাই করে নিন।",
        "qibla_note": "কিবলার দিক সত্য উত্তর থেকে আনুমানিক কোণ।",
        "loading": "সময় খোঁজা হচ্ছে…", "error": "এই মুহূর্তে নামাজের সময় পাওয়া যাচ্ছে না। অবস্থান যাচাই করে আবার চেষ্টা করুন।",
        "invalid": "সঠিক শহর ও দেশের নাম লিখুন (প্রতিটি সর্বোচ্চ ১০০ অক্ষর)।", "language": "ভাষা",
        "fajr": "ফজর", "sunrise": "সূর্যোদয়", "dhuhr": "যোহর", "asr": "আসর", "maghrib": "মাগরিব", "isha": "ইশা",
        "zawal": "সূর্য মধ্যগগনে (জাওয়াল)", "sunset": "সূর্যাস্ত",
    },
}
PRAYER_LABELS = {"Fajr": "fajr", "Sunrise": "sunrise", "Dhuhr": "dhuhr", "Asr": "asr", "Maghrib": "maghrib", "Isha": "isha"}


def _api_get(path, **params):
    response = requests.get(f"{API_BASE_URL}/{path}", params=params, timeout=REQUEST_TIMEOUT)
    response.raise_for_status()
    return response.json()


@app.route("/", methods=["GET", "POST"])
def home():
    lang = request.values.get("lang", "en")
    lang = lang if lang in TEXT else "en"
    t = TEXT[lang]
    prayers = None
    city = country = ""
    hijri_date = current_prayer = next_prayer = qibla_direction = None
    prohibited = []
    local_time = gmt_offset = None
    error = None

    if request.method == "POST":
        city = request.form.get("city", "").strip()
        country = request.form.get("country", "").strip()
        if not city or not country or len(city) > 100 or len(country) > 100:
            error = t["invalid"]
        else:
            try:
                data = _api_get("prayer-times", city=city, country=country).get("data", {})
                prayers = data.get("timings")
                if not isinstance(prayers, dict):
                    raise ValueError("Prayer API returned no timings")
                current_prayer = data.get("currentPrayer")
                next_prayer = data.get("nextPrayer")
                prohibited = data.get("prohibitedPrayerTimes", [])
                local_time, gmt_offset = data.get("currentLocalTime"), data.get("gmtOffset")
                hijri_date = (data.get("date") or {}).get("hijri")
                meta = data.get("meta") or {}
                latitude, longitude = meta.get("latitude"), meta.get("longitude")
                if latitude is not None and longitude is not None:
                    try:
                        qibla = _api_get("qibla", latitude=latitude, longitude=longitude)
                        qibla_direction = (qibla.get("data") or {}).get("direction")
                    except (requests.RequestException, ValueError, TypeError):
                        logger.warning("Qibla lookup failed for requested location")
            except (requests.RequestException, ValueError, TypeError, KeyError) as exc:
                logger.warning("Prayer times lookup failed: %s", exc)
                error = t["error"]

    return render_template(
        "index.html", prayers=prayers, city=city, country=country, hijri_date=hijri_date,
        current_prayer=current_prayer, next_prayer=next_prayer, qibla_direction=qibla_direction,
        prohibited=prohibited, local_time=local_time, gmt_offset=gmt_offset, error=error,
        lang=lang, t=t, prayer_labels=PRAYER_LABELS,
    )


@app.get("/health")
def health():
    return {"status": "healthy", "service": "islamic-companion-web"}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=os.getenv("FLASK_DEBUG", "false").lower() == "true")
