# Reference implementation of the channel look chosen on Dec 11, 2026 ("Scarier Sample", Mothman).
# Black 1080x1920 frame, white title at top, 1080x636 widescreen story panel at y=640, flat vector art with thin dark outlines,
# dark cold palette, falling snow/particles, grain, heavy vignette, glow layer for eyes/lights, quiet slow-burn shots then one jump.
# Scheduled runs: reuse these helpers (surf/arr/fillo/snow/glowmix/person_back/phone/title_layer/mark) and write new
# setting/creature drawing functions for each cryptid. Run: python3 style_kit.py still 50 200 ... | video A B out.mp4

import math, random, sys, subprocess
import numpy as np, cv2, cairocffi as cairo
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
PW, PH, PY = 1080, 636, 640          # letterboxed panel
DUR = 14.0; N = int(DUR * FPS)
OL = (0.11, 0.12, 0.17)               # outline
def hx(h, a=None):
    h = h.lstrip('#'); c = tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return c if a is None else c + (a,)
def lerp(a, b, t): return a + (b - a) * t
def ease(t): t = min(max(t, 0), 1); return t * t * (3 - 2 * t)

BOLD = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
SEMI = '/usr/share/fonts/truetype/google-fonts/Poppins-Medium.ttf'

def surf():
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, PW, PH); return s, cairo.Context(s)
def arr(s):
    s.flush(); return np.ndarray((PH, PW, 4), np.uint8, s.get_data())[:, :, :3].copy()

def fillo(c, col, lw=3.0):
    c.set_source_rgb(*hx(col)); c.fill_preserve(); c.set_source_rgb(*OL); c.set_line_width(lw); c.stroke()

SNOW = [(random.Random(k).uniform(0, PW), random.Random(k + 1).uniform(0, PH), random.Random(k + 2).uniform(1.0, 2.6), random.Random(k + 3).uniform(0.5, 1.3)) for k in range(160)]
def snow(c, t, wind=25):
    for x, y, r, sp in SNOW:
        xx = (x + t * wind * sp + math.sin(t * 1.3 + y) * 6) % PW
        yy = (y + t * 45 * sp) % PH
        c.arc(xx, yy, r, 0, 2 * math.pi); c.set_source_rgba(0.85, 0.88, 0.95, 0.55); c.fill()

# ---------------- wide roadside scene ----------------
def sky_ground(c):
    g = cairo.LinearGradient(0, 0, 0, 300)
    g.add_color_stop_rgb(0, *hx('#0d1220')); g.add_color_stop_rgb(1, *hx('#323d58'))
    c.rectangle(0, 0, PW, 300); c.set_source(g); c.fill()
    # stars
    r = random.Random(2)
    for _ in range(40):
        c.arc(r.uniform(0, PW), r.uniform(0, 200), r.uniform(0.6, 1.5), 0, 6.3); c.set_source_rgba(1, 1, 1, 0.5); c.fill()
    # treeline
    c.move_to(0, 300)
    r = random.Random(4); x = 0
    while x < PW + 20:
        h = r.uniform(14, 40); c.line_to(x, 300 - h * 0.4); c.line_to(x + 7, 300 - h); c.line_to(x + 14, 300 - h * 0.4); x += r.uniform(10, 22)
    c.line_to(PW, 300); c.line_to(PW, 312); c.line_to(0, 312); c.close_path(); c.set_source_rgb(*hx('#1f2638')); c.fill()
    # snowy field
    g = cairo.LinearGradient(0, 305, 0, PH)
    g.add_color_stop_rgb(0, *hx('#5d6883')); g.add_color_stop_rgb(1, *hx('#7c87a1'))
    c.rectangle(0, 305, PW, PH); c.set_source(g); c.fill()

def pole(c, x, base, h, crossbar=True):
    c.rectangle(x - 5, base - h, 10, h); fillo(c, '#3a2f2a', 2)
    if crossbar:
        c.rectangle(x - 42, base - h + 16, 84, 7); fillo(c, '#3a2f2a', 2)

def road(c):
    c.rectangle(0, 430, PW, 120); c.set_source_rgb(*hx('#3b404d')); c.fill()
    c.rectangle(0, 424, PW, 8); c.set_source_rgb(*hx('#d6dbe6')); c.fill()
    c.rectangle(0, 548, PW, 10); c.set_source_rgb(*hx('#d6dbe6')); c.fill()
    for x in range(-20, PW, 90):
        c.rectangle(x, 486, 48, 6); c.set_source_rgb(*hx('#d8b64a')); c.fill()

def car(c, x, y, t, hazard_on, s=1.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(-150, 0); c.line_to(-150, -42); c.line_to(-95, -48); c.line_to(-60, -88); c.line_to(55, -88); c.line_to(95, -48)
    c.line_to(150, -42); c.line_to(150, 0); c.close_path(); fillo(c, '#6b7a8c')
    c.move_to(-52, -80); c.line_to(48, -80); c.line_to(80, -50); c.line_to(-84, -50); c.close_path(); fillo(c, '#26303f', 2.5)
    c.move_to(-2, -80); c.line_to(-2, -50); c.set_source_rgb(*OL); c.set_line_width(3); c.stroke()
    # snow on roof
    c.move_to(-58, -88); c.curve_to(-30, -98, 30, -98, 55, -88); c.close_path(); fillo(c, '#e9edf5', 2)
    for wx in (-95, 95):
        c.arc(wx, 0, 26, 0, 6.3); fillo(c, '#1c2029', 3); c.arc(wx, 0, 10, 0, 6.3); c.set_source_rgb(*hx('#8a93a3')); c.fill()
    col = '#ffb030' if hazard_on else '#7a5a2a'
    for hx0 in (-150, 144):
        c.rectangle(hx0, -38, 8, 14); c.set_source_rgb(*hx(col)); c.fill()
    c.restore()

def person_back(c, x, y, s, t, coat='#c9a227'):
    br = 1 + 0.012 * math.sin(t * 2.2)
    c.save(); c.translate(x, y); c.scale(s, s * br)
    # legs
    for lx in (-22, 8):
        c.rectangle(lx, -40, 16, 40); fillo(c, '#2c3448', 2.5)
    # coat
    c.move_to(-45, -38); c.curve_to(-50, -110, -40, -150, 0, -155); c.curve_to(40, -150, 50, -110, 45, -38); c.close_path(); fillo(c, coat)
    # backpack
    c.move_to(-26, -60); c.line_to(-28, -125); c.curve_to(-20, -135, 20, -135, 28, -125); c.line_to(26, -60); c.close_path(); fillo(c, '#3d4a63', 2.5)
    c.rectangle(-16, -100, 32, 22); fillo(c, '#33405a', 2)
    # hood
    c.arc(0, -168, 30, 0, 6.3); fillo(c, coat)
    c.move_to(-14, -192); c.curve_to(0, -200, 10, -198, 18, -186); c.set_source_rgba(1, 1, 1, 0.25); c.set_line_width(3); c.stroke()
    c.restore()

def mothman(c, x, y, s, wings=0.0, eyes=1.0, glow=None):
    """dark silhouette with subtle detail; wings 0=folded, 1=spread"""
    c.save(); c.translate(x, y); c.scale(s, s)
    sp = lerp(0.25, 1.0, wings)
    for sd in (-1, 1):
        c.move_to(sd * 18, -95)
        c.curve_to(sd * 60 * sp, -150, sd * 150 * sp, -150, sd * 175 * sp, -120)
        c.curve_to(sd * 150 * sp, -90, sd * 140 * sp, -60, sd * 120 * sp, -30)
        c.curve_to(sd * 90 * sp, -45, sd * 60 * sp, -20, sd * 22, -25)
        c.close_path(); fillo(c, '#14161d', 2.5)
        # vein hints
        c.move_to(sd * 22, -90); c.line_to(sd * 150 * sp, -125); c.move_to(sd * 22, -80); c.line_to(sd * 125 * sp, -40)
        c.set_source_rgba(0.35, 0.37, 0.45, 0.6); c.set_line_width(1.5); c.stroke()
    # body
    c.move_to(-26, -100); c.curve_to(-30, -125, 30, -125, 26, -100); c.line_to(30, -20); c.line_to(18, 30); c.line_to(6, 30); c.line_to(0, 0)
    c.line_to(-6, 30); c.line_to(-18, 30); c.line_to(-30, -20); c.close_path(); fillo(c, '#14161d', 2.5)
    # antennae
    for sd in (-1, 1):
        c.move_to(sd * 8, -118); c.curve_to(sd * 14, -135, sd * 24, -142, sd * 32, -146); c.set_source_rgb(*hx('#14161d')); c.set_line_width(2.5); c.stroke()
    c.restore()
    if eyes > 0:
        for sd in (-1, 1):
            ex, ey = x + sd * 9 * s, y - 104 * s
            if glow is not None:
                glow.save(); glow.translate(ex, ey); glow.scale(1, 0.6); glow.arc(0, 0, 9 * s, 0, 6.3); glow.restore(); glow.set_source_rgba(1, 0.1, 0.05, eyes); glow.fill()
            c.save(); c.translate(ex, ey); c.scale(1, 0.55 * eyes + 0.02); c.arc(0, 0, 6 * s, 0, 6.3); c.restore()
            c.set_source_rgb(1, 0.2 * eyes + 0.05, 0.1); c.fill()

def wide(t, pole_moth, eyes_treeline=0.0, cam=0.0, field_moth=0.0):
    s, c = surf(); gs, g = surf(); g.set_source_rgb(0, 0, 0); g.paint()
    z = 1 + cam / 900
    c.save(); c.translate(PW / 2, PH * 0.6); c.scale(z, z); c.translate(-PW / 2, -PH * 0.6); g.save(); g.set_matrix(c.get_matrix())
    sky_ground(c)
    # far fence
    for x in range(0, PW + 200, 70):
        c.rectangle(x, 360, 4, 30); c.set_source_rgb(*hx('#2b2f3a')); c.fill()
    c.rectangle(0, 368, PW + 200, 2.5); c.fill(); c.rectangle(0, 380, PW + 200, 2.5); c.fill()
    if eyes_treeline > 0:
        for ex in (700, 712):
            c.arc(ex, 292, 2.4, 0, 6.3); c.set_source_rgba(1, 0.15, 0.08, eyes_treeline); c.fill()
            g.arc(ex, 292, 5, 0, 6.3); g.set_source_rgba(1, 0.1, 0.05, eyes_treeline); g.fill()
    # power line
    pole(c, 820, 430, 300)
    pole(c, 200, 430, 300)
    c.move_to(150, 150); c.curve_to(400, 175, 620, 175, 870, 150); c.move_to(250, 150); c.curve_to(450, 172, 600, 172, 780, 150)
    c.set_source_rgb(*OL); c.set_line_width(1.6); c.stroke()
    if field_moth > 0:
        mothman(c, 610, 395, 0.95 + 0.0 * field_moth, wings=0.15, eyes=field_moth, glow=g)
    if pole_moth:
        mothman(c, 820, 130, 0.62, wings=0.0, eyes=1.0, glow=g)
    road(c)
    hz = int(t * 1.6) % 2 == 0
    car(c, 760, 520, t, hz)
    if hz:
        for gx in (610, 904):
            g.arc(gx, 488, 16, 0, 6.3); g.set_source_rgba(1, 0.6, 0.1, 0.8); g.fill()
    # mailbox + person
    c.rectangle(300, 560, 8, 60); fillo(c, '#3a2f2a', 2)
    c.rectangle(282, 532, 44, 30); fillo(c, '#4a5568', 2.5)
    person_back(c, 430, 640, 1.25, t)
    c.restore(); g.restore()
    snow(c, t)
    return arr(s), arr(gs)

# ---------------- phone close-up ----------------
_tc = {}
def ptext(txt, size, font=BOLD, col=(30, 30, 30)):
    k = (txt, size, font, col)
    if k not in _tc:
        f = ImageFont.truetype(font, size); bb = f.getbbox(txt)
        im = Image.new('RGBA', (bb[2] + 6, bb[3] + 8), (0, 0, 0, 0)); ImageDraw.Draw(im).text((2, 2), txt, font=f, fill=col)
        _tc[k] = np.array(im)
    return _tc[k]
def blit(img, spr, cx, cy):
    h, w = spr.shape[:2]; x0, y0 = int(cx - w / 2), int(cy - h / 2)
    if x0 < 0 or y0 < 0 or x0 + w > img.shape[1] or y0 + h > img.shape[0]: return
    a = spr[:, :, 3:4] / 255.0; reg = img[y0:y0 + h, x0:x0 + w].astype(np.float32)
    img[y0:y0 + h, x0:x0 + w] = (reg * (1 - a) + spr[:, :, 2::-1] * a).astype(np.uint8)

def phone(t, mins, red_reflect=0.0, title='Tow Tracker', sub='Tow truck'):
    s, c = surf(); gs, g = surf(); g.set_source_rgb(0, 0, 0); g.paint()
    # snowy ground looking down
    gg = cairo.LinearGradient(0, 0, 0, PH); gg.add_color_stop_rgb(0, *hx('#4f5a74')); gg.add_color_stop_rgb(1, *hx('#66718c'))
    c.set_source(gg); c.paint()
    # footprints
    for fx, fy in ((380, 120), (430, 40), (700, 90), (650, 10)):
        c.save(); c.translate(fx, fy); c.scale(0.6, 1); c.arc(0, 0, 40, 0, 6.3); c.restore(); c.set_source_rgba(0.45, 0.5, 0.62, 0.35); c.fill()
    # shoes
    for sx in (480, 600):
        c.save(); c.translate(sx, 560); c.scale(1, 1.25); c.arc(0, 0, 40, 0, 6.3); c.restore(); fillo(c, '#b33a3a')
        c.save(); c.translate(sx, 545); c.scale(1, 0.6); c.arc(0, 0, 26, 0, 6.3); c.restore(); fillo(c, '#f2f2f2', 2)
    # sleeves
    c.move_to(300, PH); c.curve_to(330, 560, 420, 560, 470, 590); c.line_to(470, PH); c.close_path(); fillo(c, '#c9a227')
    c.move_to(780, PH); c.curve_to(750, 560, 660, 560, 610, 590); c.line_to(610, PH); c.close_path(); fillo(c, '#c9a227')
    dy = math.sin(t * 1.8) * 3
    c.save(); c.translate(0, dy)
    # hands behind phone
    for sd in (-1, 1):
        bx = 540 + sd * 120
        c.move_to(bx, 300); c.curve_to(bx + sd * 40, 300, bx + sd * 55, 360, bx + sd * 60, 470)
        c.curve_to(bx + sd * 70, 560, bx + sd * 40, 600, bx + sd * 10, 600); c.line_to(bx - sd * 10, 520); c.close_path(); fillo(c, '#e3a27f')
        for k in range(3):
            fy = 330 + k * 42
            c.move_to(bx + sd * 6, fy); c.curve_to(bx + sd * 34, fy - 6, bx + sd * 40, fy + 20, bx + sd * 8, fy + 26)
            c.close_path(); fillo(c, '#e8ad8a', 2.5)
    # phone
    x0, y0, w, h = 420, 40, 240, 470
    def rr(x, y, w, h, r):
        c.new_sub_path(); c.arc(x + w - r, y + r, r, -1.57, 0); c.arc(x + w - r, y + h - r, r, 0, 1.57); c.arc(x + r, y + h - r, r, 1.57, 3.14); c.arc(x + r, y + r, r, 3.14, 4.71); c.close_path()
    rr(x0, y0, w, h, 30); fillo(c, '#1b1e26', 3)
    rr(x0 + 10, y0 + 10, w - 20, h - 20, 22); c.set_source_rgb(*hx('#f7f7f5')); c.fill()
    c.rectangle(x0 + 10, y0 + 30, w - 20, 34); c.set_source_rgb(*hx('#f4c534')); c.fill()
    # map
    c.rectangle(x0 + 26, y0 + 78, w - 52, 120); c.set_source_rgb(*hx('#e4ebe3')); c.fill()
    c.move_to(x0 + 40, y0 + 110); c.curve_to(x0 + 120, y0 + 100, x0 + 120, y0 + 180, x0 + 200, y0 + 170)
    c.set_source_rgb(1, 1, 1); c.set_line_width(9); c.stroke_preserve(); c.set_source_rgb(*hx('#9aa9a0')); c.set_line_width(2); c.stroke()
    prog = lerp(0.1, 0.9, 1 - mins / 8)
    c.arc(x0 + 40 + 160 * prog, y0 + 110 + 60 * prog, 9, 0, 6.3); fillo(c, '#f4c534', 2)
    c.arc(x0 + 200, y0 + 170, 8, 0, 6.3); fillo(c, '#3b82f6', 2)
    # thumbs
    for sd in (-1, 1):
        c.save(); c.translate(540 + sd * 112, 455); c.rotate(-sd * 0.35); c.scale(0.5, 1); c.arc(0, 0, 32, 0, 6.3); c.restore(); fillo(c, '#e8ad8a', 2.5)
    c.restore()
    img = arr(s)
    x0, y0 = 420, int(40 + dy)
    blit(img, ptext(title, 17, BOLD, (40, 40, 40)), x0 + 120, y0 + 47)
    blit(img, ptext('6:51', 12, SEMI, (40, 40, 40)), x0 + 40, y0 + 20)
    blit(img, ptext(sub.upper(), 19, BOLD, (40, 40, 40)), x0 + 120, y0 + 228)
    blit(img, ptext(f'{mins} min', 54, BOLD, (20, 20, 20)), x0 + 120, y0 + 280)
    blit(img, ptext('to your location', 14, SEMI, (110, 110, 110)), x0 + 120, y0 + 325)
    if 0.9 < t < 1.0 or (red_reflect > 0.5 and int(t * 30) % 7 == 0):
        img[y0:y0 + 470, x0:x0 + 240] = (img[y0:y0 + 470, x0:x0 + 240] * 0.25).astype(np.uint8)
    if red_reflect > 0:  # red glow reflected on the glass
        ov = img.copy()
        cv2.ellipse(ov, (x0 + 150, y0 + 120), (40, 18), 0, 0, 360, (40, 40, 255), -1, cv2.LINE_AA)
        ov = cv2.GaussianBlur(ov, (0, 0), 14)
        m = np.zeros(img.shape[:2], np.float32); cv2.rectangle(m, (x0 + 10, y0 + 10), (x0 + 230, y0 + 460), 1, -1)
        a = (m * red_reflect * 0.6)[..., None]
        img = (img * (1 - a) + ov * a).astype(np.uint8)
    s2, c2 = surf(); a2 = np.ndarray((PH, PW, 4), np.uint8, s2.get_data()); a2[:, :, :3] = img; s2.mark_dirty()
    snow(c2, t, 10)
    return arr(s2), arr(gs)

# ---------------- final reveal: medium shot ----------------
def reveal(t):
    s, c = surf(); gs, g = surf(); g.set_source_rgb(0, 0, 0); g.paint()
    z = lerp(1.0, 1.06, ease(t / 3.0))
    c.save(); c.translate(PW / 2, PH / 2); c.scale(z, z); c.translate(-PW / 2, -PH / 2)
    g.save(); g.set_matrix(c.get_matrix())
    gr = cairo.LinearGradient(0, 0, 0, 360); gr.add_color_stop_rgb(0, *hx('#0b0f1b')); gr.add_color_stop_rgb(1, *hx('#2b3550'))
    c.rectangle(0, 0, PW, 360); c.set_source(gr); c.fill()
    c.rectangle(0, 340, PW, 20); c.set_source_rgb(*hx('#1f2638')); c.fill()
    gr = cairo.LinearGradient(0, 355, 0, PH); gr.add_color_stop_rgb(0, *hx('#56617c')); gr.add_color_stop_rgb(1, *hx('#717c96')); c.rectangle(0, 355, PW, PH); c.set_source(gr); c.fill()
    # car roof (big, close)
    hz = int((t + 0.3) * 1.6) % 2 == 0
    car(c, 640, 760, t, hz, s=2.6)
    # creature rising behind car, wings unfolding
    w = ease((t - 0.6) / 1.4)
    rise = ease(t / 1.0)
    mothman(c, 700, lerp(560, 470, rise), 2.3, wings=w, eyes=ease((t - 1.2) / 0.3), glow=g)
    # person (back), close, in front
    person_back(c, 330, 760, 2.6, t)
    c.restore(); g.restore()
    snow(c, t)
    return arr(s), arr(gs)

FUR = [(random.Random(k).uniform(-1, 1), random.Random(k + 50).uniform(-1, 1), random.Random(k + 90).uniform(0.6, 1.4)) for k in range(260)]
def face(t):
    s, c = surf(); gs, g = surf(); g.set_source_rgb(0, 0, 0); g.paint()
    c.set_source_rgb(*hx('#05070c')); c.paint()
    z = lerp(1.25, 1.0, ease(t / 0.18)) * (1 + 0.04 * t)
    jx = math.sin(t * 61) * 4 * (t < 0.6); jy = math.cos(t * 47) * 3 * (t < 0.6)
    c.save(); c.translate(PW / 2 + jx, PH * 0.55 + jy); c.scale(z, z); g.save(); g.set_matrix(c.get_matrix())
    w = ease(t / 0.25)
    for sd in (-1, 1):  # wings flaring behind head
        c.move_to(sd * 120, -40)
        c.curve_to(sd * 260, -260 * w - 40, sd * 520 * w + sd * 150, -300 * w, sd * (620 * w + 160), -180 * w)
        for k in range(6):
            tt = (k + 1) / 6
            c.line_to(sd * lerp(620 * w + 160, 160, tt) - sd * 30, lerp(-180 * w, 260, tt) - 20)
            c.line_to(sd * lerp(620 * w + 160, 160, tt), lerp(-180 * w, 260, tt) + 30)
        c.close_path(); fillo(c, '#0c0d12', 3)
    # head / shoulders: shaggy mass
    c.move_to(-260, PH); c.curve_to(-280, 100, -200, -230, 0, -250); c.curve_to(200, -230, 280, 100, 260, PH); c.close_path(); fillo(c, '#101117', 3)
    c.set_line_width(2.2)
    for fx, fy, l in FUR:
        x = fx * 230; y = -200 + (fy + 1) * 260
        if abs(x) > 240 - max(0, -y) * 0.5: continue
        c.move_to(x, y); c.curve_to(x + 6, y + 14 * l, x - 4, y + 26 * l, x + fx * 6, y + 36 * l)
        c.set_source_rgba(0.28, 0.29, 0.36, 0.75); c.stroke()
    # brow shadow
    c.move_to(-170, -95); c.curve_to(-60, -140, 60, -140, 170, -95); c.curve_to(60, -110, -60, -110, -170, -95); c.close_path(); c.set_source_rgb(0, 0, 0); c.fill()
    for sd in (-1, 1):
        c.move_to(sd * 30, -235); c.curve_to(sd * 60, -330, sd * 120, -370, sd * 170, -390)
        c.set_source_rgb(*hx('#0c0d12')); c.set_line_width(6); c.stroke()
        for k in range(10):
            tt = k / 10; ax = lerp(sd * 40, sd * 165, tt); ay = lerp(-260, -388, tt)
            c.move_to(ax, ay); c.line_to(ax + sd * 18, ay + 14); c.move_to(ax, ay); c.line_to(ax - sd * 8, ay - 18)
        c.set_line_width(2.5); c.stroke()
    flare = 1 + 0.6 * math.exp(-t * 6)
    for sd in (-1, 1):
        for ctx, gl in ((c, False), (g, True)):
            ctx.save(); ctx.translate(sd * 78, -70); ctx.rotate(sd * 0.25); ctx.scale(1, 0.55)
            ctx.arc(0, 0, 44 * (flare if gl else 1), 0, 6.3); ctx.restore()
            if gl: ctx.set_source_rgba(1, 0.08, 0.03, 1); ctx.fill()
            else:
                rg = cairo.RadialGradient(sd * 78, -70, 2, sd * 78, -70, 44)
                rg.add_color_stop_rgb(0, 1, 0.92, 0.8); rg.add_color_stop_rgb(0.3, 1, 0.25, 0.1); rg.add_color_stop_rgb(1, 0.6, 0.0, 0.0)
                ctx.set_source(rg); ctx.fill()
    c.restore(); g.restore()
    return arr(s), arr(gs)

def glowmix(img, gl, k=1.8):
    sm = cv2.resize(gl, (PW // 4, PH // 4), interpolation=cv2.INTER_AREA)
    b = cv2.resize(cv2.addWeighted(cv2.GaussianBlur(sm, (0, 0), 3), 0.8, cv2.GaussianBlur(sm, (0, 0), 10), 0.8, 0), (PW, PH))
    return cv2.addWeighted(img, 1, b, k, 0)

yy, xx = np.mgrid[0:PH, 0:PW].astype(np.float32)
PVIG = np.clip(1.05 - 0.55 * (((xx - PW / 2) / (PW / 2)) ** 2 + ((yy - PH / 2) / (PH / 2)) ** 2), 0.35, 1)[..., None].astype(np.float32)
GRAIN = [np.random.default_rng(k).normal(0, 7, (PH, PW, 1)).astype(np.float32) for k in range(6)]
FRAME_BG = None

def title_layer():
    im = Image.new('RGB', (W, H), (0, 0, 0)); d = ImageDraw.Draw(im)
    f = ImageFont.truetype(BOLD, 54)
    for k, line in enumerate(('What If You Saw', 'Mothman?')):
        d.text((W / 2, 205 + k * 70), line, font=f, fill=(255, 255, 255), anchor='mm')
    return np.array(im)[:, :, ::-1].copy()

def mark(img):
    f = ImageFont.truetype(SEMI, 16)
    im = Image.fromarray(img[:, :, ::-1]); d = ImageDraw.Draw(im)
    d.text((40, PH - 38), 'C R Y P T I D   F I L E S  ·  F I L E  0 0 8', font=f, fill=(225, 230, 240))
    return np.array(im)[:, :, ::-1].copy()

def frame(i):
    global FRAME_BG
    if FRAME_BG is None: FRAME_BG = title_layer()
    t = i / FPS
    if t < 3.4:   p, g = wide(t, pole_moth=True, cam=lerp(0, 40, ease(t / 3.4)))
    elif t < 5.6: p, g = phone(t - 3.4, 6 if t < 4.6 else 5)
    elif t < 8.2: p, g = wide(t, pole_moth=False, field_moth=ease((t - 6.3) / 0.15), cam=40 + (t - 5.6) * 8)
    elif t < 10.4: p, g = phone(t - 8.2, 1, red_reflect=ease((t - 9.0) / 1.0))
    elif t < 11.6: p, g = reveal(t - 10.4 + 0.6)
    elif t < 13.2: p, g = face(t - 11.6)
    else: p, g = face(1.6); p = (p * max(0, 1 - (t - 13.2) / 0.25)).astype(np.uint8); g = g * 0
    p = glowmix(p, g, 2.4 if t >= 11.6 else 1.8)
    if 11.6 <= t < 12.4:
        sh = 22 * (1 - (t - 11.6) / 0.8); random.seed(i)
        M = np.float32([[1, 0, random.uniform(-sh, sh)], [0, 1, random.uniform(-sh, sh)]]); p = cv2.warpAffine(p, M, (PW, PH), borderMode=cv2.BORDER_REPLICATE)
        if t < 11.65: p[:] = (25, 20, 200)
    p = np.clip(p.astype(np.float32) * PVIG + GRAIN[i % 6], 0, 255).astype(np.uint8)
    # fade transitions
    for cut in (3.4, 5.6, 8.2, 10.4):
        d = abs(t - cut)
        if d < 0.12: p = (p * (d / 0.12)).astype(np.uint8)
    p = mark(p)
    out = FRAME_BG.copy(); out[PY:PY + PH] = p
    return out

if __name__ == '__main__':
    if sys.argv[1] == 'still':
        for i in map(int, sys.argv[2:]): cv2.imwrite(f'st_{i:03d}.jpg', frame(i), [cv2.IMWRITE_JPEG_QUALITY, 88])
    else:
        a, b, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
                              '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '14', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
        for i in range(a, b): p.stdin.write(frame(i).tobytes())
        p.stdin.close(); p.wait()
