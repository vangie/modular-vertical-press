# 生成说明

唯一参数源是 `params.py`。模型、检查、打印文件和 3D 页面都从它生成，不要手改输出。在仓库根目录按顺序运行：

```bash
.venv/bin/python design/export.py         # stl/
.venv/bin/python design/check.py          # 全部检查，约 2 分钟，写 design/_build/
python3 design/make_project.py check      # 3mf/，并逐盘试切。只能在装了 Bambu Studio 的 Mac 上运行
.venv/bin/python design/build_review.py   # index.html
python3 design/build_bom.py               # BOM.md
```

BOM 和页面里的时间、克数取自试切结果 `3mf/check.json`，所以 `make_project.py check` 要先跑。没有 Bambu Studio 也能生成 STL、检查和页面，只是没有这些数字。

| 文件 | 作用 |
|---|---|
| `params.py` | 全部尺寸 |
| `parts.py` | 新零件，以及在原装网格上改出来的主机壳、齿条、提手。`cut_interface()` 是两个机头共用的唯一接口代码 |
| `marks.py`、`marks.json` | 文字和标志的图形 |
| `machine.py` | 把零件和五金摆成整机 |
| `check.py` | 干涉、行程、装配通道、强度和打印检查 |
| `export.py` | 打印姿态和防翘边耳片（`EARS`） |
| `make_project.py` | 分盘、颜色和切片参数 |
| `review.html`、`build_review.py` | 3D 页面的模板和打包脚本 |
| `slice_check.py` | 可选，用 PrusaSlicer 估克数 |

## 设计要点

- **接口**：Dock 上有三道等距 15 mm 的 45° 楔钩，机头背面是同样间距的槽。推入后上提 4 mm，左侧手拧螺丝顶住斜坑。档距和档数在 `HOOK_STEP`、`LEVELS`。
- **主机壳高度**：标准位置是上沿比立柱顶低 27 mm，最多再上移 25 mm。提手左腿有刻度。
- **拉簧**：0.8 × 8 × 60（线径 × 外径 × 含钩总长），65 mm 全程可用。挂簧的热熔螺母要压到比柱子端面低约 1.5 mm，螺丝拧到孔底就停。
- **夹板**：左右两半由两个 U 形弹性筋连成一件，底座护边的四颗螺丝斜着往里往下顶。木块边长 98.5 到 101 mm。
- **打印方向**：Dock 顶面朝下，TB1 机头背面朝下，小猴机头竖着，限位侧躺，主机壳背面朝下，齿条正面朝下、齿朝上。TB1 机头弹性梁下有两根 0.6 mm 细筋，打完划断。
- **强度**：轴的方头按 80 N 估算，层间扭应力约 13 MPa；150 N 时约 22 MPa，已接近层间强度。

坐标系、每个尺寸的来由写在 `params.py` 的注释里。
