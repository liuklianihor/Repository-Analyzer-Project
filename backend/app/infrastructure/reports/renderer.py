import csv
import io
import logging
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.domain.reports import ReportData

log = logging.getLogger(__name__)

_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/TTF/DejaVuSans.ttf",
]
_FONT_BOLD_CANDIDATES = [p.replace("DejaVuSans.ttf", "DejaVuSans-Bold.ttf") for p in _FONT_CANDIDATES]


def _register_fonts() -> tuple[str, str]:
    """Кирилиця потребує TTF-шрифту. Без нього — Helvetica (українські літери не відобразяться)."""
    regular = next((p for p in _FONT_CANDIDATES if Path(p).exists()), None)
    bold = next((p for p in _FONT_BOLD_CANDIDATES if Path(p).exists()), None)
    if not regular:
        log.warning("DejaVu не знайдено — PDF буде без кирилиці. Встановіть fonts-dejavu-core.")
        return "Helvetica", "Helvetica-Bold"
    pdfmetrics.registerFont(TTFont("Report", regular))
    pdfmetrics.registerFont(TTFont("Report-Bold", bold or regular))
    return "Report", "Report-Bold"


class ReportRenderer:
    def render(self, data: ReportData, fmt: str) -> bytes:
        return self._csv(data) if fmt == "csv" else self._pdf(data)

    # ----------------------------------------------------------------- CSV
    def _csv(self, d: ReportData) -> bytes:
        buf = io.StringIO()
        w = csv.writer(buf)
        f = d.filter
        w.writerow(["Звіт Repository-Analyzer"])
        w.writerow(["Репозиторій", d.repository])
        w.writerow(["Період", f.date_from.isoformat(), f.date_to.isoformat()])
        w.writerow(["Гілка", f.branch or "усі"])
        w.writerow(["Учасник", f.contributor or "усі"])
        w.writerow(["Сформовано (UTC)", d.generated_at.strftime("%Y-%m-%d %H:%M")])
        w.writerow([])
        t = d.totals
        w.writerow(["Загальні показники"])
        w.writerow(["Коміти", "Додано рядків", "Видалено рядків", "Учасники", "Активні дні"])
        w.writerow([t.commits, t.additions, t.deletions, t.contributors, t.active_days])
        w.writerow([])
        w.writerow(["Внесок учасників"])
        w.writerow(["Учасник", "Коміти", "Частка, %", "Додано", "Видалено", "Обсяг змін (churn)"])
        for c in d.contributors:
            w.writerow([c.contributor, c.commits, c.share, c.additions, c.deletions, c.churn])
        w.writerow([])
        w.writerow([f"Активність (групування: {d.activity_group_by})"])
        w.writerow(["Період", "Коміти", "Додано", "Видалено"])
        for p in d.activity:
            w.writerow([p.period.isoformat(), p.commits, p.additions, p.deletions])
        w.writerow([])
        pr = d.pull_requests
        w.writerow(["Pull Request"])
        w.writerow(["Усього", "Злито", "Відкрито", "Закрито без злиття", "Частка злитих, %",
                    "Сер. час до злиття, год", "Медіана, год"])
        w.writerow([pr.total, pr.merged, pr.open, pr.closed_unmerged, pr.merge_rate,
                    pr.avg_hours_to_merge if pr.avg_hours_to_merge is not None else "",
                    pr.median_hours_to_merge if pr.median_hours_to_merge is not None else ""])
        w.writerow([])
        w.writerow(["Попередження"])
        w.writerow(["Код", "Рівень", "Опис"])
        for a in d.alerts:
            w.writerow([a.code, a.severity, a.message])
        return buf.getvalue().encode("utf-8-sig")  # BOM, щоб Excel коректно відкрив кирилицю

    # ----------------------------------------------------------------- PDF
    def _pdf(self, d: ReportData) -> bytes:
        font, bold = _register_fonts()
        base = getSampleStyleSheet()
        body = ParagraphStyle("body", parent=base["Normal"], fontName=font, fontSize=9.5, leading=13)
        h1 = ParagraphStyle("h1", parent=body, fontName=bold, fontSize=18, leading=22, spaceAfter=6)
        h2 = ParagraphStyle("h2", parent=body, fontName=bold, fontSize=12, leading=16, spaceBefore=12, spaceAfter=4)

        def table(rows, widths=None):
            t = Table(rows, colWidths=widths, repeatRows=1)
            t.setStyle(TableStyle([
                ("FONTNAME", (0, 0), (-1, -1), font), ("FONTNAME", (0, 0), (-1, 0), bold),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E1F5EE")),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#B4B2A9")),
                ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]))
            return t

        f, t, pr = d.filter, d.totals, d.pull_requests
        story = [
            Paragraph("Звіт Repository-Analyzer", h1),
            Paragraph(escape(d.repository), body),
            Paragraph(
                f"Період: {f.date_from} — {f.date_to} · Гілка: {escape(f.branch or 'усі')} · "
                f"Учасник: {escape(f.contributor or 'усі')}", body),
            Paragraph(f"Сформовано (UTC): {d.generated_at:%Y-%m-%d %H:%M}", body),
            Paragraph("Загальні показники", h2),
            table([["Коміти", "Додано", "Видалено", "Учасники", "Активні дні"],
                   [t.commits, t.additions, t.deletions, t.contributors, t.active_days]]),
            Paragraph("Внесок учасників", h2),
            table([["Учасник", "Коміти", "Частка, %", "Додано", "Видалено", "Churn"]]
                  + [[c.contributor, c.commits, c.share, c.additions, c.deletions, c.churn] for c in d.contributors]
                  or [["—"]], [60 * mm, 20 * mm, 24 * mm, 24 * mm, 24 * mm, 24 * mm]),
            Paragraph("Pull Request", h2),
            table([["Усього", "Злито", "Відкрито", "Закрито", "Злитих, %", "Сер. год до злиття"],
                   [pr.total, pr.merged, pr.open, pr.closed_unmerged, pr.merge_rate,
                    pr.avg_hours_to_merge if pr.avg_hours_to_merge is not None else "—"]]),
            Paragraph("Попередження", h2),
        ]
        story += [Paragraph(f"• [{a.severity}] {escape(a.message)}", body) for a in d.alerts] or [
            Paragraph("Проблем не виявлено.", body)
        ]
        story += [
            Paragraph(f"Активність (групування: {d.activity_group_by})", h2),
            table([["Період", "Коміти", "Додано", "Видалено"]]
                  + [[p.period.isoformat(), p.commits, p.additions, p.deletions] for p in d.activity]),
        ]
        out = io.BytesIO()
        SimpleDocTemplate(out, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                          topMargin=16 * mm, bottomMargin=16 * mm, title="Repository-Analyzer report").build(story)
        return out.getvalue()
