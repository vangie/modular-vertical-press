#!/usr/bin/env python3
"""把同一套几何和检查结果打进一个 index.html (离线可开)."""
import base64, json, os, sys
import numpy as np, trimesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import params as P, parts as Q, machine as C, export as E
HERE = os.path.dirname(os.path.abspath(__file__))
VEND = os.path.join(os.path.dirname(HERE), 'tools', 'vendor')

meshes = {}


def put(k, m, simp=.004):
    """m: Manifold 或 Trimesh. 顶点量化到 0.01 mm."""
    if isinstance(m, trimesh.Trimesh):
        m = Q.man(m)
    if simp: m = m.simplify(simp)
    q = m.to_mesh(); v = np.asarray(q.vert_properties)[:, :3]; f = np.asarray(q.tri_verts)
    lo = v.min(0); s = max(float((v.max(0) - lo).max()) / 65000, 1e-6)
    vi = np.round((v - lo) / s).astype('<u2'); big = len(v) > 65535
    meshes[k] = dict(o=[round(float(x), 4) for x in lo], s=s, v=base64.b64encode(vi.tobytes()).decode(),
                     f=base64.b64encode(f.astype('<u4' if big else '<u2').tobytes()).decode(), b=int(big))


def half(k, m):
    m = m if isinstance(m, Q.M) else Q.man(m)
    h = m ^ Q.box(-400, 0, -400, 400, -500, 500); put(k + '#cut', Q.box(-.02, -.01, 40, 40.01, 20, 20.01) if h.is_empty() else h)


def screw(x, y, z, s):
    """M4x10 内六角. x = 头下端面, s = 螺纹朝向."""
    m = Q.cyl_x(3.5, -4, 0, 0, 0) - Q.cyl_x(1.7, -4.1, -1.8, 0, 0, n=6) + Q.cyl_x(2, -.1, P.SCREW_L, 0, 0)
    return (m if s > 0 else m.mirror((1, 0, 0))).translate((x, y, z))


fx = C.fixed(); ro = C.rotating(); rk = C.rack(); D = Q.make_dock()
for k, m in {**fx, **ro, 'rack': rk}.items(): put(k, m, .012)
for k in ('housing', 'base', 'column', 'handle'): half(k, fx[k])
half('rack', rk); put('dock', D); half('dock', D)
for k, f in (('tb1_head', Q.make_tb1_head), ('hoto_head', Q.make_hoto_head)): put(k, f()); half(k, f())
for k, m in C.texts().items():
    if k != 'dock': put(k + '_text', m); half(k + '_text', m)      # Dock 的字是凹刻, 已经在本体里
for pre, d in (('tb1', Q.make_tb1(True)), ('hoto', Q.make_hoto(True))):
    for k, m in d.items(): put(f'{pre}.{k}', m); half(f'{pre}.{k}', m)
put('tb1.cable', Q.tb1_plug()); half('tb1.cable', Q.tb1_plug())
put('lock', Q.thumb(Q.lock_seat_x(), P.LOCK_Y, P.LOCK_Z))
put('clamp_tb1', Q.tb1_thumb(1.2))
put('clamp_hoto', Q.hoto_thumb(.2))
put('dscrew_r', screw(P.RACK_HALF + 1.75, P.SIDE_Y, P.SIDE_Z, -1)); put('dscrew_l', screw(-P.RACK_HALF - 1.75, P.SIDE_Y, P.SIDE_Z, 1))
put('dscrew_t', screw(P.TOP_X + 1.75, P.TOP_Y, P.TOP_Z, -1))
HW = C.hardware()
for k, (m, _) in HW.items(): put(k, m, 0)
put('base_flat', C.base('03b_base_flat.stl'), .012); half('base_flat', C.base('03b_base_flat.stl'))
for k, m in (('stop', Q.make_stop()), ('jaws', C.jaws()), ('pad', C.pad())): put(k, m); half(k, m)
for k, sd in (('pad_screw_l', -1), ('pad_screw_r', 1)): put(k, Q.pad_screw(sd).translate((0, 0, C.TABLE_Z)))
for k, m in (('base', fx['base']), ('jaws', C.jaws()), ('pad', C.pad()), ('pad_screw_l', Q.pad_screw(-1).translate((0, 0, C.TABLE_Z))), ('pad_screw_r', Q.pad_screw(1).translate((0, 0, C.TABLE_Z)))):
    put(k + '#sec', (m if isinstance(m, Q.M) else Q.man(m)) ^ Q.box(-400, 400, P.RAIL_HOLE_Y, 400, -500, 500))      # 沿锁紧螺丝轴线剖开
for k in ('lo', 'up'): put('pin_' + k, Q.pin(k))
for k in P.SPRINGS: put('hook_' + k, Q.hook(k))
for i, z in enumerate(P.STOP_SCREW_Z): put(f'stop_screw{i + 1}', Q.thumb_y(z))
for k in Q.NEW:
    put('print.' + k, E.eared(E.posed(k), E.FILE[k]))
for k in Q.TEXT:
    if k in Q.NEW and k != 'dock': put(f'print.{k}_text', E.posed_text(k))

checks = json.load(open(os.path.join(HERE, '_build', 'checks.json')))
sl = json.load(open(os.path.join(HERE, '_build', 'slice.json')))
g_ = P.MOVING_G * 9.8 / 1000; SP = {}
for k in P.SPRINGS:
    c = C.spring_calc(k); SP[k] = dict(tau=round(c['tau']), left=round(100 * (1 - c['tau'] / c['lim'])), lift=round(c['lift'](0), 1), times=round(c['lift'](0) / g_, 1), max=P.SPRINGS[k][5])
import make_project as M      # 页面颜色跟着打印颜色走. 选定的一套用官方实测色, 其他几套是估计值
PAL = {'黑色': '#1C1D20', '紫色': '#7B4FC0', '黄色': '#FCE300', '青色': '#0090DA', '品红色': '#E24585', '白色': '#FFFFFF'}
MIX = {'雾蓝': None, '深蓝': None, '橙色': '橙', '天蓝': M.S1, '冷灰': ('#94989B', '白、黑'), '淡紫': ('#C8BBE5', '白、品红、青'), '中紫': ('#9880CE', '白、品红、青'), '深紫': ('#46297F', '品红、青、黑'), '青灰': ('#A2BAB4', '白、青、黄'), '墨绿': ('#34625A', '青、黄、黑')}
MIX = {k: v if isinstance(v, tuple) else next((h, '、'.join(m)) for n, h, m in M.MIX if n == (v or k)) for k, v in MIX.items()}
K = dict(plates=M.summary(), pal=PAL, mix=MIX, hw={k: g for k, (_, g) in HW.items()}, wire=dict(z=P.TB1_TAIL_Z + P.PLUG[2], hz=Q.wire_z(C.COL_TOP), top=P.HOUSING_Z[1] + 8),  raise_=P.HOUSING_RAISE, hscrew=[P.HOUSING_SCREW_Z[0], P.HOUSING_SCREW_Z[1]], shaftY=C.SHAFT_Y, shaftZ=C.SHAFT_Z, r=C.PITCH_R, travel=P.TRAVEL, lift=P.LIFT, tip=P.TIP_Z, axisY=P.AXIS_Y, table=C.TABLE_Z, base=C.BASE_Z,
         housingY=P.HOUSING_Y, hz=C.HZ, hooks=P.HOOK_Z, step=round(P.HOOK_STEP), levels=dict(P.LEVELS), rib=json.load(open(os.path.join(HERE, '_build', 'rib.json'))), face=P.FACE_Y, lockY=P.LOCK_Y, lockZ=P.LOCK_Z, beam=P.BEAM_ZC, tail=P.TB1_TAIL_Z, drop=P.HOUSING_DROP, clampZ=P.HOTO_CLAMP_Z, stick=round(P.BIT_STICKOUT, 1),
         stopAt=dict(tb1=round(C.STOP_HEAT, 1), hoto=round(C.STOP_DRILL, 1)), gap=P.HEAT_GAP, bite=P.DRILL_BITE, stopRange=P.STOP_RANGE, eye={k: Q.eye(k) for k in P.SPRINGS}, sp=SP, chain=[[float(v) for v in q] for q in Q.chain()], throat=round(P.HOUSING_Y - P.AXIS_Y), padMid=P.PAD_CY, slit=P.JAW_SLIT_B, padW=[P.PAD_W_MIN, P.PAD_W_MAX], padTh=[P.PAD_T_MIN, P.PAD_T_MAX], proud=round(P.JAW_FOOT + P.PAD_T - P.JAW_TOP, 1), loose=round(P.JAW_FREE - P.PAD_W, 1), padT=P.JAW_FOOT + P.PAD_T, stopY=P.STOP_Y0)
html = open(os.path.join(HERE, 'review.html'), encoding='utf-8').read()
for f in sorted(os.listdir(os.path.join(HERE, 'assets'))) if os.path.isdir(os.path.join(HERE, 'assets')) else []:      # 图标写进页面, index.html 单独拷走也能显示
    html = html.replace(f'src="assets/{f}"', 'src="data:image/svg+xml;base64,' + base64.b64encode(open(os.path.join(HERE, 'assets', f), 'rb').read()).decode() + '"')
html = html.replace('/*THREE*/', open(os.path.join(VEND, 'three.min.js')).read() + '\n' + open(os.path.join(VEND, 'OrbitControls.js')).read())
html = html.replace('/*DATA*/', 'const MESH=' + json.dumps(meshes, separators=(',', ':')) + ',K=' + json.dumps(K) + ',CHECKS=' + json.dumps(checks, ensure_ascii=False) + ',SLICE=' + json.dumps(sl) + ';')
os.makedirs(E.OUT, exist_ok=True)
open(os.path.join(E.OUT, 'index.html'), 'w', encoding='utf-8').write(html)
print('index.html', round(len(html) / 1e6, 2), 'MB', {k: round(len(m['f']) * .75 / (12 if m['b'] else 6)) for k, m in meshes.items() if len(m['f']) > 60000})
