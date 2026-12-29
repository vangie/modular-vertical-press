#!/usr/bin/env python3
"""logo 图形. HOTO, TB1, 正点原子按截图量出尺寸重画, 正点原子的圆标描自截图 (marks.json), 系统名称的四个字自己画. 返回 (图形, 宽, 高), 中心在原点, 单位 mm."""
import json, os
import manifold3d as m3d
CS, RO = m3d.CrossSection, m3d.JoinType.Round
R = lambda x0, x1, y0, y1: CS.square((x1 - x0, y1 - y0)).translate((x0, y0))
C = lambda x, y, r: CS.circle(r, 128).translate((x, y))


def P(p):
    a = sum(u[0] * v[1] - v[0] * u[1] for u, v in zip(p, p[1:] + p[:1])); return CS([p if a > 0 else p[::-1]])


def soft(c, r): return c.offset(-r, RO, 2, 96).offset(2 * r, RO, 2, 96).offset(-r, RO, 2, 96)          # 外角内角都倒圆


def fit(c, w=None, h=None):
    x0, y0, x1, y1 = c.bounds(); k = w / (x1 - x0) if w else h / (y1 - y0)
    return c.translate((-(x0 + x1) / 2, -(y0 + y1) / 2)).scale((k, k)), (x1 - x0) * k, (y1 - y0) * k


def hoto(w):
    h, s = 235, 60; O = lambda x: C(x, h / 2, 117.5) - C(x, h / 2, 58)
    H = R(0, s, 0, h) + R(155, 215, 0, h) + R(0, 215, 88, 147)
    T = P([(491, h), (699, h), (699, h - 61), (514, h - 61)]) + R(572, 632, 0, h)
    return fit(soft(H, 9) + O(369) + soft(T, 9) + O(833), w)


def tb1(h):
    H, s = 403, 65
    def bowl(y0, y1, x1, t):                       # 右边半圆的 D 形圈
        r, q = (y1 - y0) / 2, (y1 - y0) / 2 - t
        o = R(340, x1 - r, y0, y1) + C(x1 - r, y0 + r, r); return o - (R(340 + s, x1 - r, y0 + t, y1 - t) + C(x1 - r, y0 + r, q))
    T = R(0, 279, H - 54, H) + R(107, 172, 0, H)
    B = bowl(184, H, 612, 54) + bowl(0, 236, 628, 54)
    one = P([(830, 0), (830, H), (785, H), (683, H - 60), (683, H - 117), (767, H - 74), (767, 0)])
    return fit(soft(T, 5) + soft(B, 5) + soft(one, 5), None, h)


def hanzi():
    """正点原子, 笔画坐标量自截图. "原" 里面的两道缝加宽到 0.48 mm (总宽 36 mm 时), 不然会打糊."""
    q = lambda *p: P([(x, 0 - y) for x, y in p]); b = lambda x0, x1, y0, y1: R(x0, x1, -y1, -y0)
    zheng = b(375, 571, 84, 114) + b(463, 496, 84, 278) + b(463, 558, 161, 193) + b(393, 428, 148, 278) + b(367, 577, 247, 278)
    dian = b(694, 726, 71, 140) + b(694, 805, 88, 118) + b(629, 791, 137, 219) - b(661, 759, 166, 191)
    dots = q((632, 227), (660, 235), (632, 282), (605, 270)) + q((667, 236), (697, 232), (703, 280), (674, 284)) + q((717, 236), (745, 230), (760, 276), (731, 282)) + q((762, 233), (790, 225), (817, 272), (788, 282))
    yuan = b(860, 1054, 79, 109) + q((860, 79), (891, 79), (891, 160), (886, 230), (866, 278), (842, 263), (855, 215), (860, 150)) + q((946, 105), (984, 105), (976, 124), (940, 124))
    yuan = yuan + b(902, 1040, 120, 212) - b(933, 1009, 138, 156) - b(933, 1009, 176, 194)
    yuan = yuan + q((956, 210), (988, 210), (988, 262), (975, 280), (945, 284), (935, 258), (956, 256)) + q((915, 220), (943, 227), (912, 277), (884, 262)) + q((996, 233), (1022, 220), (1055, 262), (1030, 278))
    zi = b(1106, 1262, 82, 111) + q((1200, 82), (1262, 82), (1277, 97), (1277, 105), (1210, 158), (1207, 170), (1174, 170), (1174, 145), (1221, 111)) + b(1084, 1291, 167, 199)
    zi = zi + q((1174, 160), (1207, 160), (1207, 262), (1190, 282), (1145, 286), (1131, 254), (1174, 252))
    return soft(zheng, 3) + soft(dian, 3) + soft(dots, 3) + soft(yuan, 3) + soft(zi, 3)


def alientek(w):
    """圆标 + 正点原子."""
    return fit(CS(J['emblem']).translate((0, -85)).scale((4, 4)) + hanzi(), w)


J = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'marks.json')))          # 圆标描自截图; 字母是 Liberation Sans Bold 的轮廓 (和 Arial Bold 同形), 单位 1/2048 字号


def word(s, track):
    """粗体字, track = 字距 (字号的倍数). 基线在 y=0."""
    x, o = 0, CS()
    for ch in s:
        g = J['glyphs'][ch]; o = o + CS([q[::-1] for q in g['p']]).translate((x, 0)); x += g['w'] + track * 2048
    return o


def digits(s, cap):
    """刻度数字 0 1 2, 圆角方块笔画. 左边在 x=0, 上下居中."""
    t, w, o, x = cap * .19, cap * .6, CS(), 0
    bar = lambda x0, y0, x1, y1: CS([[(x0, y0), (x1, y0), (x1, y1), (x0, y1)]])
    for ch in s:
        if ch == '1': g, q = bar(w * .3, 0, w * .3 + t, cap) + bar(w * .05, cap - t, w * .3 + t, cap), w * .3 + t
        elif ch == '0': g, q = bar(0, 0, w, cap) - bar(t, t, w - t, cap - t), w
        elif ch == '2': m = (cap - t) / 2; g, q = bar(0, cap - t, w, cap) + bar(w - t, m, w, cap) + bar(0, m, w, m + t) + bar(0, 0, t, m + t) + bar(0, 0, w, t), w
        o = o + g.translate((x, -cap / 2)); x += q + cap * .2
    return o, x - cap * .2


NAME = '垂直压机'


def cut(x0, x1, y0, y1, c):
    """上面两个角切 45 度的方块."""
    return P([(x0, y0), (x1, y0), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c)])


def glyphs():
    """系统名称的四个字, 当标志画的粗标题体, 每格 1000 单位, 字高都是 942. 竖画约 130, 横画 84 到 88, 斜画都直来直去, 转角切 45 度.
    平行笔画之间的缝不窄于 80, 每格 5.6 mm 时笔画和缝都在 0.4 mm 以上."""
    h, t = 88, 942
    chui = R(130, 810, 0, h) + R(50, 890, 205, 205 + h) + R(0, 940, 410, 410 + h) + R(50, 890, 615, 615 + h) + R(404, 536, 0, 900) + R(186, 300, 205, 615 + h) + R(640, 754, 205, 615 + h) + P([(90, 796), (870, 852), (870, t), (90, 886)])
    zhi = R(0, 940, 0, 84) + (cut(136, 804, 0, 740, 84) - cut(264, 676, 20, 656, 36)) + R(50, 890, 820, 904) + R(404, 536, 700, t)
    for y in (164, 328, 492): zhi = zhi + R(200, 740, y, y + 84)
    ya = P([(184, t), (940, t), (940, 854), (228, 854), (228, 300), (128, 0), (-14, 0), (96, 330), (96, 858)]) + R(322, 900, 478, 478 + h) + R(525, 657, 0, 740) + R(262, 940, 0, h) + P([(748, 312), (822, 386), (940, 268), (866, 194)])
    ji = R(0, 394, 655, 655 + h) + R(140, 268, 0, t) + P([(120, 655), (215, 655), (215, 560), (66, 262), (-14, 346)]) + P([(268, 610), (268, 470), (330, 398), (398, 466)])
    ji = ji + P([(488, t), (772, t), (856, 858), (856, 88), (880, 88), (966, 174), (966, 70), (896, 0), (724, 0), (724, 854), (616, 854), (616, 310), (516, 0), (374, 0), (488, 344)])
    return [soft(g, 4) for g in (chui, zhi, ya, ji)]


def name(em, narrow=1.0, gap=115):
    """系统名称, 水平一行. em = 1000 单位对应多少 mm (字高 0.942 em); narrow = 横向收窄多少; gap = 字间空. 按外框居中."""
    o, x = CS(), 0
    for c in glyphs(): x0, _, x1, _ = c.bounds(); o = o + c.translate((x - x0, 0)); x += x1 - x0 + gap
    x0, y0, x1, y1 = o.bounds(); k = em / 1000
    return o.translate((-(x0 + x1) / 2, -(y0 + y1) / 2)).scale((k * narrow, k)), (x1 - x0) * k * narrow, (y1 - y0) * k


def dock(cap):
    """Dock, 粗体. cap = 大写字高."""
    s = cap / 1409; t = word('Dock', .03).scale((s, s)); x0, _, x1, _ = t.bounds(); return t.translate((-(x0 + x1) / 2, -cap / 2)), x1 - x0, cap
