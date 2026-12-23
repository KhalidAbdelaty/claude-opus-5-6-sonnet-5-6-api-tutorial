"""Build original.pdf and revised.pdf for a fictional retailer.

Every value is synthetic. Charts are embedded as PNG images, so nothing drawn
inside them reaches the PDF text layer. Run: python build_reports.py
"""

import copy
import io
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
matplotlib.rcParams["font.family"] = "DejaVu Sans"
import matplotlib.pyplot as plt
from matplotlib import font_manager
from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, Table, TableStyle

OUT = Path(__file__).parent / "fixture"
WIDTH, HEIGHT = letter
MARGIN = 54
BODY_WIDTH = WIDTH - 2 * MARGIN

NAVY = "#1F3A5F"
ORANGE = "#D9822B"
SLATE = "#5B6B7F"
TEAL = "#2A8C82"
LIGHT = "#EEF2F6"

for name, weight in (("Body", "normal"), ("Body-Bold", "bold")):
    font_path = font_manager.findfont(
        font_manager.FontProperties(family="DejaVu Sans", weight=weight))
    pdfmetrics.registerFont(TTFont(name, font_path))
pdfmetrics.registerFontFamily("Body", normal="Body", bold="Body-Bold",
                              italic="Body", boldItalic="Body-Bold")

BODY = ParagraphStyle("body", fontName="Body", fontSize=9.5, leading=14.5,
                      textColor=colors.HexColor("#22303F"))
NOTE = ParagraphStyle("note", parent=BODY, fontSize=8, leading=11.5,
                      textColor=colors.HexColor(SLATE))
CELL = ParagraphStyle("cell", parent=BODY, fontSize=8.8, leading=11.5)
CELL_R = ParagraphStyle("cell_r", parent=CELL, alignment=TA_RIGHT)
HEAD = ParagraphStyle("head", parent=CELL, fontName="Body-Bold",
                      textColor=colors.white)
HEAD_R = ParagraphStyle("head_r", parent=HEAD, alignment=TA_RIGHT)

ORIGINAL = {
    "prepared": "Prepared December 4, 2026",
    "gross_margin": "41.8%",
    "summary_profit": "$546K",
    "region_heading": "Revenue by Region",
    "region_bar_color": NAVY,
    "return_rates": {"Northeast": "5.2%", "Southeast": "6.1%",
                     "Midwest": "4.7%", "Mountain": "7.9%", "West": "5.8%"},
    "west_footnote": True,
    "swap_channel_series": False,
    "conversion_target": 3.2,
    "freight": "286",
    "savings_date": "Q2 2027",
    "decision_box_first": True,
}

REVISIONS = {
    "prepared": "Prepared 4 December 2026",
    "gross_margin": "40.8%",
    "summary_profit": "$596K",
    "region_heading": "Regional Revenue",
    "region_bar_color": TEAL,
    "return_rates": {"Northeast": "5.2%", "Southeast": "6.1%",
                     "Midwest": "7.9%", "Mountain": "4.7%", "West": "5.8%"},
    "west_footnote": False,
    "swap_channel_series": True,
    "conversion_target": 3.0,
    "freight": "268",
    "savings_date": "Q1 2027",
    "decision_box_first": False,
}


def save_chart(fig):
    """Return a chart as an in-memory PNG with no embedded metadata."""
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=200, metadata={"Software": None})
    plt.close(fig)
    buffer.seek(0)
    return ImageReader(buffer)


def style_axes(ax, title, ylabel):
    ax.set_title(title, loc="left", fontsize=12, fontweight="bold",
                 color="#22303F", pad=10)
    ax.set_ylabel(ylabel, fontsize=10)
    ax.tick_params(labelsize=10)
    ax.grid(axis="y", color="#D5DCE4", linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def customer_chart():
    fig, ax = plt.subplots(figsize=(7, 3.1), layout="constrained")
    months = ["Jun", "Jul", "Aug", "Sep", "Oct", "Nov"]
    ax.bar(months, [38, 40, 41, 43, 44, 46], color=NAVY, label="Returning")
    ax.bar(months, [21, 20, 22, 21, 23, 24], bottom=[38, 40, 41, 43, 44, 46],
           color=ORANGE, label="New")
    style_axes(ax, "Active customers by month", "Thousands")
    ax.set_ylim(0, 85)
    ax.legend(fontsize=10, frameon=False, ncols=2, loc="upper left")
    return save_chart(fig)


def region_chart(bar_color):
    fig, ax = plt.subplots(figsize=(7, 3.0), layout="constrained")
    ax.bar(["Northeast", "Southeast", "Midwest", "Mountain", "West"],
           [1842, 1376, 1158, 684, 1690], color=bar_color, width=0.62)
    style_axes(ax, "November net revenue", "$ thousands")
    ax.set_ylim(0, 2000)
    return save_chart(fig)


def channel_chart(swapped):
    stores = [3.62, 3.55, 3.41, 3.28, 3.17, 3.12]
    online = [2.48, 2.66, 2.95, 3.21, 3.34, 3.63]
    if swapped:
        stores, online = online, stores
    fig, ax = plt.subplots(figsize=(7, 3.1), layout="constrained")
    months = ["Jun", "Jul", "Aug", "Sep", "Oct", "Nov"]
    ax.plot(months, stores, color=NAVY, marker="o", linewidth=2.4, label="Stores")
    ax.plot(months, online, color=ORANGE, marker="s", linewidth=2.4, label="Online")
    style_axes(ax, "Net revenue by channel", "$ millions")
    ax.set_ylim(2.0, 4.0)
    ax.legend(fontsize=10, frameon=False, ncols=2, loc="lower center")
    return save_chart(fig)


def conversion_chart(target):
    fig, ax = plt.subplots(figsize=(7, 2.9), layout="constrained")
    weeks = ["Oct 5", "Oct 12", "Oct 19", "Oct 26", "Nov 2", "Nov 9", "Nov 16", "Nov 23"]
    ax.plot(weeks, [2.90, 2.93, 2.91, 2.94, 2.96, 2.98, 3.02, 3.05],
            color=NAVY, marker="o", linewidth=2.4, label="Weekly conversion")
    ax.axhline(target, color="#B23A48", linestyle="--", linewidth=2, label="Target")
    style_axes(ax, "Online conversion rate", "Percent")
    ax.set_ylim(2.6, 3.6)
    ax.set_yticks([2.6, 2.8, 3.0, 3.2, 3.4, 3.6])
    ax.legend(fontsize=10, frameon=False, ncols=2, loc="upper left")
    return save_chart(fig)


def service_chart():
    fig, ax = plt.subplots(figsize=(7, 2.9), layout="constrained")
    ax.barh(["Checkout", "Fitting room", "Repairs", "Click and collect"],
            [3.4, 5.1, 12.6, 6.2], color=NAVY, height=0.55)
    style_axes(ax, "Average wait by service point", "")
    ax.grid(axis="x", color="#D5DCE4", linewidth=0.8)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Minutes", fontsize=10)
    ax.set_xlim(0, 15)
    return save_chart(fig)


class Report:
    """Fixed-position drawing helpers, so one edit never reflows a page."""

    def __init__(self, target, content):
        self.pdf = canvas.Canvas(target, pagesize=letter, invariant=1)
        self.content = content
        self.page = 0

    def start_page(self):
        self.page += 1
        self.pdf.setFont("Body", 8)
        self.pdf.setFillColor(colors.HexColor(SLATE))
        self.pdf.drawString(MARGIN, HEIGHT - 36, "Fernhollow Supply Co.")
        self.pdf.drawRightString(WIDTH - MARGIN, HEIGHT - 36,
                                 "Monthly Performance Report, November 2026")
        self.pdf.setStrokeColor(colors.HexColor("#C9D2DC"))
        self.pdf.line(MARGIN, HEIGHT - 43, WIDTH - MARGIN, HEIGHT - 43)
        self.pdf.drawCentredString(WIDTH / 2, 30, f"Page {self.page} of 6")

    def heading(self, text, top, size=15):
        self.pdf.setFillColor(colors.HexColor(NAVY))
        self.pdf.setFont("Body-Bold", size)
        self.pdf.drawString(MARGIN, HEIGHT - top, text)

    def text(self, value, top, style=BODY, left=MARGIN, width=BODY_WIDTH):
        block = Paragraph(value, style)
        _, height = block.wrap(width, 400)
        block.drawOn(self.pdf, left, HEIGHT - top - height)

    def image(self, chart, top, height):
        self.pdf.drawImage(chart, MARGIN, HEIGHT - top - height,
                           width=BODY_WIDTH, height=height,
                           preserveAspectRatio=True, anchor="nw")

    def table(self, rows, top, widths, total_row=False):
        body = []
        for r, row in enumerate(rows):
            styles = (HEAD, HEAD_R) if r == 0 else (CELL, CELL_R)
            bold = total_row and r == len(rows) - 1
            body.append([
                Paragraph(f"<b>{v}</b>" if bold else v, styles[0 if c == 0 else 1])
                for c, v in enumerate(row)])
        grid = Table(body, colWidths=widths)
        rules = [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(NAVY)),
                 ("LINEBELOW", (0, 1), (-1, -1), 0.5, colors.HexColor("#D5DCE4")),
                 ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                 ("TOPPADDING", (0, 0), (-1, -1), 5),
                 ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]
        if total_row:
            rules.append(("BACKGROUND", (0, -1), (-1, -1), colors.HexColor(LIGHT)))
        grid.setStyle(TableStyle(rules))
        _, height = grid.wrap(BODY_WIDTH, 400)
        grid.drawOn(self.pdf, MARGIN, HEIGHT - top - height)

    def callout(self, value, top, height=44):
        self.pdf.setFillColor(colors.HexColor("#FFF4E2"))
        self.pdf.setStrokeColor(colors.HexColor(ORANGE))
        self.pdf.roundRect(MARGIN, HEIGHT - top - height, BODY_WIDTH, height, 5,
                           fill=1, stroke=1)
        self.text(value, top + 8, left=MARGIN + 12, width=BODY_WIDTH - 24)

    def summary_page(self):
        c = self.content
        self.start_page()
        self.heading("Monthly Performance Report", 84, size=20)
        self.text("November 2026", 94, NOTE)
        self.text(c["prepared"], 107, NOTE)
        self.heading("Executive Summary", 152)
        self.text(
            "Fernhollow closed November with net revenue of $6.75M, up 3.7% from "
            f"October. Operating profit was {c['summary_profit']}, helped by a stronger "
            "online month and steady store payroll. Online sales passed store sales in "
            "October and stayed ahead in November.", 164)
        self.text(
            "Two items need attention before the quarter closes. Inventory days remain "
            "above target, and online conversion is still short of its goal even though "
            "traffic grew. Both are covered in the sections that follow.", 234)
        self.heading("KPI Scorecard", 312)
        self.table([
            ["Metric", "November", "October", "Target", "Status"],
            ["Net revenue", "$6.75M", "$6.51M", "$6.60M", "On target"],
            ["Gross margin", c["gross_margin"], "41.5%", "41.0%", "On target"],
            ["Average order value", "$85.17", "$84.02", "$84.00", "On target"],
            ["Online conversion", "3.0%", "2.9%", "3.2%", "Below target"],
            ["Inventory days", "47", "49", "45", "Above target"],
            ["Net promoter score", "58", "57", "60", "Below target"],
        ], 324, [152, 88, 88, 88, 88])
        self.text("Net revenue is reported after returns and discounts. Targets were set in "
                  "the fiscal 2026 plan and have not been restated.", 505, NOTE)
        self.pdf.showPage()

    def customer_page(self):
        self.start_page()
        self.heading("Customers and Loyalty", 78)
        self.text(
            "Active customers reached 70 thousand in November. Returning customers made up "
            "about two thirds of the base, which matches the pattern seen since summer.", 90)
        self.image(customer_chart(), 134, 223)
        self.table([
            ["Segment", "Customers", "Orders", "Repeat rate"],
            ["Loyalty Gold", "8,140", "17,905", "71%"],
            ["Loyalty Standard", "24,310", "31,480", "48%"],
            ["Non-member, returning", "13,620", "15,865", "33%"],
            ["New", "23,930", "14,000", "n/a"],
        ], 376, [198, 102, 102, 102])
        self.text(
            "New customers have no repeat rate because the measure needs at least one earlier "
            "purchase. Some new accounts registered without ordering, so the segment shows "
            "fewer orders than customers.", 512)
        self.pdf.showPage()

    def region_page(self):
        c = self.content
        rates = c["return_rates"]
        west = "West*" if c["west_footnote"] else "West"
        self.start_page()
        self.heading(c["region_heading"], 78)
        self.text(
            "All five regions are shown below in thousands of dollars. The Midwest was the "
            "only region to decline, after two stores closed for flooring work in the first "
            "week of the month.", 90)
        self.image(region_chart(c["region_bar_color"]), 148, 216)
        self.table([
            ["Region", "Net revenue", "Change", "Orders", "Return rate"],
            ["Northeast", "1,842", "+3.1%", "21,460", rates["Northeast"]],
            ["Southeast", "1,376", "+1.8%", "16,905", rates["Southeast"]],
            ["Midwest", "1,158", "-0.9%", "14,220", rates["Midwest"]],
            ["Mountain", "684", "+6.4%", "7,935", rates["Mountain"]],
            [west, "1,690", "+8.2%", "18,730", rates["West"]],
            ["Total", "6,750", "+3.7%", "79,250", "5.7%"],
        ], 382, [128, 94, 94, 94, 94], total_row=True)
        self.text("Change compares November with October. Return rate is returned orders "
                  "divided by all orders.", 564, NOTE)
        if c["west_footnote"]:
            self.text("* West includes a one-time wholesale order of $310K that is not "
                      "expected to repeat in December.", 588, NOTE)
        self.pdf.showPage()

    def channel_page(self):
        c = self.content
        self.start_page()
        self.heading("Channel Trends", 78)
        self.text(
            "The first chart tracks net revenue for stores and online since June. The second "
            "compares weekly online conversion with the company target.", 90)
        self.image(channel_chart(c["swap_channel_series"]), 134, 223)
        self.image(conversion_chart(c["conversion_target"]), 378, 209)
        self.text(
            "Product pages for tents and cookware were rebuilt in late October. The web team "
            "will report on the effect of those pages in the December edition.", 606)
        self.pdf.showPage()

    def store_page(self):
        self.start_page()
        self.heading("Store Operations", 78)
        self.text(
            "Store service levels were steady. Repairs remain the longest wait because most "
            "locations have a single technician on shift.", 90)
        self.image(service_chart(), 134, 209)
        self.table([
            ["Store format", "Stores", "Sales per sq ft", "Staff turnover", "Share"],
            ["Flagship", "6", "$41", "2.1%", "38.4%"],
            ["Standard", "31", "$29", "2.8%", "52.9%"],
            ["Outlet", "9", "$22", "3.6%", "8.8%"],
        ], 364, [144, 76, 100, 100, 84])
        self.text("Shares are rounded and add up to 100.1%.", 472, NOTE)
        self.text(
            "The Boise store opened on November 12 and is left out of the turnover figures "
            "until it completes a full month. No other store changes were recorded.", 494)
        self.pdf.showPage()

    def cost_page(self):
        c = self.content
        self.start_page()
        self.heading("Operating Costs", 78)
        self.text("Costs are shown in thousands of dollars.", 90)
        self.table([
            ["Category", "November", "October", "Budget"],
            ["Payroll", "968", "955", "960"],
            ["Rent", "412", "412", "412"],
            ["Marketing", "365", "352", "370"],
            ["Freight", c["freight"], "271", "265"],
            ["Technology", "148", "146", "150"],
            ["Other", "97", "101", "100"],
            ["Total operating costs", "2,276", "2,237", "2,257"],
        ], 112, [192, 104, 104, 104], total_row=True)
        self.text("Gross profit of $2,822K less operating costs of $2,276K gives an operating "
                  "profit of $546K.", 316)
        box = ("<b>Decision needed:</b> approve the Reno carrier contract by "
               "December 18, 2026, so the new rates apply to January shipments.")
        shift = 60 if c["decision_box_first"] else 0
        if c["decision_box_first"]:
            self.callout(box, 354)
        self.heading("Outlook", 372 + shift)
        self.text(
            "December net revenue is forecast between $7.4M and $7.8M. The Reno carrier "
            f"contract should cut freight costs by $35K a month by the end of {c['savings_date']}. "
            "The plan assumes no further store closures.", 384 + shift)
        self.heading("Closing Summary", 460 + shift)
        self.text(
            "November was a solid month for revenue, with online growth making up for softer "
            "store sales. The team will focus on conversion, inventory days, and freight in "
            "December, and will report progress in the next edition.", 472 + shift)
        if not c["decision_box_first"]:
            self.callout(box, 538)
        self.pdf.showPage()

    def build(self):
        self.summary_page()
        self.customer_page()
        self.region_page()
        self.channel_page()
        self.store_page()
        self.cost_page()
        self.pdf.save()


def write_pdf(content, path):
    """Render a report, then rewrite it without document metadata."""
    buffer = io.BytesIO()
    Report(buffer, content).build()
    buffer.seek(0)
    writer = PdfWriter()
    for page in PdfReader(buffer).pages:
        writer.add_page(page)
    writer.metadata = None
    with path.open("wb") as handle:
        writer.write(handle)


def main():
    OUT.mkdir(exist_ok=True)
    revised = copy.deepcopy(ORIGINAL)
    revised.update(REVISIONS)
    write_pdf(ORIGINAL, OUT / "original.pdf")
    write_pdf(revised, OUT / "revised.pdf")
    print("Wrote fixture/original.pdf and fixture/revised.pdf")


if __name__ == "__main__":
    main()
