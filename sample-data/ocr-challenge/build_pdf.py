from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pathlib import Path

root = Path(r'D:\vnit\examcheck\sample-data\ocr-challenge')
out = root / 'OCR-Challenge-Answer-Sheet.pdf'
W,H = letter
pdfmetrics.registerFont(TTFont('Hand', r'C:\Windows\Fonts\LHANDW.TTF'))
ink=HexColor('#274C77'); navy=HexColor('#18334F'); teal=HexColor('#347E78'); muted=HexColor('#63758A'); red=HexColor('#A94B48')
p=canvas.Canvas(str(out),pagesize=letter,pageCompression=1)
p.setTitle('OCR Challenge Answer Sheet - ExamCheck'); p.setAuthor('ExamCheck synthetic test data')
p.setFillColor(HexColor('#FFFEFA')); p.rect(0,0,W,H,fill=1,stroke=0)
p.setStrokeColor(HexColor('#E4EDF1')); p.setLineWidth(.55)
for yy in range(72,670,27): p.line(48,yy,W-42,yy)
p.setStrokeColor(HexColor('#D9A4A0')); p.setLineWidth(.85); p.line(66,72,66,670)
p.setFillColor(teal); p.setFont('Helvetica-Bold',8); p.drawRightString(W-48,H-38,'EXAMCHECK  /  OCR CHALLENGE SERIES')
p.setStrokeColor(HexColor('#C8D9DF')); p.line(48,H-48,W-48,H-48)
p.setFillColor(navy); p.setFont('Helvetica-Bold',22); p.drawString(78,H-86,'OCR Challenge Answer Sheet')
p.setFillColor(muted); p.setFont('Helvetica',9.4); p.drawString(78,H-104,'A handwriting sample with notation, correction, and crossed-out work')
my=H-146; p.setFillColor(HexColor('#EAF2F5')); p.roundRect(78,my-22,W-126,40,6,fill=1,stroke=0)
for xx,label,value in [(92,'COURSE','Data Structures'),(270,'SCRIPT ID','OCR-CHALLENGE-01'),(465,'PAGE','1 of 1')]:
    p.setFillColor(teal); p.setFont('Helvetica-Bold',7); p.drawString(xx,my+7,label)
    p.setFillColor(navy); p.setFont('Helvetica-Bold',9.5); p.drawString(xx,my-8,value)
# cover-page context; page one is intentionally treated as the booklet cover by ExamCheck
p.setFillColor(teal); p.setFont('Helvetica-Bold',9); p.drawString(82,H-222,'ABOUT THIS SAMPLE')
p.setFillColor(navy); p.setFont('Helvetica',11); p.drawString(82,H-246,'A synthetic answer-booklet page for checking difficult handwriting OCR.')
p.drawString(82,H-265,'The response includes a crossed-out attempt, a correction arrow, handwritten')
p.drawString(82,H-284,'code, and a logarithm with a small base number.')
p.setFillColor(muted); p.setFont('Helvetica',9); p.drawString(82,H-322,'Open the next page to review the handwritten response and its extracted regions.')
p.showPage()
# answer page: warm ruled paper with a margin, like a scanned booklet page
p.setFillColor(HexColor('#FFFEFA')); p.rect(0,0,W,H,fill=1,stroke=0)
p.setStrokeColor(HexColor('#E4EDF1')); p.setLineWidth(.55)
for yy in range(72,670,27): p.line(48,yy,W-42,yy)
p.setStrokeColor(HexColor('#D9A4A0')); p.setLineWidth(.85); p.line(66,72,66,670)
p.setFillColor(teal); p.setFont('Helvetica-Bold',8); p.drawRightString(W-48,H-38,'OCR CHALLENGE  /  STUDENT RESPONSE  /  PAGE 2')
p.setStrokeColor(HexColor('#C8D9DF')); p.line(48,H-48,W-48,H-48)
p.setFillColor(teal); p.setFont('Helvetica-Bold',8); p.drawString(82,H-198,'Q1')
p.setFillColor(navy); p.setFont('Helvetica-Bold',12); p.drawString(82,H-218,'Give the time complexity of the loop and explain your answer.')
p.setFillColor(ink); p.setFont('Hand',14)
for yy,line in [(H-256,'i = 1'),(H-282,'while i < n:'),(H-308,'    i = i x 2'),(H-334,'    count = count + 1')]: p.drawString(100,yy,line)
p.setFillColor(ink); p.setFont('Hand',14); p.drawString(100,H-377,'My first answer:')
p.setFillColor(red); p.setFont('Hand',16); x=228; y=H-379; wrong='T(n) = O(n)'; p.drawString(x,y,wrong)
p.setStrokeColor(red); p.setLineWidth(1.35); p.line(x-2,y+6,x+pdfmetrics.stringWidth(wrong,'Hand',16)+3,y+6)
# correction arrow drawn as vector so the scanned page has a clear continuation cue
p.setStrokeColor(ink); p.setLineWidth(1.2); p.line(96,H-416,111,H-416); p.line(111,H-416,106,H-412); p.line(111,H-416,106,H-420)
p.setFillColor(ink); p.setFont('Hand',12.5); p.drawString(118,H-420,'Correction: i doubles each step,')
p.drawString(118,H-439,'so the loop runs about log')
x2=118+pdfmetrics.stringWidth('so the loop runs about log','Hand',12.5)
p.setFont('Hand',8.5); p.drawString(x2,H-435,'2')
x2+=pdfmetrics.stringWidth('2','Hand',8.5)
p.setFont('Hand',12.5); p.drawString(x2,H-439,' n times.')
def draw_formula(x,y,size,prefix,suffix):
    p.setFillColor(ink); p.setFont('Hand',size); p.drawString(x,y,prefix+'log')
    x += pdfmetrics.stringWidth(prefix+'log','Hand',size)
    p.setFont('Hand',size*.68); p.drawString(x,y-3,'2')
    x += pdfmetrics.stringWidth('2','Hand',size*.68)
    p.setFont('Hand',size); p.drawString(x,y,suffix)
draw_formula(122,H-470,17,'T(n) = O(',' n)')
p.setFillColor(ink); p.setFont('Hand',14); p.drawString(100,H-505,'Final answer:')
draw_formula(220,H-505,15,'O(',' n)')
p.setStrokeColor(HexColor('#DCE8EE')); p.setLineWidth(.6)
for yy in [H-536,H-563,H-590]: p.line(82,yy,W-54,yy)
p.setFillColor(teal); p.setFont('Helvetica-Bold',7.5); p.drawString(82,H-627,'TEST FOCUS')
p.setFillColor(muted); p.setFont('Helvetica',8.5); p.drawString(82,H-641,'Crossed-out text  ·  O / 0  ·  x / multiplication sign  ·  subscript 2  ·  correction arrow')
p.setFillColor(muted); p.setFont('Helvetica-Bold',7); p.drawCentredString(W/2,29,'SYNTHETIC TEST SCRIPT  •  NOT A STUDENT SUBMISSION')
p.showPage(); p.save(); print(out)
