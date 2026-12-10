"""Download a visually designed Ramadan prayer calendar as PDF."""

import io
import re
from datetime import datetime

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from backend.prayer import _get_aladhan, _parse_clock

router = APIRouter(prefix="/api", tags=["Islamic Calendar"])

INK = colors.HexColor("#20352C")
GREEN = colors.HexColor("#236B50")
GOLD = colors.HexColor("#D8B66A")
PAPER = colors.HexColor("#FBF8F0")
MUTED = colors.HexColor("#748078")


def _display_time(value):
    """Normalize upstream 24-hour time strings to readable 12-hour times."""
    parsed = _parse_clock(value)
    return parsed.strftime("%I:%M %p").lstrip("0") if parsed else "—"


def _draw_calendar(rows, city, country, hijri_year):
    buffer = io.BytesIO()
    page_width, page_height = A4
    pdf = canvas.Canvas(buffer, pagesize=A4, pageCompression=1)
    pdf.setTitle(f"Ramadan {hijri_year} Prayer Calendar - {city}")
    pdf.setAuthor("Islamic Companion")

    margin = 15 * mm
    table_top = page_height - 67 * mm
    row_height = 8.0 * mm
    columns = [margin, margin + 18 * mm, margin + 49 * mm, margin + 84 * mm,
               margin + 114 * mm, margin + 144 * mm, margin + 174 * mm, page_width - margin]

    # Warm paper background and a clean, editorial masthead.
    pdf.setFillColor(PAPER)
    pdf.rect(0, 0, page_width, page_height, fill=1, stroke=0)
    pdf.setFillColor(GREEN)
    pdf.roundRect(margin, page_height - 54 * mm, page_width - 2 * margin, 39 * mm, 5 * mm, fill=1, stroke=0)
    pdf.setFillColor(GOLD)
    pdf.circle(page_width - margin - 12 * mm, page_height - 27 * mm, 8 * mm, fill=0, stroke=1)
    pdf.circle(page_width - margin - 12 * mm, page_height - 27 * mm, 5 * mm, fill=0, stroke=1)

    pdf.setFillColor(colors.HexColor("#EBD79F"))
    pdf.setFont("Helvetica-Bold", 8)
    pdf.drawString(margin + 8 * mm, page_height - 25 * mm, "THE HOLY MONTH · PRAYER PLANNER")
    pdf.setFillColor(colors.white)
    pdf.setFont("Helvetica-Bold", 23)
    pdf.drawString(margin + 8 * mm, page_height - 37 * mm, "Ramadan Calendar")
    pdf.setFillColor(colors.HexColor("#E5EEE7"))
    pdf.setFont("Helvetica", 9)
    pdf.drawString(margin + 8 * mm, page_height - 46 * mm, f"{city}, {country}  ·  Hijri year {hijri_year}")

    # Helpful Sehri/Iftar legend cards.
    card_y = page_height - 64 * mm
    card_w = (page_width - 2 * margin - 5 * mm) / 2
    for x, label, caption, color in (
        (margin, "SEHRI ENDS", "Fajr begins", GREEN),
        (margin + card_w + 5 * mm, "IFTAR", "At Maghrib", colors.HexColor("#B56B3D")),
    ):
        pdf.setFillColor(colors.white)
        pdf.setStrokeColor(colors.HexColor("#E7E2D6"))
        pdf.roundRect(x, card_y, card_w, 15 * mm, 3 * mm, fill=1, stroke=1)
        pdf.setFillColor(color)
        pdf.setFont("Helvetica-Bold", 8)
        pdf.drawString(x + 5 * mm, card_y + 9 * mm, label)
        pdf.setFillColor(MUTED)
        pdf.setFont("Helvetica", 8)
        pdf.drawString(x + 5 * mm, card_y + 4 * mm, caption)

    headers = ["DAY", "DATE", "WEEKDAY", "FAJR", "DHUHR", "ASR", "MAGHRIB", "ISHA"]
    header_h = 9 * mm
    pdf.setFillColor(INK)
    pdf.roundRect(margin, table_top - header_h, page_width - 2 * margin, header_h, 2 * mm, fill=1, stroke=0)
    pdf.setFillColor(colors.white)
    pdf.setFont("Helvetica-Bold", 7.2)
    for i, label in enumerate(headers):
        pdf.drawCentredString((columns[i] + columns[i + 1]) / 2, table_top - 5.8 * mm, label)

    y = table_top - header_h
    for index, row in enumerate(rows):
        bottom = y - row_height
        pdf.setFillColor(colors.white if index % 2 == 0 else colors.HexColor("#F1EEE5"))
        pdf.rect(margin, bottom, page_width - 2 * margin, row_height, fill=1, stroke=0)
        pdf.setFillColor(GREEN if index == 0 else INK)
        pdf.setFont("Helvetica-Bold" if index == 0 else "Helvetica", 8)
        values = [str(row.get("day", "")), row.get("date", "—"), row.get("weekday", "—"),
                  row.get("Fajr", "—"), row.get("Dhuhr", "—"), row.get("Asr", "—"),
                  row.get("Maghrib", "—"), row.get("Isha", "—")]
        for i, value in enumerate(values):
            pdf.drawCentredString((columns[i] + columns[i + 1]) / 2, bottom + 2.7 * mm, value[:18])
        y = bottom

    pdf.setStrokeColor(GOLD)
    pdf.setLineWidth(1)
    pdf.line(margin, 17 * mm, page_width - margin, 17 * mm)
    pdf.setFillColor(MUTED)
    pdf.setFont("Helvetica", 7.5)
    pdf.drawString(margin, 12 * mm, "Prayer times are calculated for the selected location. Please verify with your local mosque.")
    pdf.drawRightString(page_width - margin, 12 * mm, "RAMADAN  ·  ISLAMIC COMPANION")
    pdf.save()
    buffer.seek(0)
    return buffer


@router.get("/ramadan-calendar")
def ramadan_calendar(
    city: str = Query(..., min_length=1, max_length=100),
    country: str = Query(..., min_length=1, max_length=100),
    hijri_year: int = Query(..., ge=1400, le=1600),
    method: int = Query(2, ge=0, le=23),
):
    """Download a designed Ramadan calendar PDF with 12-hour prayer times."""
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

    rows = []
    for item in days:
        date_data = item.get("date") or {}
        hijri = date_data.get("hijri") or {}
        if str((hijri.get("month") or {}).get("number", "")) != "9":
            continue
        gregorian = date_data.get("gregorian") or {}
        timings = item.get("timings") or {}
        rows.append({
            "day": hijri.get("day", ""),
            "date": gregorian.get("date", "—"),
            "weekday": (gregorian.get("weekday") or {}).get("en", "—"),
            **{name: _display_time(timings.get(name, "")) for name in ("Fajr", "Dhuhr", "Asr", "Maghrib", "Isha")},
        })
    if not rows:
        raise HTTPException(status_code=502, detail="Calendar service returned no Ramadan dates")

    pdf = _draw_calendar(rows, city, country, hijri_year)
    safe_city = re.sub(r"[^a-z0-9-]+", "-", city.lower()).strip("-") or "location"
    filename = f"ramadan-{hijri_year}-{safe_city}.pdf"
    return StreamingResponse(
        pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
