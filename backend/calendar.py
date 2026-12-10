"""Downloadable Ramadan calendar endpoint."""

import csv
import io

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse

from backend.prayer import _get_aladhan

router = APIRouter(prefix="/api", tags=["Islamic Calendar"])


@router.get("/ramadan-calendar")
def ramadan_calendar(
    city: str = Query(..., min_length=1, max_length=100),
    country: str = Query(..., min_length=1, max_length=100),
    hijri_year: int = Query(..., ge=1400, le=1600),
    method: int = Query(2, ge=0, le=23),
):
    """Download the selected Hijri year's Ramadan prayer schedule as CSV."""
    city, country = city.strip(), country.strip()
    if not city or not country:
        raise HTTPException(status_code=422, detail="City and country must not be blank")

    payload = _get_aladhan(
        f"hijriCalendarByCity/{hijri_year}/9",
        params={"city": city, "country": country, "method": method},
    )
    days = payload.get("data") or []
    if not isinstance(days, list) or not days:
        raise HTTPException(status_code=502, detail="Calendar service returned no Ramadan dates")

    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["Ramadan day", "Gregorian date", "Weekday", "Fajr / Sehri ends", "Sunrise", "Dhuhr", "Asr", "Maghrib / Iftar", "Isha"])
    for item in days:
        date = item.get("date") or {}
        hijri = date.get("hijri") or {}
        if str((hijri.get("month") or {}).get("number", "")) != "9":
            continue
        timings = item.get("timings") or {}
        gregorian = date.get("gregorian") or {}
        writer.writerow([
            hijri.get("day", ""),
            gregorian.get("date", ""),
            (gregorian.get("weekday") or {}).get("en", ""),
            timings.get("Fajr", ""), timings.get("Sunrise", ""), timings.get("Dhuhr", ""),
            timings.get("Asr", ""), timings.get("Maghrib", ""), timings.get("Isha", ""),
        ])

    content = "\ufeff" + output.getvalue()
    filename = f"ramadan-{hijri_year}-{city.lower().replace(' ', '-')}.csv"
    return StreamingResponse(
        iter([content]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
