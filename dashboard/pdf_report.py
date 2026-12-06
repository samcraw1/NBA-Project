"""Build a one-day PDF report of the 20+ points predictions.

build_day_pdf(night, day) takes the rows for ONE game date (a pandas DataFrame shaped like the dashboard's
`df`) and returns the PDF as bytes, ready for st.download_button.
"""
import unicodedata

import pandas as pd
from fpdf import FPDF

GREEN, RED, GREY = (214, 240, 220), (248, 215, 215), (235, 235, 235)


def ascii_text(text):
    # fpdf2's built-in fonts only know Latin-1, so "Dončić" would crash. Fold accents: "Doncic".
    return unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode()


def result_text(row):
    if pd.isna(row["graded_at"]):
        return "pending"
    if not row["played"]:
        return "DNP"
    return "True" if row["correct"] else "False"


def build_day_pdf(night, day):
    night = night.sort_values("p20", ascending=False)
    graded = night[night["graded_at"].notna() & night["played"].fillna(False).astype(bool)]
    hits = int(graded["correct"].fillna(False).astype(bool).sum())
    late = int((~night["locked_before_tipoff"]).sum())

    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 9, f"20+ points predictions: {day}", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    pdf.multi_cell(
        0, 4.5,
        f"Model {ascii_text(night['model_version'].iloc[0])}. Each prediction is stored before the game from the "
        "player's previous 5 games. Pick = 20+ when the chance is 50% or more. True = the pick was right, "
        "False = wrong, DNP = did not play (not counted).",
        new_x="LMARGIN", new_y="NEXT",
    )
    pdf.ln(2)

    summary = [
        f"Players predicted: {len(night)}",
        f"Picked 20+: {int(night['predicted_20_plus'].sum())}",
        f"Locked before tip-off: {len(night) - late} of {len(night)}",
        f"Correct: {hits} of {len(graded)}" + (f" ({hits / len(graded):.0%})" if len(graded) else " (not graded yet)"),
    ]
    pdf.set_font("Helvetica", "B", 10)
    for line in summary:
        pdf.cell(0, 5.5, line, new_x="LMARGIN", new_y="NEXT")
    if late:
        pdf.set_font("Helvetica", "I", 9)
        pdf.set_text_color(160, 60, 0)
        pdf.multi_cell(0, 4.5, f"{late} predictions were stored after their game had started (marked LATE). "
                               "They only use earlier games, but were not locked in time.",
                       new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(0, 0, 0)
    pdf.ln(3)

    columns = [("Player", 52), ("Tm", 12), ("Vs", 12), ("L5 pts", 16), ("P(20+)", 17),
               ("Pick", 17), ("Lock", 14), ("Actual", 15), ("Result", 20)]

    def header():
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_fill_color(*GREY)
        for name, width in columns:
            pdf.cell(width, 6, name, border=1, fill=True)
        pdf.ln()

    header()
    pdf.set_font("Helvetica", "", 9)
    for _, r in night.iterrows():
        if pdf.get_y() > 275:               # new page: repeat the header
            pdf.add_page()
            header()
            pdf.set_font("Helvetica", "", 9)
        result = result_text(r)
        fill = GREEN if result == "True" else RED if result == "False" else None
        cells = [
            ascii_text(r["player"]), r["team"], r["opp"], f"{r['prior_5_avg_pts']:.1f}", f"{r['p20']:.0%}",
            "20+" if r["predicted_20_plus"] else "under", "ok" if r["locked_before_tipoff"] else "LATE",
            "-" if pd.isna(r["actual_pts"]) else str(int(r["actual_pts"])), result,
        ]
        for (name, width), text in zip(columns, cells):
            if fill and name == "Result":
                pdf.set_fill_color(*fill)
            pdf.cell(width, 5.5, text, border=1, fill=bool(fill and name == "Result"))
        pdf.ln()

    return bytes(pdf.output())
