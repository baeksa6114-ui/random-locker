import math
import os
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from locker import locker_key

def layout(width, height, gap_x, gap_y, margin):
    vals = [float(x) for x in (width, height, gap_x, gap_y, margin)]
    if not all(math.isfinite(x) for x in vals) or vals[0] <= 0 or vals[1] <= 0 or any(x < 0 for x in vals[2:]):
        raise ValueError('명찰 크기는 양수, 간격과 여백은 0 이상의 숫자여야 합니다.')
    w, h, gx, gy, m = [x * mm for x in vals]
    cols = int((A4[0] - 2*m + gx) // (w + gx))
    rows = int((A4[1] - 2*m + gy) // (h + gy))
    if cols < 1 or rows < 1: raise ValueError('명찰이 A4 용지 안에 들어가지 않습니다.')
    return w, h, gx, gy, m, cols, rows

def save_pdf(path, assigned, dimensions, font_path=''):
    w, h, gx, gy, margin, cols, rows = layout(*dimensions)
    candidates = [font_path, os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts', 'malgun.ttf'), '/usr/share/fonts/truetype/nanum/NanumGothic.ttf']
    font = next((p for p in candidates if p and Path(p).is_file()), None)
    if not font: raise ValueError('한글 글꼴을 찾을 수 없습니다. TTF 글꼴 파일을 지정하세요.')
    pdfmetrics.registerFont(TTFont('LockerKorean', font))
    c = canvas.Canvas(str(path), pagesize=A4)
    people = sorted(assigned, key=lambda x: locker_key(x['사물함 번호']))
    per_page = cols * rows
    for i, person in enumerate(people):
        if i and i % per_page == 0: c.showPage()
        slot = i % per_page
        x = margin + (slot % cols) * (w + gx)
        y = A4[1] - margin - h - (slot // cols) * (h + gy)
        c.rect(x, y, w, h)
        texts = [person['사물함 번호'], person['학번'], person['이름']]
        for j, value in enumerate(texts):
            size = min(h / 4, 12 if j == 0 else 22)
            while size > 2 and pdfmetrics.stringWidth(str(value), 'LockerKorean', size) > w - 4*mm: size -= 0.5
            if size <= 2: raise ValueError('명찰에 글자가 들어가지 않습니다. 크기를 늘려 주세요.')
            c.setFont('LockerKorean', size)
            c.drawCentredString(x + w/2, y + h * (0.75 - j*0.25) - size/3, str(value))
    c.save()
    return cols, rows
