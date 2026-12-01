"""Generate the Patient Medical Case Summary (DOCX). Convert to PDF with LibreOffice.

Usage:  python3 build_report.py  &&  soffice --headless --convert-to pdf <docx>
"""
import re
from pathlib import Path
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor

NAVY = "1F3A5F"
NAVY_RGB = RGBColor(0x1F, 0x3A, 0x5F)
TEXT_RGB = RGBColor(0x2B, 0x2F, 0x36)
MUTED_RGB = RGBColor(0x5B, 0x64, 0x70)
PLACEHOLDER_RGB = RGBColor(0x2F, 0x6A, 0xA3)
PENDING_RGB = RGBColor(0x9A, 0x5B, 0x13)
LIGHT = "F3F5F8"
LIGHTER = "F8F9FB"
RULE = "C9D1DC"
FONT = "Calibri"

OUT = Path(__file__).with_name("Nathan_Medical_Case_Summary.docx")
HOSPITAL = "First Mercy Specialist Hospital"

doc = Document()

# ---------- base styles ----------
st = doc.styles["Normal"]
st.font.name = FONT
st.font.size = Pt(10.5)
st.font.color.rgb = TEXT_RGB
st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
st.paragraph_format.space_after = Pt(6)
st.paragraph_format.line_spacing = 1.15

h1 = doc.styles["Heading 1"]
h1.font.name = FONT
h1.font.size = Pt(13)
h1.font.bold = True
h1.font.color.rgb = NAVY_RGB
h1.element.rPr.rFonts.set(qn("w:asciiTheme"), "") if False else None
h1.paragraph_format.space_before = Pt(16)
h1.paragraph_format.space_after = Pt(8)
h1.paragraph_format.keep_with_next = True


def set_rfonts(style_or_run_element):
    rpr = style_or_run_element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.insert(0, rf)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(a), FONT)
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
        if rf.get(qn(a)) is not None:
            del rf.attrib[qn(a)]


set_rfonts(h1.element)

# ---------- page setup ----------
sec = doc.sections[0]
sec.page_width, sec.page_height = Mm(210), Mm(297)
sec.left_margin = sec.right_margin = Mm(20)
sec.top_margin = Mm(24)
sec.bottom_margin = Mm(22)
sec.header_distance = Mm(10)
sec.footer_distance = Mm(9)


# ---------- helpers ----------
def shade(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tcPr.append(shd)


def cell_margins(cell, top=70, bottom=70, left=110, right=110):
    tcPr = cell._tc.get_or_add_tcPr()
    mar = OxmlElement("w:tcMar")
    for k, v in (("top", top), ("bottom", bottom), ("start", left), ("end", right)):
        e = OxmlElement(f"w:{k}")
        e.set(qn("w:w"), str(v))
        e.set(qn("w:type"), "dxa")
        mar.append(e)
    tcPr.append(mar)


def cell_borders(cell, **edges):
    """edges: top/bottom/left/right = (size_eighths, hex) or None for nil."""
    tcPr = cell._tc.get_or_add_tcPr()
    b = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        e = OxmlElement(f"w:{edge}")
        spec = edges.get(edge, "keep")
        if spec == "keep":
            continue
        if spec is None:
            e.set(qn("w:val"), "nil")
        else:
            e.set(qn("w:val"), "single")
            e.set(qn("w:sz"), str(spec[0]))
            e.set(qn("w:color"), spec[1])
        b.append(e)
    tcPr.append(b)


def table_borders(table, color=RULE, size=4, inside=True, outer=True):
    tblPr = table._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{edge}")
        on = (edge.startswith("inside") and inside) or (not edge.startswith("inside") and outer)
        if edge in ("left", "right", "insideV"):
            on = False  # clean horizontal-rule look
        if on:
            e.set(qn("w:val"), "single")
            e.set(qn("w:sz"), str(size))
            e.set(qn("w:color"), color)
        else:
            e.set(qn("w:val"), "nil")
        b.append(e)
    tblPr.append(b)


def table_width(table, widths_mm):
    table.autofit = False
    tblPr = table._tbl.tblPr
    lay = OxmlElement("w:tblLayout")
    lay.set(qn("w:type"), "fixed")
    tblPr.append(lay)
    for row in table.rows:
        for i, w in enumerate(widths_mm):
            row.cells[i].width = Mm(w)
    grid = table._tbl.tblGrid
    for i, gc in enumerate(grid.findall(qn("w:gridCol"))):
        gc.set(qn("w:w"), str(int(widths_mm[i] * 56.7)))


def no_split(row, header=False):
    trPr = row._tr.get_or_add_trPr()
    cs = OxmlElement("w:cantSplit")
    trPr.append(cs)
    if header:
        th = OxmlElement("w:tblHeader")
        trPr.append(th)


def para_border(p, edge="bottom", color=NAVY, size=12, space=4):
    pPr = p._p.get_or_add_pPr()
    pb = OxmlElement("w:pBdr")
    e = OxmlElement(f"w:{edge}")
    e.set(qn("w:val"), "single")
    e.set(qn("w:sz"), str(size))
    e.set(qn("w:space"), str(space))
    e.set(qn("w:color"), color)
    pb.append(e)
    pPr.append(pb)


PH = re.compile(r"(\[[^\]]+\])")


def rich(p, text, size=None, bold=False, color=None, italic=False):
    """Add text; any [bracketed placeholder] is styled distinctly."""
    for part in PH.split(text):
        if not part:
            continue
        r = p.add_run(part)
        if size:
            r.font.size = Pt(size)
        if PH.fullmatch(part):
            r.font.italic = True
            r.font.color.rgb = PLACEHOLDER_RGB
            r.font.bold = bold
        else:
            r.font.bold = bold
            r.font.italic = italic
            if color is not None:
                r.font.color.rgb = color
    return p


def cell_text(cell, text, bold=False, color=None, size=10, align=None, italic=False):
    cell.text = ""
    lines = text.split("\n")
    for i, line in enumerate(lines):
        p = cell.paragraphs[0] if i == 0 else cell.add_paragraph()
        p.paragraph_format.space_after = Pt(0 if i == len(lines) - 1 else 3)
        p.paragraph_format.line_spacing = 1.1
        if align:
            p.alignment = align
        rich(p, line, size=size, bold=bold, color=color, italic=italic)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def status_run(cell, status):
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run(status.upper())
    r.font.size = Pt(8)
    r.font.bold = True
    r.font.color.rgb = NAVY_RGB if status == "Reported" else PENDING_RGB
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def data_table(headers, rows, widths, status_col=None):
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    table_borders(t)
    table_width(t, widths)
    hdr = t.rows[0]
    no_split(hdr, header=True)
    for i, h in enumerate(headers):
        c = hdr.cells[i]
        shade(c, NAVY)
        cell_margins(c)
        cell_text(c, h, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF), size=9)
    for ri, row in enumerate(rows, start=1):
        tr = t.rows[ri]
        no_split(tr)
        for ci, val in enumerate(row):
            c = tr.cells[ci]
            cell_margins(c)
            if ri % 2 == 0:
                shade(c, LIGHTER)
            if status_col is not None and ci == status_col:
                status_run(c, val)
            elif ci == 0:
                cell_text(c, val, bold=True, color=NAVY_RGB, size=9.5)
            else:
                cell_text(c, val, size=9.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def body(text, after=6, italic=False, color=None, size=None, align=WD_ALIGN_PARAGRAPH.JUSTIFY):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_after = Pt(after)
    rich(p, text, italic=italic, color=color, size=size)
    return p


def bullet(text, label=None):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(3)
    if label:
        r = p.add_run(label + " ")
        r.bold = True
        r.font.color.rgb = NAVY_RGB
    rich(p, text)
    return p


def heading(num, title):
    p = doc.add_paragraph(style="Heading 1")
    r = p.add_run(f"{num}.  {title.upper()}")
    r.font.name = FONT
    para_border(p, "bottom", NAVY, 8, 3)
    return p


def sub(title):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(title)
    r.bold = True
    r.font.size = Pt(10.5)
    r.font.color.rgb = NAVY_RGB
    return p


def callout(title, text, fill=LIGHT, edge=NAVY):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    table_width(t, [170])
    c = t.rows[0].cells[0]
    no_split(t.rows[0])
    shade(c, fill)
    cell_margins(c, 110, 110, 180, 160)
    cell_borders(c, left=(24, edge), top=None, bottom=None, right=None)
    c.text = ""
    p = c.paragraphs[0]
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(title)
    r.bold = True
    r.font.size = Pt(9)
    r.font.color.rgb = NAVY_RGB
    p2 = c.add_paragraph()
    p2.paragraph_format.space_after = Pt(0)
    p2.paragraph_format.line_spacing = 1.1
    rich(p2, text, size=9.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    return t


def add_field(run, instr):
    f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = instr
    f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t"); t.text = "1"
    f3 = OxmlElement("w:fldChar"); f3.set(qn("w:fldCharType"), "end")
    for e in (f1, it, f2, t, f3):
        run._r.append(e)


# ---------- header & footer ----------
hdr = sec.header
ht = hdr.add_table(rows=1, cols=2, width=Mm(170))
table_width(ht, [118, 52])
l, rgt = ht.rows[0].cells
l.text = rgt.text = ""
pl = l.paragraphs[0]
r = pl.add_run("PATIENT MEDICAL CASE SUMMARY")
r.bold = True; r.font.size = Pt(8.5); r.font.color.rgb = NAVY_RGB
r = pl.add_run("  |  Treatment Support")
r.font.size = Pt(8.5); r.font.color.rgb = MUTED_RGB
pr = rgt.paragraphs[0]
pr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
r = pr.add_run("DRAFT – PENDING VERIFICATION")
r.font.size = Pt(8.5); r.bold = True; r.font.color.rgb = PENDING_RGB
for c in (l, rgt):
    cell_borders(c, bottom=(8, NAVY), top=None, left=None, right=None)
    cell_margins(c, 0, 60, 0, 0)
hdr.paragraphs[0].paragraph_format.space_after = Pt(0)
hdr.paragraphs[0].runs and None
# remove empty first header paragraph spacing
hdr.paragraphs[0].paragraph_format.line_spacing = 0.5

ftr = sec.footer
fp = ftr.paragraphs[0]
para_border(fp, "top", RULE, 6, 4)
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
fp.paragraph_format.space_after = Pt(1)
r = fp.add_run(
    f"Patient-prepared case summary for treatment support purposes. Not an official report issued by {HOSPITAL}. "
    "Clinical details are pending hospital verification and endorsement."
)
r.font.size = Pt(7.5); r.font.color.rgb = MUTED_RGB; r.italic = True
fp2 = ftr.add_paragraph()
fp2.alignment = WD_ALIGN_PARAGRAPH.CENTER
fp2.paragraph_format.space_after = Pt(0)
r = fp2.add_run("Page "); r.font.size = Pt(8.5); r.font.color.rgb = NAVY_RGB
r = fp2.add_run(); r.font.size = Pt(8.5); r.bold = True; r.font.color.rgb = NAVY_RGB; add_field(r, "PAGE")
r = fp2.add_run(" of "); r.font.size = Pt(8.5); r.font.color.rgb = NAVY_RGB
r = fp2.add_run(); r.font.size = Pt(8.5); r.bold = True; r.font.color.rgb = NAVY_RGB; add_field(r, "NUMPAGES")
r = fp2.add_run("   ·   Confidential – contains personal health information")
r.font.size = Pt(8.5); r.font.color.rgb = MUTED_RGB

# ---------- title block ----------
tb = doc.add_table(rows=1, cols=1)
table_width(tb, [170])
c = tb.rows[0].cells[0]
shade(c, NAVY)
cell_margins(c, 260, 240, 300, 300)
c.text = ""
p = c.paragraphs[0]
p.paragraph_format.space_after = Pt(2)
r = p.add_run("PATIENT MEDICAL CASE SUMMARY")
r.font.size = Pt(9.5); r.bold = True; r.font.color.rgb = RGBColor(0xB8, 0xC7, 0xDB)
p = c.add_paragraph()
p.paragraph_format.space_after = Pt(4)
p.paragraph_format.line_spacing = 1.0
r = p.add_run("Medical Condition & Treatment Support Report")
r.font.size = Pt(21); r.bold = True; r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
p = c.add_paragraph()
p.paragraph_format.space_after = Pt(0)
r = p.add_run("Prepared for treatment support and financial assistance purposes  ·  Pending verification and endorsement by the treating hospital")
r.font.size = Pt(9.5); r.font.color.rgb = RGBColor(0xDD, 0xE5, 0xEF)
doc.add_paragraph().paragraph_format.space_after = Pt(0)

# ---------- document control ----------
dc = doc.add_table(rows=3, cols=4)
table_borders(dc)
table_width(dc, [32, 53, 32, 53])
dc_rows = [
    ("Patient", "Nathan [Surname to Be Inserted]", "Report Date", "[Date of Report – To Be Completed]"),
    ("Medical Facility", HOSPITAL + " (as reported)", "Case Reference", "[Hospital Case Reference – Only If Officially Issued]"),
    ("Document Type", "Patient medical case summary", "Version / Status", "Draft 1.0 – Pending hospital verification"),
]
for i, (a, b, cc, d) in enumerate(dc_rows):
    row = dc.rows[i]
    no_split(row)
    for j, v in enumerate((a, b, cc, d)):
        cl = row.cells[j]
        cell_margins(cl)
        if j in (0, 2):
            shade(cl, LIGHT)
            cell_text(cl, v, bold=True, color=NAVY_RGB, size=8.5)
        else:
            cell_text(cl, v, size=9.5)
doc.add_paragraph().paragraph_format.space_after = Pt(0)

callout(
    "IMPORTANT – DOCUMENT STATUS",
    f"This document is a patient medical case summary prepared on behalf of Nathan and the patient’s caregiver to support "
    f"applications for treatment funding and financial assistance. It is NOT an official medical report issued by {HOSPITAL}. "
    "It records information as reported by the caregiver and does not contain verified clinical findings. All diagnoses, "
    "investigation results, procedures and costs must be confirmed against the official hospital documents listed in Section 8 "
    "before any funding decision is made.",
)

sub("Information Status Key")
key = doc.add_table(rows=3, cols=2)
table_borders(key)
table_width(key, [30, 140])
for i, (k, v) in enumerate([
    ("REPORTED", "Information provided by the patient’s caregiver; not yet confirmed by hospital documentation."),
    ("PENDING", "Information to be supplied or confirmed by the treating hospital or medical team."),
    ("[Placeholder]", "Text in square brackets marks information that must be inserted from official records. Nothing has been assumed."),
]):
    row = key.rows[i]
    no_split(row)
    for cl in row.cells:
        cell_margins(cl, 50, 50, 110, 110)
    if i < 2:
        status_run(row.cells[0], "Reported" if i == 0 else "Pending")
    else:
        cell_text(row.cells[0], k, size=9)
    cell_text(row.cells[1], v, size=9)
doc.add_paragraph().paragraph_format.space_after = Pt(0)

# ---------- 1 ----------
heading(1, "Patient Identification and Case Information")
body("The following identification details must be completed and checked against the patient’s official hospital registration record.")
data_table(
    ["Field", "Details", "Status"],
    [
        ("Patient name", "Nathan [Surname to Be Inserted]", "Reported"),
        ("Date of birth / age", "[Date of Birth / Age]", "Pending"),
        ("Sex", "[To Be Inserted]", "Pending"),
        ("Hospital patient / registration no.", "[Only If Officially Issued by the Hospital]", "Pending"),
        ("Primary caregiver", "[Caregiver’s Full Name]", "Pending"),
        ("Relationship to patient", "[Relationship to Patient]", "Pending"),
        ("Caregiver contact details", "[Telephone Number]\n[Email Address]", "Pending"),
        ("Medical facility", HOSPITAL, "Reported"),
        ("Hospital address", "[Hospital Address]", "Pending"),
        ("Treating department", "[Department / Unit – To Be Confirmed]", "Pending"),
        ("Consultant responsible", "[Consultant Neurosurgeon’s Name]", "Pending"),
        ("Date of medical assessment", "[Date of Medical Assessment]", "Pending"),
    ],
    [55, 92, 23],
    status_col=2,
)

# ---------- 2 ----------
heading(2, "Medical Condition and Clinical Overview")
body(
    "According to information reported by the patient’s caregiver, Nathan has been found to have a buildup of fluid within the brain, "
    "and surgical intervention has been recommended. The patient’s caregiver has also been advised that a period of post-operative "
    "aftercare will be required following surgery."
)
body(
    "This summary does not assign a named diagnosis. The condition will be described using the terminology of the official hospital "
    "medical report once that report is available. The clinical details below are to be transcribed directly from hospital records."
)
data_table(
    ["Clinical Item", "Details", "Status"],
    [
        ("Reported condition", "Buildup of fluid within the brain (as reported by caregiver)", "Reported"),
        ("Official diagnosis", "[Official Diagnosis to Be Confirmed]", "Pending"),
        ("Onset and duration", "[Onset / Duration as Documented by Treating Clinician]", "Pending"),
        ("Presenting symptoms", "[Symptoms as Documented in the Hospital Medical Record]", "Pending"),
        ("Relevant medical history", "[Relevant Past Medical History, If Any]", "Pending"),
        ("Current treatment / medication", "[Current Treatment as Documented by Hospital]", "Pending"),
    ],
    [55, 92, 23],
    status_col=2,
)

# ---------- 3 ----------
heading(3, "Diagnostic Investigations and Findings")
body(
    "No investigation results have been supplied for inclusion in this summary. The findings of any brain imaging, clinical examination "
    "or laboratory tests must be inserted exactly as recorded in the official reports, and copies of those reports attached (see Section 8)."
)
data_table(
    ["Investigation", "Date", "Findings", "Status"],
    [
        ("Brain imaging (CT / MRI)", "[Date of Scan]", "[CT/MRI Findings to Be Inserted]", "Pending"),
        ("Neurological examination", "[Date]", "[Examination Findings to Be Inserted]", "Pending"),
        ("Laboratory investigations", "[Date]", "[Results to Be Inserted, If Performed]", "Pending"),
        ("Other investigations", "[Date]", "[Other Investigations, If Any]", "Pending"),
    ],
    [46, 28, 73, 23],
    status_col=3,
)
callout(
    "VERIFIED CLINICAL FINDINGS",
    "None recorded at the time of preparation. This section is to be completed or endorsed by the treating medical team.",
)

# ---------- 4 ----------
heading(4, "Recommended Neurosurgical Intervention")
body(
    "The patient’s caregiver reports that surgery has been recommended to treat the buildup of fluid within the brain. The specific "
    "procedure, its clinical rationale and its timing are to be confirmed in writing by the treating neurosurgeon."
)
data_table(
    ["Item", "Details", "Status"],
    [
        ("Surgical treatment recommended", "Yes – as reported by caregiver", "Reported"),
        ("Recommended procedure", "[Neurosurgeon’s Recommended Procedure]", "Pending"),
        ("Recommending clinician", "[Consultant Neurosurgeon’s Name]\n[Qualifications / Registration – As Stated by Hospital]", "Pending"),
        ("Clinical rationale", "[Indication for Surgery as Stated by Neurosurgeon]", "Pending"),
        ("Clinical urgency", "[Urgency as Advised by Treating Team]", "Pending"),
        ("Proposed admission date", "[Admission Date – To Be Confirmed]", "Pending"),
        ("Proposed date of surgery", "[Surgery Date – To Be Confirmed]", "Pending"),
        ("Anticipated length of stay", "[Inpatient Stay – To Be Confirmed by Hospital]", "Pending"),
    ],
    [55, 92, 23],
    status_col=2,
)

# ---------- 5 ----------
heading(5, "Estimated Treatment and Hospital Expenses")
tot = doc.add_table(rows=1, cols=2)
table_width(tot, [105, 65])
a, b = tot.rows[0].cells
no_split(tot.rows[0])
for cl in (a, b):
    shade(cl, NAVY)
    cell_margins(cl, 200, 200, 240, 240)
a.text = ""
p = a.paragraphs[0]; p.paragraph_format.space_after = Pt(2)
r = p.add_run("TOTAL ESTIMATED TREATMENT COST"); r.bold = True; r.font.size = Pt(12); r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
p = a.add_paragraph(); p.paragraph_format.space_after = Pt(0)
r = p.add_run("Reported estimate · itemised breakdown pending official hospital quotation")
r.font.size = Pt(8.5); r.font.color.rgb = RGBColor(0xDD, 0xE5, 0xEF)
a.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
b.text = ""
p = b.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.RIGHT; p.paragraph_format.space_after = Pt(0)
r = p.add_run("US$8,570"); r.bold = True; r.font.size = Pt(24); r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
b.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
doc.add_paragraph().paragraph_format.space_after = Pt(0)

body(
    "The total of US$8,570 is the treatment cost estimate reported for Nathan’s surgery and associated hospital care. Individual amounts "
    "for each cost category have not been provided and are therefore not shown. The breakdown below is to be completed from the official "
    "itemised quotation issued by the hospital."
)
ct = data_table(
    ["Cost Category", "Scope (to be confirmed by hospital)", "Amount (US$)"],
    [
        ("Surgical and specialist fees", "Surgeon’s and specialist consultants’ fees", "Pending quotation"),
        ("Hospital admission and accommodation", "Admission charges and inpatient ward stay", "Pending quotation"),
        ("Pre-operative investigations", "Investigations required before surgery", "Pending quotation"),
        ("Anaesthesia and surgical expenses", "Anaesthesia, theatre, consumables and surgical materials", "Pending quotation"),
        ("Medications and post-operative care", "Medicines and care following surgery", "Pending quotation"),
        ("TOTAL ESTIMATED COST", "Reported total estimate – subject to official quotation", "US$8,570"),
    ],
    [58, 77, 35],
)
# style total row and right-align amounts
last = ct.rows[-1]
for cl in last.cells:
    shade(cl, LIGHT)
    cell_borders(cl, top=(12, NAVY), bottom=(12, NAVY))
    for p in cl.paragraphs:
        for r in p.runs:
            r.bold = True
            r.font.color.rgb = NAVY_RGB
for row in ct.rows[1:-1]:
    for p in row.cells[2].paragraphs:
        for r in p.runs:
            r.italic = True
            r.font.color.rgb = PENDING_RGB
for row in ct.rows:
    row.cells[2].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT

sub("Quotation details (to be completed)")
data_table(
    ["Item", "Details"],
    [
        ("Hospital quotation reference", "[Quotation Reference Number]"),
        ("Date of quotation", "[Date Issued]"),
        ("Quotation valid until", "[Validity Date]"),
        ("Currency of quotation", "[Currency as Issued by Hospital; Exchange Rate Used, If Converted to US$]"),
    ],
    [60, 110],
)
body(
    "Note: Once the official quotation is received, the itemised amounts must be entered above and reconciled with the reported total. "
    "Any difference between the quotation and the reported estimate of US$8,570 should be explained in an updated version of this summary.",
    italic=True, color=MUTED_RGB, size=9,
)

# ---------- 6 ----------
heading(6, "Post-Operative Care and Recovery Plan")
callout(
    "ANTICIPATED AFTERCARE PERIOD:  APPROXIMATELY 8 WEEKS (AS REPORTED)",
    "An aftercare period of approximately eight weeks is anticipated following surgery. The actual recovery plan, its duration and the "
    "frequency of review must be determined by the treating medical team and may differ from this estimate.",
)
body("The following overview sets out the categories of care that are expected to be required. Specific instructions will be provided by the treating team.")
data_table(
    ["Care Component", "Purpose", "Schedule / Responsibility"],
    [
        ("Neurological monitoring", "Ongoing observation of the patient’s neurological status during recovery, as directed by the treating team", "[Frequency as Directed by Treating Team]"),
        ("Specialist follow-up appointments", "Post-operative review by the neurosurgical team to assess recovery", "[Follow-up Schedule]"),
        ("Medication management", "Administration and review of any medicines prescribed on discharge", "[Discharge Prescription – Per Hospital]"),
        ("Surgical wound care (where applicable)", "Care and review of the surgical site to support healing", "[Wound-care Instructions – Per Hospital]"),
        ("Additional investigations (where clinically recommended)", "Further tests only if requested by the treating clinician", "[As Clinically Indicated]"),
    ],
    [50, 75, 45],
)

# ---------- 7 ----------
heading(7, "Financial Assistance Requirements")
body(
    "Nathan’s caregiver is responsible for meeting the cost of the recommended surgery and the associated hospital and aftercare expenses. "
    "The caregiver has reported that the estimated cost of US$8,570 is beyond what the family is able to meet from its own resources, "
    "and is therefore seeking support from medical assistance organisations, charitable foundations and individual donors."
)
body(
    "Timely access to funding will allow Nathan to receive the surgery recommended by the treating team, the necessary inpatient hospital "
    "care, and the post-operative support required during the anticipated eight-week recovery period, in accordance with the timetable "
    "advised by the hospital. Any assistance, whether full or partial, would make a meaningful contribution towards Nathan’s care."
)
data_table(
    ["Funding Item", "Details"],
    [
        ("Total estimated treatment cost", "US$8,570 (reported estimate)"),
        ("Funds already secured", "[Amount Already Secured, If Any]"),
        ("Contributions pledged", "[Pledged Amounts and Sources, If Any]"),
        ("Balance requested", "[Outstanding Balance – To Be Calculated Against Official Quotation]"),
        ("Preferred payment route", "Direct payment to the hospital, using hospital-approved payment instructions"),
        ("Hospital payment instructions", "[To Be Provided by the Hospital Accounts Office on Official Letterhead]"),
    ],
    [60, 110],
)
callout(
    "GUIDANCE FOR DONORS AND ASSISTANCE ORGANISATIONS",
    "Wherever possible, funds should be paid directly to the hospital using payment details confirmed in writing by the hospital’s "
    "accounts office. Supporters are encouraged to verify the patient’s case and the itemised quotation with the hospital before "
    "releasing funds.",
)

# ---------- 8 ----------
heading(8, "Supporting Medical Documentation")
body("The following documents are required to verify this case. Copies should be attached to this summary when it is submitted.")
docs_rows = [
    ("1", "Official hospital medical report", HOSPITAL),
    ("2", "Brain imaging results (CT/MRI), where available", "Hospital / imaging centre"),
    ("3", "Written neurosurgical recommendation", "Treating neurosurgeon"),
    ("4", "Official itemised hospital quotation", "Hospital accounts / billing office"),
    ("5", "Hospital-approved payment instructions", "Hospital accounts office"),
    ("6", "Relevant admission or patient registration documentation", "Hospital records / admissions"),
]
dt = doc.add_table(rows=1 + len(docs_rows), cols=5)
table_borders(dt)
table_width(dt, [10, 10, 78, 50, 22])
no_split(dt.rows[0], header=True)
for i, h in enumerate(["No.", "✓", "Required Document", "Issued By", "Status"]):
    c = dt.rows[0].cells[i]
    shade(c, NAVY); cell_margins(c)
    cell_text(c, h, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF), size=9, align=WD_ALIGN_PARAGRAPH.CENTER if i < 2 else None)
for ri, (n, d, by) in enumerate(docs_rows, start=1):
    row = dt.rows[ri]
    no_split(row)
    for cl in row.cells:
        cell_margins(cl)
        if ri % 2 == 0:
            shade(cl, LIGHTER)
    cell_text(row.cells[0], n, bold=True, color=NAVY_RGB, size=9.5, align=WD_ALIGN_PARAGRAPH.CENTER)
    cell_text(row.cells[1], "☐", size=12, align=WD_ALIGN_PARAGRAPH.CENTER, color=NAVY_RGB)
    cell_text(row.cells[2], d, size=9.5)
    cell_text(row.cells[3], by, size=9)
    status_run(row.cells[4], "Pending")
doc.add_paragraph().paragraph_format.space_after = Pt(2)

# ---------- 9 ----------
doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
heading(9, "Concluding Case Summary")
body(
    f"Nathan has reportedly been found to have a buildup of fluid within the brain, for which surgical treatment has been recommended "
    f"at {HOSPITAL}. The total estimated cost of surgery and associated hospital care is reported as US$8,570, and an aftercare period "
    "of approximately eight weeks is anticipated following the operation."
)
body(
    "Nathan’s caregiver is seeking financial assistance to enable this treatment to proceed. The official diagnosis, investigation "
    "findings, recommended procedure, itemised costs and recovery plan remain to be confirmed by the treating hospital. This summary "
    "should be read together with the official documents listed in Section 8, and it will be updated once those documents are received."
)

# summary at a glance
data_table(
    ["Summary Item", "Position"],
    [
        ("Reported condition", "Buildup of fluid within the brain"),
        ("Official diagnosis", "[Official Diagnosis to Be Confirmed]"),
        ("Recommended treatment", "Surgery – [Neurosurgeon’s Recommended Procedure]"),
        ("Total estimated cost", "US$8,570 (reported; pending official quotation)"),
        ("Anticipated aftercare", "Approximately 8 weeks (reported; to be confirmed by treating team)"),
        ("Verification status", "Pending hospital verification and endorsement"),
    ],
    [60, 110],
)

# ---------- declarations ----------
def sign_block(title, lines, note):
    sub(title)
    t = doc.add_table(rows=len(lines), cols=2)
    table_borders(t, inside=False, outer=False)
    table_width(t, [55, 115])
    for i, lab in enumerate(lines):
        row = t.rows[i]
        no_split(row)
        cell_margins(row.cells[0], 120, 40, 0, 80)
        cell_margins(row.cells[1], 120, 40, 80, 0)
        cell_text(row.cells[0], lab, bold=True, color=NAVY_RGB, size=9)
        row.cells[1].text = ""
        cell_borders(row.cells[1], bottom=(4, "8A96A6"), top=None, left=None, right=None)
    body(note, italic=True, color=MUTED_RGB, size=8.5, after=8)


sign_block(
    "Prepared by (Patient’s Caregiver)",
    ["Full name", "Relationship to patient", "Signature", "Date"],
    "I confirm that the information in this summary is, to the best of my knowledge, accurately reported, and I consent to it being "
    "verified with the treating hospital.",
)
sign_block(
    f"Hospital Verification – for completion by {HOSPITAL} only",
    ["Name of verifying officer", "Designation", "Signature", "Date", "Official hospital stamp"],
    "This section must be left blank unless completed by an authorised representative of the hospital. Without hospital endorsement, "
    "this document remains an unverified patient case summary.",
)

doc.save(OUT)
print("wrote", OUT)
