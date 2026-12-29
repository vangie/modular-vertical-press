#!/usr/bin/env python3
"""生成一个工程文件 垂直压机.3mf，共 5 盘 (P3C 0.4, 7 个工具头), 全部 PLA 单色, 不叠色: 黑色件和青色件分盘. 摆好盘, 配好颜色、材料和参数, 不切片. 只用标准库, 在装了 Bambu Studio 的 Mac 上运行.

  python3 make_project.py            生成工程文件
  python3 make_project.py check      再让 Bambu Studio 读一遍并逐盘试切, 结果写到 3mf/check.json (只为核对, 不留切片文件)

叠色 (现在不用了, MIX 只留给评审页算颜色) = Bambu Studio 的混色耗材: 每一层拆成几个薄层, 分别用几卷料打. 配方在 MIX, 色值是 Bambu Studio 自带的 PLA Palette 实测数据
(resources/filament_mixing/standard_color_recipes.json), 不是估的. 薄层按耗材编号从小到大往上叠, 所以朝上的面是编号大的那种颜色."""
import json, os, re, shutil, struct, subprocess, sys, tempfile, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT, PR = ROOT, os.path.join(ROOT, 'tools', 'profiles')
STL, DEST = os.environ.get('VPT_STL') or os.path.join(OUT, 'stl'), os.environ.get('VPT_3MF') or os.path.join(OUT, '3mf')
BAMBU = '/Applications/BambuStudio.app/Contents/MacOS/BambuStudio'
NAME, VERSION = '垂直压机.3mf', '02.09.02.65'
PROF = '/Applications/BambuStudio.app/Contents/Resources/profiles/BBL/machine'
PETG = 'PETG Matte 黑'
FIL = [('黑', '#000000'), (PETG, '#1C1D20'), ('品红', '#E24585'), ('青', '#0090DA'), ('白', '#FFFFFF'), ('黄', '#FCE300')]      # 真实的料, 编号从 1 开始, 就是仓位号. 2 号仓带烘干, 放 PETG. 品红的编号必须小于青, 不然深蓝朝上的面会变成品红
MIX = [('雾蓝', '#8BAAB5', {'青': 15, '黑': 15, '白': 70}), ('深蓝', '#495A80', {'青': 65, '品红': 15, '黑': 20}), ('橙', '#DD8738', {'黄': 75, '品红': 25}),
       ('天蓝 (雾蓝的备选)', '#84C7DE', {'青': 20, '白': 80}), ('亮深蓝 (深蓝的备选)', '#496597', {'青': 80, '品红': 20}), ('偏红的橙 (橙的备选)', '#D77345', {'黄': 60, '品红': 40})]
ID = {n: i + 1 for i, (n, *_) in enumerate(FIL + MIX)}
S1 = MIX[3][0]
SOLID = {'sparse_infill_density': '100%', 'sparse_infill_pattern': 'zig-zag'}
TOOLS = 7      # 按 7 个工具头的 P3C 配置, 每个头固定一卷料, 换色 = 换头, 不冲料, 但试切下来每次换头连擦料约 40 秒. 2 号 PETG Matte 黑, 7 号空着, 其余 PLA
# 盘: 名字, 擦料塔位置, [(STL, 显示的名字, 本体颜色, 字的颜色, [(x, y, 逆时针转几个 90 度)...], 单独的参数)]. 字的颜色写 None = 不镶字, 留着凹刻
# 位置按零件俯视轮廓排, 零件之间空 8 mm 以上. 青件和黑件分盘, 整盘不换头.
PLATES = [
    ('1 黑 主机壳 TB1机头 提手', (40, 205), [('05_main_housing', '05 主机壳', '黑', None, [(61, 158, 0)], {}), ('22_vpt_head_tb1', '22 TB1 机头', '黑', None, [(190, 128, 0)], {}), ('01_handle', '01 提手', '黑', '白', [(74, 62, 0)], {})]),
    ('2 青 夹板 Dock 小猴机头', (15, 235), [('25_vpt_clamp_tray', '25 夹板', '青', None, [(72, 116, 0)], {}), ('21_vpt_dock', '21 Dock', '青', None, [(192, 60, 0)], {}), ('23_vpt_head_hoto', '23 小猴机头', '青', None, [(195, 150, 0)], {})]),
    ('3 黑 底座 轴 限位', (15, 235), [('03a_base', '03a 底座', '黑', None, [(90, 128, 0)], {}), ('10_shaft', '10 轴 100% 填充', '黑', None, [(215, 60, 0)], SOLID), ('24_vpt_depth_stop', '24 深度限位 100% 填充', '黑', None, [(214, 160, 0)], SOLID)]),
    ('4 青 齿条 齿轮 摇杆 端止', (15, 235), [('08_rack_gear', '08 齿条', '青', None, [(60, 110, 0)], {}), ('04_lever', '04 摇杆', '青', None, [(120, 125, 0)], {}), ('02_gear', '02 齿轮', '青', None, [(185, 90, 0)], {}), ('12_end_stop', '12 端止', '青', None, [(185, 145, 0)], {})]),
    ('5 黄 球', (15, 235), [('07_knob', '07 球', '黄', None, [(128, 128, 0)], {})])]
HOLD = set()      # 摆在盘里但设成不打印的件
STRIDE = 256 * 1.2
# 2 号仓的 PETG 现在没有零件用, 留着设置备用. 热床只有一个温度, 取各种料里最高的
PETG_BED = {'textured_plate_temp_initial_layer': '65', 'textured_plate_temp': '60'}
JOBS = [(NAME, FIL, [], PLATES)]
XML = '<?xml version="1.0" encoding="UTF-8"?>\n'


def run(args, cwd):
    r = subprocess.run([BAMBU, '--debug', '2', *args], cwd=cwd, capture_output=True, text=True, timeout=1800)
    return r.returncode, (r.stdout + r.stderr)[-4000:]


def mesh_xml(path):
    """二进制 STL 转 3MF 网格, 合并相同顶点."""
    b = open(path, 'rb').read(); n = struct.unpack_from('<I', b, 80)[0]; ids, vs, fs = {}, [], []
    for i in range(n):
        f = []
        for j in range(3):
            v = tuple(round(x, 4) for x in struct.unpack_from('<3f', b, 84 + 50 * i + 12 + 12 * j))
            if v not in ids: ids[v] = len(vs); vs.append(v)
            f.append(ids[v])
        if len(set(f)) == 3: fs.append(f)
    return '<mesh><vertices>' + ''.join('<vertex x="%.4f" y="%.4f" z="%.4f"/>' % v for v in vs) + '</vertices><triangles>' + ''.join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(f) for f in fs) + '</triangles></mesh>'


def settings(tmp, FIL, MIX, PLATES):
    """让 Bambu Studio 自己把机器、工艺和每个耗材的参数展开成完整的工程设置, 再补上混色和擦料塔."""
    p = json.load(open(f'{PR}/process_heatsync.json')); p.update(name='垂直压机 0.20mm', print_settings_id='垂直压机 0.20mm', brim_type='no_brim', enable_mixed_color_sublayer='1' if MIX else '0')      # 防翘边耳片已经画在 STL 里
    proc = os.path.join(tmp, 'process.json'); json.dump(p, open(proc, 'w')); fil = []
    for i, x in enumerate(FIL + MIX):
        d = json.load(open(f"{PR}/{'filament_petg_matte' if x[0] == PETG else 'filament_pla_palette'}.json")); d['filament_colour'] = [x[1]]
        fil.append(os.path.join(tmp, f'f{i}.json')); json.dump(d, open(fil[-1], 'w'))
    rc, log = run(['--curr-bed-type', 'Textured PEI Plate', '--load-settings', f'{PR}/machine.json;{proc}', '--load-filaments', ';'.join(fil), '--orient', '0', '--arrange', '1', '--outputdir', tmp, '--export-3mf', 'base.3mf', os.path.join(STL, '12_end_stop.stl')], tmp)
    base = os.path.join(tmp, 'base.3mf')
    if not os.path.exists(base): sys.exit(f'Bambu Studio 没有生成设置 ({rc})\n{log}')
    c = json.loads(zipfile.ZipFile(base).read('Metadata/project_settings.config')); n, k = len(FIL + MIX), len(FIL)
    if len(c['filament_colour']) != n: sys.exit(f"耗材数不对: {len(c['filament_colour'])}")
    ph = [''] * k; fr = ['0'] * n
    c.update(filament_colour=[x[1] for x in FIL + MIX], filament_is_mixed=['0'] * k + ['1'] * len(MIX), filament_mixed_gradient=fr, filament_mixed_gradient_per_part=fr, filament_mixed_gradient_range=[''] * n, filament_mixed_gradient_curve=[''] * n,
             filament_mixed_components=ph + [','.join(str(i) for i in sorted(ID[a] for a in m)) for _, _, m in MIX],
             filament_mixed_sublayer_ratios=ph + [','.join('%.2f' % (m[a] / 100) for a in sorted(m, key=ID.get)) for _, _, m in MIX],
             extruder_nozzle_count=[str(TOOLS)], extruder_nozzle_diameter=['0.4'] * TOOLS, extruder_nozzle_slot=[str(i) for i in range(TOOLS)], extruder_nozzle_volume_type=['Standard'] * TOOLS, extruder_nozzle_stats=[f'Standard#{TOOLS}'], extruder_ams_count=['1#0|4#0'],
             filament_map=['1'] * n, filament_map_2=['1'] * n, filament_volume_map=['0'] * n, filament_nozzle_map=['0'] * n,
             enable_mixed_color_sublayer='1' if MIX else '0', brim_type='no_brim', wipe_tower_x=[str(p[1][0]) for p in PLATES], wipe_tower_y=[str(p[1][1]) for p in PLATES])
    # 机器的开头、结尾、换头 G-code 在单独的模板文件里, 命令行不会自己带上, 会退回一段通用代码: 单料的盘就没有选头指令, 用料被记成 1 号. 从 Bambu Studio 自带的模板补上
    for key in ('machine_start_gcode', 'machine_end_gcode', 'time_lapse_gcode', 'change_filament_gcode', 'layer_change_gcode'):
        v = json.load(open(os.path.join(PROF, f"{c['printer_settings_id']} template {key}.json")))[key]; c[key] = v[0] if isinstance(v, list) else v
    q = [x[0] for x in FIL + MIX].index(PETG)
    for key, v in PETG_BED.items(): c[key][q] = v
    d = [''] * (n + 2); d[q + 1] = ';'.join(PETG_BED); c['different_settings_to_system'] = d      # 不写进这张表, 图形界面会换回系统默认的 70 度
    return c


def build(dst, FIL, MIX, PLATES):
    ID, COLS = {n: i + 1 for i, (n, *_) in enumerate(FIL + MIX)}, int(-(-len(PLATES) ** .5 // 1))
    tmp = tempfile.mkdtemp(prefix='vpt_'); c = settings(tmp, FIL, MIX, PLATES); res, items, cfg, plates, i, uid = [], [], [], [], 1, 1
    for n, (pname, _, objs) in enumerate(PLATES):
        ox, oy, inst = n % COLS * STRIDE, -(n // COLS) * STRIDE, ''
        for f, label, body, text, pos, extra in objs:
            comp, sub = '', ''
            for name, color in ((f, body), (f + '_text', text)):
                if not color: continue
                res.append(f'<object id="{i}" type="model">{mesh_xml(os.path.join(STL, name + ".stl"))}</object>'); comp += f'<component objectid="{i}"/>'
                sub += f'<part id="{i}" subtype="normal_part"><metadata key="name" value="{label + (" 的字" if name != f else "")}"/><metadata key="extruder" value="{ID[color]}"/></part>'; i += 1
            res.append(f'<object id="{i}" type="model"><components>{comp}</components></object>')
            cfg.append(f'<object id="{i}"><metadata key="name" value="{label}"/><metadata key="extruder" value="{ID[body]}"/>' + ''.join(f'<metadata key="{a}" value="{b}"/>' for a, b in extra.items()) + sub + '</object>')
            for q, (x, y, r) in enumerate(pos):
                items.append(f'<item objectid="{i}" transform="{("1 0 0 0 1 0", "0 1 0 -1 0 0", "-1 0 0 0 -1 0", "0 -1 0 1 0 0")[r]} 0 0 1 {x + ox:.4f} {y + oy:.4f} 0" printable="{int(f not in HOLD)}"/>')
                inst += f'<model_instance><metadata key="object_id" value="{i}"/><metadata key="instance_id" value="{q}"/><metadata key="identify_id" value="{uid}"/></model_instance>'; uid += 1
            i += 1
        plates.append(f'<plate><metadata key="plater_id" value="{n + 1}"/><metadata key="plater_name" value="{pname}"/><metadata key="locked" value="false"/><metadata key="filament_map_mode" value="Auto For Flush"/>{inst}</plate>')
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', XML + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/><Default Extension="png" ContentType="image/png"/></Types>')
        z.writestr('_rels/.rels', XML + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr('3D/3dmodel.model', XML + f'<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021"><metadata name="Application">BambuStudio-{VERSION}</metadata><metadata name="BambuStudio:3mfVersion">1</metadata><metadata name="Title">垂直压机</metadata><resources>' + ''.join(res) + '</resources><build>' + ''.join(items) + '</build></model>')
        z.writestr('Metadata/model_settings.config', XML + '<config>' + ''.join(cfg) + ''.join(plates) + '</config>')
        z.writestr('Metadata/project_settings.config', json.dumps(c, ensure_ascii=False, indent=4))
    shutil.rmtree(tmp); print(dst, os.path.getsize(dst))


def check(src, PLATES):
    """Bambu Studio 读入后原样导出 (看盘数、颜色、混色有没有丢), 再逐盘试切."""
    tmp = tempfile.mkdtemp(prefix='vptc_'); out = {}
    rc, log = run(['--outputdir', tmp, '--export-3mf', 'round.3mf', src], tmp); p = os.path.join(tmp, 'round.3mf'); out['读入 ' + os.path.basename(src)] = dict(rc=rc, ok=os.path.exists(p), log=log[-600:])
    if os.path.exists(p):
        z = zipfile.ZipFile(p); c = json.loads(z.read('Metadata/project_settings.config')); out['读入 ' + os.path.basename(src)].update({k: c.get(k) for k in ('filament_colour', 'filament_is_mixed', 'filament_mixed_components', 'filament_mixed_sublayer_ratios', 'filament_settings_id', 'filament_type', 'enable_mixed_color_sublayer', 'brim_type', 'wipe_tower_x', 'wipe_tower_y', 'layer_height', 'flush_volumes_matrix', 'print_settings_id')}, model=z.read('Metadata/model_settings.config').decode())
    for n, (name, *_) in enumerate(PLATES, 1):
        d = os.path.join(tmp, str(n)); os.makedirs(d); rc, log = run(['--slice', str(n), '--outputdir', d, '--export-3mf', 'p.3mf', src], d); p = os.path.join(d, 'p.3mf'); r = dict(name=name, rc=rc)
        try:
            z = zipfile.ZipFile(p); r['info'] = z.read('Metadata/slice_info.config').decode(); g = z.read(f'Metadata/plate_{n}.gcode').decode(errors='replace')
            r['changes'] = len(re.findall(r'^; CP TOOLCHANGE START', g, re.M)); r['layers'] = len(re.findall(r'^; CHANGE_LAYER', g, re.M)); r['temps'] = sorted(set(re.findall(r'^M(?:104|109|140|190) [^;\n]*', g, re.M)))[:40]; r['tools'] = sorted(set(re.findall(r'^T\d+|^M620 [^;\n]*|^M1020 [^;\n]*', g, re.M)))[:40]; r['head'] = g[:700]; r['infill'] = re.findall(r'^; sparse_infill_density = .*', g, re.M)[:1]
            t, on, xy = [], False, [0, 0]      # 擦料塔的实际范围, 只算挤出的走线
            for l in g.split('\n'):
                if l.startswith('; FEATURE:'): on = 'Prime tower' in l
                elif l[:3] in ('G1 ', 'G2 ', 'G3 ', 'G0 '):
                    q = dict((a, float(b)) for a, b in re.findall(r' ([XYE])(-?[\d.]+)', l)); new = [q.get('X', xy[0]), q.get('Y', xy[1])]
                    if on and q.get('E', 0) > 0 and new != xy: t += [xy, new]
                    xy = new
            if t: r['tower'] = [min(a for a, _ in t), min(b for _, b in t), max(a for a, _ in t), max(b for _, b in t)]
            if t and (min(r['tower']) < 0 or max(r['tower']) > 256): r['err'] = f"擦料塔超出热床: {r['tower']}"      # Bambu Studio 命令行试切不会报这个
            m = g.split('; CHANGE_LAYER'); r['sample'] = [re.findall(r'^T(\d+)$|^M620 S(\d+)', s, re.M) for s in m[8:12]]; r['z'] = re.findall(r'^; Z_HEIGHT: ([\d.]+)', g, re.M)[-1:]
            r['foot'] = re.findall(r'^; (?:filament used|total filament|estimated|filament cost|flush|model printing|total estimated)[^\n]*', g, re.M)[:20]
        except Exception as e: r['err'] = repr(e); r['log'] = log[-2500:]
        out[name] = r; print(name, rc, r.get('changes'), r.get('err', ''), flush=True); shutil.rmtree(d)
    shutil.rmtree(tmp); return out


NOTE = {'1': '提手上的白字最后几层换一次料；不想换料就整件打黑色', '2': 'Dock 顶面朝下立着打，耳片打完掰掉，再用刀片修平底边', '3': '轴和限位的 100% 填充已经设好', '5': '单独一盘，和青色件放一起要来回换头两百多次'}


def summary():
    """每盘一条: 名字、零件、用料、时间. 时间和克数取自试切结果 check.json, 没有就空着."""
    p = next((q for q in (os.path.join(DEST, 'check.json'), os.path.join(os.environ.get('VPAS_OUT', ''), '3mf', 'check.json')) if os.path.exists(q)), None); res = json.load(open(p)) if p else {}; out = []
    mix = {n: (h, m) for n, h, m in MIX}; hexs = dict(FIL)
    for name, _, objs in PLATES:
        use = []
        for f_, _, body, text, _, _ in objs:
            if f_ in HOLD: continue
            for c in (body, text):
                for q in (mix[c][1] if c in mix else [c]) if c else []:
                    if q not in use: use.append(q)
        use.sort(key=ID.get); i = res.get(name, {}).get('info', ''); k = lambda key: float(re.search(rf'key="{key}" value="([^"]*)"', i).group(1) or 0); body = objs[0][2]
        real = [f[0] for f in next(j[1] for j in JOBS if any(q[0] == name for q in j[3]))]; g = {real[int(a) - 1]: float(w) for a, w in re.findall(r'<filament id="(\d+)"[^>]*used_g="([\d.]+)"', i) if real[int(a) - 1] in use}
        t = round(k('prediction') / 60) if i else 0
        out.append(dict(no=name[0], name=name, parts='、'.join(l + (f' × {len(pos)}' if len(pos) > 1 else '') for _, l, _, _, pos, _ in objs), fil='、'.join(use), hex=mix[body][0] if body in mix else hexs[body], minutes=t, grams=round(k('weight')) if i else 0, by=g, changes=res.get(name, {}).get('changes', 0),
                        cost=(f'{t // 60} 小时 {t % 60} 分，{k("weight"):.0f} g' + (f'，换头 {res[name]["changes"]} 次' if res[name].get('changes') else '')) if i else '', note=NOTE.get(name[0], '')))
    return out


if __name__ == '__main__':
    res = {}
    for name, fil, mix, plates in JOBS:
        p = os.path.join(DEST, name)
        if sys.argv[1:] != ['check-only']: build(p, fil, mix, plates)
        if sys.argv[1:]: res.update(check(p, plates))
    if res: json.dump(res, open(os.path.join(DEST, 'check.json'), 'w'), ensure_ascii=False, indent=1)
