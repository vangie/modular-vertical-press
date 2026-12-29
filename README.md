# 垂直压机 · Modular Vertical Press Tooling System

一台 3D 打印的小型手摇压机，可以快速换头：装上正点原子 TB1 电烙铁压热熔螺母，换上 HOTO 小猴电磨钻孔。两把工具共用一条轴线。

**[打开在线 3D 安装说明](https://codelife.me/modular-vertical-press/)**：22 步安装和使用说明，可以旋转、拆开、看剖面，点开就能用。

![左：TB1 电烙铁机头。右：HOTO 小猴电磨机头](docs/hero.png)

**English:** A 3D-printed benchtop press with quick-change tool heads, for heat-set inserts (ALIENTEK TB1 iron) and light drilling (HOTO QWLDM001 rotary tool). It is a remix of [HeatSync by Thinkable](https://makerworld.com/en/models/2456766), licensed CC BY-NC-SA 4.0 (non-commercial). The current revision has passed CAD checks and test slicing but **has not been fully printed and tested yet**. Documentation is in Chinese; the STL files and the [online 3D viewer](https://codelife.me/modular-vertical-press/) work without it.

> **当前状态：这一版还没有完整的实物验证。**
> 152 项几何和估算检查全部通过，5 盘都用 Bambu Studio 试切过，没有警告。但主机壳、夹板、Dock 和两个机头是新改的形状，还没有这一版的实打记录。拉簧初拉力、夹紧力、限位防滑等数字是估算。建议先打一两件试配，再打全部。

## 实物照片

| TB1 电烙铁 | HOTO 小猴电磨 | 俯视 |
|:-:|:-:|:-:|
| <img src="docs/photos/tb1.jpg" width="260" alt="装着 TB1 电烙铁的上一版实物"> | <img src="docs/photos/hoto.jpg" width="260" alt="装着 HOTO 小猴电磨的上一版实物"> | <img src="docs/photos/top.jpg" width="260" alt="从上方看上一版实物"> |

照片是**上一版**的实物，配色和部分结构与现在的文件不同：现行版把 TB1 夹紧旋钮移到了右侧，重做了挂簧点和夹板，照片里也没有装深度限位。背景做过虚化，机器没有修图。

## 和原版 HeatSync 的主要区别

- **快换机头**：齿条上固定一个 Dock，机头推入、上提，拧一颗手拧螺丝锁紧。
- **分档挂高**：每档 15 mm，TB1 机头 5 档，小猴机头 2 档，适应不同高度的工件。
- **深度限位**：夹在立柱上，防止钻头或烙铁压到底座。
- **夹板**：夹住一块 100 × 100 × 10 mm 的木块当台面，用坏了就换。
- **拉簧**：每侧一根，两端都用螺丝固定，65 mm 行程。
- **主机壳**：固定螺丝藏进机体，可以整体上移 25 mm。

## 现行版渲染图

| 换机头 | 分档挂高 |
|:-:|:-:|
| <img src="docs/renders/swap.jpg" width="400" alt="TB1 机头从 Dock 上取下"> | <img src="docs/renders/levels.jpg" width="400" alt="TB1 机头挂在较高的档位"> |
| **深度限位** | **夹板和木块** |
| <img src="docs/renders/depth-stop.jpg" width="400" alt="压到底时齿条停在深度限位上"> | <img src="docs/renders/clamp-tray.jpg" width="400" alt="夹板夹住木块当台面"> |
| **背面** | |
| <img src="docs/renders/back.jpg" width="400" alt="背面和走线"> | |

## 文件

| 位置 | 内容 |
|---|---|
| [`3mf/垂直压机.3mf`](3mf/) | Bambu Studio 工程，5 盘，按 Bambu Lab P3C 0.4 喷嘴设好，没有切片 |
| [`stl/`](stl/) | 全部打印件，已经是打印姿态，带防翘边耳片。其他打印机用这个 |
| [`BOM.md`](BOM.md) | 五金、打印件、耗材和时间 |
| [`index.html`](index.html) | 可交互的 3D 页面：22 步安装和使用说明、爆炸图、剖面、换头演示。**[在线打开](https://codelife.me/modular-vertical-press/)**，也可以下载后离线用 |
| [`design/`](design/) | 参数化源码（Python），改尺寸从这里改 |
| [`ref/original_parts/`](ref/original_parts/) | 用到的 HeatSync 原装件网格，生成脚本要读 |

![爆炸图](docs/exploded.png)

## 怎么做一台

1. **备料**：看 [`BOM.md`](BOM.md)。主要是 2020 欧标型材 300 mm 一根、M4×10 内六角 22 颗、M4×10 手拧螺丝 5 颗、M4×6×6 热熔螺母 18 颗、欧标 20 的 M4 弹珠螺母 9 颗、0.8 × 8 × 60 mm 拉簧 2 根。
2. **打印**：全部 PLA，不用支撑。轴（10）和深度限位（24）要 **100% 填充**，其余 15%、4 圈墙、0.2 mm 层高。
   - STL 已经摆好方向，不要再转。
   - 底边的薄圆片是防翘边耳片，打完掰掉并修平。切片时关掉自动 brim。
   - `*_text.stl` 是镶字，和同名零件坐标相同。只有提手的白字需要换料，不想换就只打 `01_handle.stl`，字会是凹刻。
   - 26 是临时木块，有 10 mm 木板就不用打。
3. **装配**：打开[在线 3D 页面](https://codelife.me/modular-vertical-press/)，点“安装步骤”，跟着做。

## 使用限制

- 平时下压**不要超过 80 N**（约 8 kg）。最弱的地方是轴的方头。
- **用之前必须设好深度限位**。换工具、钻头、工件、挂高档位或主机壳高度后都要重设。
- 热烙铁不能碰打印件。PLA 约 57 °C 开始变软，TB1 机头第一次连续用半小时后摸一下，烫手就改用 PETG 打。
- PLA 件的螺丝装好一天后再拧紧一次。
- 钻孔时戴护目镜，工件要压稳。常用的话，用底座四个沉头孔（孔距 90 × 110 mm）把机器固定住。
- 主机壳、Dock、TB1 机头、小猴机头要用同一版的，不能和早期版本混用。

机头尺寸按实物卡尺测量：TB1 颈部 14.64 mm，小猴 QWLDM001 握持段 30.35 mm。别的工具要改 `design/params.py` 或另做机头，接口代码在 `design/parts.py` 的 `cut_interface()`。

## 自己生成

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python design/export.py
.venv/bin/python design/check.py
```

更多说明见 [`design/README.md`](design/README.md)。

## 来源和许可

本项目改编自 **Thinkable** 的 [HeatSync - Ultimate Heat Insert Press](https://makerworld.com/en/models/2456766)，原作采用 CC BY-NC-SA 4.0。本仓库沿用同一许可：[**CC BY-NC-SA 4.0**](LICENSE)。

你可以打印、修改和分享，但要署名（原作者 Thinkable 和本项目）、注明改动、不得商用，并用同一许可发布改编版本。这个许可禁止商用，所以不属于 OSI 定义的开源许可。

哪些零件改过、第三方内容和商标说明见 [`NOTICE.md`](NOTICE.md)。本项目与 Thinkable、正点原子、HOTO、Bambu Lab 没有关联，也没有得到它们的认可。
