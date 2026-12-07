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
REQUEST_TIMEOUT = (3.05, 10)


def _api_get(path, **params):
    response = requests.get(f"{API_BASE_URL}/{path}", params=params, timeout=REQUEST_TIMEOUT)
    response.raise_for_status()
    return response.json()


@app.route("/", methods=["GET", "POST"])
def home():
    prayers = None
    city = country = ""
    hijri_date = current_prayer = next_prayer = qibla_direction = None
    error = None

    if request.method == "POST":
        city = request.form.get("city", "").strip()
        country = request.form.get("country", "").strip()
        if not city or not country or len(city) > 100 or len(country) > 100:
            error = "Enter a valid city and country (up to 100 characters each)."
        else:
            try:
                payload = _api_get("prayer-times", city=city, country=country)
                data = payload.get("data", {})
                prayers = data.get("timings")
                if not isinstance(prayers, dict):
                    raise ValueError("Prayer API returned no timings")
                current_prayer = data.get("currentPrayer")
                next_prayer = data.get("nextPrayer")
                hijri_date = (data.get("date") or {}).get("hijri")
                meta = data.get("meta") or {}
                latitude, longitude = meta.get("latitude"), meta.get("longitude")
                if latitude is not None and longitude is not None:
                    try:
                        qibla_payload = _api_get("qibla", latitude=latitude, longitude=longitude)
                        qibla_direction = (qibla_payload.get("data") or {}).get("direction")
                    except (requests.RequestException, ValueError):
                        # Prayer times remain useful if the optional Qibla lookup is down.
                        logger.warning("Qibla lookup failed for the requested location")
            except (requests.RequestException, ValueError, TypeError, KeyError) as exc:
                logger.warning("Prayer times lookup failed: %s", exc)
                error = "Unable to fetch prayer times right now. Please check the location and try again."

    return render_template(
        "index.html",
        prayers=prayers,
        city=city,
        country=country,
        hijri_date=hijri_date,
        current_prayer=current_prayer,
        next_prayer=next_prayer,
        qibla_direction=qibla_direction,
        error=error,
    )


@app.get("/health")
def health():
    return {"status": "healthy", "service": "islamic-companion-web"}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=os.getenv("FLASK_DEBUG", "false").lower() == "true")
