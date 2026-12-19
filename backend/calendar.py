"""Download a visually designed Ramadan prayer calendar as PDF."""

import io
import re

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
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


def _safe_pdf_text(value):
    """Keep built-in PDF fonts safe for non-Latin city names."""
    return str(value).encode("latin-1", "replace").decode("latin-1")


def _draw_calendar(rows, city, country, hijri_year):
    """Render a landscape A4 calendar, splitting long months across pages."""
    buffer = io.BytesIO()
    page_width, page_height = landscape(A4)
    pdf = canvas.Canvas(buffer, pagesize=(page_width, page_height), pageCompression=1)
    pdf.setTitle(_safe_pdf_text(f"Ramadan {hijri_year} Prayer Calendar - {city}"))
    pdf.setAuthor("Islamic Companion")

    margin = 13 * mm
    table_top = page_height - 49 * mm
    header_h = 8 * mm
    row_height = 7.0 * mm
    available_rows = int((table_top - header_h - 21 * mm) // row_height)
    # Deliberately use two pages for a readable, print-friendly layout.
    page_capacity = max(1, min(16, available_rows))
    table_width = page_width - 2 * margin
    widths = [15, 29, 34, 30, 30, 30, 34, 30]
    scale = table_width / sum(widths)
    boundaries = [margin]
    for width in widths:
        boundaries.append(boundaries[-1] + width * scale)

    page_rows = [rows[i:i + page_capacity] for i in range(0, len(rows), page_capacity)]
    for page_index, page_data in enumerate(page_rows, start=1):
        pdf.setFillColor(PAPER)
        pdf.rect(0, 0, page_width, page_height, fill=1, stroke=0)

        pdf.setFillColor(GREEN)
        pdf.roundRect(margin, page_height - 40 * mm, table_width, 32 * mm, 4 * mm, fill=1, stroke=0)
        pdf.setFillColor(GOLD)
        pdf.circle(page_width - margin - 12 * mm, page_height - 24 * mm, 7 * mm, fill=0, stroke=1)
        pdf.circle(page_width - margin - 12 * mm, page_height - 24 * mm, 4 * mm, fill=0, stroke=1)

        pdf.setFillColor(colors.HexColor("#EBD79F"))
        pdf.setFont("Helvetica-Bold", 8)
        pdf.drawString(margin + 7 * mm, page_height - 18 * mm, "THE HOLY MONTH  /  PRAYER PLANNER")
        pdf.setFillColor(colors.white)
        pdf.setFont("Helvetica-Bold", 20)
        pdf.drawString(margin + 7 * mm, page_height - 28 * mm, "Ramadan Calendar")
        pdf.setFillColor(colors.HexColor("#E5EEE7"))
        pdf.setFont("Helvetica", 8.5)
        pdf.drawString(margin + 7 * mm, page_height - 35 * mm,
                       _safe_pdf_text(f"{city}, {country}  ·  Hijri year {hijri_year}"))

        # Sehri and iftar pointers are shown as a compact legend on each page.
        legend_y = page_height - 47 * mm
        pdf.setFillColor(GREEN)
        pdf.setFont("Helvetica-Bold", 8)
        pdf.drawString(margin, legend_y, "SEHRI ENDS: Fajr begins")
        pdf.setFillColor(colors.HexColor("#B56B3D"))
        pdf.drawString(margin + 76 * mm, legend_y, "IFTAR: At Maghrib")
        pdf.setFillColor(MUTED)
        pdf.setFont("Helvetica", 7.5)
        pdf.drawRightString(page_width - margin, legend_y,
                            f"DAYS {page_data[0]['day']}–{page_data[-1]['day']}")

        headers = ["DAY", "DATE", "WEEKDAY", "FAJR", "DHUHR", "ASR", "MAGHRIB", "ISHA"]
        pdf.setFillColor(INK)
        pdf.roundRect(margin, table_top - header_h, table_width, header_h, 1.8 * mm, fill=1, stroke=0)
        pdf.setFillColor(colors.white)
        pdf.setFont("Helvetica-Bold", 7.3)
        for col_index, label in enumerate(headers):
            center = (boundaries[col_index] + boundaries[col_index + 1]) / 2
            pdf.drawCentredString(center, table_top - 5.2 * mm, label)

        y = table_top - header_h
        for row_index, row in enumerate(page_data):
            bottom = y - row_height
            pdf.setFillColor(colors.white if row_index % 2 == 0 else colors.HexColor("#F1EEE5"))
            pdf.rect(margin, bottom, table_width, row_height, fill=1, stroke=0)
            pdf.setFillColor(GREEN if row.get("day") == "1" else INK)
            pdf.setFont("Helvetica-Bold" if row.get("day") == "1" else "Helvetica", 8)
            values = [str(row.get("day", "")), row.get("date", "—"), row.get("weekday", "—"),
                      row.get("Fajr", "—"), row.get("Dhuhr", "—"), row.get("Asr", "—"),
                      row.get("Maghrib", "—"), row.get("Isha", "—")]
            for col_index, value in enumerate(values):
                center = (boundaries[col_index] + boundaries[col_index + 1]) / 2
                pdf.drawCentredString(center, bottom + 2.4 * mm, _safe_pdf_text(value[:20]))
            y = bottom

        pdf.setStrokeColor(GOLD)
        pdf.setLineWidth(1)
        pdf.line(margin, 14 * mm, page_width - margin, 14 * mm)
        pdf.setFillColor(MUTED)
        pdf.setFont("Helvetica", 7)
        pdf.drawString(margin, 9 * mm,
                       "Times are calculated for the selected location. Please verify with your local mosque.")
        pdf.drawRightString(page_width - margin, 9 * mm,
                            f"RAMADAN  ·  {page_index}/{len(page_rows)}")
        pdf.showPage()

    pdf.save()
    buffer.seek(0)
    return buffer


@router.get("/ramadan-calendar")
def ramadan_calendar(
    city: str = Query(..., min_length=1, max_length=100),
    country: str = Query(..., min_length=1, max_length=100),
    hijri_year: int = Query(..., ge=1400, le=1600),
    method: int = Query(2, ge=0, le=23),
    school: int = Query(0, ge=0, le=1),
):
    """Download a designed Ramadan calendar PDF with 12-hour prayer times."""
    city, country = city.strip(), country.strip()
    if not city or not country:
        raise HTTPException(status_code=422, detail="City and country must not be blank")

    payload = _get_aladhan(
        f"hijriCalendarByCity/{hijri_year}/9",
        params={"city": city, "country": country, "method": method, "school": school},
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
            "day": str(hijri.get("day", "")),
            "date": gregorian.get("date", "—"),
            "weekday": (gregorian.get("weekday") or {}).get("en", "—"),
            **{name: _display_time(timings.get(name, ""))
               for name in ("Fajr", "Dhuhr", "Asr", "Maghrib", "Isha")},
        })
    if not rows:
        raise HTTPException(status_code=502, detail="Calendar service returned no Ramadan dates")

    rows.sort(key=lambda row: int(row["day"]) if row["day"].isdigit() else 0)
    pdf = _draw_calendar(rows, city, country, hijri_year)
    safe_city = re.sub(r"[^a-z0-9-]+", "-", city.lower()).strip("-") or "location"
    filename = f"ramadan-{hijri_year}-{safe_city}.pdf"
    return StreamingResponse(
        pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
