#!/usr/bin/env python3
"""整机装配: 把原装件按网格配合关系摆到真实位置.

固定坐标 = 齿条在最高点时的齿条坐标. 齿条下行 s 时, 运动件 z -= s, 摇杆/齿轮转 s / 25 rad.
"""
import os, sys
import numpy as np, trimesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import params as P, parts as Q
ORIG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'ref', 'original_parts')

HZ = 31.3                                   # 主机壳中心高
SHAFT_Y, SHAFT_Z = P.HOUSING_Y - 30.0, HZ - 1.0      # 主机壳轴孔的圆心 (量自网格)
PITCH_R = 25.0                              # 50 齿, 模数 1
COL_TOP = P.HOUSING_Z[1] + P.HOUSING_DROP
COL_BOT = COL_TOP - P.COLUMN_L
BASE_Z = COL_BOT - 10.0
TABLE_Z = COL_BOT                           # 底座台面


def load(name):
    m = trimesh.load(os.path.join(ORIG, name), process=True); m.apply_scale(1000.0)
    ps = m.split(only_watertight=False)
    if len(ps) > 1:
        m = trimesh.util.concatenate([q for q in ps if len(q.faces) > 3 and abs(q.volume) > .01])
    b = m.bounds; m.apply_translation([-(b[0][0] + b[1][0]) / 2, -b[0][1], -b[0][2]])
    return m


def T(m, R=np.eye(3), t=(0, 0, 0)):
    m = m.copy(); A = np.eye(4); A[:3, :3] = R; A[:3, 3] = t; m.apply_transform(A); return m


def rotx(a):
    c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def centre_z(m):
    b = m.bounds; return T(m, t=(0, 0, -(b[0][2] + b[1][2]) / 2))


def about_shaft(m, a):
    return T(T(T(m, t=(0, -SHAFT_Y, -SHAFT_Z)), rotx(a)), t=(0, SHAFT_Y, SHAFT_Z))


def extrusion():
    """2020 欧标型材, 槽 6.2."""
    import manifold3d as m3d
    q = [(3.1, 10), (3.1, 8.2), (5.6, 8.2), (5.6, 6.6), (3.0, 4.0), (-3.0, 4.0), (-5.6, 6.6), (-5.6, 8.2), (-3.1, 8.2), (-3.1, 10.1), (3.1, 10.1)]
    cs = m3d.CrossSection.square((17, 17), True).offset(1.5, m3d.JoinType.Round, 2, 24) - m3d.CrossSection.circle(2.2, 32)
    for i in range(4):
        cs = cs - Q.poly(q).rotate(90 * i)
    return Q.tri(m3d.Manifold.extrude(cs, P.COLUMN_L).translate((0, P.HOUSING_Y + 10, COL_BOT)))


LEVER0 = np.radians(0.3 + 7.2 * P.LEVER_TEETH)      # 最高点时摇杆往前倾约 15 度 (齿轮每转一个齿是 7.2 度)
SHAFT_IN = 5.7                               # 轴的台阶靠到主机壳的台阶, 轴端到端止


def fixed():
    RH = np.array([[0, 0, 1], [0, -1, 0], [1, 0, 0]], float)
    RB = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)
    RHD = np.diag([1., -1., -1.])
    return dict(housing=Q.tri(Q.mod_housing(Q.man(T(load('05_main_housing.stl'), RH, (-20.5, P.HOUSING_Y, HZ))))),
                base=T(load('03a_base_jig.stl'), RB, (0, P.HOUSING_Y + 30, BASE_Z)),
                column=extrusion(),
                handle=Q.tri(Q.mod_handle(Q.man(T(load('01_handle.stl'), RHD, (0, P.HOUSING_Y + 20, COL_TOP + 60))), COL_TOP + 60)))


def texts(): return {**{k: f() for k, f in Q.TEXT.items()}, 'handle': Q.handle_text(COL_TOP + 60)}


def spring_calc(k, travel=None, f0=None):
    """拉簧估算: 最高点和压到底时的拉长量 (每根), 应力, 托力. lift(s) 是两侧合计的向上分力."""
    d, D, L, n, F0, T_ = P.SPRINGS[k]; T_ = T_ if travel is None else travel; F0 = F0 if f0 is None else f0
    dm = D - d; coils = (L - 2 * D) / d; rate = 70000 * d ** 4 / (8 * dm ** 3 * coils) / n; c = dm / d; kw = (4 * c - 1) / (4 * c - 4) + .615 / c
    span = lambda s: np.linalg.norm(np.subtract(Q.chain(s)[1], Q.chain(s)[0])); x = lambda s: span(s) - Q.free_c(k); F = lambda s: F0 + rate * x(s)
    return dict(x0=x(0) / n, x1=x(T_) / n, F=F(T_), tau=8 * F(T_) * dm * kw / (np.pi * d ** 3), lim=.45 * 1900, lift=lambda s: 2 * F(s) * (P.UP_Z - P.LO_Z + s) / span(s))


def pad(): return Q.make_pad().translate((0, 0, TABLE_Z))
def jaws(): return Q.make_jaws(P.PAD_W).translate((0, 0, TABLE_Z))
REACH = P.TIP_Z - (TABLE_Z + P.JAW_FOOT + P.PAD_T)                      # 最高时尖端离木块
STOP_DRILL, STOP_HEAT = REACH + P.DRILL_BITE, REACH - P.HEAT_GAP   # 两种用法的限位行程
def stop(s=STOP_DRILL): return Q.make_stop().translate((0, 0, -s))
def base(kind='03a_base_jig.stl'):
    return T(load(kind), np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float), (0, P.HOUSING_Y + 30, BASE_Z))


def rotating():
    """摇杆组, 最高点姿态."""
    RS = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1]], float)        # 件的 y -> -X
    X = SHAFT_IN; sh = T(about_shaft(T(centre_z(load('10_shaft.stl')), RS, (60.5, SHAFT_Y, SHAFT_Z)), np.radians(-6.1)), t=(-X, 0, 0))      # 转到和摇杆的两个螺丝孔, 齿轮的方孔对齐
    st = T(centre_z(load('12_end_stop.stl')), RS, (-14.6, SHAFT_Y, SHAFT_Z))
    g = T(centre_z(load('02_gear.stl')), RS @ np.array([[np.cos(np.pi/4), 0, np.sin(np.pi/4)], [0, 1, 0], [-np.sin(np.pi/4), 0, np.cos(np.pi/4)]]), (7.6, SHAFT_Y, SHAFT_Z))
    lv = T(T(load('04_lever.stl'), t=(0, 0, -14.95)), np.diag([-1., -1., 1.]) @ RS, (60.6 - X, SHAFT_Y, SHAFT_Z))      # 沉孔朝外
    # 旋钮: 件的 y 轴 = 旋钮轴
    kn = T(load('07_knob.stl'), t=(0, 0, -18.0))
    kn = T(kn, np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0]], float) @ np.diag([1., -1., 1.]))
    kn = T(kn, t=(68.1 - X, SHAFT_Y, SHAFT_Z + 133.5 - 14.95 + 11.05))
    d = dict(shaft=sh, end_stop=st, gear=g, lever=lv, knob=kn)
    return {k: about_shaft(m, LEVER0) for k, m in d.items()}


def rack():
    return Q.tri(Q.mod_rack(Q.man(T(load('08_rack_gear.stl'), t=(0, P.RACK_Y, 0)))))



# ------------------------------------------------------------------ 五金 (页面的爆炸图和分步安装, 也给安装检查用)
def _ax(m, d):
    """把沿 +X 的件转到方向 d (X, Y, Z 轴之一, 带正负)."""
    return {'+x': m, '-x': m.rotate((0, 0, 180)), '+y': m.rotate((0, 0, 90)), '-y': m.rotate((0, 0, -90)), '+z': m.rotate((0, -90, 0)), '-z': m.rotate((0, 90, 0))}[d]


def cap_screw(at, d):
    """M4x10 内六角. at = 头下端面中心, d = 螺纹朝向."""
    m = Q.cyl_x(3.5, -4, 0, 0, 0) - Q.cyl_x(1.7, -4.1, -1.8, 0, 0, n=6) + Q.cyl_x(2, -.1, P.SCREW_L, 0, 0, n=24)
    return _ax(m, d).translate(tuple(map(float, at)))


def insert(at, d):
    """热熔螺母. at = 外端面中心, d = 压入方向."""
    return _ax(Q.cyl_x(2.9, 0, P.INSERT_L, 0, 0, n=32) - Q.cyl_x(1.9, -.1, 9, 0, 0, n=24), d).translate(tuple(map(float, at)))


def tnut(at, d):
    """弹珠螺母 (欧标 20). at = 型材表面上的螺丝中心, d = 进槽方向."""
    c = Q.ext_x([(-5, 0), (5, 0), (5, 1.4), (3, 3.4), (-3, 3.4), (-5, 1.4)], -5, 5)                  # 截面 (Y 宽, Z 深), 长沿 X
    m = c.rotate((0, 90, 0)).translate((P.SLOT_LIP + .1, 0, 0)) - Q.cyl_x(1.9, -1, 9, 0, 0, n=24)      # 深沿 X, 长沿 Z
    return _ax(m, d).translate(tuple(map(float, at)))


BASE_Z3 = (-185.2, -168.6, -152.1)
HANDLE_Z = COL_TOP - 18.0
COL_Y = P.HOUSING_Y + 10


def hardware():
    """名字 -> (网格, 跟着谁动). 名字开头: cs = M4x10 内六角, in = 热熔螺母, nt = 弹珠螺母."""
    H, back = {}, P.HOUSING_Y + 20; hy, hx = SHAFT_Y, SHAFT_Z
    for i, z in enumerate(BASE_Z3): H[f'cs_base{i + 1}'] = cap_screw((0, 144.3, z), '-y'), 'fix'; H[f'nt_base{i + 1}'] = tnut((0, back, z), '-y'), 'fix'
    for i, z in enumerate(P.HOUSING_SCREW_Z): H[f'cs_house{i + 1}'] = cap_screw((0, P.HOUSING_Y - P.HOUSING_SEAT, z), '+y'), 'house'; H[f'nt_house{i + 1}'] = tnut((0, P.HOUSING_Y, z), '+y'), 'house'
    for n, s in (('l', -1), ('r', 1)): d = '+x' if s < 0 else '-x'; H['cs_handle_' + n] = cap_screw((s * 14.5, COL_Y + .05, HANDLE_Z), d), 'fix'; H['nt_handle_' + n] = tnut((s * 10, COL_Y, HANDLE_Z), d), 'fix'
    for i, z in enumerate(P.STOP_SCREW_Z): H[f'nt_stop{i + 1}'] = tnut((0, P.HOUSING_Y, z), '+y'), 'stop'
    # 转动的 (按 LEVER0 = 0 摆, 再一起转)
    e = 60.5 - SHAFT_IN; r = {}
    r['cs_knob'] = cap_screw((68.1 - SHAFT_IN, hy, 151.2), '-z'); r['in_lever'] = insert((68.1 - SHAFT_IN, hy, 148.8), '-z')
    for i, y in enumerate((hy - 7.5, hy + 7.5)): r[f'cs_lever{i + 1}'] = cap_screw((e + LEVER_SEAT, y, hx), '-x'); r[f'in_shaft{i + 1}'] = insert((e, y, hx), '-x')
    r['cs_end'] = cap_screw((-17.6, hy, hx), '+x'); r['in_shaft3'] = insert((-8.5 - SHAFT_IN, hy, hx), '+x')
    for k, m in r.items(): H[k] = Q.man(about_shaft(Q.tri(m), LEVER0)), 'rot'
    # 跟着齿条和 Dock 的
    H['in_rack_l'] = insert((-P.RACK_HALF, P.SIDE_Y, P.SIDE_Z), '+x'), 'car'; H['in_rack_r'] = insert((P.RACK_HALF, P.SIDE_Y, P.SIDE_Z), '-x'), 'car'; H['in_rack_t'] = insert((P.TOP_X, P.TOP_Y, P.TOP_Z), '-x'), 'car'
    H['in_dock'] = insert((P.EAR_X0, P.LOCK_Y, P.LOCK_Z), '+x'), 'dock'
    for n, s in (('l', -1), ('r', 1)): d = '+x' if s < 0 else '-x'; H['in_spr_house_' + n] = insert((s * (P.UP_BOSS - P.PIN_SINK), P.UP_Y, P.UP_Z), d), 'house'; H['in_spr_dock_' + n] = insert((s * (P.LO_BOSS - P.PIN_SINK), P.LO_Y, P.LO_Z), d), 'dock'      # 挂拉簧, 埋进本体
    H['in_tb1'] = insert((-Q.tb1_clamp_x(), P.AXIS_Y, P.BEAM_ZC), '-x'), 'tb1'
    H['in_hoto'] = Q.hoto_turn(insert((P.HOTO_SPLIT / 2 + P.HOTO_EAR_R, Q.hoto_screw_y(), P.HOTO_CLAMP_Z), '-x')), 'hoto'
    a = insert((-P.RAIL_T / 2 - 3.2, 0, 0), '+x').rotate((0, 45, 0)); a = sum((a.translate((-P.RAIL_HOLE_X, q, P.RAIL_HOLE_Z)) for q in (P.RAIL_HOLE_Y, P.RAIL_HOLE_Y2)), Q.M())      # 每侧前后两颗
    H['in_base_l'] = a.translate((0, 0, TABLE_Z)), 'fix'; H['in_base_r'] = a.mirror((1, 0, 0)).translate((0, 0, TABLE_Z)), 'fix'
    return H
LEVER_SEAT = 3.3
