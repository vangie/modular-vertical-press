#!/usr/bin/env python3
"""三个新零件: 楔形挂座, TB1 机头, HOTO 机头. 外加两种工具的替身实体."""
import os, sys
import numpy as np, trimesh, manifold3d as m3d
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import params as P, marks as K

M = m3d.Manifold


def box(x0, x1, y0, y1, z0, z1):
    return M.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def cyl_z(r, z0, z1, x=0., y=0., r2=None, n=128):
    return M.cylinder(z1 - z0, r, r if r2 is None else r2, n).translate((x, y, z0))


def cyl_x(r, x0, x1, y, z, r2=None, n=64):
    return M.cylinder(x1 - x0, r, r if r2 is None else r2, n).rotate((0, 90, 0)).translate((x0, y, z))


def poly(pts):
    a = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1]))
    return m3d.CrossSection([pts if a > 0 else pts[::-1]])


def ext_z(pts, z0, z1):
    return M.extrude(poly(pts), z1 - z0).translate((0, 0, z0))


def ext_x(pts_yz, x0, x1):
    m = M.extrude(poly(pts_yz), x1 - x0)                     # (u=Y, v=Z, w=X)
    return m.transform(np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]], float))


def cbox(x0, x1, y0, y1, z0, z1, c):
    """四条竖边倒角的方柱."""
    return ext_z([(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)], z0, z1)


def tri(m):
    q = m.to_mesh()
    return trimesh.Trimesh(np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts), process=True)


def man(t):
    return M(m3d.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))


# ------------------------------------------------------------------ 镶嵌的 logo
def front_mark(cs, y, z, deep):
    """朝正面读的图形, 从 y 往里镶 deep."""
    return M.extrude(cs, deep).transform(np.array([[1, 0, 0, 0], [0, 0, 1, y], [0, 1, 0, z]], float))


def side_mark(cs, x, y, z, deep):
    """机头侧面的字, 从上往下读, 从外面往里 deep. x > 0 是右侧面, x < 0 是左侧面."""
    s = 1 if x > 0 else -1; o = .3                      # 往外多伸一点, 刻穿表面
    return M.extrude(cs, deep + o).transform(np.array([[0, 0, -s, x + s * o], [0, s, 0, y], [-1, 0, 0, z]], float))


def tb1_logo():
    """两行: 圆标加正点原子, 下面 TB1. 中心在原点."""
    a, _, h = K.alientek(P.TB1_LOGO); b = K.tb1(P.TB1_CAP)[0]; H = h + P.TB1_GAP + P.TB1_CAP
    return a.translate((0, H / 2 - h / 2)) + b.translate((0, P.TB1_CAP / 2 - H / 2))


def tb1_mark(): return side_mark(tb1_logo(), P.HEAD_HALF, P.TB1_LOGO_Y, P.TB1_LOGO_Z, P.ENG)
def hoto_mark():
    """刻在圆面上, 深度处处一样."""
    r = P.HOTO_BORE_D / 2 + P.HOTO_WALL
    m = side_mark(K.hoto(P.HOTO_LOGO)[0], -r, 0, P.HOTO_LOGO_Z, 3.0) - cyl_z(r - P.ENG, -9, 99, 0, 0)
    return m.rotate((0, 0, P.HOTO_LOGO_A)).translate((0, P.AXIS_Y, 0))


def rack_text():
    """齿条顶端 45 度斜面上的系统名称."""
    d = P.BROW_Y - P.RACK_Y; c = 2 ** -.5; m = M.extrude(K.name(P.NAME_EM, P.NAME_NARROW)[0], P.MARK_DEEP)
    return m.transform(np.array([[1, 0, 0, 0], [0, c, c, P.RACK_Y + d / 2], [0, c, -c, P.BROW_Z + d / 2]], float))


def dock_text():
    """Dock 顶面的字, 站在前面往下看是正的."""
    return M.extrude(K.dock(P.DOCK_CAP)[0], P.MARK_FLAT).translate((P.DOCK_TEXT_X, (P.FACE_Y + P.RACK_Y) / 2, P.DOCK_TOP - P.MARK_FLAT))


# ------------------------------------------------------------------ 接口
def hook_profile(a, grow=0.0, back=0.0):
    """楔钩侧影 (Y, Z). a = 楔面根部高度; 楔面从 (FACE_Y, a) 斜向前下方 45 度."""
    f, d, h = P.FACE_Y, P.HOOK_D, P.HOOK_H
    return [(f + back, a - grow + back), (f - d - grow, a - d - 2 * grow), (f - d - grow, a + h - d + grow), (f + back, a + h + 2 * grow + back)]


def make_dock():
    """挂座: 三颗 M4 内六角固定在原装齿条上, 以后不用再拆."""
    f, w, t = P.FACE_Y, P.DOCK_HALF, P.DOCK_TOP
    z0 = -P.LIP_T
    # 前板: 上窄下宽
    c = P.DOCK_C; d = ext_z([(-w, f + c), (-w + c, f), (w - c, f), (w, f + c), (w, P.RACK_Y), (-w, P.RACK_Y)], z0, t)
    # 两侧夹耳: 上沿 45 度 (倒置打印不用支撑)
    y1 = P.CHEEK_Y1
    ck = [(P.RACK_Y - .01, z0), (y1, z0), (y1, 24.0), (P.RACK_Y - .01, 24.0 + y1 - P.RACK_Y)]
    r = P.RACK_HALF + 0.12
    d = d + ext_x(ck, r, w) + ext_x(ck, -w, -r)
    # 兜住齿条底面的两个角托 (压入时的反力走这里, 不走螺丝)
    for s in (-1, 1):
        d = d + ext_z([(s * (r + .1), P.RACK_Y - .1), (s * (r - 11), P.RACK_Y - .1), (s * (r + .1), P.RACK_Y + 11)], z0, -0.05)
    # 伸进齿条正面槽里的舌头
    tz0, tz1 = P.SLOT_Z0 + .15, P.SLOT_Z1 - .15
    d = d + box(P.TOP_X + .05, P.TOP_X + 4.55, P.RACK_Y - .01, 44.6, tz0, tz1)
    d = d - ext_x([(0, z0 - 1), (60, z0 - 1), (60, 0), (0, 0)], -3, 3)        # 底边中间的缺口: 长扳手从这里伸进去拧主机壳下面那颗螺丝
    # 楔钩, 等距
    for a in P.HOOK_Z:
        d = d + ext_x(hook_profile(a, 0, .5), -P.HOOK_HALF, P.HOOK_HALF)
    # 锁紧耳 (左)
    zl, hz = P.LOCK_Z, P.EAR_HALF_Z
    top = zl + hz + (P.FACE_Y + 1 - P.EAR_Y0)      # 上沿 45 度
    low = zl - hz      # 下沿是平的 (Dock 顶面朝下打, 朝上的面不用斜撑), 给抬高后的 TB1 螺丝座让位
    ear = [(P.EAR_Y0 + 5, zl - hz), (P.FACE_Y, low), (P.RACK_Y, low), (P.RACK_Y, top + 5), (P.FACE_Y + 1, top), (P.EAR_Y0, zl + hz), (P.EAR_Y0, zl - hz)]
    e = ext_x(ear, P.EAR_X0, P.EAR_X1)
    e = e - ext_z([(P.EAR_X0 - 1, P.EAR_Y0 - 1), (P.EAR_X0 + 2, P.EAR_Y0 - 1), (P.EAR_X0 - 1, P.EAR_Y0 + 2)], -50, 80)
    d = d + (e - box(-60, 60, 0, 60, P.DOCK_TOP, 90))
    # 孔
    d = d - cyl_x(P.INSERT_D / 2, P.EAR_X0 - 1, P.EAR_X0 + P.INSERT_L + .4, P.LOCK_Y, zl)
    d = d - cyl_x(P.M4_CLR / 2, P.EAR_X0, P.EAR_X1 + 1, P.LOCK_Y, zl)
    for s in (-1, 1):
        q = cyl_x(P.M4_CLR / 2, 15, 30, P.SIDE_Y, P.SIDE_Z) + cyl_x(4.3, P.RACK_HALF + 1.75, 30, P.SIDE_Y, P.SIDE_Z)
        d = d - (q if s > 0 else q.mirror((1, 0, 0)))
    d = d + both(spring_boss()) - both(pin_hole(P.LO_BOSS, P.LO_Y, P.LO_Z))
    d = d - cyl_x(P.M4_CLR / 2, P.TOP_X - 1, 30, P.TOP_Y, P.TOP_Z) - cyl_x(4.2, P.TOP_X + 1.75, 60, P.TOP_Y, P.TOP_Z)
    return d - dock_text()


def slot_z(n):
    """n 档机头上所有楔槽的高度: 每抬一档, 用下面一组槽."""
    return sorted({a - P.HOOK_STEP * i for a in P.HOOK_Z for i in range(n)})


def cut_interface(b, n):
    """所有机头共用的后接口: 等距楔槽 + 左侧每档一个锁紧斜坑. 只有这一份代码. n = 档数."""
    f, d, h, c = P.FACE_Y, P.HOOK_D, P.HOOK_H, P.CLR
    x = P.HOOK_HALF + c
    for a in slot_z(n):
        zt = a + h + P.LIFT + .6                       # 推入窗口的上沿
        b = b - ext_x([(f + 1, a + 1), (f, a), (f - d - c, a - d - c), (f - d - c, zt - d - c), (f, zt), (f + 1, zt)], -x, x)
    # 锁紧斜坑: 螺丝尖 (r=2) 前进时顶斜面, 把机头往上推, 楔面随之贴紧
    r = 2.0
    zc, y, xs = P.LOCK_Z, P.LOCK_Y, -P.HEAD_HALF
    # 斜面: 深 LOCK_BITE 处的高度正好 = 螺丝尖上缘
    up = lambda dep: zc + r + (P.LOCK_BITE - dep)
    prof = [(xs - 1, zc - 4.2), (xs - 1, up(-1)), (xs + 3.4, up(3.4)), (xs + 3.4, zc - 4.2)]
    m = M.extrude(poly(prof), 5.6).transform(np.array([[1, 0, 0, 0], [0, 0, 1, y - 2.8], [0, 1, 0, 0]], float))
    for i in range(n): b = b - m.translate((0, 0, -P.HOOK_STEP * i))
    return b


def head_block(z0, z1, y0):
    return ext_z([(-P.HEAD_HALF, y0), (P.HEAD_HALF, y0), (P.HEAD_HALF, P.FACE_Y - 1), (P.HEAD_HALF - 1, P.FACE_Y),
                  (-P.HEAD_HALF + 1, P.FACE_Y), (-P.HEAD_HALF, P.FACE_Y - 1)], z0, z1)


# ------------------------------------------------------------------ TB1 机头
def make_tb1_head(rigid=False):
    """rigid=True: 去掉弹性梁和压块, 给干涉检查用."""
    ya, w, t = P.AXIS_Y, P.TB1_W, P.TB1_T
    yb = ya + t / 2                                     # 机身背面 = 后壁
    yf = ya - t / 2 + 0.6                               # 侧壁前沿 (不挡屏幕)
    xr = w / 2 + .05; xl = -w / 2 - P.BEAM_SIDE_CLR
    X = P.HEAD_HALF
    z0, z1, zt = P.TB1_FORK_Z[0], P.HEAD_TOP, P.TB1_TAIL_Z
    # 一整根等截面方柱, 再挖出机身腔
    b = ext_z([(-X, yf + 2), (-X + 2, yf), (X - 2, yf), (X, yf + 2), (X, P.FACE_Y - 1), (X - 1, P.FACE_Y), (-X + 1, P.FACE_Y), (-X, P.FACE_Y - 1)], z0, z1)
    b = b - box(xl, xr, -40, yb, P.TB1_FORK_Z[1], zt)
    # 防掉落叉: 正面敞开的 U 槽
    fh = P.TB1_FORK_HALF
    b = b - box(-fh, fh, -40, ya, z0 - 1, P.TB1_FORK_Z[1] + 1) - cyl_z(fh, z0 - 1, P.TB1_FORK_Z[1] + 1, 0, ya)
    # USB-C 口
    b = b - box(-7.25, 7.25, -40, ya + 4.5, zt - .01, z1 + 1)
    # 入口导角
    for s, x in ((1, xr), (-1, xl)):
        b = b - ext_z([(x - s * .01, yf - .01), (x + s * 1.4, yf - .01), (x - s * .01, yf + 1.4)], P.TB1_FORK_Z[1], zt)
    # 夹紧梁: 左壁削薄的一段, 上下两端都连着
    zc, hl = P.BEAM_ZC, P.BEAM_L / 2
    y1 = yb - 2.0
    out = xl - P.BEAM_T
    b = b - box(-X - 1, xl + .01 if rigid else out, yf - 1, yb, zc - hl, zc + hl)
    if not rigid:
        b = b - box(-X - 1, xl + .01, y1, yb, zc - hl, zc + hl)
        for q in (-12, 12):                              # 打印支撑筋 0.6 mm, 把梁下沿的悬空分成三段, 打完划断
            b = b + box(out, xl, y1 - .1, yb + .1, zc + q - .3, zc + q + .3)
        xa = -w / 2 + P.PAD_INTERF
        b = b + ext_z([(xl - .01, ya + 5), (xa, ya + 2.5), (xa, ya - 5), (xl - .01, ya - 6)], zc - 6, zc + 6)
        # 正面防脱钩: 平时停在机身前圆角外面, 不接触
        yk = ya - t / 2
        b = b + ext_z([(xl - .01, yk + 2.2), (xa + P.PAD_HOOK, yk + .3), (xa + P.PAD_HOOK, yk - .1), (xl - .01, yk - .9), (out, yk - .9), (out, yk + 2.2)], zc - 6, zc + 6)
    # 手拧螺丝座: 往后一直连到机头背面, 整段贴在侧壁上; 背面朝下打印, 直接落在床上. 前窄后宽
    xb = out - P.BEAM_GAP; xo = xb - P.BOSS_T
    h0, h1 = P.BOSS_H; ys = yb - 2.0; f = P.FACE_Y
    b = b + (ext_z([(xo, yf + 2), (xo + 2, yf), (xb, yf), (xb, f), (xo + 1, f), (xo, f - 1)], zc - h1, zc + h1)
             ^ ext_x([(yf - 1, zc - h0), (yf + 6, zc - h0), (ys, zc - h1), (f + 1, zc - h1), (f + 1, zc + h1), (ys, zc + h1), (yf + 6, zc + h0), (yf - 1, zc + h0)], xo - 1, xb + 1))
    b = b - cyl_x(P.INSERT_D / 2, xo - 1, xo + 6.4, ya, zc) - cyl_x(2.3, xo, xb + .3, ya, zc)
    return cut_interface(b.mirror((1, 0, 0)), P.LEVELS['tb1']) - tb1_mark()      # 夹紧部分按左侧画, 整个翻到右侧


def tube(pts, d, n=8):
    pts = np.array(pts, float); q = [pts[0]]
    for i in range(len(pts) - 1):
        p = [pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]]
        for u in np.linspace(1 / n, 1, n): q.append(.5 * (2 * p[1] + (p[2] - p[0]) * u + (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3]) * u ** 2 + (3 * p[1] - p[0] - 3 * p[2] + p[3]) * u ** 3))
    ball = [M.sphere(d / 2, 16).translate(tuple(map(float, v))) for v in q]
    return M.batch_boolean([M.batch_hull([a_, b_]) for a_, b_ in zip(ball, ball[1:])], m3d.OpType.Add), float(np.linalg.norm(np.diff(q, axis=0), axis=1).sum()), np.array(q)


def tb1_plug():
    """Type-C 插头, 跟着机头走."""
    w, t, n = P.PLUG; return rrect(w, t, 3, P.TB1_TAIL_Z - 1, P.TB1_TAIL_Z + n, P.AXIS_Y)


def wire_z(col): return col + 5.0 + 3.2                       # 线在理线钩里的中心高


def rear_path(s, u, col, base, off=(0., 0.)):
    """插头到后方桌面的整条线, 从齿条左边绕过去, 弯曲半径 20 以上. s = 下压, u = 主机壳上移, off = 机头换头时的 (前移, 下移). 提手和立柱不动. 评审页里有同样的一份."""
    def herm(a, ta, b, tb): return [tuple((2 * t ** 3 - 3 * t * t + 1) * a_ + (t ** 3 - 2 * t * t + t) * ta_ + (3 * t * t - 2 * t ** 3) * b_ + (t ** 3 - t * t) * tb_ for a_, ta_, b_, tb_ in zip(a, ta, b, tb)) for t in np.linspace(0, 1, 11)]
    ze, y, hz, y1 = P.TB1_TAIL_Z + P.PLUG[2] - s + u - off[1], P.AXIS_Y - off[0], wire_z(col), P.HOUSING_Y
    m = max(ze + 30, P.HOUSING_Z[1] + u + 8); w = (-24, 36, m); tw = (-20, 80, 0)
    pts = [(0, y, ze - 3)] + herm((0, y, ze + 4), (0, 0, 40 + .6 * (m - ze - 4)), w, tw) + herm(w, tw, (0, y1 + 4, hz), (0, 70, 0))[1:]
    return pts + [(0, y1 + 19, hz), (0, y1 + 36, hz - 9.5), (0, y1 + 43, hz - 34)] + [(0, y1 + 44, z) for z in np.linspace(hz - 80, base + 45, 4)] + [(0, y1 + 52, base + 17), (-6, y1 + 74, base + 4), (-14, y1 + 105, base + 2.2)]


def tb1_wire(s, u, col, base, d=4.0, **k): return tube(rear_path(s, u, col, base, **k), d)


def tb1_right(m):
    """夹 TB1 的螺丝, 螺母都先按左侧画, 再翻到右侧."""
    return m.mirror((1, 0, 0))


def tb1_thumb(gap=0.0): return tb1_right(thumb(tb1_clamp_x() - gap, P.AXIS_Y, P.BEAM_ZC))


def tb1_clamp_x():
    xl = -P.TB1_W / 2 - P.BEAM_SIDE_CLR
    return xl - P.BEAM_T - P.BEAM_GAP - P.BOSS_T


def rrect(w, t, r, z0, z1, y):
    cs = m3d.CrossSection.square((w - 2 * r, t - 2 * r)).translate((-w / 2 + r, -t / 2 + r)).offset(r, m3d.JoinType.Round, 2, 48)
    return M.extrude(cs, z1 - z0).translate((0, y, z0))


def make_tb1(split=False):
    y, zt = P.AXIS_Y, P.TB1_TAIL_Z
    zb, zs = zt - P.TB1_BODY_L, zt - P.TB1_SHOULDER
    body = rrect(P.TB1_W, P.TB1_T, 3, zb, zt, y) + M.batch_hull([rrect(P.TB1_W, P.TB1_T, 3, zb, zb + .1, y), cyl_z(P.TB1_NECK_D / 2, zs, zs + .1, 0, y)])
    zg = zs - P.TB1_GRIP_L; zk = zg - P.TB1_COLLAR_L
    grip = cyl_z(P.TB1_GRIP_D / 2, zg, zs, 0, y)
    metal = cyl_z(P.TB1_COLLAR_D / 2, zk, zg, 0, y) + cyl_z(2.4, zk - 26, zk, 0, y) + cyl_z(1.0, zk - P.TB1_TIP_L, zk - 26, 0, y, r2=2.4)
    if split:
        f = y - P.TB1_T / 2
        scr = box(-6, 6, f - .15, f + .1, zt - 38, zt - 8)
        btn = box(-3.5, 3.5, f - .4, f + .1, zt - 48, zt - 42) + box(-3.5, 3.5, f - .4, f + .1, zt - 61, zt - 55)
        return dict(body=body, grip=grip, metal=metal, screen=scr, buttons=btn)
    return body + grip + metal


# ------------------------------------------------------------------ HOTO 机头
def hoto_turn(m):
    """抱箍的开口, 夹耳和螺丝先按开口朝前画, 再转到右侧: 正面留给字, 手拧头朝前."""
    return m.translate((0, -P.AXIS_Y, 0)).rotate((0, 0, 90)).translate((0, P.AXIS_Y, 0))


def make_hoto_head():
    """抱箍竖着打印 (底面 z=0 贴床), 夹紧力沿层内走."""
    ya, r = P.AXIS_Y, P.HOTO_BORE_D / 2
    R, z1, X = r + P.HOTO_WALL, P.HOTO_COLLAR_Z1, P.HEAD_HALF
    back = head_block(0, z1, ya + 9)
    b = M.batch_hull([cyl_z(R, 0, z1, 0, ya), back])
    for s in (-1, 1):                                    # 给左侧锁紧耳让位, 右侧对称
        b = b - ext_z([(s * X, 40), (s * X, P.EAR_Y0 - 1), (s * (X + 3), P.EAR_Y0 - 4), (s * 40, P.EAR_Y0 - 4), (s * 40, 40)], -1, 99)
    # 抱箍以上只剩挂板
    yp = ya + P.HOTO_DIAL_D / 2 + .6
    b = b + head_block(z1 - .01, P.HEAD_TOP, yp) 
    # 抱箍耳: 从床面长起, 开口朝前
    zc, zt = P.HOTO_CLAMP_Z, P.HOTO_CLAMP_Z + 9.0
    e0, e1 = ya - R - P.HOTO_SCREW_OUT - 5.4, ya - r - 1
    for s, xw in ((-1, P.HOTO_EAR_L), (1, P.HOTO_EAR_R)):
        k = [(e0, 0), (e1, 0), (e1, zt + 10), (e0 + 3, zt), (e0, zt - 3)]
        q = ext_x(k, .2, P.HOTO_SPLIT / 2 + xw)
        b = b + hoto_turn(q if s > 0 else q.mirror((1, 0, 0)))
    yf = ya - P.HOTO_SPLIT / 2 - P.HOTO_EAR_L; g = np.radians(-62)      # 前面那只耳根部的斜撑, 顺着抱箍切线过来. 夹紧时弯矩在这里最大
    b = b + ext_z([(R * np.cos(g), ya + R * np.sin(g)), (R + 2.7, yf), (R - 2, yf + 1)], 0, zt)
    b = b - hoto_mark()
    b = b - cyl_z(r, -1, z1 + .01, 0, ya) - cyl_z(r + 2.2, -1, 1.2, 0, ya, r2=r) - cyl_z(P.HOTO_DIAL_D / 2 + .55, z1, 99, 0, ya)
    b = b - hoto_turn(box(-P.HOTO_SPLIT / 2, P.HOTO_SPLIT / 2, -60, ya, -1, z1 + 9))
    ys = hoto_screw_y()
    b = b - hoto_turn(cyl_x(P.M4_CLR / 2, -20, 0, ys, zc) + cyl_x(P.INSERT_D / 2, P.HOTO_SPLIT / 2 + P.HOTO_WEB, 20, ys, zc) + cyl_x(2.3, 0, 12, ys, zc))   # 螺母从后面烫入, 越拧越往里拉
    return cut_interface(b, P.LEVELS['hoto'])


def hoto_thumb(gap=0.0):
    """小猴的夹紧手拧螺丝, 在抱箍右侧, 头朝前."""
    return hoto_turn(thumb(-P.HOTO_SPLIT / 2 - P.HOTO_EAR_L - gap, hoto_screw_y(), P.HOTO_CLAMP_Z))


def hoto_screw_y():
    return P.AXIS_Y - P.HOTO_BORE_D / 2 - P.HOTO_WALL - P.HOTO_SCREW_OUT


def make_hoto(split=False):
    y = P.AXIS_Y; g = P.HOTO_GRIP_D / 2; s = P.HOTO_SILVER_D / 2
    zs = 0.0; zn = zs - P.HOTO_SILVER_L; zc = zn - P.HOTO_NOSE_L; tail = zs + P.HOTO_GRIP_L
    black = cyl_z(g, zs - 1, tail - P.HOTO_DIAL_L, 0, y)
    dial = cyl_z(P.HOTO_DIAL_D / 2, tail - P.HOTO_DIAL_L + .3, tail - 1.5, 0, y) + cyl_z(P.HOTO_DIAL_D / 2, tail - 1.5, tail, 0, y, r2=P.HOTO_DIAL_D / 2 - 1.5)
    silver = cyl_z(s, zs - 3, zs, 0, y, r2=s - 2) + cyl_z(s, zn + 8, zs - 3, 0, y) + cyl_z(14.5, zn, zn + 3, 0, y, r2=17.3) + cyl_z(17.3, zn + 3, zn + 8, 0, y, r2=s)
    nose = cyl_z(P.HOTO_NOSE_D / 2, zc + 14, zn + .5, 0, y)
    chuck = cyl_z(5, zc, zc + 14.1, 0, y)
    bit = cyl_z(1.17, P.TIP_Z + 1, zc + 1, 0, y) + cyl_z(.05, P.TIP_Z, P.TIP_Z + 1, 0, y, r2=1.17)
    if split:
        zb = tail - (P.HOTO_G - P.HOTO_BUTTON)
        f = y - g
        btn = (cyl_x(P.HOTO_BUTTON_W / 2, 0, 3, 0, P.HOTO_BUTTON_L / 2 - P.HOTO_BUTTON_W / 2) + cyl_x(P.HOTO_BUTTON_W / 2, 0, 3, 0, -P.HOTO_BUTTON_L / 2 + P.HOTO_BUTTON_W / 2) + box(0, 3, -P.HOTO_BUTTON_W / 2, P.HOTO_BUTTON_W / 2, -3, 3)).rotate((0, 0, 90)).translate((0, f - .15, zb))
        zv = tail - P.HOTO_VENT_TAIL
        vent = M()
        for k in range(-3, 4):
            q = box(-s - .1, s + .1, y - .8 + k * 2.6, y + .8 + k * 2.6, zv - 2.4, zv + 2.4)
            vent = vent + q
        vent = vent ^ (cyl_z(s + .12, zv - 5, zv + 5, 0, y) - cyl_z(s - 1.5, zv - 5, zv + 5, 0, y))
        return dict(black=black, dial=dial, silver=silver, nose=nose, chuck=chuck, bit=bit, button=btn, vent=vent)
    return black + dial + silver + nose + chuck + bit


# ------------------------------------------------------------------ 深度限位, 垫板, 拉簧
def stop_profile():
    """侧影 (Y, Z), 内外角都倒圆."""
    y1, ys = P.HOUSING_Y, P.HOUSING_Y - P.STOP_SEAT_T; dz = -P.STOP_ARM_TOP - 2; g = P.STOP_GUS; zg = P.STOP_SCREW_Z[0] - P.HEAD_D / 2 - 1.2
    q = [(P.STOP_Y0, 0), (P.STOP_Y0, -P.STOP_TIP), (ys, P.STOP_ARM_BOT), (ys, P.STOP_BOT), (y1, P.STOP_BOT), (y1, 0), (ys, 0), (ys, zg), (ys - g, zg - g), (ys - g, P.STOP_ARM_TOP), (P.STOP_Y1 + dz * .1, -dz), (P.STOP_Y1, 0)]
    c = poly(q); r = m3d.JoinType.Round
    return c.offset(-1.2, r, 2, 48).offset(3.2, r, 2, 48).offset(-2.0, r, 2, 48)


def make_stop():
    """深度限位: 两颗手拧螺丝固定在立柱正面的槽里, 齿条底面落在它上面就停."""
    b = M.extrude(stop_profile(), P.STOP_W).transform(np.array([[0, 0, 1, -P.STOP_W / 2], [1, 0, 0, 0], [0, 1, 0, 0]], float))
    w, t = P.STOP_KEY; y = P.HOUSING_Y                   # 凸筋两边 45 度, 侧躺着打印不用支撑
    b = b + ext_z([(-w / 2, y - .1), (w / 2, y - .1), (w / 2, y), (w / 2 - t, y + t), (-w / 2 + t, y + t), (-w / 2, y)], P.STOP_BOT + 2, -2)
    for z in P.STOP_SCREW_Z:
        b = b - cyl_y(P.M4_CLR / 2, 90, 130, 0, z)
    return b


def cyl_y(r, y0, y1, x, z, n=64):
    return M.cylinder(y1 - y0, r, r, n).rotate((-90, 0, 0)).translate((x, y0, z))


def rslab(x0, x1, y0, y1, z0, z1, r):
    cs = m3d.CrossSection.square((x1 - x0 - 2 * r, y1 - y0 - 2 * r)).translate((x0 + r, y0 + r)).offset(r, m3d.JoinType.Round, 2, 64)
    return M.extrude(cs, z1 - z0).translate((0, 0, z0))


def make_jaws(w=P.JAW_FREE):
    """夹板, 两半之间夹住边长 w 的木块. 默认是打印出来的自由状态, w 更小时 U 形筋跟着弯."""
    a, y = w / 2, P.RAIL_HOLE_Y; X = a + P.JAW_T; k = P.JAW_K + a - P.PAD_W / 2; s0 = P.JAW_SLIT / 2 + a - P.PAD_W / 2; d = (P.JAW_FREE - w) / 2
    along = lambda q, y0, y1: M.extrude(poly(q), y1 - y0).rotate((90, 0, 0)).translate((0, y1, 0))
    rect = lambda x0, x1, y0, y1: poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
    top, y0, y2, rx, sb = P.JAW_TOP, P.JAW_Y0, P.JAW_TAIL, P.JAW_RIB_X + a - P.PAD_W / 2, P.JAW_SLIT_B / 2 + a - P.PAD_W / 2
    side = [(X, 0), (X, k - X), (k - top, top)]                       # 外侧斜面和护边平行
    body = along([(a, 0)] + side + [(a, top)], y0, y2) + along([(sb, 0)] + side + [(sb, top)], P.PAD_Y1, y2)      # 两侧, 后面整块平台, 都和木块齐平
    body += along([(rx, 0), (X, 0), (X, k - X), (k - P.JAW_RIB_Z, P.JAW_RIB_Z), (rx, P.JAW_RIB_Z)], P.JAW_RIB_Y0, y2)      # 贴着护边的窄棱, 四颗螺丝顶在它的斜面上
    yb = P.PAD_Y1 + .1
    body -= ext_x([(y2 + 1, -1), (y2 - .8, -1), (y2 - .8, 0), (y2 + .01, .81), (y2 + 1, .81)], a - 60, X + 1)      # 后沿下面的小倒角: 掰掉耳片留下的毛边不会顶住后墙
    body -= cyl_z(1.2, P.JAW_FOOT, P.JAW_TOP + 1, a - .2, P.PAD_Y1 + .2)                             # 让开木块的尖角
    foot = rect(s0, a + .1, y0, yb); flex = m3d.CrossSection()
    r0 = P.JAW_L / 2 - P.FLEX_END; h = P.FLEX_T / 2; us = np.linspace(0, 1, 25)     # 筋根部靠前后两端, U 形底朝中间
    for sg in (-1, 1):
        Y = lambda v: y + sg * v
        foot -= rect(s0 - 1, P.FLEX_X + h + P.FLEX_CLR - d, *sorted((Y(r0), Y(r0 - P.FLEX_L - P.FLEX_TIP - 2.5))))
        mid = [(P.FLEX_X - d * (1 - u * u * (3 - 2 * u)), Y(r0 - P.FLEX_L * u)) for u in us]          # 根部跟着夹板走, U 形底在中线上不动
        mid = [(mid[0][0], Y(r0 + .5))] + mid + [(mid[-1][0], Y(r0 - P.FLEX_L - 1))]
        flex += poly([(x - h, v) for x, v in mid] + [(x + h, v) for x, v in mid[::-1]]) + rect(0, P.FLEX_X + h, *sorted((Y(r0 - P.FLEX_L), Y(r0 - P.FLEX_L - P.FLEX_TIP))))
    cs = foot + flex; cs = cs + cs.mirror((1, 0)); cs = cs.offset(.7, m3d.JoinType.Round, 2, 32).offset(-.7, m3d.JoinType.Round, 2, 32)      # 内角倒圆 0.7
    foot = foot + foot.mirror((1, 0))
    return body + body.mirror((1, 0, 0)) + M.extrude(cs, P.FLEX_H) + M.extrude(foot, P.JAW_FOOT)


def make_pad(w=P.PAD_W, t=P.PAD_T):
    """木块, 坐在夹板的托脚上. 打印件和木块一样."""
    return box(-w / 2, w / 2, P.PAD_Y1 - w, P.PAD_Y1, P.JAW_FOOT, P.JAW_FOOT + t)


def pad_screw(side=-1, knob=False, ys=(P.RAIL_HOLE_Y, P.RAIL_HOLE_Y2)):
    """一侧前后两颗. 从护边外面斜着拧进去的 M4x10, 尖端刚好顶到夹板斜边. 内六角和手拧头都能用."""
    x = -P.SCREW_L + P.PAD_SLOPE                         # 头下端面
    m = thumb(x, 0, 0) if knob else cyl_x(3.5, x - 4, x, 0, 0) - cyl_x(1.7, x - 4.1, x - 1.8, 0, 0, n=6) + cyl_x(2, x - .1, x + P.SCREW_L, 0, 0)
    m = m.rotate((0, 45, 0)); m = sum((m.translate((-P.RAIL_HOLE_X, q, P.RAIL_HOLE_Z)) for q in ys), M())
    return m if side < 0 else m.mirror((1, 0, 0))


def both(m): return m + m.mirror((1, 0, 0))


LO_X = P.LO_BOSS + P.PIN_GAP / 2                     # 圆环所在平面
UP_X = P.UP_BOSS + P.PIN_GAP / 2
PIN_BITE = P.SCREW_L - P.PIN_GAP                     # 螺丝进孔的深度 = 孔深


def clear_springs(up):
    """弹簧全行程扫过的地方 (外扩 0.3), 从安装柱上让开."""
    m = M()
    for s in np.linspace(0, P.TRAVEL, 6):
        for k in P.SPRINGS:
            a, b = chain(s); t = P.SPRINGS[k][0] / 2 - P.PIN_GAP / 2      # 圆环贴着柱子时
            m = m + one_body(a, b, k, .3).translate((t, 0, 0 if up else s))
    return m


def pin_hole(face, y, z):
    """挂簧螺丝的热熔螺母孔: 从安装柱端面一直通进本体. 螺丝顶到孔底就停, 头下正好留出圆环的宽度."""
    return cyl_x(P.INSERT_D / 2, face - PIN_BITE, face + 1, y, z)


def up_boss():
    """主机壳侧面的安装柱. 靠立柱一侧 45 度收口 (背面朝下打印不用支撑)."""
    x0, x1, r = P.RACK_HALF - .01, P.UP_BOSS, P.BOSS_R; c = lambda x, dy: cyl_x(r, x, x + .01, P.UP_Y + dy, P.UP_Z)
    return M.batch_hull([c(x0 - 2, 0), c(x0, x1 - x0), c(x1 - .01, 0)]) - (clear_springs(True) ^ box(x0 + .02, 99, -99, 199, -99, 199))


def mod_housing(h):
    """原装主机壳: 两个侧面各加一个安装柱和 M4 热熔螺母孔 (挂拉簧), 孔通进机体. 填平背面的 HeatSync 和齿轮腔底的 Thinkable.
    固定螺丝藏在齿轮上下的实心块里, 从正面顺着通道拧."""
    h = h + box(-3.5, 3.5, P.HOUSING_Y - .65, P.HOUSING_Y, 18.3, 50) + box(-.6, 5.8, 114.75, 115.3, 16, 47.5)
    h = h ^ box(-200, 200, 0, P.HOUSING_Y + 1, *P.HOUSING_Z)                 # 切掉上下外伸的固定耳
    for z in P.HOUSING_SCREW_Z: h = h - cyl_y(P.M4_CLR / 2, 100, P.HOUSING_Y + 1, 0, z) - cyl_y(P.HOUSING_BORE, 0, P.HOUSING_Y - P.HOUSING_SEAT, 0, z)
    return h + both(up_boss()) - both(pin_hole(P.UP_BOSS, P.UP_Y, P.UP_Z))


def handle_text(top):
    """提手顶梁正面的两行全称. top = 原装提手的顶高."""
    k = P.NAME_CAP / 1409; z = top + P.GRIP_ADD / 2 - 5.0; o = m3d.CrossSection()
    for i, s in enumerate(P.NAME_LINES):
        c = K.word(s, P.NAME_TRACK).scale((k, k)); x0, _, x1, _ = c.bounds()
        o = o + c.translate((-(x0 + x1) / 2, P.NAME_GAP / 2 if i == 0 else -P.NAME_GAP / 2 - P.NAME_CAP))
    t = m3d.CrossSection()                 # 左腿上的高度刻度
    for n in range(0, int(P.HOUSING_RAISE) + 1, 5):
        zc = P.HOUSING_Z[1] + n; L = 3.6 if n % 10 == 0 or n == P.HOUSING_RAISE else 1.8
        t = t + poly([(P.SCALE_X - L, zc - P.SCALE_W / 2), (P.SCALE_X, zc - P.SCALE_W / 2), (P.SCALE_X, zc + P.SCALE_W / 2), (P.SCALE_X - L, zc + P.SCALE_W / 2)])
        if n % 10 == 0: c, w_ = K.digits(str(n), P.SCALE_CAP); t = t + c.translate((P.SCALE_X - 1.8 - w_ / 2, zc + 1.0 + P.SCALE_CAP / 2))      # 数字在线的上方, 对齐时看得见
    return front_mark(o, P.HOUSING_Y, z, P.MARK_BED) + front_mark(t, P.HOUSING_Y, 0, P.MARK_BED)


def mod_handle(h, top):
    """原装提手: 顶梁往上加厚 GRIP_ADD, 正面镶全称. 两条腿不变. 下沿的理线钩改成能放进 5 mm 的线."""
    up = (h ^ box(-99, 99, 0, 200, top - 30, top + 1)).translate((0, 0, P.GRIP_ADD))
    z = top - 55.0; W, t = P.WIRE_HALF, P.WIRE_T; zt = z + P.WIRE_H + t; a = z + P.WIRE_SILL; b = a + P.WIRE_GAP          # z = 开口下沿
    h = h - box(-13, 13, 0, 200, z + .001, z + 12)                                # 换掉原来的钩: 开口只有 3 mm, 线塞不进去
    c = poly([(-W, z - 1), (-W, zt - 3), (-W + 3, zt), (W - 3, zt), (W, zt - 3), (W, b), (W - t, b + .6), (W - t, zt - t - 1.2), (W - t - 1.2, zt - t), (-W + t + 1.2, zt - t), (-W + t, zt - t - 1.2), (-W + t, z - 1)]) + poly([(W - t - 1.6, z - 1), (W + 1.6, z - 1), (W, a), (W - t, a)])
    hook = M.extrude(c, 20.0).transform(np.array([[1, 0, 0, 0], [0, 0, 1, P.HOUSING_Y], [0, 1, 0, 0]], float))
    return h + up + hook - both(cyl_x(4.2, 14.5, 20, P.HOUSING_Y + 10.05, top - 78.0)) - handle_text(top)      # 螺丝头沉进去 1.5, M4x10 多吃一圈半牙


def rack_ears(r):
    """法兰两侧的尖顶整段重建: 原装这里有一个左右贯通的三角孔, 补块贴上去会留一圈印子. 先把尖顶切掉, 再用一整块实体接上, 左右对称."""
    x, y0, y1, zc, z = P.RACK_HALF, P.RACK_Y, 48.9, 20.0, 22.7; a = (x + 11.5) / 2; top = z + x - a
    cut = box(11.5, x + 1, y0 - 1, y1 + 1, z - .7, 30) - M.extrude(poly([(11.4, 48.567), (15, 54.8), (11.4, 54.8)]), 60)      # 三角棱柱 = 燕尾根部, 不能碰
    ear = M.extrude(poly([(11.0, zc), (x, zc), (x, z), (a, top), (11.5, z), (11.0, z)]), y1 - y0).rotate((90, 0, 0)).translate((0, y1, 0))
    ear = ear - ext_x([(y1 + 1, 73.93 - y1 - 1), (y1 + 1, 40), (33.93, 40)], 10, x + 1)      # 后沿保留原装的 45 度倒角
    return r - both(cut) + both(ear)


def mod_rack(r):
    """原装齿条: 两侧固定挂座的螺母孔上移, 给挂簧的安装柱让位; 顶端的斜面镶系统名称, 和齿条同宽. 填平底端的 HeatSync, 正面的箭头和斜面下的短槽. 补切最顶上的齿槽, 重建两侧的尖顶."""
    r = r + box(-10.2, 15.2, 46.8, 52.6, 0, .35) + box(-4, 3.2, P.RACK_Y, P.RACK_Y + .55, 61.9, 69.2) + box(-10.2, 10.2, P.RACK_Y, P.RACK_Y + 3.2, 72.2, 80)
    x, h, y0, y1, z = P.RACK_HALF, P.BROW_HALF, P.RACK_Y, P.BROW_Y, P.BROW_Z; top = z + y1 - y0
    brow = ext_x([(y0, z - 12), (48.6, z - 12), (48.6, top), (y1, top), (y0, z)], -h, h)      # 和齿条同宽, 一直接到顶面, 原装的圆角不留半截
    flat = ext_x([(y0 - 1, z - 1), (y0 - 1, top + 1), (y1 + 1, top + 1)], -25, 25)      # 削平, 和原装斜面的微小高差不留薄皮
    r = rack_ears(r + brow - flat) - rack_text()
    r = r - ext_x([(62.05, 98.90), (64.1, 98.16), (66, 97.47), (66, 102), (62.05, 102)], -12, 12)      # 原装最顶上少切一个齿槽, 平台会顶住齿轮, 从下面推不进去, 压到 60 mm 也会卡. 切成一颗正常的齿
    return r + both(cyl_x(3.4, 10.2, x, *P.SIDE_OLD)) - both(cyl_x(P.INSERT_D / 2, x - 10, x + 1, P.SIDE_Y, P.SIDE_Z))


def chain(s=0.0):
    """下, 上两个挂点 (右侧, 螺丝中心). s = 齿条下行."""
    return np.array([LO_X, P.LO_Y, P.LO_Z - s]), np.array([UP_X, P.UP_Y, P.UP_Z])


def cap(x, y, z, d=1):
    """M4x10 内六角. x = 头下端面, d = 头朝 +X 还是 -X."""
    m = cyl_x(3.5, 0, 4, 0, 0) - cyl_x(1.7, 1.8, 4.1, 0, 0, n=6) + cyl_x(2, -P.SCREW_L, .1, 0, 0)
    return (m if d > 0 else m.mirror((1, 0, 0))).translate((x, y, z))


def pin(kind):
    if kind == 'lo': return cap(P.LO_BOSS + P.PIN_GAP, P.LO_Y, P.LO_Z)
    return cap(P.UP_BOSS + P.PIN_GAP, P.UP_Y, P.UP_Z)


def eye(k): d, D = P.SPRINGS[k][:2]; return D / 2 - d - 2.0             # 圆环内侧靠在 M4 螺杆上时, 环心离螺丝中心
def free_c(k): d, D, L, n = P.SPRINGS[k][:4]; return n * (L - 2 * d - 4.0)     # 没拉长时上下两颗螺丝的中心距


def hook(k='new'):
    """拉簧端部的圆环, 圆心在原点, 平面 = YZ."""
    d, D = P.SPRINGS[k][:2]
    return M.revolve(m3d.CrossSection.circle(d / 2, 20).translate(((D - d) / 2, 0)), 64).rotate((0, 90, 0))


def one_body(a, b, k, grow=0.0):
    """一根弹簧的簧身包络圆柱. a, b = 两头的螺丝中心."""
    r = P.SPRINGS[k][1] / 2; d = b - a; L = np.linalg.norm(d); u = d / L; e = eye(k) + r
    c = M.cylinder(L - 2 * e + 2 * grow, r + grow, r + grow, 48).translate((0, 0, e - grow))
    v = np.cross([0, 0, 1.], u); n = np.linalg.norm(v); X = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    R = np.eye(3) + X + X @ X * ((1 - u[2]) / n ** 2)
    return c.transform(np.c_[R, a])


def spans(k, s=0.0):
    """每根弹簧两头的螺丝中心. 串联时中间两个圆环并排套在同一颗螺丝上."""
    a, b = chain(s)
    if P.SPRINGS[k][3] == 1: return [(a, b)]
    m = (a + b) / 2; o = np.array([P.SPRINGS[k][0] / 2, 0, 0]); return [(a, m - o), (m + o, b)]


TILT = eye('new') * abs(LO_X - UP_X) / np.linalg.norm(np.subtract(*chain()))      # 上下柱子不一样长, 弹簧斜着, 下端圆环的中心会往里偏一点
SEAT = {k: v[0] / 2 - P.PIN_GAP / 2 + TILT for k, v in P.SPRINGS.items()}      # 圆环贴着安装柱时, 从居中位置往里挪多少


def springs(s=0.0, k='new'):
    """右侧的拉簧: 圆环加簧身."""
    m = M()
    for a, b in spans(k, s):
        u = (b - a) / np.linalg.norm(b - a) * eye(k); m = m + hook(k).translate(a + u) + hook(k).translate(b - u) + one_body(a, b, k)
    return m


def spring_boss():
    """挂座夹耳上的安装柱. 上侧 45 度收口 (倒置打印不用支撑)."""
    x0, x1, h = P.DOCK_HALF - .01, P.LO_BOSS, P.BOSS_R; y, z = P.LO_Y, P.LO_Z; b = -P.LIP_T; d = x1 - x0
    f = lambda x, e: box(x, x + .01, y - h, P.CHEEK_Y1, b, z + h + e)
    m = M.batch_hull([f(x0 - .01, d), f(x1 - .01, 0)])
    return m - (clear_springs(False) ^ box(x0 + .02, 99, -99, 199, -99, 199))      # 拉簧随行程摆动, 给簧身让位


def thumb_y(z):
    """限位用的手拧螺丝, 头朝前. 和其他几颗同一规格."""
    y = P.HOUSING_Y - P.STOP_SEAT_T
    return thumb(0, 0, 0).rotate((0, 0, 90)).translate((0, y, z))


# ------------------------------------------------------------------ 五金
def thumb(x_seat, y, z):
    """手拧螺丝, 头在 -X 侧, 螺纹朝 +X. x_seat = 头下端面."""
    a, b, r = x_seat - P.KNOB_L, x_seat - P.KNOB_L + P.KNURL_L, P.KNOB_DS / 2
    return cyl_x(P.HEAD_D / 2, a, b, y, z) + cyl_x(P.HEAD_D / 2 - .6, b - .1, b + 1.6, y, z, r2=r - .3) + cyl_x(r - .3, b + 1.5, x_seat - 1.5, y, z) + cyl_x(r, x_seat - 1.6, x_seat, y, z) + cyl_x(2, x_seat - .1, x_seat + P.SCREW_L, y, z)


def lock_seat_x():
    """锁紧到位时的头下端面位置 (螺丝尖伸进机头 LOCK_BITE)."""
    return -P.HEAD_HALF + P.LOCK_BITE - P.SCREW_L


NEW = dict(dock=make_dock, tb1_head=make_tb1_head, hoto_head=make_hoto_head, stop=make_stop, jaw=make_jaws, pad=make_pad)
TEXT = dict(dock=dock_text, rack=rack_text)
