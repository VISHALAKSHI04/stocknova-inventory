import io

from django.http import HttpResponse


def _slug(report):
    return report["title"].lower().replace(" ", "_")


def export_excel(report):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = report["title"][:30]
    ws.append([f"StockNova — {report['title']}"])
    ws.append([report["subtitle"]])
    ws.append([])
    ws.append(report["headers"])
    header_row = ws.max_row
    for cell in ws[header_row]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1A1712")
        cell.alignment = Alignment(horizontal="center")
    ws["A1"].font = Font(bold=True, size=14)
    for row in report["rows"]:
        ws.append([float(c) if hasattr(c, "quantize") else c for c in row])
    ws.append([])
    for label, value in report["totals"]:
        ws.append([label, float(value) if hasattr(value, "quantize") else value])
        ws.cell(row=ws.max_row, column=1).font = Font(bold=True)
    for idx in range(1, len(report["headers"]) + 1):
        letter = get_column_letter(idx)
        width = max((len(str(c.value)) for c in ws[letter] if c.value is not None and c.row >= header_row), default=10)
        ws.column_dimensions[letter].width = min(max(width + 3, 12), 42)
    buf = io.BytesIO()
    wb.save(buf)
    resp = HttpResponse(
        buf.getvalue(), content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    resp["Content-Disposition"] = f'attachment; filename="{_slug(report)}.xlsx"'
    return resp


def export_pdf(report):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    def txt(value):  # the built-in PDF font has no rupee sign
        return str(value).replace("₹", "Rs.")

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=24, rightMargin=24, topMargin=24, bottomMargin=24)
    styles = getSampleStyleSheet()
    story = [Paragraph(f"StockNova - {txt(report['title'])}", styles["Title"]),
             Paragraph(txt(report["subtitle"]), styles["Normal"]), Spacer(1, 12)]
    data = [[txt(h) for h in report["headers"]]] + [[txt(c) for c in row] for row in report["rows"]]
    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a1712")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#e6c98a")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7f3ea")]),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#d9ccb0")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story += [table, Spacer(1, 12)]
    for label, value in report["totals"]:
        story.append(Paragraph(f"<b>{txt(label)}:</b> {txt(value)}", styles["Normal"]))
    doc.build(story)
    resp = HttpResponse(buf.getvalue(), content_type="application/pdf")
    resp["Content-Disposition"] = f'attachment; filename="{_slug(report)}.pdf"'
    return resp
