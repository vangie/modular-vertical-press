#!/usr/bin/env python3
"""用 PrusaSlicer 试切新零件, 只为估克数和确认能切."""
import json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import export as E


def one(k):
    g = os.path.join(tempfile.gettempdir(), f'vpt_{k}.gcode')
    r = subprocess.run(['prusa-slicer', '--export-gcode', '--layer-height', '0.2', '--perimeters', '4', '--fill-density', '15%', *(['--top-solid-layers', '6', '--bottom-solid-layers', '6'] if k == 'pad' else []), '--filament-type', 'PETG', '--filament-density', '1.27', '--nozzle-diameter', '0.4', '--bed-shape', '0x0,256x0,256x256,0x256', '--center', '128,128', '-o', g, os.path.join(E.OUT, 'stl', E.FILE[k] + '.stl')], capture_output=True, text=True, check=True)
    s = open(g).read(); return k, dict(grams=float(re.search(r'total filament used \[g\] = ([\d.]+)', s).group(1)), log=[l for l in (r.stdout + r.stderr).splitlines() if not re.match(r'\d+ =>|Slicing result', l)])


with ThreadPoolExecutor(5) as ex: d = dict(ex.map(one, E.FILE))
print(d); json.dump(d, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '_build', 'slice.json'), 'w'))
