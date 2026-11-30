from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.section import WD_SECTION
from pathlib import Path

out = Path(r'D:\vnit\examcheck\sample-data\ocr-challenge')
out.mkdir(parents=True, exist_ok=True)
doc = Document()
sec = doc.sections[0]
sec.page_width = Inches(8.5)
sec.page_height = Inches(11)
sec.top_margin = Inches(.58)
sec.bottom_margin = Inches(.56)
sec.left_margin = Inches(.68)
sec.right_margin = Inches(.68)
sec.header_distance = Inches(.28)
sec.footer_distance = Inches(.28)

# Palette
navy = '18334F'; teal = '347E78'; ink = '274C77'; muted = '63758A'; pale = 'EAF2F5'; red = 'A94B48'; rule = 'DCE8EE'

def set_cell_shading(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr(); shd = OxmlElement('w:shd'); shd.set(qn('w:fill'), fill); tcPr.append(shd)

def set_cell_margins(cell, top=100, start=130, bottom=100, end=130):
    tc = cell._tc; tcPr = tc.get_or_add_tcPr(); mar = OxmlElement('w:tcMar')
    for m, v in [('top', top), ('start', start), ('bottom', bottom), ('end', end)]:
        node = OxmlElement('w:' + m); node.set(qn('w:w'), str(v)); node.set(qn('w:type'), 'dxa'); mar.append(node)
    tcPr.append(mar)

def set_bottom_border(paragraph, color=rule, size='5', space='4'):
    p = paragraph._p; pPr = p.get_or_add_pPr(); pBdr = pPr.find(qn('w:pBdr'))
    if pBdr is None: pBdr = OxmlElement('w:pBdr'); pPr.append(pBdr)
    bottom = OxmlElement('w:bottom'); bottom.set(qn('w:val'), 'single'); bottom.set(qn('w:sz'), size); bottom.set(qn('w:space'), space); bottom.set(qn('w:color'), color); pBdr.append(bottom)

def set_font(run, name='Aptos', size=11, color=navy, bold=False, italic=False):
    run.font.name = name; run._element.rPr.rFonts.set(qn('w:eastAsia'), name)
    run.font.size = Pt(size); run.font.color.rgb = RGBColor.from_string(color); run.bold = bold; run.italic = italic

# Header: clean, restrained branding
header = sec.header.paragraphs[0]
header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
r = header.add_run('EXAMCHECK  /  OCR CHALLENGE SERIES')
set_font(r, 'Aptos', 8, teal, True)
set_bottom_border(header, color='C8D9DF', size='6', space='5')

# Footer
footer = sec.footer.paragraphs[0]
footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = footer.add_run('SYNTHETIC TEST SCRIPT  •  NOT A STUDENT SUBMISSION')
set_font(r, 'Aptos', 8, muted, True)

p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(2)
r = p.add_run('OCR Challenge Answer Sheet'); set_font(r, 'Aptos Display', 24, navy, True)
p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(14)
r = p.add_run('A handwriting sample with notation, correction, and crossed-out work'); set_font(r, 'Aptos', 10, muted)

meta = doc.add_table(rows=1, cols=3); meta.alignment = WD_TABLE_ALIGNMENT.CENTER; meta.autofit = False
widths = [2.35, 2.35, 2.25]
labels = [('COURSE', 'Data Structures'), ('SCRIPT ID', 'OCR-CHALLENGE-01'), ('PAGE', '1 of 2')]
for cell, w, (label, value) in zip(meta.rows[0].cells, widths, labels):
    cell.width = Inches(w); cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER; set_cell_shading(cell, pale); set_cell_margins(cell)
    p = cell.paragraphs[0]; p.paragraph_format.space_after = Pt(2)
    r = p.add_run(label + '\n'); set_font(r, 'Aptos', 7.5, teal, True)
    r = p.add_run(value); set_font(r, 'Aptos', 10, navy, True)

p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(20); p.paragraph_format.space_after = Pt(8)
r = p.add_run('ABOUT THIS SAMPLE'); set_font(r, 'Aptos', 9, teal, True)
p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(6)
r = p.add_run('A synthetic answer-booklet page for checking difficult handwriting OCR.'); set_font(r, 'Aptos', 12, navy)
p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(6)
r = p.add_run('The response includes a crossed-out attempt, a correction arrow, handwritten code, and a logarithm with a small base number.'); set_font(r, 'Aptos', 11, navy)
p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(8)
r = p.add_run('Open the next page to review the handwritten response and its extracted regions.'); set_font(r, 'Aptos', 9, muted)
doc.add_page_break()
p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(12)
r = p.add_run('STUDENT RESPONSE  /  PAGE 2'); set_font(r, 'Aptos', 8, teal, True)
p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(16); p.paragraph_format.space_after = Pt(5)
r = p.add_run('Q1'); set_font(r, 'Aptos', 9, teal, True)
p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(8)
r = p.add_run('Give the time complexity of the loop and explain your answer.'); set_font(r, 'Aptos', 13, navy, True)

# Code-like response set in a handwriting font to form a realistic OCR input.
for line in ['i = 1', 'while i < n:', '    i = i x 2', '    count = count + 1']:
    p = doc.add_paragraph(); p.paragraph_format.left_indent = Inches(.32); p.paragraph_format.space_after = Pt(3); p.paragraph_format.line_spacing = 1.07
    r = p.add_run(line); set_font(r, 'Lucida Handwriting', 13.5, ink)

p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(7); p.paragraph_format.space_after = Pt(4)
r = p.add_run('My first answer:  '); set_font(r, 'Lucida Handwriting', 14, ink)
r = p.add_run('T(n) = O(n)'); set_font(r, 'Lucida Handwriting', 16, red); r.font.strike = True

p = doc.add_paragraph(); p.paragraph_format.left_indent = Inches(.2); p.paragraph_format.space_after = Pt(5)
r = p.add_run('Correction: i doubles each step, so the loop runs about log2 n times.'); set_font(r, 'Lucida Handwriting', 13.5, ink)
p = doc.add_paragraph(); p.paragraph_format.left_indent = Inches(.56); p.paragraph_format.space_after = Pt(8)
r = p.add_run('T(n) = O(log2 n)'); set_font(r, 'Lucida Handwriting', 17, ink, True)

p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(4); p.paragraph_format.space_after = Pt(5)
r = p.add_run('Final answer:  '); set_font(r, 'Lucida Handwriting', 14, ink)
r = p.add_run('O(log2 n)'); set_font(r, 'Lucida Handwriting', 15, ink, True)

# A short ruled response area mimics an answer booklet and gives OCR clean context.
for _ in range(3):
    p = doc.add_paragraph(' '); p.paragraph_format.space_after = Pt(4); p.paragraph_format.line_spacing = 1
    set_bottom_border(p, color=rule, size='4', space='3')

p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(10); p.paragraph_format.space_after = Pt(2)
r = p.add_run('TEST FOCUS'); set_font(r, 'Aptos', 8, teal, True)
p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(0)
r = p.add_run('Crossed-out text  ·  O / 0  ·  letter x / multiply sign  ·  log base 2  ·  correction'); set_font(r, 'Aptos', 9, muted)

# Set Normal defaults and keep the full challenge on one page.
normal = doc.styles['Normal']; normal.font.name = 'Aptos'; normal.font.size = Pt(11); normal.font.color.rgb = RGBColor.from_string(navy)
normal.paragraph_format.space_after = Pt(0)
path = out / 'OCR-Challenge-Answer-Sheet.docx'
doc.save(path)
print(path)
