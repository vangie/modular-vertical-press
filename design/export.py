#!/usr/bin/env python3
"""导出全部打印件的 STL (打印姿态, 带防翘边耳片). 工程文件由 make_project.py 生成."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import params as P, parts as Q, machine as C
OUT = os.environ.get('VPT_OUT') or os.environ.get('VPAS_OUT') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSE = dict(dock=np.diag([1., -1, -1]),        # 顶面朝下立着打, 单色, 不用支撑. 12-28 平躺加支撑、叠色打过一次: 大平面下垂起丝, 放弃. 立着高 58, 本体贴床只有 50 × 6, 靠 EARS 的大耳片站稳
            tb1_head=np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float),    # 背面朝下
            hoto_head=np.eye(3),                                             # 底面朝下
            stop=np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]], float),        # 侧躺, 受力都在层内
            jaw=np.eye(3), pad=np.eye(3),                   # 平放
            housing=np.array([[0, 0, 1], [-1, 0, 0], [0, -1, 0]], float),    # 贴立柱的背面朝下. 轴孔的尖顶朝上, 齿轮腔和燕尾槽敞口朝上, 不用支撑
            rack=np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float),        # 正面朝下, 齿朝上. 这两件和原装 STL 的朝向一致
            handle=np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float))      # 背面朝下, 字朝上
FILE = dict(dock='21_vpt_dock', tb1_head='22_vpt_head_tb1', hoto_head='23_vpt_head_hoto', stop='24_vpt_depth_stop', jaw='25_vpt_clamp_tray', pad='26_vpt_work_pad', housing='05_main_housing', rack='08_rack_gear', handle='01_handle')
SRC = dict(housing=lambda: C.fixed()['housing'], rack=C.rack, handle=lambda: C.fixed()['handle'])
# 不改形状的原装件: 原装 STL 是 Y 朝上, 转成 Z 朝上就是打印姿态
ORIG = {'02_gear': '02_gear', '03a_base': '03a_base_jig', '04_lever': '04_lever', '07_knob': '07_knob', '10_shaft': '10_shaft', '12_end_stop': '12_end_stop'}
# 防翘边的耳片: 一层厚的圆片, 压住底边一小段, 打完掰掉再用刀片修平. (x, y, 半径), 以零件底面外框中心为原点
EAR_T = 0.2
EARS = {
    '01_handle': [(-55, 42.5, 9), (55, 42.5, 9), (-26, -42.5, 8), (26, -42.5, 8)],
    '03a_base': [(x, y, 13) for x in (-68, 68) for y in (-83, 83)],
    '04_lever': [(x, -54, 7) for x in (-12.5, 12.5)] + [(x, 63, 7) for x in (-12, 12)],
    '10_shaft': [(-13.5, 8, 6), (13.5, 8, 6), (0, -16, 6)],
    '05_main_housing': [(x, y, 9) for x in (-42, 42) for y in (-22.5, 22.5)],
    '08_rack_gear': [(0, 55.6, 10), (-17, -34, 8), (17, -34, 8)],                   # 避开两侧夹耳贴合的地方
    '21_vpt_dock': [(-32, -9, 12), (32, -9, 12), (-28, 7, 12), (28, 7, 12), (-9.5, 7, 9), (9.5, 7, 9)],         # 前后都要有, 防止往前后倒. 后面只放两端 (X 20 以外), 不碰贴齿条的面和舌头
    '22_vpt_head_tb1': [(x, y, 9) for x in (-7, 14) for y in (-65.5, 65.5)],
    '23_vpt_head_hoto': [(-32, 15, 9), (14, 24, 7), (-26, -21, 9), (7, -22, 8)],
    '25_vpt_clamp_tray': [(-52, -74.5, 9), (52, -74.5, 9), (-45, 73, 9), (45, 73, 9)],  # 避开斜边外侧和弹性筋. 后沿下面有倒角, 毛边不顶墙
    '26_vpt_work_pad': [(x, y, 10) for x in (-53, 53) for y in (-53, 53)],
}
EAR_IN = 1.0                     # 压进零件底边多少, 再往里 (孔, 缝) 不碰


def orig(f):
    return centred(C.T(C.load(ORIG[f] + '.stl'), np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)))


def centred(t):
    b = t.bounds; t.apply_translation([-(b[0][0] + b[1][0]) / 2, -(b[0][1] + b[1][1]) / 2, -b[0][2]]); return t


def eared(t, f):
    if f not in EARS: return t
    m = Q.man(t); foot = Q.m3d.CrossSection([max(m.slice(EAR_T / 2).to_polygons(), key=lambda q: abs(Q.m3d.CrossSection([q]).area()))])
    core = foot.offset(-EAR_IN, Q.m3d.JoinType.Miter, 2)
    for x, y, r in EARS[f]: m = m + Q.M.extrude(Q.m3d.CrossSection.circle(r, 48).translate((x, y)) - core, EAR_T)
    return Q.tri(m)


def posed(k):
    return centred(C.T(SRC[k]() if k in SRC else Q.tri(Q.NEW[k]()), POSE[k]))


def posed_text(k):
    """镶字, 和 posed(k) 同一个位置."""
    b = C.T(SRC[k]() if k in SRC else Q.tri(Q.NEW[k]()), POSE[k]).bounds; t = C.T(Q.tri(C.texts()[k]), POSE[k])
    t.apply_translation([-(b[0][0] + b[1][0]) / 2, -(b[0][1] + b[1][1]) / 2, -b[0][2]]); return t


def main():
    os.makedirs(os.path.join(OUT, 'stl'), exist_ok=True)
    for f, t in [(f, orig(f)) for f in ORIG] + [(FILE[k], posed(k)) for k in FILE]:
        e = eared(t, f); e.export(os.path.join(OUT, 'stl', f + '.stl')); print(f, np.round(e.extents, 1), e.is_watertight, len(e.split()), f'耳片 {len(EARS.get(f, []))} 个')
    for k in C.texts(): posed_text(k).export(os.path.join(OUT, 'stl', FILE[k] + '_text.stl')); print(FILE[k] + '_text')


if __name__ == '__main__':
    main()
