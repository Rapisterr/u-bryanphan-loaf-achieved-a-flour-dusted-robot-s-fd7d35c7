#!/usr/bin/env python3
"""Loaf Achieved - a flour-dusted robot hoists its first sourdough.
Pure stdlib procedural illustration, writes /output/entry.png (1024x1024).
"""
import math, os, struct, zlib

W = H = 1024
buf = bytearray(W * H * 3)

def clamp(v):
    return 0 if v < 0 else 255 if v > 255 else int(v)

def px(x, y, c, a=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if a >= 1.0:
            buf[i], buf[i+1], buf[i+2] = c[0], c[1], c[2]
        elif a > 0:
            buf[i]   = clamp(buf[i]   + (c[0] - buf[i])   * a)
            buf[i+1] = clamp(buf[i+1] + (c[1] - buf[i+1]) * a)
            buf[i+2] = clamp(buf[i+2] + (c[2] - buf[i+2]) * a)

def span(y, x0, x1, c, a=1.0):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(math.ceil(x0))); x1 = min(W - 1, int(math.floor(x1)))
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    if a >= 1.0:
        row = bytes(c) * (x1 - x0 + 1)
        buf[i:i + len(row)] = row
    else:
        r, g, b = c
        for _ in range(x0, x1 + 1):
            buf[i]   = clamp(buf[i]   + (r - buf[i])   * a)
            buf[i+1] = clamp(buf[i+1] + (g - buf[i+1]) * a)
            buf[i+2] = clamp(buf[i+2] + (b - buf[i+2]) * a)
            i += 3

def ellipse(cx, cy, rx, ry, c, a=1.0, rot=0.0):
    if rot == 0.0:
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1: continue
            dx = rx * math.sqrt(1 - t * t)
            span(y, cx - dx, cx + dx, c, a)
    else:
        pts = []
        for k in range(72):
            th = 2 * math.pi * k / 72
            ex, ey = rx * math.cos(th), ry * math.sin(th)
            pts.append((cx + ex * math.cos(rot) - ey * math.sin(rot),
                        cy + ex * math.sin(rot) + ey * math.cos(rot)))
        poly(pts, c, a)

def soft_ellipse(cx, cy, rx, ry, c, a=0.35, steps=7):
    for s in range(steps, 0, -1):
        f = 0.55 + 0.45 * s / steps
        ellipse(cx, cy, rx * f, ry * f, c, a / steps * 1.6)

def poly(pts, c, a=1.0):
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]; x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(y, nodes[i], nodes[i+1], c, a)

def rrect(x0, y0, x1, y1, r, c, a=1.0):
    for y in range(int(y0), int(y1) + 1):
        if y < y0 + r:
            dy = y0 + r - y; inset = r - math.sqrt(max(0, r*r - dy*dy))
        elif y > y1 - r:
            dy = y - (y1 - r); inset = r - math.sqrt(max(0, r*r - dy*dy))
        else:
            inset = 0
        span(y, x0 + inset, x1 - inset, c, a)

def capsule(x0, y0, x1, y1, r, c, a=1.0):
    minx, maxx = int(min(x0, x1) - r - 1), int(max(x0, x1) + r + 1)
    miny, maxy = int(min(y0, y1) - r - 1), int(max(y0, y1) + r + 1)
    dx, dy = x1 - x0, y1 - y0
    L2 = dx*dx + dy*dy or 1
    for y in range(miny, maxy + 1):
        # find x-range quickly by scanning (bounded boxes are modest)
        for x in range(minx, maxx + 1):
            t = max(0.0, min(1.0, ((x-x0)*dx + (y-y0)*dy) / L2))
            ddx, ddy = x - (x0 + t*dx), y - (y0 + t*dy)
            d = math.sqrt(ddx*ddx + ddy*ddy)
            if d <= r:
                px(x, y, c, a * min(1.0, (r - d) / 2.0 + 0.5))

def curve(pts, r, c, a=1.0):
    for i in range(len(pts) - 1):
        capsule(pts[i][0], pts[i][1], pts[i+1][0], pts[i+1][1], r, c, a)

def arc(cx, cy, rx, ry, a0, a1, r, c, alpha=1.0):
    pts = []
    steps = 40
    for k in range(steps + 1):
        th = a0 + (a1 - a0) * k / steps
        pts.append((cx + rx * math.cos(th), cy + ry * math.sin(th)))
    curve(pts, r, c, alpha)

def rot_pt(x, y, cx, cy, ang):
    ca, sa = math.cos(ang), math.sin(ang)
    return (cx + (x-cx)*ca - (y-cy)*sa, cy + (x-cx)*sa + (y-cy)*ca)

def hash01(n):
    v = math.sin(n * 127.1 + 311.7) * 43758.5453
    return v - math.floor(v)

# ---------- palette ----------
CREAM   = (255, 238, 214)
WALL_T  = (255, 226, 188)
WALL_B  = (246, 183, 130)
WOOD    = (166, 102, 58)
WOOD_D  = (124, 72, 38)
WOOD_L  = (196, 132, 76)
TEAL    = (38, 128, 128)
TEAL_D  = (24, 92, 98)
ENAMEL  = (255, 244, 224)
ENAMEL_S= (232, 205, 172)
VISOR   = (38, 42, 58)
GLOW    = (255, 196, 64)
GLOW_L  = (255, 232, 150)
CRUST   = (196, 116, 44)
CRUST_D = (146, 76, 28)
CRUST_L = (232, 160, 76)
FLOUR   = (255, 252, 244)
PINK    = (244, 138, 122)
RED     = (204, 72, 58)
BROWN   = (92, 54, 32)

def background():
    for y in range(H):
        t = y / H
        c = tuple(clamp(WALL_T[i] + (WALL_B[i] - WALL_T[i]) * t) for i in range(3))
        span(y, 0, W - 1, c)
    # warm radial glow behind hero
    soft_ellipse(512, 470, 470, 470, (255, 244, 205), 0.55, 10)
    soft_ellipse(512, 430, 300, 300, (255, 250, 225), 0.5, 8)
    # arched window, left
    rrect(58, 120, 252, 520, 90, (255, 214, 160))
    rrect(78, 140, 232, 500, 74, (255, 240, 196))
    ellipse(155, 235, 52, 52, (255, 205, 105))
    soft_ellipse(155, 235, 95, 95, (255, 220, 140), 0.5, 6)
    capsule(155, 145, 155, 500, 7, (196, 132, 76))
    capsule(82, 330, 228, 330, 7, (196, 132, 76))
    rrect(48, 505, 262, 532, 10, WOOD_L)
    # little plant on sill
    poly([(196,505),(236,505),(228,462),(204,462)], RED)
    for dx, dy, r in [(-16,-58,17),(0,-72,20),(17,-56,16)]:
        ellipse(216+dx, 462+dy+18, r, r*1.25, (84, 150, 84))
    # shelf, right (kept quiet / soft)
    rrect(760, 300, 986, 322, 8, WOOD)
    for x, w, h, c in [(782,52,86,(214,120,86)),(852,44,66,(96,150,140)),(914,54,96,(226,168,92))]:
        rrect(x, 300-h, x+w, 300, 12, c)
        rrect(x+4, 300-h-14, x+w-4, 300-h+2, 6, WOOD_D)
        ellipse(x+w/2, 300-h/2, w*0.28, h*0.26, FLOUR, 0.55)
    # hanging lamp (small, clear of the bunting)
    capsule(920, 0, 920, 58, 5, BROWN)
    poly([(876,118),(964,118),(940,58),(900,58)], TEAL)
    ellipse(920, 121, 44, 10, TEAL_D)
    ellipse(920, 130, 22, 15, GLOW_L)
    soft_ellipse(920, 150, 90, 80, (255, 220, 140), 0.4, 7)
    # bunting for festivity, top corners only
    for side in range(2):
        pts = []
        for k in range(21):
            t = k / 20
            x = (30 + 330*t) if side == 0 else (994 - 330*t)
            y = 36 + 70*math.sin(t*math.pi) + 26*t
            pts.append((x, y))
        curve(pts, 3, BROWN, 0.75)
        cols = [RED, GLOW, TEAL, PINK]
        for k in range(1, 7):
            t = k / 7
            x = (30 + 330*t) if side == 0 else (994 - 330*t)
            y = 36 + 70*math.sin(t*math.pi) + 26*t
            poly([(x-24,y),(x+24,y),(x,y+46)], cols[k % 4])
    # counter
    poly([(0,852),(1024,852),(1024,1024),(0,1024)], WOOD)
    poly([(0,852),(1024,852),(1024,886),(0,886)], WOOD_L)
    for i, y in enumerate([922, 962, 1000]):
        capsule(-10, y, 1034, y, 3, WOOD_D, 0.55)
    for n in range(26):
        x = hash01(n*3+1) * 1024; y = 900 + hash01(n*3+2) * 110
        capsule(x, y, x + 40 + hash01(n)*70, y, 2, WOOD_D, 0.28)
    soft_ellipse(512, 905, 330, 52, (70, 38, 18), 0.5, 7)

def flour_puffs():
    # drifting flour cloud around the action
    for n in range(38):
        ang = hash01(n*7+1) * 2*math.pi
        rad = 230 + hash01(n*7+2) * 260
        x = 512 + math.cos(ang) * rad * 1.05
        y = 400 + math.sin(ang) * rad * 0.78
        r = 3 + hash01(n*7+3) * 9
        if y < 800:
            soft_ellipse(x, y, r*1.5, r, FLOUR, 0.38, 3)
    for n in range(70):
        x = 90 + hash01(n*11+1) * 850
        y = 90 + hash01(n*11+2) * 720
        px(int(x), int(y), FLOUR, 0.85)
        px(int(x)+1, int(y), FLOUR, 0.6)

def arms_and_board():
    # arms raised, straining a little (elbows bent outward)
    # left arm
    capsule(372, 660, 268, 520, 34, TEAL_D)
    capsule(372, 660, 268, 520, 27, TEAL)
    capsule(268, 520, 298, 338, 30, TEAL_D)
    capsule(268, 520, 298, 338, 23, TEAL)
    ellipse(268, 520, 30, 30, TEAL_D)
    ellipse(268, 520, 21, 21, GLOW)
    # right arm (lower: that side of the board is sinking under the loaf)
    capsule(652, 660, 762, 505, 34, TEAL_D)
    capsule(652, 660, 762, 505, 27, TEAL)
    capsule(762, 505, 726, 382, 30, TEAL_D)
    capsule(762, 505, 726, 382, 23, TEAL)
    ellipse(762, 505, 30, 30, TEAL_D)
    ellipse(762, 505, 21, 21, GLOW)
    # flour smears on arms
    for x, y, r in [(300,585,20),(282,452,16),(716,575,19),(744,428,15)]:
        soft_ellipse(x, y, r, r*0.7, FLOUR, 0.85, 4)

def loaf_and_board():
    ang = 0.14  # board tilts down to the right: loaf about to slide
    cx, cy = 512, 318
    def R(x, y): return rot_pt(x, y, cx, cy, ang)
    # board: pale wood, wider than the loaf so both ends read clearly
    board = [R(206,300), R(818,300), R(834,340), R(190,340)]
    poly([R(206,314), R(818,314), R(834,354), R(190,354)], WOOD_D)
    poly(board, (222, 170, 104))
    for off in (12, 26):
        p0, p1 = R(224, 300+off), R(800, 300+off)
        capsule(p0[0], p0[1], p1[0], p1[1], 2.5, WOOD, 0.75)
    # handle hole end
    hx, hy = R(232, 320)
    ellipse(hx, hy, 13, 9, WOOD_D, 1.0, ang)
    # --- lopsided loaf: tall proud left, sagging droopy right overhang ---
    pts = []
    for k in range(90):
        th = 2*math.pi*k/90
        # radius profile: bulge left-top, collapse right, droop bottom-right
        rx = 224 + 30*math.cos(th+2.6)
        ry = 150 + 26*math.sin(th-0.7)
        x = 498 + rx*math.cos(th)
        y = 222 + ry*math.sin(th)
        if math.cos(th) > 0.25 and math.sin(th) > -0.2:
            y += 66*(math.cos(th)-0.25)   # right side slumps down
            x += 30*(math.cos(th)-0.25)
        if math.sin(th) > 0.72:
            y = 222 + ry*0.62            # flat-ish bottom on board
        pts.append(R(x, y))
    poly(pts, CRUST_D)
    # main crust, slightly smaller / lifted
    pts2 = []
    for k in range(90):
        th = 2*math.pi*k/90
        rx = 214 + 28*math.cos(th+2.6)
        ry = 140 + 24*math.sin(th-0.7)
        x = 494 + rx*math.cos(th)
        y = 214 + ry*math.sin(th)
        if math.cos(th) > 0.25 and math.sin(th) > -0.2:
            y += 62*(math.cos(th)-0.25); x += 28*(math.cos(th)-0.25)
        if math.sin(th) > 0.72:
            y = 214 + ry*0.62
        pts2.append(R(x, y))
    poly(pts2, CRUST)
    # golden top light
    pts3 = []
    for k in range(90):
        th = 2*math.pi*k/90
        rx = 178 + 24*math.cos(th+2.6)
        ry = 108 + 20*math.sin(th-0.7)
        x = 462 + rx*math.cos(th); y = 192 + ry*math.sin(th)
        if math.cos(th) > 0.25 and math.sin(th) > -0.2:
            y += 44*(math.cos(th)-0.25)
        if math.sin(th) > 0.7:
            y = 192 + ry*0.66
        pts3.append(R(x, y))
    poly(pts3, CRUST_L, 0.9)
    # baked shading along the loaf's belly + a darker sagging right cheek
    bx, by = R(500, 292)
    soft_ellipse(bx, by, 210, 42, CRUST_D, 0.55, 6)
    sx2, sy2 = R(664, 248)
    soft_ellipse(sx2, sy2, 62, 78, CRUST_D, 0.5, 6)
    hx2, hy2 = R(392, 158)
    soft_ellipse(hx2, hy2, 92, 52, (255, 205, 130), 0.55, 6)
    # flour dusting on top of loaf
    for n in range(40):
        x = 340 + hash01(n*5+1)*330
        y = 104 + hash01(n*5+2)*80 + (x-340)*0.08
        r = 6 + hash01(n*5+3)*17
        ex, ey = R(x, y)
        soft_ellipse(ex, ey, r, r*0.55, FLOUR, 0.7, 3)
    # scoring slashes: three short lens-shaped gashes, pale and opened
    for sx, sy in [(398,164),(496,140),(592,156)]:
        lens = [R(sx-44,sy+22), R(sx-10,sy-6), R(sx+40,sy-24),
                R(sx+12,sy+8), R(sx-18,sy+24)]
        poly(lens, (250, 226, 182))
        p0 = R(sx-44, sy+22); p1 = R(sx, sy-2); p2 = R(sx+40, sy-24)
        curve([p0, p1, p2], 3, (214, 138, 62))
    # droopy drip of dough over board edge (the punchline)
    dx, dy = R(692, 292)
    ellipse(dx, dy+26, 34, 52, CRUST, 1.0, ang)
    ellipse(dx-6, dy+16, 24, 38, CRUST_L, 1.0, ang)
    soft_ellipse(dx-4, dy-6, 26, 14, FLOUR, 0.8, 3)
    # steam curls
    for sx in (408, 512, 616):
        pts = [(sx + 18*math.sin(t*2.4), 92 - t*54) for t in
               [i/14 for i in range(15)]]
        curve(pts, 5, FLOUR, 0.45)
    # gripping hands over board edges (three stubby fingers each)
    for hx, hy in [R(300, 336), R(726, 336)]:
        ellipse(hx, hy, 40, 34, ENAMEL_S, 1.0, ang)
        ellipse(hx, hy-4, 34, 28, ENAMEL, 1.0, ang)
        for f in (-20, 0, 20):
            fx, fy = rot_pt(hx+f, hy-26, hx, hy, ang)
            capsule(hx+f*0.7, hy-6, fx, fy, 10, ENAMEL)
        soft_ellipse(hx-8, hy-12, 22, 13, FLOUR, 0.9, 3)
    # sparkles of triumph
    for sx, sy, s in [(232,150,20),(806,128,24),(856,268,16),(176,300,15)]:
        poly([(sx,sy-s),(sx+s*0.28,sy-s*0.28),(sx+s,sy),(sx+s*0.28,sy+s*0.28),
              (sx,sy+s),(sx-s*0.28,sy+s*0.28),(sx-s,sy),(sx-s*0.28,sy-s*0.28)],
             GLOW)

def robot():
    # legs / feet peeking under body, braced wide under the weight
    capsule(448, 848, 408, 896, 24, TEAL_D)
    capsule(576, 848, 622, 896, 24, TEAL_D)
    ellipse(398, 902, 58, 24, RED)
    ellipse(398, 894, 52, 20, (226, 92, 72))
    ellipse(634, 902, 58, 24, RED)
    ellipse(634, 894, 52, 20, (226, 92, 72))
    # body
    rrect(356, 612, 668, 878, 86, ENAMEL_S)
    rrect(366, 606, 658, 866, 80, ENAMEL)
    soft_ellipse(620, 760, 70, 140, ENAMEL_S, 0.65, 6)
    soft_ellipse(420, 680, 60, 90, FLOUR, 0.7, 5)
    # belly dial / heart light
    ellipse(512, 648, 26, 26, TEAL_D)
    ellipse(512, 648, 20, 20, GLOW)
    ellipse(505, 641, 7, 7, GLOW_L)
    # apron (flour-bombed)
    poly([(408,668),(616,668),(648,856),(376,856)], (122, 168, 176))
    poly([(408,668),(616,668),(624,716),(400,716)], (104, 150, 160))
    capsule(408, 668, 448, 612, 10, RED)
    capsule(616, 668, 576, 612, 10, RED)
    # apron pocket + wooden spoon
    rrect(458, 776, 566, 848, 16, (104, 150, 160))
    capsule(548, 790, 596, 706, 9, WOOD)
    ellipse(602, 692, 20, 27, WOOD_L, 1.0, 0.5)
    # big flour splats + handprint on apron
    for x, y, r in [(452,724,42),(572,742,34),(500,812,30),(430,820,22),(596,820,24)]:
        soft_ellipse(x, y, r, r*0.72, FLOUR, 0.72, 4)
    for n in range(60):
        x = 396 + hash01(n*13+1)*232; y = 676 + hash01(n*13+2)*168
        r = 2 + hash01(n*13+3)*7
        ellipse(x, y, r, r*0.8, FLOUR, 0.9)
    ellipse(470, 748, 17, 20, FLOUR, 0.85)  # flour handprint palm
    for f in (-15, -5, 5, 14):
        capsule(470+f*0.6, 738, 470+f, 720, 4, FLOUR, 0.85)
    # neck
    rrect(478, 584, 546, 626, 12, TEAL_D)
    # ears / side dials
    ellipse(318, 508, 34, 44, TEAL_D); ellipse(318, 508, 25, 34, TEAL)
    ellipse(706, 508, 34, 44, TEAL_D); ellipse(706, 508, 25, 34, TEAL)
    ellipse(318, 508, 11, 15, GLOW); ellipse(706, 508, 11, 15, GLOW)
    # head: big rounded dome
    rrect(320, 368, 704, 612, 118, ENAMEL_S)
    rrect(330, 358, 694, 600, 112, ENAMEL)
    soft_ellipse(640, 500, 62, 120, ENAMEL_S, 0.6, 6)
    soft_ellipse(400, 420, 80, 55, FLOUR, 0.75, 5)
    # antenna with a flour pom-pom
    capsule(512, 362, 512, 322, 8, TEAL_D)
    ellipse(512, 312, 22, 22, RED)
    ellipse(505, 304, 8, 8, (255, 170, 150))
    soft_ellipse(522, 300, 20, 13, FLOUR, 0.9, 3)
    # chef-hat-ish flour mound on head (lost the fight with the bag)
    for x, y, r in [(408,372,44),(472,350,52),(540,352,48),(602,374,40)]:
        ellipse(x, y, r, r*0.72, FLOUR)
    for x, y, r in [(440,356,30),(512,338,34),(576,358,28)]:
        ellipse(x, y, r, r*0.7, (255,255,250))
    # flour clumps spilling down both sides of the head (visible under board)
    for x, y, r in [(356,398,30),(344,442,22),(668,398,30),(680,442,22)]:
        soft_ellipse(x, y, r, r*0.75, FLOUR, 0.95, 4)
    # visor face
    rrect(372, 412, 652, 574, 78, (24, 27, 40))
    rrect(382, 420, 642, 564, 70, VISOR)
    soft_ellipse(452, 452, 105, 34, (120, 140, 180), 0.35, 5)
    # ONE big glowing eye, squinting with pride (happy crescent under a lid)
    # the squint itself: one wide, vertically-squeezed glowing eye,
    # pupil big and bright, lids pressed in from above and below
    soft_ellipse(512, 484, 122, 70, GLOW, 0.55, 7)
    ellipse(512, 484, 90, 48, GLOW)
    ellipse(512, 480, 76, 38, GLOW_L)
    ellipse(512, 486, 40, 36, (120, 62, 20))       # iris
    ellipse(512, 488, 24, 24, (52, 30, 18))        # pupil
    ellipse(497, 472, 12, 10, (255,255,255))       # sparkle
    ellipse(529, 500, 6, 5, (255,255,255))
    # upper lid line hugging the eye + raised proud brow above it
    arc(512, 484, 94, 52, math.pi*1.12, math.pi*1.88, 8, (24, 27, 40))
    arc(512, 484, 94, 52, math.pi*1.12, math.pi*1.88, 3, GLOW_L)
    arc(512, 478, 104, 66, math.pi*1.28, math.pi*1.72, 9, ENAMEL)
    # lower lid crease, pushed up by the grin
    arc(512, 496, 72, 42, math.pi*0.22, math.pi*0.78, 5, GLOW, 0.8)
    # rosy cheeks (one flour-dusted)
    soft_ellipse(414, 534, 34, 20, PINK, 0.85, 4)
    soft_ellipse(610, 534, 34, 20, PINK, 0.85, 4)
    soft_ellipse(612, 528, 26, 15, FLOUR, 0.8, 3)
    # small smug-proud smile
    arc(512, 532, 30, 22, math.pi*0.15, math.pi*0.85, 8, GLOW_L)
    # flour dust across face / chin
    for x, y, r in [(392,452,26),(636,470,22),(512,586,44),(428,580,26),(600,582,24)]:
        soft_ellipse(x, y, r, r*0.6, FLOUR, 0.85, 4)
    for n in range(36):
        x = 352 + hash01(n*17+1)*320; y = 382 + hash01(n*17+2)*216
        r = 2 + hash01(n*17+3)*6
        ellipse(x, y, r, r*0.8, FLOUR, 0.85)

def props():
    # tipped flour sack, bottom left, spill toward robot
    poly([(96,900),(212,900),(196,786),(112,786)], (238, 226, 200))
    poly([(112,786),(196,786),(188,824),(120,824)], (222, 204, 172))
    rrect(118, 832, 190, 876, 8, (250, 240, 220))
    capsule(154, 868, 154, 840, 3, WOOD)
    for dy in (844, 852, 860):
        capsule(154, dy+6, 140, dy-4, 3, CRUST)
        capsule(154, dy+6, 168, dy-4, 3, CRUST)
    soft_ellipse(150, 792, 52, 20, FLOUR, 0.95, 4)
    soft_ellipse(258, 902, 96, 24, FLOUR, 0.9, 5)
    soft_ellipse(180, 918, 120, 22, FLOUR, 0.85, 5)
    for n in range(40):
        x = 70 + hash01(n*19+1)*330; y = 884 + hash01(n*19+2)*44
        ellipse(x, y, 3+hash01(n)*7, 3, FLOUR, 0.9)
    # mixing bowl, bottom right, dough blob escaping
    poly([(792,842),(964,842),(928,916),(828,916)], TEAL)
    poly([(792,842),(964,842),(956,868),(800,868)], TEAL_D)
    ellipse(878, 838, 74, 30, (250, 232, 196))
    ellipse(850, 822, 42, 26, (255, 242, 214))
    soft_ellipse(878, 830, 60, 20, FLOUR, 0.8, 4)
    capsule(916, 830, 972, 762, 8, WOOD)
    ellipse(978, 750, 17, 23, WOOD_L, 1.0, 0.6)
    soft_ellipse(878, 926, 110, 20, (70, 38, 18), 0.45, 5)
    # rolling pin on counter left of feet
    capsule(238, 946, 392, 946, 17, WOOD_L)
    capsule(206, 946, 244, 946, 9, WOOD_D)
    capsule(386, 946, 424, 946, 9, WOOD_D)

def vignette():
    for y in range(H):
        for x in range(0, W, 4):
            dx, dy = (x-512)/640, (y-512)/640
            d = dx*dx + dy*dy
            if d > 0.62:
                a = min(0.30, (d-0.62)*0.42)
                for xx in range(x, min(x+4, W)):
                    px(xx, y, (96, 48, 24), a)

def main():
    background()
    flour_puffs()
    arms_and_board()
    robot()
    loaf_and_board()
    props()
    vignette()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += buf[y*W*3:(y+1)*W*3]
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(png)
    print("wrote entry.png", W, H, len(png))

if __name__ == "__main__":
    main()
