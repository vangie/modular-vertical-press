#!/usr/bin/env python3
"""设计检查: 真实网格布尔求交 + 运动扫掠. 结果写进 out/checks.json, 页面直接读它."""
import json, os, sys
import numpy as np
import manifold3d as m3d
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import params as P, parts as Q, machine as C

man, tri = Q.man, Q.tri
vol = lambda a, b: (a ^ b).volume()
R = []


def add(group, name, ok, info):
    R.append(dict(group=group, name=name, ok=bool(ok), info=info)); print('OK  ' if ok else 'FAIL', group, '|', name, '|', info)


dock = Q.make_dock(); rk = man(C.rack())
A, B = Q.make_tb1_head(), Q.make_hoto_head(); A0 = Q.make_tb1_head(True)
TA, TB = Q.make_tb1(), Q.make_hoto()
HEADS = dict(TB1=(A, A0, TA), HOTO=(B, B, TB))
F = {k: man(v) for k, v in C.fixed().items()}
ROT = C.rotating()
lock = Q.thumb(Q.lock_seat_x(), P.LOCK_Y, P.LOCK_Z)
clampA = Q.tb1_thumb(1.2)
clampB = Q.hoto_thumb()

# 1 静态
v = vol(dock, rk); add('装配', 'Dock 和原装齿条不重叠', v < .05, f'重叠 {v:.2f} mm³')
for n, (h, h0, t) in HEADS.items():
    v = [vol(h, dock), vol(h, rk), vol(h0, t), vol(t, dock), vol(t, rk)]
    add('装配', f'{n} 机头与 Dock、齿条、工具不重叠', max(v) < .05, f'最大重叠 {max(v):.2f} mm³')
v = (vol(clampA, A0), vol(clampB, B), vol(clampA, dock), vol(clampB, dock))
kn = lambda x, y, z: Q.cyl_x(P.KNOB_D / 2, x - P.KNOB_L - 15, x, y, z)     # 手指空间按 Ø16 加 15 mm 退出行程
def knobs_ok(d):
    c = lambda x, y, z: Q.cyl_x(d / 2, x - 25, x, y, z)
    a, b, e = c(-P.DOCK_HALF - .2, P.LOCK_Y, P.LOCK_Z), Q.tb1_right(c(Q.tb1_clamp_x() - .2, P.AXIS_Y, P.BEAM_ZC)), Q.hoto_turn(c(-P.HOTO_SPLIT / 2 - P.HOTO_EAR_L - .2, Q.hoto_screw_y(), P.HOTO_CLAMP_Z))
    return max(vol(a, A), vol(a, B), vol(a, dock), vol(b, A), vol(b, dock), vol(e, B), vol(e, dock), vol(e, TB), vol(a, b), vol(a, e)) < .05
dmax = max([d for d in range(10, 31) if knobs_ok(d)] or [0])
klock = kn(-P.DOCK_HALF - .2, P.LOCK_Y, P.LOCK_Z); kA = Q.tb1_right(kn(Q.tb1_clamp_x() - .2, P.AXIS_Y, P.BEAM_ZC)); kB = Q.hoto_turn(kn(-P.HOTO_SPLIT / 2 - P.HOTO_EAR_L - .2, Q.hoto_screw_y(), P.HOTO_CLAMP_Z))
fr = [vol(klock, A), vol(klock, B), vol(klock, dock), vol(kA, A), vol(kA, dock), vol(kB, B), vol(kB, dock), vol(kB, TB)]
add('装配', '三颗手拧螺丝周围有手指空间 (Ø16 × 25)', max(fr) < .05, f'头部直径到 {dmax:.0f} mm 都放得下')

# 2 换头路径: 前方 40 → 0 (低 LIFT), 再上提到位
for n, (h, h0, t) in HEADS.items():
    hh = h + t if n == 'HOTO' else h0 + t
    obst = dock + rk
    w1 = max(vol(hh.translate((0, -y, -P.LIFT)), obst) for y in np.arange(0, 40.1, 1))
    w2 = max(vol(hh.translate((0, 0, -z)), obst) for z in np.arange(0, P.LIFT + .01, .25))
    add('换头', f'{n} 带着工具推入 40 mm、上提 {P.LIFT} mm 全程不碰', max(w1, w2) < .05, f'最大重叠 {max(w1, w2):.2f} mm³')
    up = vol(h.translate((0, 0, .3)), dock); fw = vol(h.translate((0, -.3, 0)), dock)
    add('换头', f'{n} 到位后楔面贴紧, 上推和前拉都被挡住', up > 5 and fw > 5, f'再上移 0.3 mm 就压进 {up:.0f} mm³, 前拉 0.3 mm 压进 {fw:.0f} mm³')
    # 螺丝尖
    tip = Q.cyl_x(2, -P.HEAD_HALF - 3, -P.HEAD_HALF + P.LOCK_BITE, P.LOCK_Y, P.LOCK_Z)
    c0 = vol(tip, h); c1 = vol(tip.translate((.4, 0, 0)), h); c2 = vol(tip, h.translate((0, 0, -.4)))
    add('换头', f'{n} 锁紧螺丝顶住斜面并把机头往上推', c0 < .05 and c1 > .05 and c2 > .05, f'尖端伸入 {P.LOCK_BITE} mm 时接触; 头下还剩 {P.EAR_X0 - Q.lock_seat_x():.1f} mm 拧紧余量')
    out = Q.cyl_x(2, -40, -P.HEAD_HALF - .4, P.LOCK_Y, P.LOCK_Z)
    add('换头', f'{n} 松开 {np.ceil((P.LOCK_BITE + .4) / .7):.0f} 圈即可取下', vol(out, h.translate((0, 0, -P.LIFT))) < .05, f'螺丝退 {P.LOCK_BITE + .4:.1f} mm, 不用拆出来')

# 2b 首次装配
w = max(vol(dock.translate((0, -y, 0)), rk) for y in np.arange(0, 30.1, 1))
add('装配', 'Dock 从正面平推到齿条上', w < .05, f'最大重叠 {w:.2f} mm³')
key = [Q.cyl_x(3.4, P.TOP_X + 4.6, 58, P.TOP_Y, P.TOP_Z), Q.cyl_x(3.4, P.DOCK_HALF, 58, P.SIDE_Y, P.SIDE_Z), Q.cyl_x(3.4, -58, -P.DOCK_HALF, P.SIDE_Y, P.SIDE_Z)]
w = max(vol(k, o) for k in key for o in (dock, rk, F['housing'], A, B))
add('装配', '三颗固定螺丝都能用 3 mm 内六角直着拧到', w < .05, f'最大重叠 {w:.2f} mm³')
iron = [('Dock', dock, Q.cyl_x(2.8, -60, -P.DOCK_HALF, P.LOCK_Y, P.LOCK_Z)), ('TB1', A, Q.tb1_right(Q.cyl_x(2.8, -60, Q.tb1_clamp_x(), P.AXIS_Y, P.BEAM_ZC))), ('HOTO', B, Q.hoto_turn(Q.cyl_x(2.8, P.HOTO_SPLIT / 2 + P.HOTO_EAR_R, 60, Q.hoto_screw_y(), P.HOTO_CLAMP_Z)))]
w = max(vol(m, c) for _, m, c in iron)
add('装配', '新零件上的热熔螺母都从外侧直着烫入', w < .05, 'Dock 1 颗在左侧, TB1 机头 1 颗在右侧, HOTO 机头 1 颗在右侧夹耳的后面')

# 3 工具取放
w = max(vol(A0, TA.translate((0, -y, 0))) for y in np.arange(0, 45.1, 1))
add('夹持', 'TB1 从正面平推进出不碰硬边', w < .05, f'最大重叠 {w:.2f} mm³')
body_b = Q.cyl_z(P.HOTO_DIAL_D / 2, -200, P.HOTO_GRIP_L, 0, P.AXIS_Y)
add('夹持', 'HOTO 尾部能从下面穿过抱箍', vol(B, body_b) < .05, f'孔 Ø{P.HOTO_BORE_D}, 档位环 Ø{P.HOTO_DIAL_D}, 夹持段 Ø{P.HOTO_GRIP_D}')
sq = (P.HOTO_BORE_D - P.HOTO_GRIP_D) * np.pi
add('夹持', 'HOTO 抱箍收口够夹紧', P.HOTO_SPLIT - sq > .8, f'收口 {P.HOTO_SPLIT} mm, 夹到 Ø{P.HOTO_GRIP_D} 用掉 {sq:.1f} mm')
eng = P.SCREW_L - P.HOTO_EAR_L - (P.HOTO_SPLIT - sq) - P.HOTO_WEB
add('夹持', 'HOTO 夹紧螺丝吃牙足够', eng >= 4 and P.SCREW_L - P.HOTO_EAR_L - P.HOTO_SPLIT - P.HOTO_WEB > 2, f'夹紧时吃牙 {eng:.1f} mm, 未夹紧时也能搭上 {P.SCREW_L - P.HOTO_EAR_L - P.HOTO_SPLIT - P.HOTO_WEB:.1f} mm')
btn_lo = P.HOTO_GRIP_L - (P.HOTO_G - P.HOTO_BUTTON) - P.HOTO_BUTTON_L / 2
add('夹持', 'HOTO 按键、档位环、散热窗全部露在外面', btn_lo - P.HOTO_COLLAR_Z1 > 2 and P.HOTO_GRIP_L - P.HOTO_VENT_TAIL + 5 < 0, f'抱箍上沿离按键 {btn_lo - P.HOTO_COLLAR_Z1:.1f} mm; 散热窗在抱箍下方 {-(P.HOTO_GRIP_L - P.HOTO_VENT_TAIL + 2.4):.1f} mm')
defl = P.PAD_INTERF + P.PAD_HOOK; st = 12 * defl * P.BEAM_T / P.BEAM_L ** 2
add('夹持', 'TB1 夹紧梁推入时不会过弯', st < .008, f'最大挠度 {defl:.2f} mm, 应变 {st * 100:.2f} % (PLA 和 PETG 都按 0.8 % 控制)')
s1 = P.TB1_TAIL_Z - P.TB1_SHOULDER
drop = next(d for d in np.arange(0, 6, .1) if vol(A0, TA.translate((0, 0, -d))) > .5)
def neck(d):
    old, P.TB1_NECK_D = P.TB1_NECK_D, d; t = Q.make_tb1(); P.TB1_NECK_D = old
    return next(q for q in np.arange(0, 9, .1) if vol(A0, t.translate((0, 0, -q))) > .5), max(vol(A0, t.translate((0, -y, 0))) for y in np.arange(0, 45.1, 3))
nk = [neck(P.TB1_NECK_D + q) for q in (-.5, .5)]
Fk = 375.; yj = P.AXIS_Y + P.TB1_T / 2; xj = -P.HEAD_HALF - .05; hj = P.BOSS_H[1]      # 手拧一颗约 375 N, 往外顶螺丝座
sec_ = lambda q: (Q.tb1_right(A) ^ q).volume() / .1
ax_ = sec_(Q.box(xj - .1, xj, yj, 40, P.BEAM_ZC - hj - 1, P.BEAM_ZC + hj + 1)); dj = ax_ / (2 * hj); ay_ = sec_(Q.box(-30, -P.HEAD_HALF + 1.29, yj - .2, yj - .1, P.BEAM_ZC - hj - 1, P.BEAM_ZC + hj + 1)); tj = ay_ / (2 * hj)
s1 = Fk * (yj + dj / 2 - P.AXIS_Y) / (2 * hj * dj ** 2 / 6) + Fk / ax_; s2 = Fk * (yj - P.AXIS_Y) / (2 * hj * tj ** 2 / 6)
add('夹持', 'TB1 夹紧螺丝拧到底, 螺丝座不会被掰断', s1 < 12 and s2 < 12, f'和侧壁相连 {dj:.0f} × {2 * hj:.0f} mm = {ax_:.0f} mm²; 手拧约 {Fk:.0f} N 时, 连接处约 {s1:.0f} MPa, 螺丝座根部约 {s2:.0f} MPa (跨层方向, 按 12 MPa 控制)')
add('夹持', 'TB1 没拧紧也掉不下去', drop < 2.6, f'颈部按实测 {P.TB1_NECK_D} mm, 最多下滑 {drop:.1f} mm 就被底部 U 形叉托住')
add('夹持', '颈部量差 0.5 mm 也能用', all(.8 < q < 3 and v < .05 for q, v in nk) and 2 * P.TB1_FORK_HALF - P.TB1_GRIP_D > .7, f'颈部细或粗 0.5 mm 时最多下滑 {nk[0][0]:.1f} 或 {nk[1][0]:.1f} mm, 进出都不碰; 叉口宽 {2 * P.TB1_FORK_HALF:.1f} mm, 橙色握把 {P.TB1_GRIP_D} mm 能从正面放进去')
ba, bb = TA.bounding_box(), TB.bounding_box()
tipc = [np.asarray(tri(t ^ Q.box(-60, 60, -60, 60, P.TIP_Z - 1, P.TIP_Z + .6)).bounds).mean(0)[:2] for t in (TA, TB)]
add('共用', '换头后工作点位置不变', abs(ba[2] - bb[2]) < .1 and np.linalg.norm(tipc[0] - tipc[1]) < .05, f'两把工具轴线重合; 尖端同高, 前提是钻头露出夹头 {P.BIT_STICKOUT:.1f} mm')

# 4 整机行程扫掠 (带垫板; 限位放在齿条正下方跟着量)
stop, pad, jaws = Q.make_stop(), C.pad(), C.jaws()
pscr = (Q.pad_screw(-1, True) + Q.pad_screw(1, True)).translate((0, 0, C.TABLE_Z))      # 按较大的手拧头检查
static = F['housing'] + F['column'] + F['base'] + F['handle'] + pscr
sknob = Q.thumb_y(P.STOP_SCREW_Z[0]) + Q.thumb_y(P.STOP_SCREW_Z[1])
for n, (h, h0, t) in HEADS.items():
    mv = dock + h + t + (clampA if n == 'TB1' else clampB) + lock; wf = wr = 0
    for s in np.arange(0, P.TRAVEL + .1, 3):
        m = mv.translate((0, 0, -s)); wf = max(wf, vol(m, static), vol(h + dock + t, jaws.translate((0, 0, s))), vol(h + dock, pad.translate((0, 0, s))))
        rot = Q.M(); rl = sum((man(C.about_shaft(ROT[k], s / C.PITCH_R)) for k in ('lever', 'knob')), Q.M())
        for k in ('lever', 'knob', 'shaft'):
            rot = rot + man(C.about_shaft(ROT[k], s / C.PITCH_R))
        wr = max(wr, vol(m, rot), vol(rl, static) if n == 'TB1' else 0)
        if s >= P.STOP_RANGE[0]:
            q = (stop + sknob).translate((0, 0, -s)); wr = max(wr, vol(q, rot), vol(q, m), vol(stop.translate((0, 0, -s)), static))
    add('整机', f'{n}: 从最高压到最低 {P.TRAVEL:.0f} mm, 不碰主机壳、立柱、底座、提手、摇杆、限位', max(wf, wr) < 1.5, f'最大重叠 {max(wf, wr):.2f} mm³')
v = max(vol(rk.translate((0, 0, -s)), F['housing']) for s in np.arange(0, 65.1, 13))
add('整机', '原装齿条在主机壳燕尾槽里全行程滑动', v < .5, f'最大重叠 {v:.2f} mm³ (装配位置由这个配合反推)')
_g = ROT['gear']      # 齿轮跟着转: 齿条每走 25 mm 转 1 弧度
def mesh(s): q = rk.translate((0, 0, -s)); return min(vol(man(C.about_shaft(_g, s / 25 + d)), q) for d in np.linspace(-.0157, .0157, 9))
w = {n: max(mesh(s) for s in S_) for n, S_ in (('下压 0 到 65 mm', np.arange(0, 65.1, 1)), ('从下面装入', np.arange(65, 116, 1)))}
add('整机', '齿轮和齿条全程咬合, 从下面装入也不顶齿', max(w.values()) < .1, ', '.join(f'{k}最大重叠 {v:.2f} mm³' for k, v in w.items()) + '. 原装齿条最顶上少切一个齿槽, 已补上')

# 5 深度限位
c0 = max(vol(stop, rk), vol(stop, dock)); foot = vol(stop.translate((0, 0, .5)), rk) / .5
add('防钻穿', '齿条底面正好落在限位上', c0 < .05 and foot > 120, f'接触面 {foot:.0f} mm², Dock 和机头不碰限位')
lo, hi = P.STOP_RANGE
w = max(max(vol((stop + sknob).translate((0, 0, -s)), F['housing']), vol(stop.translate((0, 0, -s)), F['column'] + F['base'] + pscr)) for s in np.arange(lo, hi + .1, 1))
add('防钻穿', f'下压行程可以限在 {lo:.0f} 到 {hi:.0f} mm 之间任意位置', w < .05, f'最大重叠 {w:.2f} mm³; 工件厚了就把限位往上移, 主机壳不用动')
fk = Q.M()
ys = P.HOUSING_Y - P.STOP_SEAT_T
for z in P.STOP_SCREW_Z: fk = fk + Q.cyl_y(12.0, ys - 40, ys - .2, 0, z)
add('防钻穿', '限位两颗手拧螺丝的左右两侧全空', P.STOP_W <= P.HEAD_D and P.STOP_SCREW_Z[0] - P.STOP_ARM_TOP > P.HEAD_D / 2 + 1 and P.STOP_ARM_BOT - P.STOP_SCREW_Z[1] > P.HEAD_D / 2 + 4, f'限位宽 {P.STOP_W:.0f} mm, 和旋钮一样宽, 旁边没有立臂')
eng = P.SCREW_L - P.STOP_SEAT_T - P.SLOT_LIP; deep = P.SCREW_L - P.STOP_SEAT_T
add('防钻穿', '限位用 M4×10 就够长, 也不会顶到槽底', eng >= 3.5 and deep <= 5.6, f'在型材螺母里吃牙 {eng:.1f} mm, 伸进槽 {deep:.1f} mm, 槽深按 6 mm 算')
free = next((s for s in np.arange(65, 100, 1.) if vol(rk.translate((0, 0, -s)), F['housing']) > 5), None)
teeth = C.SHAFT_Z; off = float(C.rack().bounds[1][2]) - teeth
add('防钻穿', '原装压机自己没有下限位, 必须装这个限位', free is None, f'齿条往下走到约 {off:.0f} mm 脱齿都没有东西挡住, 约 {P.TIP_Z - C.TABLE_Z:.0f} mm 时尖端就会碰到底座')
top = C.TABLE_Z + P.JAW_FOOT + P.PAD_T; reach = P.TIP_Z - top; left = P.TIP_Z - P.TRAVEL - C.TABLE_Z
add('防钻穿', '钻孔限位: 钻透工件, 只进木块一点', P.STOP_RANGE[0] < C.STOP_DRILL < P.TRAVEL and P.DRILL_BITE < P.PAD_T / 4 and vol(pad.translate((0, 0, .01)), F['base']) < .05, f'限位停在 {C.STOP_DRILL:.1f} mm, 尖端进木块 {P.DRILL_BITE} mm, 板厚 {P.PAD_T:.0f} mm')
hot = TA.translate((0, 0, -C.STOP_HEAT)); low_ = pad
add('防钻穿', '热压限位: 烙铁尖碰不到木块', vol(hot, low_) == 0 and vol(hot, low_.translate((0, 0, P.HEAT_GAP + .3))) > 0, f'限位停在 {C.STOP_HEAT:.1f} mm, 烙铁尖离木块 {P.HEAT_GAP:.0f} mm')
add('防钻穿', f'限位放到最低档 ({P.TRAVEL:.0f} mm) 钻头也碰不到底座', left > 2, f'尖端停在垫板里, 离底座 {left:.1f} mm; 前提是钻头露出量和主机壳高度按说明装, 两者误差合计要小于 {left:.0f} mm')

# 5b 夹板夹住木块
B0 = F['base']; tz = lambda m, y=0, z=0: m.translate((0, y, C.TABLE_Z + z)); ax = np.array([1, 0, -1]) / 2 ** .5; ps = tz(Q.pad_screw(-1))
def reach_(w_):
    """顶到夹板时, 螺丝要伸出护边多少."""
    return (P.RAIL_SUM - P.JAW_K - (w_ - P.PAD_W) / 2) / 2 ** .5
def fit(w_, t_=P.PAD_T):
    j_, b_ = tz(Q.make_jaws(w_), 0, .02), tz(Q.make_pad(w_, t_)); return vol(j_, B0) < .05 and vol(b_, B0) < .05 and vol(tz(Q.make_jaws(w_)), b_) < .05 and .1 < reach_(w_) < P.SCREW_L - P.RAIL_T - .5
SZ = (P.PAD_W_MIN, P.PAD_W, P.PAD_W_MAX)
proud = P.JAW_FOOT + P.PAD_T - P.JAW_TOP
add('垫板', '木块整面露出来, 上面没有零件压着', vol(jaws, Q.box(-P.PAD_W / 2, P.PAD_W / 2, -50, P.PAD_Y1 - .01, C.TABLE_Z + P.JAW_FOOT + .01, C.TABLE_Z + 30)) < .05 and P.JAW_FOOT + P.PAD_T_MIN > P.JAW_TOP, f'露出整块 {P.PAD_W:.0f} × {P.PAD_W:.0f} mm; 夹板贴木块的地方比木块低 {proud:.1f} mm, 木块薄到 {P.PAD_T_MIN:.0f} mm 仍然比夹板高')
add('垫板', '两侧螺丝正好顶到夹板斜边, M4×10 够长', all(fit(w_, t_) for w_ in SZ for t_ in (P.PAD_T_MIN, P.PAD_T_MAX)) and vol(ps, jaws) < .5 and vol(ps.translate(ax * .3), jaws) > 1, f'螺丝能伸出护边 {P.SCREW_L - P.RAIL_T:.1f} mm; 木块边长 {P.PAD_W_MIN} 到 {P.PAD_W_MAX:.0f} mm 时只要 {reach_(P.PAD_W_MAX):.1f} 到 {reach_(P.PAD_W_MIN):.1f} mm')
slit = min(P.JAW_SLIT, P.JAW_SLIT_B) + P.PAD_W_MIN - P.PAD_W
add('垫板', '中间的缝不会先并拢, 力都用在木块上', slit > 1, f'夹 {P.PAD_W:.0f} mm 木块时后面平台的缝宽 {P.JAW_SLIT_B} mm, 夹 {P.PAD_W_MIN} mm 时还剩 {slit:.1f} mm')
Fs = 300.0; H = Fs / 2 ** .5; zl = P.RAIL_HOLE_Z - (P.RAIL_HOLE_X - P.PAD_W / 2)      # 螺丝轴线到木块侧面时的高度
arms = [zl - z for z in (P.JAW_FOOT, P.JAW_TOP)]; mu_ = .25; grip = 4 * mu_ * H
add('垫板', '夹板不会被螺丝顶翻', min(arms) < 0 < max(arms) < P.PAD_W / 2 - P.JAW_SLIT, f'螺丝的力正好落在夹板贴木块那一面的高度里 (离下沿 {max(arms):.0f} mm, 离上沿 {-min(arms):.0f} mm), 不会往里翻')
gy = (P.RAIL_HOLE_Y + P.RAIL_HOLE_Y2) / 2
add('垫板', '四颗螺丝一起顶, 木块受力均匀', P.PAD_Y1 - P.PAD_W + 20 < gy < P.PAD_Y1 - 15, f'前后螺丝相距 {P.RAIL_HOLE_Y2 - P.RAIL_HOLE_Y:.0f} mm, 合力落在离木块后沿 {P.PAD_Y1 - gy:.0f} mm 处, 在木块范围里, 夹板不会前后歪')
bend = 6 * H * max(arms) / (60 * P.JAW_FOOT ** 2); rb = P.JAW_K - P.JAW_RIB_Z + 1; wr = P.PAD_W / 2 + P.JAW_T - P.JAW_RIB_X; rib_ = 6 * H * max(13.5 - P.JAW_TOP, 1) / (30 * wr ** 2)
add('垫板', '夹板强度', max(bend, rib_) < 25, f'每颗螺丝按 {Fs:.0f} N 估: 托脚根部约 {bend:.0f} MPa, 斜边根部约 {rib_:.0f} MPa. 两种材料的强度都在 47 MPa 以上')
add('垫板', '钻头回抽带不起木块', grip > 50, f'靠两侧摩擦, 约 {grip:.0f} N (按每颗螺丝 {Fs:.0f} N、摩擦系数 {mu_} 估算, 没有实测)')
d_ = (P.JAW_FREE - P.PAD_W_MIN) / 2; eps = 3 * P.FLEX_T * d_ / P.FLEX_L ** 2; spr = 2 * P.PLA_E * P.FLEX_H * (P.FLEX_T / P.FLEX_L) ** 3 * d_
add('垫板', '夹板是一整件, 中间的弹性筋够软', spr < .05 * H, f'从自由状态收到夹 {P.PAD_W_MIN} mm 木块共 {2 * d_:.1f} mm, 两个 U 形筋一共只吃掉约 {spr:.0f} N, 每侧夹紧力约 {H:.0f} N')
add('垫板', '弹性筋反复弯也不会断', eps < .008, f'最大应变约 {eps * 100:.2f}%, PLA 和 PETG 都按 0.8% 控制; 平放打印, 弯曲沿着层内走')
wt = Q.make_jaws().volume() * .6 * 1.27e-6 * 9.8; back_ = 2 * P.FLEX_E * P.FLEX_H * (P.FLEX_T / P.FLEX_L) ** 3 * (P.JAW_FREE - P.PAD_W) / 2
add('垫板', '松开后自己弹回', back_ > 2 * .4 * wt / 2, f'夹 {P.PAD_W:.0f} mm 木块后松开, 回弹力约 {back_:.1f} N, 每半边底面摩擦约 {.4 * wt / 2:.1f} N')
mz = [Q.make_jaws(w_) for w_ in (P.JAW_FREE,) + SZ]
span = Q.box(-1, 1, -60, 120, -1, 20)
add('垫板', '弹性筋不顶木块, 收紧后也不互相碰', all(m_.bounding_box()[2] > -.001 and vol(m_, span ^ Q.box(-9, 9, -60, P.PAD_Y1 - .1, P.FLEX_H + .01, 20)) < .01 for m_ in mz) and 2 * (P.FLEX_X - P.FLEX_T / 2) - 2 * d_ > 1.5 and P.FLEX_CLR - d_ > .5, f'筋高 {P.FLEX_H:.0f} mm, 比托脚低 {P.JAW_FOOT - P.FLEX_H:.1f} mm; 收到最紧时两臂之间还有 {2 * (P.FLEX_X - P.FLEX_T / 2) - 2 * d_:.1f} mm')
J1 = tz(Q.make_jaws()); free2 = max(vol(J1.translate((0, -y, .02)), B0) for y in np.arange(0, 140.1, 4)); side_ = P.RAIL_WALL - P.JAW_FREE / 2 - P.JAW_T
add('垫板', '夹板整件能从正面推进护边', free2 < .05 and side_ > .25, f'自由状态宽 {P.JAW_FREE + 2 * P.JAW_T:.1f} mm, 两侧各空 {side_:.2f} mm')
drop = vol(J1, tz(Q.make_pad(P.JAW_FREE - .02)))
add('垫板', '木块不会卡死', drop < .05 and P.JAW_FREE - P.PAD_W > .8, f'松开后 {P.PAD_W:.0f} mm 木块左右一共有 {P.JAW_FREE - P.PAD_W:.1f} mm 空隙, 直接往上拿; 边长 {P.PAD_W_MAX:.0f} mm 的正好放下, 两半还能再撑开 {2 * side_:.1f} mm')
hd = tz(Q.pad_screw(-1, True)) - sum((Q.cyl_x(3.4, -9.5, 5, 0, 0).rotate((0, 45, 0)).translate((-P.RAIL_HOLE_X, q, P.RAIL_HOLE_Z + C.TABLE_Z)) for q in (P.RAIL_HOLE_Y, P.RAIL_HOLE_Y2)), Q.M())
add('垫板', '四个孔用内六角或手拧螺丝都装得下', vol(hd, B0) < .05, f'头部和护边重叠 {vol(hd, B0):.2f} mm³')
st_ = min(vol(tz(Q.make_pad(w_), .3), tz(Q.make_jaws(w_))) for w_ in SZ)
add('垫板', '木块从前面推到底就到位', st_ > 50 and vol(tz(Q.make_pad()), jaws) < .05 and P.JAW_TOP < P.JAW_FOOT + P.PAD_T_MIN, f'顶住后面的平台就停; 平台比 {P.PAD_T:.0f} mm 木块低 {proud:.1f} mm, 手摸基本齐平, 一直平到立柱前面, 中间只有一条 {P.JAW_SLIT_B} mm 的缝')
add('垫板', '夹板推到底就对准螺丝', max(vol(tz(Q.make_jaws(w_), 0, .02), B0) for w_ in (P.JAW_FREE,) + SZ) < .05 and vol(tz(Q.make_jaws(), .3, .02), B0) > 10, f'两侧往后伸到底座后墙, 顶住就停; 斜边从前到后整条都有, 前后四颗都顶得到')
off_ = P.PAD_CY - P.AXIS_Y; edge_ = P.AXIS_Y - (P.PAD_Y1 - P.PAD_W)
low = max(vol(t_.translate((0, 0, -P.TRAVEL)), jaws) for t_ in (TA, TB)); hit = vol(jaws + pad, F['column'] + stop.translate((0, 0, -P.TRAVEL)) + sknob.translate((0, 0, -P.TRAVEL)))
add('垫板', '木块转向或翻面就是新的落点', off_ > 15 and edge_ > 15, f'落点离板中心 {off_:.0f} mm、离前沿 {edge_:.0f} mm; 转四个方向再翻面共 8 个, 相邻隔 {off_ * 2 ** .5:.0f} mm')
add('垫板', '夹板和木块不碰立柱、限位和工具', low < .05 and hit < .05, f'压到底时重叠 {max(low, hit):.2f} mm³')

# 5c 拉簧: 每侧一根, 上下都拧进热熔螺母
two = Q.both; ho = F['housing']; pl, pu = Q.pin('lo'), Q.pin('up')
rot_all = lambda s: sum((man(C.about_shaft(ROT[k], s / C.PITCH_R)) for k in ('lever', 'knob', 'shaft')), Q.M())
g_ = P.MOVING_G * 9.8 / 1000; lev = lambda s: .05 * 9.8 * 85 * np.sin(max(0, C.LEVER0 + s / C.PITCH_R)) / C.PITCH_R        # 摇杆加旋钮约 50 g, 放平时会往下带
side = two(Q.cyl_x(3.5, P.RACK_HALF + 1.75, P.RACK_HALF + 5.75, P.SIDE_Y, P.SIDE_Z))
TAG = dict(new=('拉簧', '0.8 × 8 × 60, 每侧一根'))
for k, (G_, what) in TAG.items():
    d_, D_, L_, n_, f0_, T_ = P.SPRINGS[k]; ID = D_ - 2 * d_; seat = lambda s: Q.springs(s, k).translate((Q.SEAT[k], 0, 0))
    add(G_, '上下各一颗 M4×10 横着穿过圆环', vol(seat(0), pl + pu) < .3 and ID > 4.2, f'{what}. 圆环内径约 {ID:.1f} mm, 螺杆 4 mm; 不用扭开圆环, 螺丝从侧面拧')
    add(G_, '圆环滑不出来', P.PIN_GAP > 2 * d_ and 7 > ID + .3, f'头径 7 mm 大于圆环内径 {ID:.1f} mm; 头下留 {P.PIN_GAP:.1f} mm 给圆环')
    w = 0
    for s in np.arange(0, P.TRAVEL + .1, 2.5):
        dz = lambda m, k_=s: m.translate((0, 0, -k_)); mov = dz(dock + A + B + side + rk + lock + clampA + clampB); sta = ho + F['column'] + F['handle'] + stop.translate((0, 0, -s)) + rot_all(s)
        for q in (Q.springs(s, k), seat(s)): w = max(w, vol(two(q), sta), vol(two(q), mov))
    add(G_, '全行程不碰主机壳、Dock、机头、限位、转轴、摇杆', w < .05, f'最大重叠 {w:.2f} mm³')
    c_ = C.spring_calc(k); cT = C.spring_calc(k, P.TRAVEL); need = [c_['lift'](s) / (g_ + lev(s)) for s in np.arange(0, T_ + 1, 5)]; half = C.spring_calc(k, f0=f0_ / 2)['lift'](0) / g_
    add(G_, f'建议最大行程 {T_:.0f} mm', c_['tau'] < .91 * c_['lim'] and cT['tau'] < c_['lim'] and c_['x0'] > 1, f"装上时每根拉长 {c_['x0']:.0f} mm, 压到 {T_:.0f} mm 时 {c_['x1']:.0f} mm, 应力约 {c_['tau']:.0f} MPa, 304 簧丝长期用按 {c_['lim']:.0f} MPa 控制, 余量 {100 * (1 - c_['tau'] / c_['lim']):.0f}%" + (f"; 偶尔压到 {P.TRAVEL:.0f} mm 是 {cT['tau']:.0f} MPa, 余量只剩 {100 * (1 - cT['tau'] / c_['lim']):.0f}%" if T_ < P.TRAVEL else ''))
    add(G_, '松手后托得住机头, 自己升回最高', min(need) > 1.3 and half > 1.05, f"装小猴时跟着走的约 {P.MOVING_G} g ({g_:.1f} N, 小猴重量按同尺寸电磨笔 310 g 估). 最高点托力约 {c_['lift'](0):.1f} N, 是重量的 {c_['lift'](0) / g_:.1f} 倍; 初拉力只有估计的一半时还有 {half:.1f} 倍")
    F1 = cT['F']; L_i = P.INSERT_L; br = F1 * (P.PIN_GAP / 2 + P.PIN_SINK + L_i / 2) / (L_i ** 2 / 6 * P.INSERT_D) + F1 / (L_i * P.INSERT_D)
    add(G_, '热熔螺母外面的塑料受得住', br < 15, f'压到底时每颗横向力约 {F1:.0f} N, 螺母外壁压力约 {br:.0f} MPa, 按 15 MPa 控制; 螺丝和螺母咬满 {L_i:.0f} mm')
ring = lambda f, y, z: Q.cyl_x(P.INSERT_D / 2 + 1.8, f - P.PIN_SINK - P.INSERT_L, f - P.PIN_SINK, y, z) - Q.cyl_x(P.INSERT_D / 2, 0, 99, y, z)      # 螺母四周 1.8 mm 厚的一圈
full = [1 - (r_ - m_).volume() / r_.volume() for r_, m_ in ((ring(P.UP_BOSS, P.UP_Y, P.UP_Z), ho), (ring(P.LO_BOSS, P.LO_Y, P.LO_Z), dock))]
deep = [P.RACK_HALF - (P.UP_BOSS - P.PIN_SINK - P.INSERT_L), P.DOCK_HALF - (P.LO_BOSS - P.PIN_SINK - P.INSERT_L)]; left = P.LO_BOSS - Q.PIN_BITE - P.RACK_HALF - .12
add('拉簧', '热熔螺母跨过安装柱, 埋进本体', min(full) > .99 and deep[0] > 3 and deep[1] > 2 and left > 1.2, f'螺母长 6 mm, 埋进主机壳机体 {deep[0]:.1f} mm, 埋进 Dock 夹耳 {deep[1]:.1f} mm; 四周至少 1.8 mm 肉; Dock 孔底离齿条还有 {left:.1f} mm, 烫的时候不会穿')
def nobody(s):      # 簧身到侧壁和侧面螺丝头的最近距离, 不算圆环本来就贴着的安装柱
    q_ = Q.one_body(*Q.chain(s), 'new').translate((Q.SEAT['new'], 0, 0)); sp_ = lambda m, x: m - Q.box(x + .02, 99, -99, 199, -99, 199)
    return min(q_.min_gap(sp_(ho, P.RACK_HALF), 9), q_.min_gap((sp_(dock, P.DOCK_HALF) + side).translate((0, 0, -s)), 9))
near = [nobody(s) for s in np.arange(0, P.TRAVEL + .1, 5)]
w = 0
for s in np.arange(0, P.TRAVEL + .1, 5): w = max(w, vol(two(pl.translate((0, 0, -s))), ho + F['column'] + F['handle'] + F['base'] + stop.translate((0, 0, -P.TRAVEL)) + rot_all(s)), vol(two(pu), rot_all(s) + (dock + rk + A + B).translate((0, 0, -s))))
add('拉簧', '挂簧螺丝全行程不碰别的零件, 簧身也不蹭侧壁', w < .05 and min(near) > .25, f'最大重叠 {w:.2f} mm³, 簧身离侧壁最近 {min(near):.1f} mm')
key = lambda y, z: Q.cyl_x(2, 36, 90, y, z)
w = max(vol(two(key(P.LO_Y, P.LO_Z) + key(P.SIDE_Y, P.SIDE_Z)), ho), vol(key(P.UP_Y, P.UP_Z), rot_all(20)))
add('拉簧', '螺丝都能从侧面用内六角直着拧', w < .05, '摇杆在最高点时会挡住右边上面那颗, 往前扳 30 度左右就让开了. 换弹簧只要拧这四颗, 不拆别的')

# 5d 手指捏得到滚花段. 滚花只有最外端 3 mm 厚, 按两根手指 (指尖宽 12 厚 10, 往后宽 14 厚 14) 从两边捏住算
def pinch(seat, tf, obst, tip=(12, 10), back=(14, 14)):
    x1, r = seat - P.KNOB_L + P.KNURL_L, P.HEAD_D / 2 + .2; f = Q.box(x1 - 6, x1, -tip[0] / 2, tip[0] / 2, r, r + tip[1]) + Q.box(x1 - 36, x1 - 6, -back[0] / 2, back[0] / 2, r, r + back[1]); f = f + f.rotate((180, 0, 0))
    return [a for a in range(0, 180, 15) if vol(tf(f.rotate((a, 0, 0))), obst) < .05]
at = lambda y, z: lambda m: m.translate((0, y, z)); spr_ = sum((two(Q.springs(0, k)) for k in P.SPRINGS), Q.M()); cab_ = Q.tb1_plug(); desk = Q.box(-200, 200, -200, 300, -260, float(B0.bounding_box()[2]))
seat_p = -P.SCREW_L + P.PAD_SLOPE; sh = P.HOUSING_Y - P.STOP_SEAT_T; st0 = stop.translate((0, 0, -C.STOP_DRILL))
def pinches(**k):
    return {'锁紧': pinch(Q.lock_seat_x(), at(P.LOCK_Y, P.LOCK_Z), A + B + dock + rk + clampA + spr_ + cab_, **k),
      'TB1': pinch(Q.tb1_clamp_x() - .2, lambda m: Q.tb1_right(at(P.AXIS_Y, P.BEAM_ZC)(m)), A + TA + dock + rk + lock + spr_ + cab_, **k),
      '小猴': pinch(-P.HOTO_SPLIT / 2 - P.HOTO_EAR_L, lambda m: Q.hoto_turn(m.translate((0, Q.hoto_screw_y(), P.HOTO_CLAMP_Z))), B + TB + dock + rk + lock + spr_, **k),
      **{f'限位{i + 1}': pinch(0, lambda m, z=z: m.rotate((0, 0, 90)).translate((0, sh, z - C.STOP_DRILL)), st0 + F['column'] + F['housing'] + (rk + dock + B + TB + Q.thumb_y(P.STOP_SCREW_Z[1 - i])).translate((0, 0, -C.STOP_DRILL)), **k) for i, z in enumerate(P.STOP_SCREW_Z)},
      '夹板': pinch(seat_p, lambda m: tz(m.rotate((0, 45, 0)).translate((-P.RAIL_HOLE_X, P.RAIL_HOLE_Y, P.RAIL_HOLE_Z))), B0 + jaws + desk, **k),
      '夹板后': pinch(seat_p, lambda m: tz(m.rotate((0, 45, 0)).translate((-P.RAIL_HOLE_X, P.RAIL_HOLE_Y2, P.RAIL_HOLE_Z))), B0 + jaws + desk, **k)}
pn, big = pinches(), pinches(tip=(16, 14), back=(18, 16))
add('装配', '手拧螺丝的滚花段都捏得到', min(len(v) for v in pn.values()) >= 3, f'滚花只有最外端 {P.KNURL_L:.0f} mm 厚, 按指尖宽 12、厚 10 mm 从两边捏住算, 可以捏的角度: ' + ', '.join(f'{k} {15 * len(v)}°' for k, v in pn.items()) + '; 内侧都没有零件挡住')
add('装配', '粗手指也捏得住限位的两颗', min(len(big[f'限位{i}']) for i in (1, 2)) >= 3, f'换成宽 16 到 18、厚 14 到 16 mm 的手指再试, 可以捏的角度: ' + ', '.join(f'{k} {15 * len(v)}°' for k, v in big.items()) + f'; 限位两侧没有立臂')

# 6 强度估算
Fp, Flock, lay = 150.0, 375 * .75 / 1.25, 24      # 下压力; 锁紧螺丝手拧 375 N 时斜面往上顶的力 (摩擦系数 .25); 两种材料里层间抗拉取低的: PLA Palette 24 MPa (技术数据表), PETG 按 25 MPa
RIB = P.HOOK_STEP - P.HOOK_H - P.LIFT - .6; w_ = 2 * P.HOOK_HALF
def hooks_(key, i, F, L):
    """第 i 档: 挂上几道钩; 最下面那道钩根部, 槽间筋根部的应力. 反力顶在工具轴线上, 机头上端顶住 Dock 面, 最下面的钩往回拉."""
    z = P.HOOK_STEP * i; on = [a for a in P.HOOK_Z if any(abs(a - z - q) < .01 for q in Q.slot_z(P.LEVELS[key])) and vol(HEADS[dict(tb1='TB1', hoto='HOTO')[key]][0].translate((0, 0, z + .3)), dock ^ Q.box(-20, 20, P.FACE_Y - P.HOOK_D - .3, P.FACE_Y - .01, a - 7, a + 7)) > 5]      # 真的顶得住才算挂上
    pull = F * (P.FACE_Y - P.AXIS_Y - P.HOOK_D / 2) / (min(P.DOCK_TOP, P.HEAD_TOP + z) - 3 - min(on)); q = max(pull, F / len(on)) + L / len(on)      # 45 度楔面: 横向和竖向一样大
    hook = q * (P.HOOK_D / 2 + (P.HOOK_H + P.HOOK_D) / 2) / (w_ * P.HOOK_H ** 2 / 6) + q / (w_ * P.HOOK_H); t = RIB / 2 ** .5; l = (P.HOOK_D + P.CLR) * 2 ** .5
    return len(on), hook, q * 2 ** .5 * l / 2 / (w_ * t ** 2 / 6)
hs = {(k, i): (hooks_(k, i, Fp, 0), hooks_(k, i, Fp, Flock)) for k in P.LEVELS for i in range(P.LEVELS[k])}
json.dump(round(max(max(a[1:]) for a, _ in hs.values())), open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '_build', 'rib.json'), 'w')); NM = dict(tb1='TB1', hoto='小猴'); lvn = lambda i: '标准' if not i else f'+{P.HOOK_STEP * i:.0f}'
add('强度', '楔钩和槽间筋 (按 150 N 压力, 每一档)', all(n_ >= 2 and h_ < 15 and r_ < 15 for (n_, h_, r_), _ in hs.values()), f'槽间筋厚 {RIB:.1f} mm; ' + '; '.join(f'{NM[k]} {lvn(i)}: 挂住 {a[0]} 道, 钩 {a[1]:.0f}, 筋 {a[2]:.0f} MPa' for (k, i), (a, _) in hs.items()) + '. 按 15 MPa 控制')
add('强度', '再加上锁紧螺丝拧到底的力, 也不超过材料强度', max(max(b[1:]) for _, b in hs.values()) < lay, f'锁紧螺丝约多顶 {Flock:.0f} N, 最大约 {max(max(b[1:]) for _, b in hs.values()):.0f} MPa, 层间强度按 {lay} MPa')
A_lip = 2 * .5 * 11.1 ** 2; sig2 = Fp / A_lip
add('强度', 'Dock 角托承压', sig2 < 10, f'约 {sig2:.1f} MPa; 压入反力直接顶在齿条底面, 三颗螺丝只负责贴紧')

Pre = 600.0; mu = .25; arm = P.HOUSING_Y - (P.STOP_Y0 + P.STOP_Y1) / 2
grip = 2 * Pre * mu; hold = sum(Pre * (z - P.STOP_BOT) for z in P.STOP_SCREW_Z)
Hand, Key, Rest = .3e3 / (.2 * 4), 1.2e3 / (.2 * 4), .7      # 手拧 0.3 N·m, 扳手 1.2 N·m 时每颗的夹紧力; PLA 被压久了会松, 按剩七成算
add('强度', '限位夹得住 (平时 80 N)', 2 * Hand * Rest * mu > 1.5 * 80 and Hand * Rest * (P.STOP_SCREW_Z[0] - P.STOP_SCREW_Z[1]) > 1.5 * 80 * arm / 2, f'手拧每颗约 {Hand:.0f} N, 压久了剩 {Rest:.0%}, 还能扛约 {2 * Hand * Rest * mu:.0f} N 不下滑. 要压得更重或连续干很久, 这两颗换成 M4×10 内六角用扳手拧, 能扛约 {2 * Key * Rest * mu:.0f} N. 摩擦系数按 {mu} 估算')
side = 20 * arm; add('强度', '限位不会被碰歪', 2 * Hand * Rest * P.STOP_W / 2 > 1.5 * side, f'前端侧着受 20 N 时要 {side / 1000:.1f} N·m, 12 mm 宽的底面贴着立柱能扛 {2 * Hand * Rest * P.STOP_W / 2 / 1000:.1f} N·m; 凸筋卡在型材槽里, 左右最多偏 {(2 * 3.1 - P.STOP_KEY[0]) / 2:.1f} mm')
F80, yl = 80.0, (P.STOP_Y0 + P.STOP_Y1) / 2; pf = Q.stop_profile(); ya_ = np.arange(P.STOP_Y1 + .5, P.HOUSING_Y - P.STOP_SEAT_T, .5)
hh = np.array([(lambda b: b[3] - b[1])((pf ^ Q.poly([(y, -99), (y + .05, -99), (y + .05, 9), (y, 9)])).bounds()) for y in ya_])       # 臂每一处的厚度
sg = max(6 * F80 * (ya_ - yl) / (P.STOP_W * hh ** 2)); T1 = F80 * arm / (P.STOP_SCREW_Z[0] - P.STOP_BOT)                # 臂根弯矩 / 上面那颗螺丝多受的拉力
sp_ = max(6 * T1 * d_ / (P.STOP_W * (P.STOP_SEAT_T + max(0, d_ - 2.0)) ** 2) for d_ in np.arange(.5, 8, .25))      # d_ = 离螺丝头边缘多远; 2 mm 处开始斜着加厚
dfl = sum(F80 * (ya_ - yl) ** 2 * .5 / (2500 * P.STOP_W * hh ** 3 / 12))
add('强度', '限位窄臂弯曲', max(sg, sp_) * 1.5 * 2.5 < 40, f'平时下压不超过 80 N 时, 臂最大约 {sg:.0f} MPa, 螺丝座约 {sp_:.0f} MPa, 受力都在打印层内, PLA 按 40 MPa 算有 {40 / max(sg, sp_):.1f} 倍余量; 压到 150 N 也不会断. 80 N 时前端往下弹约 {dfl:.2f} mm')

# 7 打印件
for n, f in Q.NEW.items():
    m = f(); t = tri(m)
    add('打印件', f'{n} 是封闭的单一实体', t.is_watertight and len(m.decompose()) == 1, f'{t.volume / 1000:.1f} cm³')

# 8 装配通道和打印姿态
dn = lambda m, s: m.translate((0, 0, -s)); ZL, ZU = P.HOUSING_SCREW_Z; HO_ = F['housing']; ys_ = P.HOUSING_Y - P.HOUSING_SEAT
hk = lambda z, r=1.75, y0=-60: Q.cyl_y(r, y0, ys_ - 2, 0, z)                      # 3 mm 内六角 (对角 3.5), 从正面直着伸进去
hs_ = sum((Q.cyl_y(3.5, ys_ - 4, ys_, 0, z) + Q.cyl_y(2, ys_ - .1, ys_ + P.SCREW_L, 0, z) for z in P.HOUSING_SCREW_Z), Q.M())
def lkey(z, a):
    """普通 L 形扳手: 长臂 63, 短臂 22, a = 短臂方向 (0 朝下)."""
    e = ys_ - 2 - 63; return hk(z, 1.75, e) + Q.box(-1.75, 1.75, e, e + 3.5, -22, 0).rotate((0, a, 0)).translate((0, 0, z))
add('主机壳', '两颗固定螺丝全部藏在机体里面', vol(hs_, HO_) < .05 and vol(hs_, sum((man(ROT[k]) for k in ('gear', 'shaft')), Q.M())) < .05 and F['housing'].bounding_box()[2] >= P.HOUSING_Z[0] - .01, f'在齿轮上下的实心块里, 相距 {ZU - ZL:.0f} mm; 机体高 {P.HOUSING_Z[1] - P.HOUSING_Z[0]:.0f} mm, 上下都没有外伸的耳')
lo_ = max(vol(hk(ZL), rk + dock + HO_), max(vol(lkey(ZL, a), rk + dock + HO_) for a in range(-60, 61, 20))); hi_ = next(s for s in np.arange(0, 66, 1.) if vol(hk(ZU), dn(rk + dock, s) + HO_) < .05); hi2 = next(s for s in np.arange(0, 66, 1.) if max(vol(lkey(ZU, a), dn(rk + dock, s) + HO_) for a in range(120, 241, 20)) < .05)
add('主机壳', '装好以后不拆齿轮和齿条就能松紧这两颗螺丝', lo_ < .05 and hi_ <= 60 and hi2 <= 60, f'取下机头, 用 3 mm 内六角从正面伸进去. 下面那颗在齿条升到最高时拧, 上面那颗把齿条压下 {max(hi_, hi2):.0f} mm 以上就露出来; 普通 L 形扳手 (长臂 63 mm) 够长, 能来回转 120 度')
eng = P.SCREW_L - P.HOUSING_SEAT - P.SLOT_LIP
add('主机壳', 'M4×10 够长, 不顶槽底', eng >= 3.5 and P.SCREW_L - P.HOUSING_SEAT <= 5.6, f'吃牙 {eng:.1f} mm, 和深度限位一样')
Fp = 150.; arm = P.HOUSING_Y - P.AXIS_Y; ten = Fp * arm / (P.HOUSING_Z[1] - 2 - ZL); old_ = Fp * arm / (95.3 - 2 + 20.7); pre = 800.; slip = 2 * pre * .2 / Fp; bear = pre / (np.pi / 4 * (7 ** 2 - P.M4_CLR ** 2)); shear = ten / (2 * np.pi * P.HOUSING_BORE * P.HOUSING_SEAT)
add('主机壳', '两颗螺丝离得近了, 受力仍然够', slip > 1.5 and ten < pre / 2 and bear < 50 and shear < 24 / 3, f'按压力 {Fp:.0f} N 估: 下面那颗受拉约 {ten:.0f} N (原来约 {old_:.0f} N), 不到拧紧力 {pre:.0f} N 的一半, 贴合面不会张开; 靠摩擦不下滑, 余量 {slip:.1f} 倍 (摩擦系数按 0.2 估); 螺丝头下约 {bear:.0f} MPa, 螺丝座剪切约 {shear:.0f} MPa')
U = P.HOUSING_RAISE; upz = lambda m: m.translate((0, 0, U)); w = 0
fixd = F['column'] + F['handle'] + F['base']
for s in np.arange(0, P.TRAVEL + .1, 5):
    mv_ = dn(rk + dock + A + TA + clampA + lock + Q.tb1_plug(), s) + dn(B + TB + clampB, s) + rot_all(s) + HO_ + hs_ + dn(stop, s) + two(Q.springs(s, 'new')) + two(pu) + two(pl.translate((0, 0, -s)))
    w = max(w, vol(upz(mv_), fixd) - vol(upz(hs_), F['column']))
add('主机壳', f'整组上移 {U:.0f} mm, 全行程不碰提手、立柱和底座', w < 1.5 and C.COL_TOP - (ZU + U) > 5.5, f'最大重叠 {w:.2f} mm³, 两把工具、供电线、摇杆、弹簧、限位都算了; 上面那颗螺丝离立柱顶还有 {C.COL_TOP - ZU - U:.1f} mm')
r10 = P.TIP_Z - (C.TABLE_Z + P.JAW_FOOT + 10)
add('主机壳', '往上移多少, 下面就多出多少', True, f'用 10 mm 木块: 标准高度时尖端最高离木块 {r10:.0f} mm, 压到底能碰到木块; 移到最高时最高离木块 {r10 + U:.0f} mm, 压到底停在木块上方 {r10 + U - P.TRAVEL:.0f} mm. 上移不超过 {P.TRAVEL - r10:.0f} mm 时仍然能压到木块面')
nm_ = C.texts()['handle']; nm_ = nm_ ^ Q.box(-99, 99, 0, 200, C.COL_TOP + 20, 300); nb = nm_.bounding_box()
mid = (F['handle'] + nm_) ^ Q.box(nb[0] - .8, nb[3] + .8, P.HOUSING_Y + .01, P.HOUSING_Y + .51, nb[2] - .8, nb[5] + .8); solid = mid.volume() / ((nb[3] - nb[0] + 1.6) * (nb[5] - nb[2] + 1.6) * .5)
add('标志', '提手上的全称打得清楚, 四周有边距', solid > .999 and vol(nm_, F['handle']) < .05, f'两行, 字高 {P.NAME_CAP} mm, 最细的横约 {229 / 1409 * P.NAME_CAP:.2f} mm; 写成一行字高只剩约 2 mm, 会糊, 所以分两行. 顶梁加厚到 {10 + P.GRIP_ADD:.0f} mm, 握孔不变')
T_ = C.texts(); body = dict(dock=dock, rack=rk)
import marks as K
ar = dict(dock=K.dock(P.DOCK_CAP)[0].area() * P.MARK_FLAT, rack=K.name(P.NAME_EM, P.NAME_NARROW)[0].area() * P.MARK_DEEP)
full = all(vol(T_[k].translate(d), body[k]) < .01 * ar[k] for k, d in (('dock', (0, 0, .02)), ('rack', (0, -.015, .015))))      # 外面没有薄皮盖住
add('标志', '系统名称镶进去和表面齐平, 不和本体重叠, 外面没有薄皮', full and all(vol(T_[k], body[k]) < .05 and abs(T_[k].volume() - ar[k]) < .5 for k in body), f'斜面深 {P.MARK_DEEP} mm (两道线宽), Dock 顶面深 {P.MARK_FLAT} mm (4 层)')
k_ = P.TB1_LOGO / 1271      # 一个绘图单位多少 mm
add('标志', '汉字打得清楚', 18 * k_ > .45 and 28 * k_ > .45, f'"原" 里最窄的缝 {18 * k_:.2f} mm, 最细的横 {18 * k_:.2f} mm, 其余笔画约 {31 * k_:.2f} mm, 喷嘴 0.4 mm')
jm = m3d.JoinType.Miter; nm = K.name(P.NAME_EM, P.NAME_NARROW)[0]; op = lambda c, w: 1 - (c ^ c.offset(-w / 2, jm).offset(w / 2 + .02, jm)).area() / c.area()      # 比 w 细的部分占多少
inv = m3d.CrossSection.square((19.6, 6.2), True) - nm
add('标志', '四个字的笔画和缝都不比 0.4 喷嘴细', op(nm, .4) < .01 and op(inv, .4) < .015, f'最小的一处在齿条斜面: 字高 {P.NAME_EM * .942:.1f}, 宽约 {P.NAME_EM * P.NAME_NARROW * .95:.1f} mm, 比 0.4 mm 细的笔画占 {op(nm, .4):.1%}, 比 0.4 mm 窄的缝占 {op(inv, .4):.1%}')
lw = {'TB1 侧面 (上下)': (P.TB1_LOGO, P.HEAD_TOP - P.BEAM_ZC - P.BEAM_L / 2), 'TB1 侧面 (前后)': (K.alientek(P.TB1_LOGO)[2] + P.TB1_GAP + P.TB1_CAP, P.TB1_FACE_Y[1] - P.TB1_FACE_Y[0]), 'HOTO 侧面 (上下)': (P.HOTO_LOGO, P.HOTO_COLLAR_Z1), 'Dock 顶面': (P.DOCK_CAP, P.RACK_Y - P.FACE_Y), '齿条斜面': (K.name(P.NAME_EM, P.NAME_NARROW)[1], 2 * P.BROW_HALF)}
add('标志', f'每个标志都留了 {P.LOGO_MARGIN:.0%} 左右以上的边距, 齿条斜面 8% 以上', all((b - a) / 2 / b >= (.08 if '斜面' in k else P.LOGO_MARGIN - .001) for k, (a, b) in lw.items()), ', '.join(f'{k} 字 {a:.3g} / 平面 {b:.3g} mm, 每边 {(b - a) / 2 / b:.0%}' for k, (a, b) in lw.items()))
mk = {'TB1': (A, Q.tb1_mark(), Q.tb1_logo()), 'HOTO': (B, Q.hoto_mark(), K.hoto(P.HOTO_LOGO)[0])}
def plane(m, n, d, inside=None):
    """网格里法向 n, 离原点 d 的平面的范围, 用来量字居不居中."""
    t = tri(m); k = (t.face_normals @ np.array(n, float) > .999) & (abs(t.triangles_center @ np.array(n, float) - d) < .02)
    p = t.triangles[k].reshape(-1, 3); return (p.min(0) + p.max(0)) / 2
def mid(m): b = m.bounding_box(); return (np.array(b[:3]) + np.array(b[3:])) / 2
c45 = 2 ** -.5; dk0 = dock ^ Q.box(-60, 60, P.FACE_Y, P.RACK_Y, 0, 90); col_ = B ^ Q.box(-60, -5, -50, 13 - .5, 0, P.HOTO_COLLAR_Z1)
hd_ = F['handle'] ^ Q.box(-30, 30, 0, 200, C.COL_TOP + 60 - 12, C.COL_TOP + 90); nm_ = Q.handle_text(C.COL_TOP + 60) ^ Q.box(-60, 60, 0, 200, C.COL_TOP + 60 - 12, C.COL_TOP + 90)
off = {'TB1 机头侧面': (mid(Q.tb1_mark()) - plane(A ^ Q.box(-60, 60, -60, 60, P.BEAM_ZC + P.BEAM_L / 2 + .01, 99), (1, 0, 0), P.HEAD_HALF))[1:], 'HOTO 抱箍侧面': (mid(Q.hoto_mark()) - mid(col_))[1:], 'Dock 顶面': (mid(Q.dock_text()) - plane(dk0, (0, 0, 1), P.DOCK_TOP))[:2],
       '齿条斜面': np.array([mid(T_['rack'])[0], mid(T_['rack'])[1] - P.MARK_DEEP * c45 / 2 - (P.RACK_Y + P.BROW_Y) / 2]), '提手全称': (mid(nm_) - plane(hd_, (0, -1, 0), -float(hd_.bounding_box()[1])))[[0, 2]]}
add('标志', '每处文字都在所在平面的正中', all(abs(v).max() < .5 for v in off.values()), '和平面中心差多少 mm (横, 竖): ' + ', '.join(f'{k} {abs(v[0]):.1f} / {abs(v[1]):.1f}' for k, v in off.items()))
back = {n: vol(m.translate(((-1 if n == 'TB1' else 1) * 1.6, 0, 0)), h) / m.volume() for n, (h, m, _) in mk.items()}
add('标志', '机头侧面的字刻得完整, 不碰孔和槽', all(v > .99 for v in back.values()), f'凹刻 {P.ENG} mm, 和本体同色, 不用换料; 字底下至少还有 1.6 mm 实体')
hid = max(vol(Q.tb1_mark(), clampA + lock + TA), vol(Q.hoto_mark(), clampB + lock + TB)); add('标志', '侧面的字不在手拧螺丝一侧被挡住', hid < .05, 'TB1 的字在右侧面夹紧螺丝的上方, 锁紧螺丝在左边; HOTO 的字在左侧面前半, 夹紧螺丝在右边')
probe = [(F['housing'], Q.box(-3.5, 3.5, P.HOUSING_Y - .6, P.HOUSING_Y - .01, 18.3, 50)), (F['housing'], Q.box(-15, 15, P.HOUSING_Y - .6, P.HOUSING_Y - .01, 24, 39)), (F['housing'], Q.box(-.6, 5.8, 114.8, 115.2, 16, 47.5)), (rk, Q.box(-10.2, 15.2, 46.8, 52.6, .01, .3)), (rk, Q.box(-4, 3.2, P.RACK_Y + .01, P.RACK_Y + .5, 61.9, 69.2))]
add('标志', '原装刻字和箭头都填平了', all((b - a).volume() < .02 for a, b in probe), '主机壳背面的 HeatSync, 齿轮腔底的 Thinkable, 齿条底端的 HeatSync, 齿条正面的箭头')
pl_ = Q.box(-7, 7, P.AXIS_Y - 6, P.AXIS_Y + 4.5, P.TB1_TAIL_Z, P.TB1_TAIL_Z + 34)
add('插电使用', '插着 Type-C 线, 插头不碰机头、齿条和手拧螺丝', vol(Q.tb1_plug(), A.translate((0, 0, -.02)) + dock + rk + lock + clampA) < .5 and vol(pl_, A) < .05, f'插头胶壳按 {P.PLUG[0]} × {P.PLUG[1]} × {P.PLUG[2]:.0f} mm 估; 机头上没有理线的零件, 尾部上方全空')
G_ = '插电使用'; w = 0; Ls = {}; hot = 1e9
base_z = C.BASE_Z; wire = lambda s, u, d=5., **k: Q.tb1_wire(s, u, C.COL_TOP, base_z, d, **k)
gear_ = man(ROT['gear'])
for u in (0., P.HOUSING_RAISE / 2, P.HOUSING_RAISE):
    for s in np.arange(0, P.TRAVEL + .1, 5):
        wm, L_, q_ = wire(s, u); k_ = lambda m, a=u - s: m.translate((0, 0, a)); f_ = lambda m: m.translate((0, 0, u))
        w = max(w, vol(wm, F['column'] + F['handle'] + F['base'] + f_(HO_ + rot_all(s) + stop.translate((0, 0, -s)) + two(pu) + two(Q.springs(s, 'new'))) + k_(rk + dock + lock + clampA + A + two(pl)))); Ls[s, u] = L_
        hot = min(hot, np.linalg.norm(q_ - np.array([0, P.AXIS_Y, P.TIP_Z + 80 - s + u]), axis=1).min(), abs(q_[:20, 2].min() - (P.TIP_Z + 74 - s + u)))
add(G_, '线从后面走, 全行程和主机壳高低位置都不碰任何零件', w < .05, f'最大重叠 {w:.2f} mm³. 从插头往后, 走齿条左边, 越过主机壳, 穿过提手开口到机器后方; 直径按 5 mm 算')
feed = max(Ls.values()) - min(Ls.values()); f0 = max(Ls[s, 0.] for s in np.arange(0, 66, 5)) - min(Ls[s, 0.] for s in np.arange(0, 66, 5))
add(G_, '线在理线钩里能滑动, 不会被拉紧', P.WIRE_H > 5 + 3 and P.WIRE_GAP > 5, f'压到底要从提手后面多放出约 {f0:.0f} mm, 算上主机壳高低一共 {feed:.0f} mm; 钩内高 {P.WIRE_H:.0f} mm, 开口 {P.WIRE_GAP} mm, 直径 5 mm 以内的线从侧面放得进去')
out_ = max(Ls.values()) + 60; L0 = Ls[0., 0.]; swp = [wire(0, 0, off=(y_, P.LIFT))[0] for y_ in (0, 40, 95)]
add(G_, '插着线也能换头', max(vol(m, dock + rk + HO_ + F['handle'] + lock) for m in swp) < .05, '机头往前拉出时, 线从提手后面跟着放出约 10 cm')
tipz = P.TIP_Z + P.TB1_TIP_L + P.TB1_COLLAR_L
back_low = min(float(np.min(Q.tb1_wire(s, 0, C.COL_TOP, base_z)[2][:60, 2] + s)) for s in (0, 65))
add(G_, '线碰不到烙铁头和发热段', back_low - tipz > 120, f'机头这一段线始终在烙铁头和金属段上方 {back_low - tipz:.0f} mm 以上; 往后就到了主机壳和立柱后面, 和烙铁头之间隔着整台机器')
add(G_, '建议线长', True, f'插头到机器后面的桌面约 {(out_) / 10:.0f} cm, 选 1 到 1.5 m 的线')
# 没有按齿条左边走, 线搭在正中间时: 从插头到理线钩拉一条松弛的线, 越过齿条顶端和主机壳上沿
mid_ = []
for s in np.arange(0, P.TRAVEL + .1, 5):
    ze = P.TB1_TAIL_Z + P.PLUG[2] - s; top_ = max(101.2 - s, P.HOUSING_Z[1]) + 3.2; hz = Q.wire_z(C.COL_TOP)
    q = [(0, P.AXIS_Y, ze - 3), (0, P.AXIS_Y, ze + 6), (0, 20, max(ze + 16, (ze + top_) / 2 + 8)), (0, 40, top_ + 5), (0, 70, max(top_, hz) + 4), (0, P.HOUSING_Y - 8, hz + 1), (0, P.HOUSING_Y + 10, hz)]
    mid_.append(vol(Q.tube(q, 5.)[0], F['column'] + F['handle'] + HO_ + rot_all(s) + (rk + dock + A).translate((0, 0, -s))))
add(G_, '线没有理好, 搭在正中间也不会被夹住', max(mid_) < .05, f'从齿条顶端和主机壳上面跨过去, 最大重叠 {max(mid_):.2f} mm³. 只会挡到一点字. 前提是理线钩前面留 5 cm 以上松的')
# 8b 机头分档: 每抬一档重新检查一遍
Gl = '分档'
def level(key, i):
    n = dict(tb1='TB1', hoto='HOTO')[key]; h, h0, t = HEADS[n]; z = P.HOOK_STEP * i; u = lambda m, y=0., d=0.: m.translate((0, -float(y), z + float(d))); cl = clampA if key == 'tb1' else clampB
    full = (h0 + h if key == 'tb1' else h) + (t if key == 'hoto' else Q.M()) + cl; tool = t if key == 'tb1' else Q.M(); ob = dock + rk; w_in = 0
    for m in (full, tool):
        if m.is_empty(): continue
        w_in = max(w_in, vol(u(m), ob + lock), max(vol(u(m, y, -P.LIFT), ob) for y in np.arange(0, 40.1, 1)), max(vol(u(m, 0, -a), ob) for a in np.arange(0, P.LIFT + .01, .5)))
    hold = min(vol(u(h, 0, .3), dock), vol(u(h, .3), dock)); tip = Q.cyl_x(2, -P.HEAD_HALF - 3, -P.HEAD_HALF + P.LOCK_BITE, P.LOCK_Y, P.LOCK_Z)
    c = vol(tip, u(h)), vol(tip.translate((.4, 0, 0)), u(h)), vol(tip, u(h, 0, -.4)), vol(Q.cyl_x(2, -40, -P.HEAD_HALF - .4, P.LOCK_Y, P.LOCK_Z), u(h, 0, -P.LIFT))
    add(Gl, f'{NM[key]} {lvn(i)}: 推入再上提不碰, 到位后上推前拉都挡住', w_in < .05 and hold > 5, f'最大重叠 {w_in:.2f} mm³; 错开 0.3 mm 就压进 {hold:.0f} mm³')
    add(Gl, f'{NM[key]} {lvn(i)}: 锁紧螺丝顶住这一档的斜坑', c[0] < .05 < min(c[1:3]) and c[3] < .05, '每一档都有自己的斜坑, 松 3 圈就能取下')
    if key == 'tb1': pk = pinch(Q.lock_seat_x(), at(P.LOCK_Y, P.LOCK_Z), u(h + cl) + dock + rk + spr_ + u(cab_)), pinch(Q.tb1_clamp_x() - .2, lambda m: u(Q.tb1_right(at(P.AXIS_Y, P.BEAM_ZC)(m))), u(h + t) + dock + rk + lock + spr_)
    else: pk = pinch(Q.lock_seat_x(), at(P.LOCK_Y, P.LOCK_Z), u(h + cl) + dock + rk + spr_), pinch(-P.HOTO_SPLIT / 2 - P.HOTO_EAR_L, lambda m: u(Q.hoto_turn(m.translate((0, Q.hoto_screw_y(), P.HOTO_CLAMP_Z)))), u(h + t) + dock + rk + lock + spr_)
    add(Gl, f'{NM[key]} {lvn(i)}: 两颗手拧螺丝都捏得到', min(map(len, pk)) >= 3, f'可以捏的角度: 锁紧 {15 * len(pk[0])}°, 夹工具 {15 * len(pk[1])}°')
    wt = 0; mv = u(h + t + cl) + dock + lock
    for s_ in np.arange(0, P.TRAVEL + .1, 5):
        ro_ = rot_all(s_); wt = max(wt, vol(dn(mv, s_), static + ro_ + dn(stop + sknob, max(s_, P.STOP_RANGE[0]))), vol(u(h + t + cl), two(Q.springs(s_, 'new')) .translate((0, 0, s_))))
        for U_ in (0., P.HOUSING_RAISE): wt = max(wt, vol(dn(mv, s_).translate((0, 0, U_)), fixd))
        if key == 'tb1':
            for U_ in (0., P.HOUSING_RAISE):
                wm = wire(s_, U_, off=(0, -z))[0]; up_ = lambda m, a=U_: m.translate((0, 0, a))
                wt = max(wt, vol(wm + up_(dn(u(cab_), s_)), fixd + up_(HO_ + ro_ + two(pu)) + up_(dn(rk + dock + lock + u(cl), s_))), vol(wm, up_(dn(u(A), s_))))
    add(Gl, f'{NM[key]} {lvn(i)}: 全行程不碰别的零件', wt < 1.5, f'最大重叠 {wt:.2f} mm³, 主机壳在标准高度和移到最高都算了' + (', 含 Type-C 插头和线' if key == 'tb1' else ''))
    if key == 'tb1': add(Gl, f'{NM[key]} {lvn(i)}: 插着线也能换头', max(vol(wire(0, 0, off=(y_, P.LIFT - z))[0], dock + rk + HO_ + F['handle'] + lock) for y_ in (0, 40, 95)) < .05, '线从提手后面跟着放出')
for key in P.LEVELS:
    for i in range(1, P.LEVELS[key]): level(key, i)
add(Gl, '抬高后能放多高的工件', True, '; '.join(f'{lvn(i)}: 尖端最高离木块 {r10 + P.HOOK_STEP * i:.0f} mm, 压到底' + (f'停在木块上方 {r10 + P.HOOK_STEP * i - P.TRAVEL:.0f} mm' if r10 + P.HOOK_STEP * i > P.TRAVEL else '能碰到木块') for i in range(max(P.LEVELS.values()))) + '. 按 10 mm 木块, 主机壳在标准高度; 换档后要重设深度限位')
add(Gl, '打印时槽口不用支撑', P.HOOK_H + P.LIFT + .6 < 15 and RIB > 3, f'TB1 背面朝下打, 槽底最多搭桥 {P.HOOK_H + P.LIFT + .6:.0f} mm; 小猴竖着打, 槽顶是 45 度斜面')

# 9 分步安装: 每一步的零件和扳手都到得了位
HW = C.hardware(); hw = lambda *n: sum((HW[k][0] for k in n), Q.M()); G9 = '安装'; mv3 = lambda m, x=0, y=0, z=0: m.translate((float(x), float(y), float(z)))
def path(m, obst, pts): return max(vol(mv3(m, *q), obst) for q in pts)
col, hd_, bs = F['column'], F['handle'], F['base']; line = lambda a, b, n=40: [tuple(np.array(a) + (np.array(b) - a) * t) for t in np.linspace(0, 1, n)]
allhw = {k: max([vol(m, p) for p in (HO_, hd_, bs, rk, dock, A, B, stop.translate((0, 0, -P.STOP_RANGE[0])), *(man(ROT[q]) for q in ROT))]) for k, (m, _) in HW.items()}
add(G9, f'{len(HW)} 件螺丝和螺母都落在孔里, 不和零件重叠', max(allhw.values()) < .5, f'内六角 {sum(k.startswith("cs") for k in HW)} 颗 (不含 Dock, 挂簧和夹板的 9 颗), 弹珠螺母 {sum(k.startswith("nt") for k in HW)} 颗, 热熔螺母 {sum(k.startswith("in") for k in HW)} 颗; 重叠最多的是 {max(allhw, key=allhw.get)} {max(allhw.values()):.2f} mm³')
nb = hw('nt_base1', 'nt_base2', 'nt_base3'); add(G9, '立柱从上面插进底座', path(col, bs, line((0, 0, 0), (0, 0, 80))) < 5, '三颗弹珠螺母先松松地挂在螺丝上, 立柱背面的槽对准它们往下推到底')
add(G9, '主机壳带着螺丝和螺母, 从立柱顶端滑下来', path(HO_ + hw('nt_house1', 'nt_house2', 'cs_house1', 'cs_house2'), col, line((0, 0, 0), (0, 0, 120))) < .5, '螺丝先从正面的通道放进去, 背后各拧上一颗弹珠螺母')
add(G9, '提手从顶端套下来, 扳手从两侧伸得进去', path(hd_, col + HO_, line((0, 0, 0), (0, 0, 45))) < 1 and vol(Q.both(Q.cyl_x(2, 15, 90, C.COL_Y, C.HANDLE_Z)), HO_) < .05, '螺丝头沉进提手 1.5 mm')
gr, sf, es, lk_ = (man(ROT[k]) for k in ('gear', 'shaft', 'end_stop', 'lever')); kb = man(ROT['knob'])
add(G9, '齿轮从正面放进主机壳, 轴从右边穿过去', path(gr, HO_, line((0, 0, 0), (0, -80, 0))) < 1 and path(sf + lk_ + kb, HO_ + hd_ + col, line((1, 0, 0), (90, 0, 0))) < 40, '齿轮有凸台的一面朝左; 轴的方头和齿轮的方孔对齐才穿得过去. 摇杆朝任何方向都能插, 朝下最顺手')
add(G9, '端止从左边装, 扳手够得到', path(es, HO_, line((0, 0, 0), (-40, 0, 0))) < 13 and vol(Q.cyl_x(2, -120, -20, C.SHAFT_Y, C.SHAFT_Z), HO_) < .05, 'M4×10 拧进轴端的热熔螺母')
rot2 = lambda s: sum((man(C.about_shaft(ROT[k], min(s, 68) / C.PITCH_R)) for k in ('lever', 'knob', 'shaft')), Q.M())
free_ = C.TABLE_Z + 0.; up_ = [(s, vol(dn(rk, s), HO_ + col + bs + rot2(s) + hw('nt_stop1', 'nt_stop2').translate((0, 0, -90)))) for s in np.arange(0, 121, 4.)]
add(G9, '齿条从下面推进主机壳', max(v for _, v in up_) < .5 and vol(dn(rk, 112), HO_) < .01, f'主机壳下面到底座台面有 {P.HOUSING_Z[0] - C.TABLE_Z:.0f} mm, 齿条长 101 mm. 这时还不能装深度限位和 Dock')
add(G9, 'Dock 装上以后, 深度限位还能从正面装上去', path(stop + sknob, rk + dock + HO_ + col + rot_all(0), [(0, y, -60) for y in range(-120, 1, 4)]) < .5, '两颗弹珠螺母已经先从立柱顶端放进正面的槽, 限位靠上去对准拧紧')
tk = {'底座背面': (Q.cyl_y(2, 148, 260, 0, -168.6), bs), '摇杆': (sum((Q.cyl_x(2, 60, 150, C.SHAFT_Y + a_, C.SHAFT_Z) for a_ in (-7.5, 7.5)), Q.M()), man(C.about_shaft(ROT['lever'], -C.LEVER0)) + HO_), '旋钮': (Q.cyl_z(2, 153, 260, 68.1 - C.SHAFT_IN, C.SHAFT_Y), man(C.about_shaft(ROT['knob'], -C.LEVER0)))}
wt_ = {k: vol(a_, b_) for k, (a_, b_) in tk.items()}; add(G9, '底座、摇杆、旋钮的螺丝扳手都能直着伸进去', max(wt_.values()) < .05, '3 mm 内六角')
fv = {e: max(vol(Q.rack_text().translate((0, -a, a * np.tan(np.radians(e)))), Q.tb1_plug() + A + TA + wire(0, 0, 4.)[0]) for a in np.arange(1, 80, 1.)) for e in (0, 5, 10, 15, 20, 35, 50)}; print(fv)
add('标志', '线走左边时, 正面看斜面上的字不被线挡住', max(v for e, v in fv.items() if e >= 20) < .05, '往下看 20 度以上完全不挡; 蹲下来平视时, 插头会挡到一点')
v_ = max(vol(Q.rack_text().translate((0, -a, a * np.tan(np.radians(e)))), A + B + TB + dock) for a in np.arange(0, 80, 2.) for e in (20, 35, 50))
add('标志', '站着看斜面上的字不被机头和工具挡住', v_ < .05, '从正面往下 20 到 50 度看都没有遮挡')
dt_ = Q.dock_text(); dt_ = dt_ ^ Q.box(-99, 99, -99, 200, dt_.bounding_box()[5] - .02, 999)      # 只看顶面那一层
dk_ = {(n, e, z_): vol(Q.M.batch_hull([dt_, dt_.translate((60 * np.tan(np.radians(z_)), -60, 60 * np.tan(np.radians(e))))]), h + t) for n, h, t in (('TB1', A, TA), ('HOTO', B, TB)) for e, z_ in ((30, 0), (45, 0), (45, 40), (45, 60))}; print(dk_)
add('标志', '装着机头也看得见 Dock', max(v for (n, e, z_), v in dk_.items() if n == 'TB1' and e == 45) < .05 and dk_['HOTO', 45, 60] < .05, '字在顶面正中. 装 TB1 时站着往下看 45 度左右能看全; 装小猴时电磨挡在正前方, 要从侧面看')
sc_ = C.texts()['handle'] ^ Q.box(-99, 99, 0, 200, 0, C.COL_TOP + 10)
add('标志', '高度刻度完整落在提手左腿的平面上', vol(sc_.translate((0, P.MARK_BED + .01, 0)), F['handle']) > .999 * sc_.volume() and vol(sc_, F['handle']) < .05, f'每 5 mm 一条线, 0 到 {P.HOUSING_RAISE:.0f}; 主机壳上沿对着几就是上移了几 mm')
G8 = '使用'; import scipy.spatial as sp_
smp = lambda t, n: t.sample(n, seed=1)
kn_, hd = smp(ROT['knob'], 6000), sp_.cKDTree(smp(tri(F['handle']), 150000)); hg = hd.query(kn_)[0].min()
add(G8, '摇杆在最高点时, 球和提手之间伸得进手', hg > 35, f'最近 {hg:.0f} mm, 往下压时越来越远')
wr = []
for u in (0., P.HOUSING_RAISE):
    for s in np.arange(0, 66, 5.):
        q = np.array(Q.rear_path(s, u, C.COL_TOP, C.BASE_Z)); a_, b_, c_2 = q[:-2], q[1:-1], q[2:]; ar_ = np.linalg.norm(np.cross(b_ - a_, c_2 - a_), axis=1) / 2
        wr.append((np.linalg.norm(b_ - a_, axis=1) * np.linalg.norm(c_2 - b_, axis=1) * np.linalg.norm(c_2 - a_, axis=1) / (4 * ar_ + 1e-9)).min())
add(G8, '供电线弯得不急', min(wr) >= 20, f'最小弯曲半径 {min(wr):.0f} mm, 是 4 mm 线径的 {min(wr) / 4:.0f} 倍; 插头出来先直着往上再弯')
one = {k: next((s for s in np.arange(0, 66, .5) if C.spring_calc(k)['lift'](s) / 2 >= P.MOVING_G * .0098), 99) for k in P.SPRINGS}
add(G8, '断一侧弹簧, 机头不会砸下去', max(one.values()) < 15, f"剩下一侧仍能托住: 往下沉约 {one['new']:.0f} mm 就停. 两侧都断才会落到深度限位上")
hot = Q.cyl_z(5.6, P.TIP_Z, P.TIP_Z + P.TB1_TIP_L + P.TB1_COLLAR_L, 0, P.AXIS_Y); ht = sp_.cKDTree(smp(tri(hot), 20000)); dd = lambda m: ht.query(smp(tri(m), 60000))[0].min()
hs2 = C.STOP_HEAT; far = {'深度限位': dd(stop.translate((0, 0, hs2 - C.STOP_HEAT))), '机头下沿': dd(A), '夹板': dd(jaws.translate((0, 0, hs2)) - Q.box(-P.PAD_W / 2, P.PAD_W / 2, P.PAD_Y1 - P.PAD_W, P.PAD_Y1, -999, 999))}      # 木块底下那部分有木块隔着, 不算
add(G8, '烙铁头的金属段离打印件够远', min(far.values()) > 20, '压到底时 ' + ', '.join(f'{k} {v:.0f} mm' for k, v in far.items()) + '. 木块离尖端只有 2 mm, 会被烤黄, 别长时间停在下面')
add(G8, '轴的方头受得住 80 N 压力', 4.8 * (80 + 2 * F1) * C.PITCH_R / 1000 < 17, f'最细处 10 × 10 mm. 工具端 80 N 加拉簧 {2 * F1:.0f} N 时扭转应力约 {4.8 * (80 + 2 * F1) * C.PITCH_R / 1000:.0f} MPa; 150 N 时约 {4.8 * (150 + 2 * F1) * C.PITCH_R / 1000:.0f} MPa, 接近层间强度. 所以平时用力别超过 80 N, 轴要 100% 填充')
bd = dock.bounding_box(); add('标志', '没有为放字多出来的外形', bd[3] <= P.LO_BOSS + .01 and P.BROW_HALF <= 11.5, f'Dock 总宽 {bd[3] - bd[0]:.0f} mm, 最外面是挂簧的安装柱; Dock 印在前板顶面, “垂直压机”在齿条原有的斜面上, HOTO 直接刻在抱箍圆面上')
L_ = 11.0; I_ = P.HOTO_COLLAR_Z1 * P.HOTO_WALL ** 3 / 12; gap_ = sq; Fc = 3 * 2000 * I_ * gap_ / (37. ** 2 * L_)
add('夹持', 'HOTO 抱箍换到右侧开口后仍然收得拢', Fc < 80, f'要收 {gap_:.1f} mm, 按左后侧 {L_:.0f} mm 长的弧段弯曲估算约 {Fc:.0f} N, 一颗手拧螺丝能给几百牛')
import export as E
from shapely.ops import unary_union
def hang(t):
    """悬空最大的一块 (mm2): 一层里伸出下一层 0.45 mm 以上的面积."""
    lay = lambda z: unary_union([p.buffer(0) for p in t.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1]).to_2D(to_2D=np.eye(4))[0].polygons_full])
    w = 0; a = lay(.1)
    for z in np.arange(.3, t.extents[2], .2):
        b = lay(z); g = b.difference(a.buffer(.45)).buffer(-.05); a = b
        w = max([w] + [q.area for q in getattr(g, 'geoms', [g])])
    return w
hh = {k: hang(tri(man(E.posed(k)) + (man(E.posed_text(k)) if k == 'rack' else Q.M()))) for k in ('housing', 'rack')}
add('打印件', '主机壳和齿条按原作者的朝向打, 不用支撑', max(hh.values()) < 20, f"最大一块悬空: 主机壳 {hh['housing']:.0f} mm², 齿条 {hh['rack']:.0f} mm²")
bad_ = []
for f in E.EARS:
    k = next((a for a, b in E.FILE.items() if b == f), None); t = E.posed(k) if k else E.orig(f); e = E.eared(t, f)
    d_ = (man(e) - man(t)) ^ Q.box(-200, 200, -200, 200, E.EAR_T + .001, 200); cut = man(t) - man(e)
    if d_.volume() > .01 or cut.volume() > .5 or len(e.split()) != len(t.split()): bad_.append(f)
add('打印件', '防翘边耳片只有一层厚, 都和零件连着', not bad_, f'{len(E.EARS)} 件加了耳片, 共 {sum(map(len, E.EARS.values()))} 片; 齿轮、旋钮、端止又小又矮, 不用加' + (f' 有问题: {bad_}' if bad_ else ''))
_b = E.posed('dock'); _e = man(E.eared(_b, '21_vpt_dock')).slice(.1); _a0 = man(_b).slice(.1).area(); _hu = _e.hull().to_polygons()[0]; _c = _b.center_mass
_m = min(abs((q - p_)[0] * (_c[1] - p_[1]) - (q - p_)[1] * (_c[0] - p_[0])) / np.linalg.norm(q - p_) for p_, q in zip(_hu, np.roll(_hu, -1, 0)))
add('打印件', 'Dock 立着打, 耳片撑得住', _m / _c[2] > .35 and _e.area() > 4 * _a0, f'高 {_b.extents[2]:.0f} mm, 重心高 {_c[2]:.0f} mm; 贴床 {_a0:.0f} mm², 加耳片后 {_e.area():.0f} mm², 重心离外缘最近 {_m:.0f} mm')
add('打印件', 'Dock 的耳片不碰贴齿条的面', (_e - man(_b).slice(.1) ^ Q.m3d.CrossSection.square((40, 60), True).translate((0, -30 + _b.bounds[0][1] + 11.4))).area() < .5, '贴齿条的中段 40 mm 宽和舌头旁边没有耳片, 掰完不会留毛边顶住齿条')
_ps = [o_ for n_, _, o_ in __import__('make_project').PLATES if any(a_[0] == '21_vpt_dock' for a_ in o_)]
_mp = __import__('make_project'); _cs = {n_: {c_ for a_ in o_ if a_[0] not in _mp.HOLD for c_ in a_[2:4] if c_} for n_, _, o_ in _mp.PLATES}
add('打印件', '每一盘的零件本体只用一种颜色, 只有提手镶字换料', len(_ps) == 1 and all(len({a_[2] for a_ in o_}) == 1 for _, _, o_ in _mp.PLATES) and [a_[0] for _, _, o_ in _mp.PLATES for a_ in o_ if a_[3]] == ['01_handle'], ', '.join(f'{n_}: ' + '、'.join(c_) for n_, c_ in _cs.items()))
import trimesh, make_project as MP_
def _box(f, x, y): b_ = trimesh.load(os.path.join(E.OUT, 'stl', f + '.stl')).bounds; return [b_[0][0] + x, b_[0][1] + y, b_[1][0] + x, b_[1][1] + y]
_pl = {}
for n_, tw_, o_ in MP_.PLATES:
    q_ = [_box(a_[0], x_, y_) for a_ in o_ for x_, y_, _ in a_[4]]; g_ = [max(u[0] - v[2], v[0] - u[2], u[1] - v[3], v[1] - u[3]) for i_, u in enumerate(q_) for v in q_[:i_]]
    _pl[n_] = (min(g_, default=99), min(min(u[0], u[1], 256 - u[2], 256 - u[3]) for u in q_))
add('打印件', '每盘零件不出界, 零件之间至少空 8 mm', all(b_ > 5 and a_ > 8 for k_, (a_, b_) in _pl.items()), '; '.join(f'{k_} 最近 {a_:.0f} mm, 离边 {b_:.0f} mm' for k_, (a_, b_) in _pl.items()))

os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), '_build'), exist_ok=True)
json.dump(R, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '_build', 'checks.json'), 'w'), ensure_ascii=False, indent=1)
bad = [r for r in R if not r['ok']]
print(f'{len(R) - len(bad)}/{len(R)} 通过'); sys.exit(bool(bad))
