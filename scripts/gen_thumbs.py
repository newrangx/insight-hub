#!/usr/bin/env python3
"""오늘의 인사이트 허브 · AI 활용법 & GitHub 추천 썸네일 생성기

- 1600×900으로 그린 뒤 800×450 WebP로 줄여 저장한다(각 15~30KB).
- 사진·AI 일러스트 없이 도형과 글자만으로 그리는 담백한 에디토리얼/다이어그램 톤.
- 왼쪽: 분류 라벨 → 제목 → 한 줄 설명, 오른쪽: 항목마다 다른 최소 다이어그램.
- 실행: python3 scripts/gen_thumbs.py   (리포 루트 기준)
"""
import os
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'assets', 'thumbs')
FDIR = os.environ.get('THUMB_FONT_DIR', '/workspace/.fonts')

W, H = 1600, 900
BG = '#EEF1F4'
INK = '#222B36'
SUB = '#46505C'
MUTE = '#7B8694'
HAIR = '#CBD3DC'
CARD = '#F8F9FB'

ACC = {
    '글반장': '#3F6B58', '뉴랑마켓': '#96703E', '외주·디자인': '#47618C',
    '구직·포트폴리오': '#6E5380', '일상 자동화': '#3F727C', '업무 시스템': '#3F4D5E',
    'AI': '#47618C', '디자인': '#6E5380', '사업': '#96703E', '브랜딩': '#3F6B58',
    '성공': '#3F727C', '마케팅': '#96703E', '뜨는 영상': '#6E5380', '국내 노트': '#3F4D5E',
}


def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    ra, rb = rgb(a), rgb(b)
    return '#%02X%02X%02X' % tuple(int(round(ra[i] + (rb[i] - ra[i]) * t)) for i in range(3))


@lru_cache(maxsize=None)
def F(weight, size):
    return ImageFont.truetype(os.path.join(FDIR, 'Pretendard-%s.otf' % weight), size)


class C:
    """도형 그리기 도우미 — 모티프는 (0,0)~(650,600) 로컬 좌표로 그린다."""

    def __init__(self, img, draw, accent, ox=895, oy=150):
        self.img, self.d = img, draw
        self.A = accent
        self.ink = INK
        self.hair = HAIR
        self.tint = mix(BG, accent, .16)
        self.tint2 = mix(BG, accent, .36)
        self.soft = mix(BG, accent, .08)
        self.paper = CARD
        self.ox, self.oy = ox, oy

    def _p(self, x, y):
        return (self.ox + x, self.oy + y)

    def rr(self, x, y, w, h, r=24, fill=None, outline=None, width=8):
        self.d.rounded_rectangle([self.ox + x, self.oy + y, self.ox + x + w, self.oy + y + h],
                                 radius=r, fill=fill, outline=outline, width=width)

    def box(self, x, y, w, h, fill=None, outline=None, width=8):
        self.d.rectangle([self.ox + x, self.oy + y, self.ox + x + w, self.oy + y + h],
                         fill=fill, outline=outline, width=width)

    def ln(self, pts, color=INK, w=8, cap=True):
        p = [self._p(px, py) for px, py in pts]
        self.d.line(p, fill=color, width=w, joint='curve')
        if cap and w >= 4:
            r = w / 2
            for q in (p[0], p[-1]):
                self.d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=color)

    def dash(self, x1, y1, x2, y2, color=INK, w=6, on=18, off=14):
        import math
        L = math.hypot(x2 - x1, y2 - y1)
        if L == 0:
            return
        ux, uy = (x2 - x1) / L, (y2 - y1) / L
        t = 0.0
        while t < L:
            e = min(L, t + on)
            self.ln([(x1 + ux * t, y1 + uy * t), (x1 + ux * e, y1 + uy * e)], color, w, cap=False)
            t = e + off

    def dot(self, x, y, r, fill=None, outline=None, width=0):
        self.d.ellipse([self.ox + x - r, self.oy + y - r, self.ox + x + r, self.oy + y + r],
                       fill=fill, outline=outline, width=width)

    def ring(self, cx, cy, rx, ry=None, fill=None, outline=None, width=8):
        ry = rx if ry is None else ry
        self.d.ellipse([self.ox + cx - rx, self.oy + cy - ry, self.ox + cx + rx, self.oy + cy + ry],
                       fill=fill, outline=outline, width=width)

    def arc(self, cx, cy, rx, ry, start, end, color=INK, w=8):
        self.d.arc([self.ox + cx - rx, self.oy + cy - ry, self.ox + cx + rx, self.oy + cy + ry],
                   start=start, end=end, fill=color, width=w)

    def pie(self, cx, cy, rx, ry, start, end, fill=None, outline=None):
        self.d.pieslice([self.ox + cx - rx, self.oy + cy - ry, self.ox + cx + rx, self.oy + cy + ry],
                        start=start, end=end, fill=fill, outline=outline)

    def poly(self, pts, fill=None, outline=None, w=8):
        p = [self._p(px, py) for px, py in pts]
        if fill:
            self.d.polygon(p, fill=fill)
        if outline:
            self.d.line(p + [p[0]], fill=outline, width=w, joint='curve')
            if w >= 4:
                r = w / 2
                for q in p:
                    self.d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=outline)

    def txt(self, x, y, s, weight, size, fill=INK, anchor='la'):
        self.d.text(self._p(x, y), s, font=F(weight, size), fill=fill, anchor=anchor)

    def arrow(self, x1, y1, x2, y2, color=None, w=8, head=22):
        color = color or INK
        import math
        self.ln([(x1, y1), (x2, y2)], color, w)
        a = math.atan2(y2 - y1, x2 - x1)
        for s in (-0.5, 0.5):
            self.ln([(x2, y2), (x2 - head * math.cos(a + s), y2 - head * math.sin(a + s))], color, w)

    def arrow_r(self, x1, y, x2, color=None, w=8, head=22):
        self.arrow(x1, y, x2, y, color, w, head)

    def play(self, cx, cy, s, color=None):
        self.poly([(cx - s * .55, cy - s), (cx - s * .55, cy + s), (cx + s, cy)], fill=color or self.ink)

    def spark(self, cx, cy, r, color=None):
        """4각 반짝이"""
        color = color or self.A
        k = r * 0.30
        self.poly([(cx, cy - r), (cx + k, cy - k), (cx + r, cy), (cx + k, cy + k),
                   (cx, cy + r), (cx - k, cy + k), (cx - r, cy), (cx - k, cy - k)], fill=color)

    def panel(self, x=14, y=14, w=622, h=572, r=44):
        """뒤에 깔리는 아주 옅은 판(톤을 잡아 준다)"""
        self.rr(x, y, w, h, r, fill=self.soft)


# ── 모티프 ──────────────────────────────────────────────────────
def m_gem(c):
    c.panel()
    c.rr(56, 200, 190, 190, 42, fill=c.paper, outline=c.A, width=8)
    c.poly([(151, 236), (207, 295), (151, 358), (95, 295)], fill=c.A)
    c.ln([(111, 295), (191, 295)], BG, 7)
    c.ln([(151, 236), (135, 295), (151, 358)], c.tint2, 6)
    c.arrow_r(266, 295, 372, c.ink, 8, 22)
    c.rr(392, 232, 208, 126, 63, fill=c.paper, outline=c.ink, width=8)
    c.txt(496, 296, '/skill', 'ExtraBold', 46, c.ink, 'mm')


def m_voice(c):
    c.panel()
    c.txt(70, 228, '“', 'Black', 300, c.A, 'la')
    bars = [120, 210, 300, 190, 250, 140, 300, 220, 110]
    x = 300
    for i, h in enumerate(bars):
        col = c.A if i in (2, 6) else c.ink
        c.ln([(x, 520 - h), (x, 520)], col, 12, cap=False)
        x += 36
    c.ln([(270, 250), (590, 250)], c.hair, 6)
    c.ring(284, 250, 10, fill=c.A)
    c.txt(284, 560, 'brand voice', 'SemiBold', 30, MUTE, 'mm')


def m_deck(c):
    c.panel()
    for i, (x, y) in enumerate([(56, 148), (84, 168), (112, 188)]):
        c.rr(x, y, 150, 196, 18, fill=c.paper, outline=c.ink if i == 2 else c.hair, width=7)
    for yy in (300, 326, 352):
        c.ln([(136, yy), (226 if yy != 352 else 190, yy)], c.hair, 7)
    c.arrow_r(292, 300, 386, c.ink, 8, 22)
    c.rr(408, 146, 210, 300, 24, fill=c.paper, outline=c.ink, width=8)
    c.ln([(436, 196), (560, 196)], c.ink, 10)
    for i, h in enumerate([70, 104, 52]):
        bx = 454 + i * 54
        c.rr(bx, 400 - h, 30, h, 8, fill=c.A if i == 1 else c.tint2)
    c.ln([(436, 400), (590, 400)], c.hair, 6)


def m_spec(c):
    c.panel()
    steps = [(60, 440), (168, 376), (276, 312), (384, 248), (492, 184)]
    for i, (x, y) in enumerate(steps):
        last = i == len(steps) - 1
        c.rr(x, y, 104, 74, 18, fill=c.A if last else c.paper, outline=c.A if last else c.ink, width=7)
        c.txt(x + 52, y + 38, str(i + 1), 'ExtraBold', 34, BG if last else c.ink, 'mm')
        if i:
            px, py = steps[i - 1]
            c.ln([(px + 104, py + 37), (x, y + 37)], c.hair, 7, cap=False)
    c.ln([(60, 540), (596, 540)], c.hair, 6)
    c.txt(60, 556, 'constitution · spec · plan · tasks', 'Medium', 26, MUTE, 'la')


def m_slash(c):
    c.panel()
    c.rr(44, 84, 562, 432, 30, fill=c.paper, outline=c.ink, width=8)
    c.ln([(44, 158), (606, 158)], c.hair, 6, cap=False)
    for i in range(3):
        c.dot(86 + i * 34, 122, 9, fill=c.A if i == 0 else c.hair)
    c.rr(78, 194, 494, 94, 22, fill=c.tint, outline=c.A, width=7)
    c.txt(112, 242, '/', 'ExtraBold', 52, c.A, 'lm')
    c.ln([(152, 242), (420, 242)], c.ink, 9, cap=False)
    c.ln([(434, 218), (434, 266)], c.A, 7)
    for i in range(3):
        x = 78 + i * 170
        c.rr(x, 326, 148, 64, 18, fill=None, outline=c.hair, width=7)
        c.ln([(x + 26, 358), (x + 104, 358)], c.hair, 7)


def m_comic(c):
    c.panel()
    P = [(60, 70), (340, 70), (60, 320), (340, 320)]
    for i, (x, y) in enumerate(P):
        c.rr(x, y, 250, 210, 18, fill=c.paper, outline=c.ink, width=7)
    # 1 해
    c.ring(130, 150, 34, fill=c.A)
    c.ln([(78, 248), (290, 248)], c.hair, 6)
    # 2 산
    c.ln([(368, 250), (438, 152), (482, 208), (516, 168), (562, 250)], c.ink, 8)
    # 3 말풍선
    c.rr(96, 384, 178, 84, 30, fill=c.tint, outline=c.A, width=7)
    c.ln([(130, 468), (118, 496), (162, 468)], c.A, 7)
    c.ln([(130, 426), (240, 426)], c.A, 7)
    # 4 컷 번호
    c.txt(465, 425, '4', 'ExtraBold', 70, c.hair, 'mm')


def m_sources(c):
    c.panel()
    for i in range(4):
        y = 116 + i * 84
        c.rr(40, y, 190, 60, 14, fill=c.paper, outline=c.hair if i else c.A, width=6)
        c.ln([(62, y + 30), (62 + 106 - i * 12, y + 30)], c.A if i == 0 else c.hair, 7)
        c.ln([(230, y + 30), (300, y + 30)], c.hair, 5, cap=False)
        c.ln([(300, y + 30), (300, 296)], c.hair, 5, cap=False)
    c.ln([(300, 296), (336, 296)], c.hair, 5, cap=False)
    c.rr(352, 176, 244, 240, 34, fill=c.paper, outline=c.ink, width=8)
    c.ln([(384, 228), (560, 228)], c.ink, 9)
    c.ln([(384, 268), (540, 268)], c.hair, 8)
    c.ln([(384, 304), (560, 304)], c.hair, 8)
    c.rr(384, 348, 108, 36, 18, fill=c.tint, outline=c.A, width=6)
    c.dot(404, 366, 6, fill=c.A)
    c.ln([(424, 366), (470, 366)], c.A, 6)
    c.txt(474, 466, '출처 600개', 'SemiBold', 28, MUTE, 'mm')


def m_swatch(c):
    c.panel()
    cols = [c.A, c.tint2, c.tint]
    for i in range(3):
        x = 56 + i * 176
        c.rr(x, 132 + (14 if i == 1 else 0), 150, 262, 20, fill=c.paper, outline=c.ink, width=7)
        c.rr(x + 16, 148 + (14 if i == 1 else 0), 118, 150, 12, fill=cols[i])
        c.ln([(x + 16, 336), (x + 112, 336)], c.hair, 7)
        c.ln([(x + 16, 362), (x + 82, 362)], c.hair, 7)
    # 커서
    c.poly([(330, 360), (330, 460), (362, 428), (388, 478), (412, 466), (386, 418), (430, 414)], fill=c.ink)
    c.txt(56, 510, '#F7F0E6 · 붓터치 · 금지 요소', 'SemiBold', 28, c.ink, 'la')


def m_calendar(c):
    c.panel()
    x0, y0, cw, ch, gap = 64, 110, 66, 66, 12
    hi = {(0, 3): c.A, (2, 1): c.tint2, (4, 2): c.tint2, (6, 3): c.A, (3, 4): c.tint}
    for r in range(5):
        for col in range(7):
            x, y = x0 + col * (cw + gap), y0 + r * (ch + gap)
            f = hi.get((col, r))
            c.rr(x, y, cw, ch, 14, fill=f or c.paper, outline=f or c.hair, width=5)
    c.rr(60, 498, 470, 56, 28, fill=c.tint, outline=c.A, width=6)
    c.ring(90, 526, 12, outline=c.A, width=6)
    c.ln([(90, 526), (90, 517)], c.A, 5)
    c.ln([(90, 526), (98, 529)], c.A, 5)
    c.txt(116, 526, '04:00 예약 · 09:00 · 12:00 · 18:00', 'SemiBold', 23, c.ink, 'lm')


def m_monitor(c):
    c.panel()
    c.rr(44, 84, 562, 432, 26, fill=c.paper, outline=c.ink, width=8)
    c.ln([(44, 152), (606, 152)], c.hair, 6, cap=False)
    c.ln([(84, 122), (220, 122)], c.hair, 8)
    rows = [206, 262, 318, 374, 430]
    for i, y in enumerate(rows):
        hl = i == 2
        c.rr(72, y - 24, 384, 48, 14, fill=c.tint if hl else None, outline=c.A if hl else None, width=5)
        c.ln([(96, y), (96 + [210, 170, 246, 190, 140][i], y)], c.A if hl else c.hair, 8)
    # 돋보기
    c.ring(506, 334, 56, fill=BG, outline=c.ink, width=9)
    c.ln([(546, 374), (592, 420)], c.ink, 10)
    c.dot(490, 318, 8, fill=c.A)
    c.ln([(506, 330), (522, 350)], c.A, 7)


def m_checklist(c):
    c.panel()
    c.rr(70, 70, 510, 470, 26, fill=c.paper, outline=c.ink, width=8)
    for i in range(4):
        y = 150 + i * 92
        ok = i < 3
        c.ring(122, y, 24, fill=c.tint if ok else None, outline=c.A if ok else c.hair, width=6)
        if ok:
            c.ln([(110, y), (120, y + 10), (136, y - 10)], c.A, 8)
        c.ln([(170, y - 10), (170 + [250, 210, 280, 160][i], y - 10)], c.ink if ok else c.hair, 9)
        c.ln([(170, y + 16), (170 + [190, 150, 200, 120][i], y + 16)], c.hair, 6)
    # 체크 표시 하나
    c.ring(540, 480, 48, fill=c.A, outline=c.A, width=8)
    c.ln([(520, 480), (534, 494), (562, 464)], BG, 10)


def m_brief(c):
    c.panel()
    c.rr(170, 44, 310, 512, 40, fill=c.paper, outline=c.ink, width=9)
    c.ring(246, 116, 26, outline=c.A, width=7)
    for a in range(0, 360, 45):
        import math
        rad = math.radians(a)
        c.ln([(246 + 36 * math.cos(rad), 116 + 36 * math.sin(rad)),
              (246 + 48 * math.cos(rad), 116 + 48 * math.sin(rad))], c.A, 6)
    c.ln([(300, 104), (410, 104)], c.ink, 9)
    c.ln([(300, 134), (372, 134)], c.hair, 7)
    for i in range(4):
        y = 216 + i * 74
        c.rr(200, y - 30, 250, 60, 16, fill=c.tint if i == 1 else None, outline=None)
        c.dot(226, y, 9, fill=c.A if i == 1 else c.hair)
        c.ln([(250, y), (250 + [160, 190, 140, 170][i], y)], c.A if i == 1 else c.hair, 8)


def m_gauge(c):
    c.panel()
    cx, cy, R = 325, 360, 190
    c.arc(cx, cy, R, R, 180, 360, c.hair, 26)
    c.arc(cx, cy, R, R, 180, 180 + 0.8 * 180, c.A, 26)
    import math
    ang = math.radians(180 + 0.8 * 180)
    c.ln([(cx, cy), (cx + (R - 44) * math.cos(ang), cy + (R - 44) * math.sin(ang))], c.ink, 10)
    c.dot(cx, cy, 16, fill=c.ink)
    c.txt(cx, cy + 62, '80%', 'ExtraBold', 46, c.A, 'mm')
    for i, lab in enumerate(['확인', '초안', '실행']):
        x = 96 + i * 168
        c.rr(x, 480, 144, 62, 18, fill=c.tint if i == 2 else c.paper, outline=c.A if i == 2 else c.hair, width=6)
        c.txt(x + 72, 511, lab, 'SemiBold', 27, c.A if i == 2 else c.ink, 'mm')


def m_timeline(c):
    c.panel()
    c.rr(44, 84, 562, 168, 22, fill=c.paper, outline=c.ink, width=8)
    c.rr(68, 108, 240, 120, 14, fill=c.tint, outline=c.A, width=6)
    c.rr(326, 108, 256, 120, 14, fill=None, outline=c.hair, width=6)
    c.play(188, 168, 30, c.A)
    c.txt(454, 168, '8초 클립', 'SemiBold', 28, MUTE, 'mm')
    # 웨이브폼
    import math
    for i in range(38):
        x = 60 + i * 13.2
        h = 24 + 46 * abs(math.sin(i * 0.7)) * (0.55 + 0.45 * abs(math.sin(i * 0.23)))
        c.ln([(x, 420 - h), (x, 420 + h)], c.A if i < 15 else c.hair, 7, cap=False)
    c.ln([(64, 552), (590, 552)], c.hair, 6)
    c.ln([(64, 552), (64, 508)], c.hair, 6)
    c.ln([(590, 552), (590, 508)], c.hair, 6)
    c.ln([(252, 300), (252, 560)], c.ink, 8)
    c.poly([(232, 296), (272, 296), (252, 326)], fill=c.ink)


def m_picks5(c):
    c.panel()
    for i in range(5):
        x = 40 + i * 116
        sel = i == 2
        c.rr(x, 120, 100, 150, 22, fill=c.A if sel else c.paper, outline=c.A if sel else c.ink, width=7)
        c.txt(x + 50, 195, str(i + 1), 'ExtraBold', 56, BG if sel else c.ink, 'mm')
    c.arrow(300, 310, 300, 390, c.ink, 8, 24)
    c.rr(226, 408, 148, 148, 22, fill=c.tint, outline=c.A, width=7)
    c.txt(300, 482, '9:16', 'ExtraBold', 42, c.A, 'mm')


def m_vertical(c):
    c.panel()
    c.rr(210, 46, 216, 396, 24, fill=c.paper, outline=c.ink, width=8)
    c.ring(318, 246, 44, fill=c.tint, outline=c.A, width=7)
    c.play(324, 246, 26, c.A)
    c.ln([(250, 392), (386, 392)], c.hair, 7)
    c.ln([(250, 122), (330, 122)], c.hair, 7)
    for i in range(3):
        c.rr(448 + i * 16, 150 + i * 16, 128, 100, 16, fill=c.tint if i == 2 else c.paper, outline=c.A if i == 2 else c.hair, width=6)
    c.txt(528, 320, 'GIF', 'ExtraBold', 40, c.A, 'mm')
    c.txt(318, 494, '5~10초 · 1:1 · 9:16', 'SemiBold', 27, MUTE, 'mm')


def m_timecode(c):
    c.panel()
    y = 330
    c.ln([(48, y), (602, y)], c.ink, 8)
    segw = 554 / 10
    for i in range(11):
        x = 48 + i * segw
        c.ln([(x, y - 24), (x, y + 24)], c.ink, 7)
    for i in range(10):
        x = 48 + i * segw
        c.rr(x + 6, 220, segw - 12, 62, 12, fill=c.tint2 if i == 1 else c.tint)
    c.ln([(48, y), (48 + segw, y)], c.A, 14, cap=False)
    c.ln([(48 + segw, 170), (48 + segw, 420)], c.A, 8)
    for i, lab in enumerate(['0s', '5s', '10s']):
        c.txt(48 + i * 5 * segw, y + 62, lab, 'SemiBold', 28, c.ink if i < 2 else MUTE, 'ma')
    c.txt(318, 494, '10초를 5구간으로 나눠 지시', 'SemiBold', 27, MUTE, 'mm')


def m_avatar(c):
    c.panel()
    for i, (dx, dx2, alpha) in enumerate([(-140, -90, 0), (0, 0, 1), (140, 96, 0)]):
        cx, cy = 325 + dx, 290 + dx2
        col = c.A if alpha else c.hair
        c.ring(cx, cy, 78, fill=c.paper if alpha else None, outline=col, width=7)
        c.ring(cx, cy - 20, 24, outline=col, width=6)
        c.arc(cx, cy + 52, 40, 34, 200, 340, col, 6)
    c.ln([(200, 478), (450, 478)], c.hair, 6)
    c.dot(325, 478, 12, fill=c.A)


def m_wireframe(c):
    c.panel()
    c.rr(44, 76, 562, 448, 24, fill=c.paper, outline=c.ink, width=8)
    c.ln([(44, 140), (606, 140)], c.hair, 6, cap=False)
    c.ln([(76, 108), (200, 108)], c.ink, 9)
    c.rr(70, 170, 110, 326, 14, fill=c.tint, outline=None)
    for i in range(3):
        c.ln([(88, 210 + i * 44), (162, 210 + i * 44)], c.A, 7)
    for r in range(2):
        for col in range(2):
            x, y = 206 + col * 194, 170 + r * 168
            c.rr(x, y, 176, 148, 14, fill=c.paper, outline=c.A if (r == 0 and col == 0) else c.hair, width=6)
            c.rr(x + 18, y + 18, 60, 40, 8, fill=c.tint2 if (r == 0 and col == 0) else c.hair)
            c.ln([(x + 18, y + 86), (x + 130, y + 86)], c.hair, 7)
            c.ln([(x + 18, y + 112), (x + 96, y + 112)], c.hair, 7)


def m_slide(c):
    c.panel()
    c.rr(40, 190, 150, 196, 16, fill=c.paper, outline=c.ink, width=7)
    for yy in (232, 262, 292, 322):
        c.ln([(62, yy), (168 if yy != 322 else 130, yy)], c.hair, 7)
    c.arrow_r(218, 290, 300, c.ink, 8, 22)
    c.rr(322, 120, 300, 344, 22, fill=c.paper, outline=c.ink, width=8)
    c.ln([(350, 168), (520, 168)], c.ink, 10)
    c.ln([(350, 200), (470, 200)], c.hair, 7)
    for i, h in enumerate([84, 128, 60]):
        c.rr(358 + i * 64, 420 - h, 40, h, 8, fill=c.A if i == 1 else c.tint2)
    c.ln([(350, 420), (590, 420)], c.hair, 6)
    c.dot(560, 170, 12, fill=c.A)


def m_magazine(c):
    c.panel()
    c.rr(40, 66, 570, 468, 20, fill=c.paper, outline=c.ink, width=8)
    c.rr(66, 94, 250, 300, 12, fill=c.tint, outline=None)
    c.ring(150, 190, 36, outline=c.A, width=8)
    c.ln([(90, 350), (230, 230), (290, 300)], c.A, 8)
    c.ln([(344, 104), (580, 104)], c.ink, 12)
    c.ln([(344, 140), (520, 140)], c.ink, 12)
    for i in range(5):
        c.ln([(344, 190 + i * 34), (344 + [230, 200, 220, 170, 210][i], 190 + i * 34)], c.hair, 7)
    c.ln([(66, 440), (330, 440)], c.hair, 7)
    c.ln([(66, 474), (250, 474)], c.hair, 7)
    c.txt(500, 462, '01 / 03', 'SemiBold', 30, MUTE, 'mm')


def m_figma2code(c):
    c.panel()
    c.rr(36, 110, 262, 300, 22, fill=c.paper, outline=c.A, width=8)
    c.rr(60, 140, 120, 70, 10, fill=c.tint2)
    c.ln([(60, 250), (210, 250)], c.ink, 9)
    c.ln([(60, 286), (170, 286)], c.hair, 7)
    c.ln([(60, 320), (190, 320)], c.hair, 7)
    for qx, qy in ((36, 110), (298, 110), (36, 410), (298, 410)):
        c.box(qx - 7, qy - 7, 14, 14, fill=BG, outline=c.A, width=5)
    c.arrow_r(318, 260, 398, c.ink, 8, 22)
    c.rr(420, 110, 200, 300, 22, fill=c.paper, outline=c.ink, width=8)
    c.txt(520, 190, '{ }', 'ExtraBold', 64, c.A, 'mm')
    for i in range(4):
        c.ln([(452, 268 + i * 30), (452 + [120, 86, 136, 70][i], 268 + i * 30)], c.ink if i == 0 else c.hair, 7)
    c.txt(140, 476, 'Figma', 'SemiBold', 28, MUTE, 'mm')
    c.txt(520, 476, 'code', 'SemiBold', 28, MUTE, 'mm')


def m_tokens(c):
    c.panel()
    sw = [c.ink, c.A, c.tint2, c.tint, c.hair]
    for i, col in enumerate(sw):
        c.rr(52 + i * 112, 96, 96, 96, 20, fill=col, outline=c.hair, width=4)
    for i in range(4):
        c.rr(52 + i * 112, 250, 96, 22 + i * 14, 10, fill=c.tint2 if i < 2 else c.tint)
    c.ln([(52, 390), (598, 390)], c.hair, 6)
    for i, (size, wid) in enumerate([(40, 220), (30, 300), (22, 380)]):
        c.rr(52, 428 + i * 58, wid, size, 12, fill=c.ink if i == 0 else (c.tint2 if i == 1 else c.hair))
    c.txt(52, 356, 'tokens · WCAG', 'SemiBold', 26, MUTE, 'la')


def m_shot2code(c):
    c.panel()
    c.rr(36, 110, 250, 300, 22, fill=c.paper, outline=c.ink, width=8)
    c.rr(56, 130, 210, 168, 12, fill=c.tint)
    c.ring(120, 190, 24, fill=c.A)
    c.ln([(66, 276), (150, 196), (196, 236), (236, 206), (258, 240)], c.A, 8)
    c.ln([(60, 330), (200, 330)], c.ink, 9)
    c.ln([(60, 362), (150, 362)], c.hair, 7)
    c.arrow_r(304, 260, 386, c.ink, 8, 22)
    c.rr(410, 130, 208, 260, 22, fill=c.paper, outline=c.ink, width=8)
    c.txt(514, 218, '</>', 'ExtraBold', 56, c.A, 'mm')
    for i in range(3):
        c.ln([(440, 290 + i * 30), (440 + [120, 90, 140][i], 290 + i * 30)], c.hair, 7)


def m_film(c):
    c.panel()
    c.rr(36, 170, 578, 260, 24, fill=c.paper, outline=c.ink, width=8)
    for i in range(3):
        x = 62 + i * 182
        c.rr(x, 208, 164, 132, 12, fill=c.tint if i == 1 else None, outline=c.A if i == 1 else c.hair, width=6)
        if i == 1:
            c.play(x + 86, 274, 28, c.A)
    for i in range(14):
        x = 70 + i * 40
        c.rr(x, 182, 24, 14, 4, fill=c.hair)
        c.rr(x, 404, 24, 14, 4, fill=c.hair)
    c.txt(325, 484, 'React → frames → mp4', 'SemiBold', 27, MUTE, 'mm')


def m_nodes(c):
    c.panel()
    P = [(56, 250), (238, 128), (238, 372), (420, 250), (580, 250)]
    for a, b in [(0, 1), (0, 2), (1, 3), (2, 3), (3, 4)]:
        x1, y1 = P[a]; x2, y2 = P[b]
        mx = (x1 + x2) / 2
        c.ln([(x1 + 40, y1), (mx, y1), (mx, y2), (x2 - 40, y2)], c.hair, 6, cap=False)
    for i, (x, y) in enumerate(P):
        c.rr(x - 40, y - 40, 80, 80, 22, fill=c.A if i == 3 else c.paper, outline=c.A if i == 3 else c.ink, width=7)
        c.dot(x, y, 10, fill=BG if i == 3 else c.A)
    c.txt(326, 506, 'trigger → app → output', 'SemiBold', 27, MUTE, 'mm')


def m_templates(c):
    c.panel()
    for r in range(2):
        for col in range(3):
            x, y = 52 + col * 188, 100 + r * 210
            hi = (r == 0 and col == 1)
            c.rr(x, y, 168, 178, 20, fill=c.tint if hi else c.paper, outline=c.A if hi else c.ink, width=6)
            c.dot(x + 34, y + 40, 13, fill=c.A if hi else c.hair)
            c.ln([(x + 60, y + 40), (x + 136, y + 40)], c.A if hi else c.hair, 7)
            c.ln([(x + 22, y + 92), (x + 146, y + 92)], c.hair, 7)
            c.ln([(x + 22, y + 124), (x + 108, y + 124)], c.hair, 7)
    c.txt(326, 534, '280+ templates', 'SemiBold', 27, MUTE, 'mm')


def m_rag(c):
    c.panel()
    # DB 원통
    c.rr(44, 168, 150, 188, 20, fill=c.paper, outline=c.ink, width=8)
    c.ring(119, 180, 75, 26, fill=c.tint, outline=c.ink, width=8)
    c.arc(119, 300, 75, 26, 0, 180, c.ink, 8)
    c.arrow_r(216, 262, 292, c.ink, 8, 22)
    c.rr(306, 206, 150, 112, 26, fill=c.tint, outline=c.A, width=8)
    c.dot(352, 262, 10, fill=c.A); c.dot(380, 262, 10, fill=c.A); c.dot(408, 262, 10, fill=c.A)
    c.arrow_r(476, 262, 540, c.ink, 8, 22)
    c.rr(470, 86, 150, 104, 30, fill=c.paper, outline=c.ink, width=7)
    c.ln([(494, 122), (592, 122)], c.hair, 7)
    c.ln([(494, 152), (560, 152)], c.hair, 7)
    c.rr(470, 336, 150, 104, 16, fill=c.paper, outline=c.ink, width=7)
    c.ln([(492, 372), (596, 372)], c.hair, 7)
    c.ln([(492, 402), (560, 402)], c.hair, 7)
    c.txt(326, 500, '검색 → 근거 → 답', 'SemiBold', 27, MUTE, 'mm')


def _terminal(c, glyph):
    c.panel()
    c.rr(40, 84, 570, 432, 28, fill=c.paper, outline=c.ink, width=8)
    c.ln([(40, 152), (610, 152)], c.hair, 6, cap=False)
    for i in range(3):
        c.dot(84 + i * 32, 118, 9, fill=c.A if i == 0 else c.hair)
    c.txt(82, 214, '$', 'ExtraBold', 46, c.A, 'lm')
    c.ln([(122, 214), (360, 214)], c.ink, 9, cap=False)
    c.ln([(372, 190), (372, 240)], c.A, 8)
    for i, wid in enumerate([420, 330, 470]):
        c.ln([(82, 292 + i * 52), (82 + wid, 292 + i * 52)], c.hair, 8)
    if glyph == 'spark':
        c.spark(520, 350, 46, c.A)
        c.spark(574, 300, 20, c.tint2)
    else:
        c.ring(520, 320, 18, outline=c.A, width=8)
        c.ln([(538, 320), (574, 320), (574, 372)], c.A, 8)
        c.dot(574, 392, 18, fill=c.A)


def m_terminal_gemini(c):
    _terminal(c, 'spark')


def m_terminal_claude(c):
    _terminal(c, 'branch')


def m_book(c):
    c.panel()
    c.rr(60, 122, 246, 360, 18, fill=c.paper, outline=c.ink, width=8)
    c.rr(344, 122, 246, 360, 18, fill=c.paper, outline=c.ink, width=8)
    c.ln([(306, 122), (306, 482)], c.hair, 0, cap=False)
    c.rr(300, 122, 16, 360, 0, fill=c.A)
    for i in range(5):
        c.ln([(92, 176 + i * 54), (276, 176 + i * 54)], c.ink if i == 0 else c.hair, 8)
        c.ln([(372, 176 + i * 54), (556 if i != 4 else 480, 176 + i * 54)], c.ink if i == 0 else c.hair, 8)
    c.rr(478, 124, 34, 96, 8, fill=c.tint2, outline=c.A, width=5)


def m_layers(c):
    c.panel()
    for i in range(3):
        y = 118 + i * 104
        c.rr(70, y, 430, 84, 20, fill=c.tint if i == 0 else c.paper, outline=c.A if i == 0 else c.ink, width=7)
        c.txt(104, y + 42, '%d' % (i + 1), 'ExtraBold', 32, c.A if i == 0 else c.ink, 'lm')
        c.ln([(148, y + 42), (148 + [300, 250, 280][i], y + 42)], c.A if i == 0 else c.hair, 8)
    c.ln([(70, 490), (590, 490)], c.hair, 6)
    c.rr(70, 516, 130, 40, 20, fill=c.tint2, outline=None)
    c.ln([(92, 536), (176, 536)], c.A, 6)


def m_plug(c):
    c.panel()
    c.rr(90, 210, 190, 170, 30, fill=c.paper, outline=c.ink, width=8)
    c.ln([(280, 250), (340, 250)], c.A, 14)
    c.ln([(280, 340), (340, 340)], c.A, 14)
    c.dot(282, 250, 12, fill=c.A)
    c.dot(282, 340, 12, fill=c.A)
    c.rr(388, 190, 172, 210, 30, fill=c.tint, outline=c.A, width=8)
    c.dot(420, 250, 13, fill=c.A)
    c.dot(420, 340, 13, fill=c.A)
    c.ln([(90, 260), (54, 260)], c.hair, 10)
    c.ln([(90, 330), (54, 330)], c.hair, 10)
    c.txt(325, 476, 'MCP · tools', 'SemiBold', 28, MUTE, 'mm')


def m_graph(c):
    c.panel()
    P = [(96, 170), (250, 300), (96, 440), (440, 290), (560, 170), (560, 430)]
    for a, b in [(0, 1), (2, 1), (1, 3), (3, 4), (3, 5)]:
        c.ln([P[a], P[b]], c.hair, 6, cap=False)
    labs = ['img', 'ks', 'mask', 'out', 'png', 'gif']
    for i, (x, y) in enumerate(P):
        c.rr(x - 46, y - 34, 92, 68, 18, fill=c.A if i == 3 else c.paper, outline=c.A if i == 3 else c.ink, width=7)
        c.txt(x, y, labs[i], 'SemiBold', 29, BG if i == 3 else c.ink, 'mm')


def m_apps(c):
    c.panel()
    for r in range(2):
        for col in range(3):
            x, y = 54 + col * 188, 100 + r * 210
            hi = (r == 0 and col == 0)
            c.rr(x, y, 168, 178, 24, fill=c.A if hi else c.paper, outline=c.A if hi else c.ink, width=7)
            colr = BG if hi else c.A
            k = r * 3 + col
            if k % 4 == 0:
                c.ring(x + 84, y + 89, 34, outline=colr, width=8)
            elif k % 4 == 1:
                c.poly([(x + 84, y + 48), (x + 122, y + 124), (x + 46, y + 124)], fill=colr)
            elif k % 4 == 2:
                c.ln([(x + 52, y + 112), (x + 84, y + 70), (x + 116, y + 112)], colr, 9)
                c.ln([(x + 52, y + 112), (x + 116, y + 112)], colr, 9)
            else:
                c.rr(x + 52, y + 58, 64, 64, 16, fill=colr)
    c.txt(326, 534, '100+ apps', 'SemiBold', 27, MUTE, 'mm')


def m_browser(c):
    c.panel()
    c.rr(44, 84, 562, 432, 26, fill=c.paper, outline=c.ink, width=8)
    c.ln([(44, 152), (606, 152)], c.hair, 6, cap=False)
    c.rr(78, 108, 300, 30, 15, fill=c.tint, outline=None)
    c.ln([(94, 123), (300, 123)], c.A, 6)
    c.rr(86, 204, 250, 64, 16, fill=c.tint, outline=c.A, width=6)
    c.ln([(108, 236), (260, 236)], c.A, 8)
    c.rr(86, 302, 360, 44, 12, fill=None, outline=c.hair, width=6)
    c.rr(86, 368, 300, 44, 12, fill=None, outline=c.hair, width=6)
    # 커서 + 클릭 파문
    c.ring(398, 250, 58, outline=c.A, width=6)
    c.ring(398, 250, 24, outline=c.A, width=6)
    c.poly([(410, 232), (410, 330), (440, 298), (466, 348), (490, 336), (464, 288), (506, 284)], fill=c.ink)


def m_index_ai(c):
    c.panel()
    c.rr(56, 84, 150, 150, 26, fill=c.A, outline=c.A, width=7)
    c.txt(131, 159, 'AI', 'ExtraBold', 62, BG, 'mm')
    c.rr(56, 264, 150, 150, 26, fill=c.paper, outline=c.ink, width=7)
    c.txt(131, 339, 'RAG', 'ExtraBold', 44, c.ink, 'mm')
    rows = ['모델 사용법', '프롬프트 모음', '에이전트 스킬', 'MCP · 도구']
    for i, lab in enumerate(rows):
        y = 110 + i * 100
        c.txt(262, y, '0%d' % (i + 1), 'ExtraBold', 30, c.A, 'lm')
        c.txt(326, y, lab, 'SemiBold', 34, c.ink, 'lm')
        c.ln([(262, y + 44), (590, y + 44)], c.hair, 5)


MOTIFS = {
    'gem': m_gem, 'voice': m_voice, 'deck': m_deck, 'spec': m_spec, 'slash': m_slash,
    'comic': m_comic, 'sources': m_sources, 'swatch': m_swatch, 'calendar': m_calendar,
    'monitor': m_monitor, 'checklist': m_checklist, 'brief': m_brief, 'gauge': m_gauge,
    'timeline': m_timeline, 'picks5': m_picks5, 'vertical': m_vertical, 'timecode': m_timecode,
    'avatar': m_avatar, 'wireframe': m_wireframe, 'slide': m_slide, 'magazine': m_magazine,
    'figma2code': m_figma2code, 'tokens': m_tokens, 'shot2code': m_shot2code, 'film': m_film,
    'nodes': m_nodes, 'templates': m_templates, 'rag': m_rag, 'terminal_gemini': m_terminal_gemini,
    'terminal_claude': m_terminal_claude, 'book': m_book, 'layers': m_layers, 'plug': m_plug,
    'graph': m_graph, 'apps': m_apps, 'browser': m_browser, 'index_ai': m_index_ai,
}

# 파일명 → (시리즈, kicker, 제목, 부제, meta, 강조색 키, 모티프)
INS_SERIES = '오늘의 인사이트 허브'
PB_SERIES = 'AI 활용법 · GitHub 추천'

THUMBS = {
    # ── 오늘의 인사이트 허브 (썸네일 없던 카드 4건) ──
    'ins-gems-to-skills': ('ins', 'GOOGLE 공식 · AI', 'Gems가 스킬로 바뀐다', '지시문은 미리 옮겨 두고, 캔버스에서는 아직', 'AI · 2026.11.19', 'AI', 'gem'),
    'ins-brandvoice': ('ins', 'AI · 브랜딩', '로고가 없어도 알아보는 말투', '브랜드 보이스가 아이덴티티가 된다', '브랜딩 · 2026.12.09', '브랜딩', 'voice'),
    'ins-publy-annual-review': ('ins', '퍼블리 · 뉴스레터', '메일·회의록을 성과 발표 PPT로', '올해 뭐 했냐는 질문에 답하는 법', '사업 · 2026.12.02', '사업', 'deck'),
    'ins-speckit': ('ins', 'GITHUB · SPEC KIT', '‘만들어 줘’ 대신 명세부터', 'constitution → spec → plan → tasks', 'AI · 2026.12.09', 'AI', 'spec'),

    # ── AI 활용법 · GitHub 추천 (SNS·블로그 14) ──
    'pb-x-gemini-chrome-skill': ('pb', 'X · @smartzgh', '크롬 안 Gemini 스킬 3가지', '대화로 만들고, 첨부하고, 자동 적용', 'SNS · 2026.12.11', '외주·디자인', 'slash'),
    'pb-x-notebooklm-comic': ('pb', 'X · @665162', 'PDF·노트를 멀티컷 만화로', 'NotebookLM Studio → Comic', 'SNS · 2026.12.11', '글반장', 'comic'),
    'pb-x-notebooklm-g4': ('pb', 'X · @xwbbb8', 'NotebookLM이 Gemini 4로', '출처 600개 · 환각 감소 주장(검증 필요)', 'SNS · 2026.12.11', '업무 시스템', 'sources'),
    'pb-x-prompt-reference': ('pb', 'X · @Andrew_Blumson', '‘예쁘게 해줘’는 통하지 않는다', '레퍼런스와 정확한 단어, 그리고 반복', 'SNS · 2026.12.11', '외주·디자인', 'swatch'),
    'pb-blog-pickle-month': ('pb', '블로그 · 니스럭키데이즈', '한 달 쓰면 생기는 발행 흐름', '새벽 4시 쇼츠 예약 · 티스토리 하루 3편', '블로그 · 2026.12.04', '글반장', 'calendar'),
    'pb-blog-pickle-7days': ('pb', '블로그 · bysoohanmoo', '7일 써본 피클 5기능', '경쟁사 모니터링이 제일 실무적', '블로그 · 2026.11.13', '뉴랑마켓', 'monitor'),
    'pb-blog-pickle-check': ('pb', '블로그 · datapopcorn', '첫 일 맡기기 — 결과는 검산', '캘린더 하나부터, 출처는 직접 누른다', '블로그 · 2026.10.26', '업무 시스템', 'checklist'),
    'pb-blog-pickle-5': ('pb', '블로그 · jjung3.tistory', '브리핑은 형식으로 고정한다', '한 번 정해 두면 매일 같은 순서로', '블로그 · 2026.11.27', '일상 자동화', 'brief'),
    'pb-blog-pickle-10days': ('pb', '블로그 · mamal1.tistory', '한도는 운영 규칙으로 관리한다', '확인 · 초안 · 되돌리기 어려운 실행', '블로그 · 2026.11.20', '일상 자동화', 'gauge'),
    'pb-note-muse-mv': ('pb', 'note · hana_etc', '영상·곡·가사를 말로 완성', '8초 영상 + SUNO + Muse 편집', '블로그 · 2026.11.08', '뉴랑마켓', 'timeline'),
    'pb-note-muse-halloween': ('pb', 'note · kouchun888', '아이디어 5개, 번호로 고르기', '‘3번으로 만들어줘’ — 9:16 재제작', '블로그 · 2026.10.31', '글반장', 'picks5'),
    'pb-blog-muse-clip': ('pb', '블로그 · 조각보', '10초 클립과 GIF를 한 번에', '5~10초 영상, 채팅으로 자르고 붙이고', '블로그 · 2026.12.10', '뉴랑마켓', 'vertical'),
    'pb-note-muse-43': ('pb', 'note · noel_ai_lab', '초 단위 지시가 결과를 가른다', '레퍼런스 이미지 + 10초를 5구간으로', '블로그 · 2026.10.24', '뉴랑마켓', 'timecode'),
    'pb-velog-muse-avatar': ('pb', 'velog · @mimic1995', '아바타, 아직은 일관성이 흔들', '생성은 되지만 외형과 동작이 번갈아', '블로그 · 날짜 미표기', '뉴랑마켓', 'avatar'),

    # ── AI 활용법 · GitHub 추천 (GitHub 19) ──
    'pb-gh-uiux': ('pb', 'GITHUB · MIT', 'ui-ux-pro-max-skill', '여러 플랫폼 UI/UX 설계 스킬', '★ 162,484', '외주·디자인', 'wireframe'),
    'pb-gh-pptx': ('pb', 'GITHUB · MIT', 'ppt-master', '문서와 주제를 네이티브 PPT로', '★ 83,953', '외주·디자인', 'slide'),
    'pb-gh-guizang-ppt': ('pb', 'GITHUB · AGPL-3.0', 'guizang-ppt-skill', '매거진·스위스 레이아웃 HTML 슬라이드', '★ 31,218', '글반장', 'magazine'),
    'pb-gh-figma-mcp': ('pb', 'GITHUB · MIT', 'Figma-Context-MCP', 'Figma 레이아웃을 AI 코딩 도구로', '★ 16,430', '외주·디자인', 'figma2code'),
    'pb-gh-design-extract': ('pb', 'GITHUB · MIT', 'design-extract', '사이트에서 디자인 토큰·WCAG 점검', '★ 5,312', '외주·디자인', 'tokens'),
    'pb-gh-s2c': ('pb', 'GITHUB · MIT', 'screenshot-to-code', '스크린샷을 HTML·React 코드로', '★ 81,749', '외주·디자인', 'shot2code'),
    'pb-gh-remotion': ('pb', 'GITHUB', 'remotion', 'React로 영상 — 같은 포맷, 다른 문장', '★ 78,965', '글반장', 'film'),
    'pb-gh-n8n': ('pb', 'GITHUB', 'n8n', '400개 서비스를 잇는 워크플로 자동화', '★ 213,846', '업무 시스템', 'nodes'),
    'pb-gh-n8n-templates': ('pb', 'GITHUB', 'awesome-n8n-templates', 'n8n 템플릿 280여 개', '★ 26,784', '업무 시스템', 'templates'),
    'pb-gh-dify': ('pb', 'GITHUB', 'dify', '에이전트·RAG 파이프라인을 한 화면에', '★ 162,855', '글반장', 'rag'),
    'pb-gh-gemini-cli': ('pb', 'GITHUB · Apache-2.0', 'gemini-cli', '터미널 속 Gemini 에이전트', '★ 109,908', '업무 시스템', 'terminal_gemini'),
    'pb-gh-gemini-cookbook': ('pb', 'GITHUB · Apache-2.0', 'gemini cookbook', 'Gemini API 예제·가이드', '★ 18,191', '업무 시스템', 'book'),
    'pb-gh-claude-code': ('pb', 'GITHUB', 'claude-code', '터미널에서 저장소를 고치는 에이전트', '★ 158,984', '업무 시스템', 'terminal_claude'),
    'pb-gh-prompt-guide': ('pb', 'GITHUB · MIT', 'Prompt-Engineering-Guide', '프롬프트·컨텍스트 엔지니어링 가이드', '★ 80,693', '업무 시스템', 'layers'),
    'pb-gh-mcp-servers': ('pb', 'GITHUB · MIT', 'awesome-mcp-servers', 'MCP 서버 카탈로그', '★ 99,051', '업무 시스템', 'plug'),
    'pb-gh-comfyui': ('pb', 'GITHUB · GPL-3.0', 'ComfyUI', '노드 그래프 이미지 파이프라인', '★ 150,898', '뉴랑마켓', 'graph'),
    'pb-gh-llm-apps': ('pb', 'GITHUB · Apache-2.0', 'awesome-llm-apps', '돌려볼 수 있는 AI 앱 100여 개', '★ 147,638', '업무 시스템', 'apps'),
    'pb-gh-browser-use': ('pb', 'GITHUB · MIT', 'browser-use', '에이전트가 브라우저를 직접 조작', '★ 123,240', '업무 시스템', 'browser'),
    'pb-gh-ai-guide': ('pb', 'GITHUB', 'ai-guide', '중문 AI 자료·프롬프트·RAG 정리', '★ 22,819', '업무 시스템', 'index_ai'),
}


def wrap_text(draw, text, font, max_w):
    """어절 단위 줄바꿈. 한 어절이 너무 길면(영문 저장소 이름) 통째로 한 줄."""
    if draw.textlength(text, font=font) <= max_w:
        return [text]
    words = text.split(' ')
    if len(words) == 1:
        return [text]
    lines, cur = [], ''
    for w in words:
        cand = (cur + ' ' + w).strip()
        if draw.textlength(cand, font=font) <= max_w or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def fit_head(draw, text, max_w=768, max_lines=3, start=84, floor=46):
    """제목 크기를 폭에 맞춰 조정한다."""
    size = start
    while size >= floor:
        font = F('ExtraBold', size)
        lines = wrap_text(draw, text, font, max_w)
        widest = max(draw.textlength(l, font=font) for l in lines)
        if widest <= max_w and len(lines) <= max_lines:
            return size, lines
        size -= 2
    font = F('ExtraBold', floor)
    return floor, wrap_text(draw, text, font, max_w)


def render(name, spec, out_dir=OUT, preview_scale=1.0):
    series, kicker, head, sub, meta, acc_key, motif = spec
    accent = ACC.get(acc_key, ACC['업무 시스템'])
    img = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(img)

    # 오른쪽 모티프
    MOTIFS[motif](C(img, d, accent))

    # 왼쪽 텍스트
    x = 96
    d.rectangle([x, 100, x + 18, 118], fill=accent)
    d.text((x + 34, 109), kicker, font=F('SemiBold', 26), fill=accent, anchor='lm')

    hsize, lines = fit_head(d, head)
    hy = 168
    lh = int(hsize * 1.16)
    for l in lines:
        d.text((x, hy), l, font=F('ExtraBold', hsize), fill=INK, anchor='la')
        hy += lh
    sy = hy + 12
    if sub:
        ssize = 34 if len(lines) <= 2 else 30
        for l in wrap_text(d, sub, F('SemiBold', ssize), 768)[:2]:
            d.text((x, sy), l, font=F('SemiBold', ssize), fill=SUB, anchor='la')
            sy += int(ssize * 1.42)

    # 하단 꼬리말
    d.line([(x, 792), (W - 96, 792)], fill=HAIR, width=2)
    d.text((x, 836), INS_SERIES if series == 'ins' else PB_SERIES, font=F('Medium', 24), fill=MUTE, anchor='lm')
    d.text((W - 96, 836), meta, font=F('Medium', 24), fill=MUTE, anchor='rm')

    out = img.resize((800, 450), Image.LANCZOS)
    if preview_scale != 1.0:
        out = out.resize((int(800 * preview_scale), int(450 * preview_scale)), Image.LANCZOS)
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, name + '.webp')
    out.save(path, 'WEBP', quality=82, method=6)
    return path


def main():
    os.makedirs(OUT, exist_ok=True)
    total = 0
    for name, spec in THUMBS.items():
        p = render(name, spec)
        total += os.path.getsize(p)
    print('generated %d thumbs, %.1f KB total' % (len(THUMBS), total / 1024))


if __name__ == '__main__':
    main()
