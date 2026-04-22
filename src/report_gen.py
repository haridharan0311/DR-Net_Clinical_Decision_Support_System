"""
report_gen.py — Hospital-grade PDF report generator for DR-Net CDSS.
Uses fpdf2 (pip install fpdf2). Produces a 3-page A4 report.

Page 1 : Patient & Clinical Summary  (demographics, diagnosis badge, grade bars)
Page 2 : XAI Findings               (biomarker table, differential diagnosis)
Page 3 : Visual Evidence            (2×2 image grid)
"""

from fpdf import FPDF
import os

# ─── COLOUR PALETTE ──────────────────────────────────────────────────────────
C_NAVY       = (10,  45,  90)
C_TEAL       = (0,  110, 120)
C_WHITE      = (255, 255, 255)

def _clean(text):
    """Sanitize text for standard PDF fonts (Latin-1)."""
    if not text: return ""
    # Map common non-ASCII characters to ASCII then strip the rest
    return str(text).replace("\u2014", "-").replace("\u25c4", "<<").encode("ascii", "ignore").decode("ascii")

C_LIGHT_BG   = (245, 248, 252)
C_LIGHTER_BG = (250, 252, 255)
C_DARK_TXT   = (30,  30,  30)
C_MED_TXT    = (90,  90,  90)
C_LIGHT_TXT  = (160, 160, 160)
C_BORDER     = (200, 210, 220)

# Grade-specific colours (RGB tuples)
GRADE_BADGE_RGB = {
    0: (0,   140,  0),
    1: (52,  152, 219),
    2: (204, 102,   0),
    3: (180,  40,  20),
    4: (120,  20,  10),
}
GRADE_BAR_RGB = {
    0: (0,   180,   0),
    1: (52,  152, 219),
    2: (230, 120,  10),
    3: (210,  50,  30),
    4: (150,  20,  10),
}
DR_LABELS     = ["No DR", "Mild DR", "Moderate DR", "Severe DR", "Proliferative DR"]
DR_RISK       = ["Healthy", "Low Risk", "Moderate Risk", "High Risk", "Critical"]

# ─── FPDF SUBCLASS ────────────────────────────────────────────────────────────
class MedicalPDF(FPDF):
    """Customised FPDF with persistent header/footer and shared design helpers."""

    def __init__(self):
        super().__init__()
        self.set_margins(15, 15, 15)
        self.set_auto_page_break(auto=True, margin=22)

    def cell(self, w, h=0, txt="", border=0, ln=0, align="", fill=False, link="", **kwargs):
        """Override to sanitize text automatically."""
        return super().cell(w, h, _clean(txt), border, ln, align, fill, link, **kwargs)

    def multi_cell(self, w, h=0, txt="", border=0, align="J", fill=False, **kwargs):
        """Override to sanitize text automatically."""
        return super().multi_cell(w, h, _clean(txt), border, align, fill, **kwargs)

    # ── Page decorations ─────────────────────────────────────────────────────
    def header(self):
        # Full-width navy banner
        self.set_fill_color(*C_NAVY)
        self.rect(0, 0, 210, 16, "F")

        self.set_font("Helvetica", "B", 12)
        self.set_text_color(*C_WHITE)
        self.set_xy(0, 3)
        self.cell(210, 10, "DR-NET  CLINICAL  AI  REPORT", align="C")

        # Teal accent strip
        self.set_fill_color(*C_TEAL)
        self.rect(0, 16, 210, 2, "F")

        self.set_text_color(*C_DARK_TXT)
        self.set_y(22)

    def footer(self):
        self.set_y(-14)
        self.set_font("Helvetica", "I", 7)
        self.set_text_color(*C_LIGHT_TXT)
        self.cell(
            0, 8,
            f"Page {self.page_no()}  |  CONFIDENTIAL MEDICAL RECORD  |  "
            "DR-Net AI CDSS  |  This report must be validated by a licensed ophthalmologist.",
            align="C",
        )
        self.set_text_color(*C_DARK_TXT)

    # ── Design primitives ────────────────────────────────────────────────────
    def section_title(self, label: str, color: tuple = None):
        """Filled section-header bar."""
        if color is None:
            color = C_NAVY
        self.set_fill_color(*color)
        self.set_text_color(*C_WHITE)
        self.set_font("Helvetica", "B", 10)
        self.cell(0, 8, f"   {_clean(label)}", border=0, align="L", fill=True)
        self.ln(10)
        self.set_text_color(*C_DARK_TXT)

    def kv_row(self, label: str, value: str, label_w: float = 38):
        """Single key–value line."""
        self.set_font("Helvetica", "B", 9)
        self.set_text_color(*C_MED_TXT)
        self.cell(label_w, 6, _clean(label))
        self.set_font("Helvetica", "", 9)
        self.set_text_color(*C_DARK_TXT)
        self.cell(0, 6, _clean(value if value else "-"))
        self.ln(6)

    def h_line(self, color: tuple = None, thickness: float = 0.3):
        if color is None:
            color = C_BORDER
        self.set_draw_color(*color)
        self.set_line_width(thickness)
        self.line(15, self.get_y(), 195, self.get_y())
        self.ln(3)

    def filled_rect(self, x, y, w, h, fill_color, border_color=None, border_w=0.2):
        self.set_fill_color(*fill_color)
        if border_color:
            self.set_draw_color(*border_color)
            self.set_line_width(border_w)
            self.rect(x, y, w, h, "FD")
        else:
            self.rect(x, y, w, h, "F")


# ─── TABLE HELPERS ───────────────────────────────────────────────────────────
def _table_header(pdf: MedicalPDF, cols: list):
    """Draw a styled table-header row. cols = [(label, width), ...]"""
    pdf.set_fill_color(225, 232, 242)
    pdf.set_text_color(*C_NAVY)
    pdf.set_font("Helvetica", "B", 9)
    for label, w in cols:
        pdf.cell(w, 8, f"  {label}", border=1, align="L", fill=True)
    pdf.ln()


def _table_row(pdf: MedicalPDF, cells: list, cols: list, alt: bool = False):
    """Draw one data row. cells = list of strings, cols = [(label, width), ...]"""
    pdf.set_fill_color(*(C_LIGHTER_BG if alt else C_WHITE))
    pdf.set_text_color(*C_DARK_TXT)
    pdf.set_font("Helvetica", "", 9)
    for val, (_, w) in zip(cells, cols):
        pdf.cell(w, 7, f"  {str(val)}", border=1, align="L", fill=True)
    pdf.ln()


# ─── PROBABILITY BARS ────────────────────────────────────────────────────────
def _draw_prob_bars(pdf: MedicalPDF, probs: list, predicted_grade: int):
    """Render a mini horizontal bar-chart for all 5 DR grades."""
    bar_x      = 55.0   # left edge of bar
    bar_max_w  = 90.0   # max bar width (mm) = 100 %
    row_h      = 7.0
    label_w    = 40.0
    pct_w      = 18.0

    for i, prob in enumerate(probs):
        y = pdf.get_y()

        # Grade label
        pdf.set_font("Helvetica", "B" if i == predicted_grade else "", 8)
        pdf.set_text_color(*(C_NAVY if i == predicted_grade else C_MED_TXT))
        pdf.set_xy(15, y)
        pdf.cell(label_w, row_h, _clean(f"Grade {i} - {DR_LABELS[i]}"))

        # Background track
        pdf.set_fill_color(220, 228, 238)
        pdf.rect(bar_x, y + 1.5, bar_max_w, row_h - 3, "F")

        # Filled portion
        bar_w = bar_max_w * prob
        if bar_w > 0:
            rgb = GRADE_BAR_RGB[i]
            pdf.set_fill_color(*rgb)
            pdf.rect(bar_x, y + 1.5, bar_w, row_h - 3, "F")

        # Percentage label
        pdf.set_font("Helvetica", "B" if i == predicted_grade else "", 8)
        pdf.set_text_color(*C_DARK_TXT)
        pdf.set_xy(bar_x + bar_max_w + 3, y)
        pdf.cell(pct_w, row_h, f"{prob * 100:.1f}%", align="R")

        # "← DETECTED" badge
        if i == predicted_grade:
            pdf.set_xy(bar_x + bar_max_w + pct_w + 5, y)
            pdf.set_font("Helvetica", "B", 7)
            pdf.set_text_color(*GRADE_BADGE_RGB[i])
            pdf.cell(25, row_h, "<< DETECTED", align="L")

        pdf.set_text_color(*C_DARK_TXT)
        pdf.ln(row_h)


# ─── MAIN ENTRY POINT ────────────────────────────────────────────────────────
def generate_pdf(meta: dict, patient: dict, doctor_name: str,
                 xai_data: dict, img_paths: dict, save_path: str):
    """
    Generate and save a multi-page clinical PDF report.

    Parameters
    ----------
    meta        : {'id', 'date', 'grade', 'label', 'conf' (0–100), 'probs' (optional list[5])}
    patient     : DB row dict with patient demographics
    doctor_name : Attending doctor's full name
    xai_data    : {'assessment': {...}, 'biomarkers': [...], 'logic': [...]}
    img_paths   : {'Original Fundus': path, 'Visual 1': path, ...}
    save_path   : Destination file path for the PDF
    """
    pdf   = MedicalPDF()
    grade = int(meta["grade"])
    label = meta["label"]
    conf  = float(meta["conf"])   # already 0–100
    probs = meta.get("probs", None)

    badge_rgb  = GRADE_BADGE_RGB[grade]
    risk_label = DR_RISK[grade]

    # ══════════════════════════════════════════════════════════════════════════
    # PAGE 1 — PATIENT SUMMARY + DIAGNOSIS
    # ══════════════════════════════════════════════════════════════════════════
    pdf.add_page()

    # ── Patient Demographics Block ────────────────────────────────────────────
    pdf.section_title("PATIENT & CLINICAL DETAILS")

    start_y    = pdf.get_y()
    left_x     = 15
    text_x     = 15

    # Profile photo (if available)
    img_path   = (patient or {}).get("profile_image")
    has_photo  = img_path and os.path.exists(img_path)
    if has_photo:
        try:
            pdf.image(img_path, x=15, y=start_y, w=28, h=34)
            pdf.set_draw_color(*C_BORDER)
            pdf.set_line_width(0.3)
            pdf.rect(15, start_y, 28, 34)
            text_x = 47
        except Exception:
            has_photo = False

    # Patient text fields
    pdf.set_xy(text_x, start_y)
    pat = patient or {}

    def _pat(key, fallback="-"):
        return str(pat.get(key, "") or fallback)

    pdf.set_font("Helvetica", "B", 13)
    pdf.set_text_color(*C_NAVY)
    pdf.cell(0, 8, _clean(_pat("full_name")))
    pdf.ln(9)

    # Left column details
    left_cols = [
        ("Patient ID",  _pat("id")),
        ("Date of Birth", _pat("dob")),
        ("Gender",      _pat("gender", "Not specified")),
        ("Blood Group", _pat("blood_group")),
    ]
    for lbl_txt, val_txt in left_cols:
        pdf.set_xy(text_x, pdf.get_y())
        pdf.kv_row(lbl_txt + ":", val_txt, label_w=36)

    right_col_y = start_y
    right_x     = 125
    pdf.set_xy(right_x, right_col_y)

    right_cols = [
        ("Doctor",     doctor_name),
        ("Report ID",  meta.get("id", "-")),
        ("Scan Date",  meta.get("date", "-")),
        ("Phone",      _pat("phone")),
        ("Emergency",  _pat("emergency_contact")),
    ]
    for lbl_txt, val_txt in right_cols:
        pdf.set_xy(right_x, pdf.get_y())
        pdf.kv_row(lbl_txt + ":", val_txt, label_w=28)

    next_y = max(start_y + 36, pdf.get_y() + 4)
    pdf.set_y(next_y)
    pdf.h_line()

    # Diabetes history (can be long)
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(*C_MED_TXT)
    pdf.cell(38, 6, "Diabetes History:")
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(*C_DARK_TXT)
    pdf.multi_cell(0, 6, _pat("diabetes_history", "Not recorded"))
    pdf.ln(4)

    # ── AI Diagnosis Badge ────────────────────────────────────────────────────
    pdf.section_title("AI DIAGNOSTIC RESULT")

    badge_y = pdf.get_y()
    pdf.filled_rect(15, badge_y, 180, 28, fill_color=badge_rgb + (255,) if False else badge_rgb,
                    border_color=badge_rgb, border_w=0.5)
    # Grade label (large, white)
    pdf.set_xy(15, badge_y + 4)
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(*C_WHITE)
    txt_grade = f"Grade {grade}  -  {label}"
    pdf.cell(180, 10, _clean(txt_grade), align="C")
    pdf.ln(11)

    # Sub-line: confidence + risk
    pdf.set_xy(15, badge_y + 16)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(180, 7, _clean(f"Confidence: {conf:.1f}%    |    Risk Profile: {risk_label}"), align="C")
    pdf.set_text_color(*C_DARK_TXT)
    pdf.set_y(badge_y + 30)
    pdf.ln(4)

    # ── Grade Probability Bars ────────────────────────────────────────────────
    if probs and len(probs) == 5:
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(*C_NAVY)
        pdf.cell(0, 7, "Grade Probability Breakdown", align="L")
        pdf.ln(7)
        _draw_prob_bars(pdf, probs, grade)
    pdf.ln(4)

    # ══════════════════════════════════════════════════════════════════════════
    # PAGE 2 — XAI FINDINGS
    # ══════════════════════════════════════════════════════════════════════════
    pdf.add_page()

    # ── 1. Patient Assessment Box ─────────────────────────────────────────────
    pdf.section_title("EXPLAINABLE AI (XAI) FINDINGS")
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(*C_NAVY)
    pdf.cell(0, 7, "1. Patient Assessment", align="L")
    pdf.ln(8)

    asm   = xai_data.get("assessment", {})
    box_y = pdf.get_y()
    pdf.filled_rect(15, box_y, 180, 18, C_LIGHT_BG, C_BORDER)

    # Col 1 — Diagnosis
    pdf.set_xy(20, box_y + 3)
    pdf.set_font("Helvetica", "B", 7); pdf.set_text_color(*C_MED_TXT)
    pdf.cell(50, 5, "DIAGNOSIS")
    pdf.set_xy(20, box_y + 9)
    pdf.set_font("Helvetica", "B", 11); pdf.set_text_color(*badge_rgb)
    pdf.cell(50, 6, str(asm.get("grade", label)))

    # Col 2 — Confidence
    pdf.set_xy(90, box_y + 3)
    pdf.set_font("Helvetica", "B", 7); pdf.set_text_color(*C_MED_TXT)
    pdf.cell(35, 5, "CONFIDENCE", align="C")
    pdf.set_xy(90, box_y + 9)
    pdf.set_font("Helvetica", "B", 11); pdf.set_text_color(*C_DARK_TXT)
    conf_val = asm.get("conf", conf)
    pdf.cell(35, 6, f"{float(conf_val):.1f}%", align="C")

    # Col 3 — Risk
    pdf.set_xy(150, box_y + 3)
    pdf.set_font("Helvetica", "B", 7); pdf.set_text_color(*C_MED_TXT)
    pdf.cell(40, 5, "RISK PROFILE", align="C")
    pdf.set_xy(150, box_y + 9)
    pdf.set_font("Helvetica", "B", 11); pdf.set_text_color(*badge_rgb)
    pdf.cell(40, 6, str(asm.get("risk", risk_label)), align="C")

    pdf.set_y(box_y + 22)
    pdf.set_text_color(*C_DARK_TXT)
    pdf.ln(4)

    # ── 1.5. Doctor's Clinical Notes ──────────────────────────────────────────
    notes = meta.get("doctor_notes", "")
    if notes:
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(*C_NAVY)
        pdf.cell(0, 7, "2. Clinician's Observations & Notes", align="L")
        pdf.ln(8)
        
        pdf.set_font("Helvetica", "I", 9)
        pdf.set_text_color(*C_DARK_TXT)
        pdf.multi_cell(0, 6, _clean(notes), border=0, align="L")
        pdf.ln(6)

    # ── 2. Clinical Biomarkers Table ──────────────────────────────────────────
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(*C_NAVY)
    pdf.cell(0, 7, "3. Clinical Biomarkers (GNN Detection)", align="L")
    pdf.ln(8)

    bm_cols = [("Biomarker", 60), ("Result", 28), ("Interpretation", 92)]
    _table_header(pdf, bm_cols)

    for i, row in enumerate(xai_data.get("biomarkers", [])):
        # Result cell colour
        is_pos = "POSITIVE" in str(row.get("Result", ""))
        result_rgb = (200, 0, 0) if is_pos else (0, 128, 0)

        pdf.set_fill_color(*(C_LIGHTER_BG if i % 2 == 0 else C_WHITE))
        pdf.set_font("Helvetica", "", 9)
        pdf.set_text_color(*C_DARK_TXT)
        pdf.cell(60, 7, f"  {row.get('Biomarker','')}", border=1, fill=True)

        # Coloured result
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(*result_rgb)
        pdf.cell(28, 7, f"  {row.get('Result','')}", border=1, fill=True, align="C")

        pdf.set_font("Helvetica", "", 9)
        pdf.set_text_color(*C_DARK_TXT)
        pdf.cell(92, 7, f"  {row.get('Interpretation','')}", border=1, fill=True)
        pdf.ln()

    pdf.ln(6)

    # ── 4. Differential Diagnosis Table ──────────────────────────────────────
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(*C_NAVY)
    pdf.cell(0, 7, "4. Differential Diagnosis (Logic Trace)", align="L")
    pdf.ln(8)

    ld_cols = [("Decision", 28), ("Stage", 38), ("Clinical Logic", 114)]
    _table_header(pdf, ld_cols)

    for i, row in enumerate(xai_data.get("logic", [])):
        decision = str(row.get("Decision", ""))
        is_match = "MATCH" in decision

        pdf.set_fill_color(*(C_LIGHTER_BG if i % 2 == 0 else C_WHITE))

        # Decision color
        pdf.set_font("Helvetica", "B" if is_match else "", 9)
        pdf.set_text_color(*((0, 130, 0) if is_match else C_MED_TXT))
        pdf.cell(28, 7, f"  {decision}", border=1, fill=True)

        pdf.set_font("Helvetica", "", 9)
        pdf.set_text_color(*C_DARK_TXT)
        pdf.cell(38,  7, f"  {row.get('Stage','')}", border=1, fill=True)
        pdf.cell(114, 7, f"  {row.get('Clinical Logic','')}", border=1, fill=True)
        pdf.ln()

    # ══════════════════════════════════════════════════════════════════════════
    # PAGE 3 — VISUAL EVIDENCE
    # ══════════════════════════════════════════════════════════════════════════
    pdf.add_page()
    pdf.section_title("VISUAL EVIDENCE & IMAGING")
    pdf.ln(4)

    # 2×2 absolute grid
    img_w = 85
    img_h = 85
    coords = [
        (15,  42),   # top-left
        (110, 42),   # top-right
        (15,  142),  # bottom-left
        (110, 142),  # bottom-right
    ]
    img_items = list(img_paths.items())   # [(label, path), ...]

    for idx, (x, y) in enumerate(coords):
        if idx >= len(img_items):
            break
        lbl_txt, path = img_items[idx]
        if not (path and os.path.exists(path)):
            continue

        # Title above image
        pdf.set_xy(x, y - 8)
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(*C_NAVY)
        pdf.cell(img_w, 6, lbl_txt, align="C")

        # Image + border
        try:
            pdf.image(path, x=x, y=y, w=img_w, h=img_h)
        except Exception:
            pass
        pdf.set_draw_color(*C_BORDER)
        pdf.set_line_width(0.4)
        pdf.rect(x, y, img_w, img_h)

    # ── Medical Disclaimer ────────────────────────────────────────────────────
    pdf.set_y(240)
    pdf.set_fill_color(255, 243, 220)
    pdf.set_draw_color(200, 140, 0)
    pdf.set_line_width(0.4)
    pdf.rect(15, pdf.get_y(), 180, 30, "FD")

    pdf.set_xy(18, pdf.get_y() + 3)
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(140, 80, 0)
    pdf.cell(0, 6, "!! IMPORTANT MEDICAL DISCLAIMER")
    pdf.ln(7)
    pdf.set_xy(18, pdf.get_y())
    pdf.set_font("Helvetica", "", 8)
    pdf.set_text_color(*C_DARK_TXT)
    pdf.multi_cell(
        174, 5,
        "DR-Net is a Clinical Decision Support System (CDSS) and NOT a replacement for "
        "professional medical judgment. All AI-generated findings must be reviewed and "
        "validated by a licensed ophthalmologist before clinical action. Maintain informed "
        "patient consent and comply with applicable healthcare regulations."
    )
    pdf.set_text_color(*C_DARK_TXT)

    # ── Save ──────────────────────────────────────────────────────────────────
    pdf.output(save_path)
