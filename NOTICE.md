# 署名和第三方内容

## HeatSync（CC BY-NC-SA 4.0）

原作：HeatSync - Ultimate Heat Insert Press，作者 Thinkable
<https://makerworld.com/en/models/2456766>
许可：<https://creativecommons.org/licenses/by-nc-sa/4.0/>（2026-12-29 在原页面核对）

`ref/original_parts/` 里是原装件的网格，取自 MakerWorld 页面的预览模型，不是作者的 STEP 源文件。

| 零件 | 和原作的关系 |
|---|---|
| 02 齿轮、03a 底座、04 摇杆、07 旋钮、10 轴、12 端止 | 原装几何，形状没有改；导出时部分零件加了一层厚的防翘边耳片 |
| 01 提手 | 改编：顶梁加厚并加字，加高度刻度和理线钩 |
| 05 主机壳 | 改编：去掉外伸固定耳，固定螺丝藏进机体，加挂簧柱，填平原刻字 |
| 08 齿条 | 改编：移动螺母孔，补切顶端齿槽，重建两侧斜面，加字，填平原刻字 |
| 21 Dock、22 TB1 机头、23 小猴机头、24 深度限位、25 夹板、26 临时木块 | 本项目新设计，按原作的安装位置配合 |

原刻字（HeatSync、Thinkable）填平是为了避免让人误以为改编件出自原作者。

## 其他第三方内容

下面这些不在本仓库的 CC BY-NC-SA 4.0 授权范围内：

- **three.js 和 OrbitControls**（`tools/vendor/`，也嵌在 `index.html` 里）：MIT 许可，全文见 `tools/vendor/LICENSE-three.txt`。
- **Bambu Studio 预设**（`tools/profiles/`，以及 3MF 里的机器设置和 G-code 模板）：来自 Bambu Studio，在其基础上改了部分参数。版权和许可归原项目，见 <https://github.com/bambulab/BambuStudio>。
- **Liberation Sans Bold 字形轮廓**（`design/marks.json` 的 `glyphs`）：SIL Open Font License 1.1，见 <https://github.com/liberationfonts/liberation-fonts>。

## 商标

机头上的“正点原子 TB1”和“HOTO”字标及图形归各自权利人所有，只用来说明这个机头适配哪种工具。本许可不授予任何商标权。不想要这些标志，可以在 `design/parts.py` 里去掉 `tb1_mark()` 和 `hoto_mark()` 的凹刻后重新导出。
