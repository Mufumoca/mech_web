# 六杆刨床机构 Python 一条龙分析程序

本目录 `python_onestop/` 是课程设计用的独立 Python 版程序，整合了：

1. 参数输入；
2. 机构运动分析；
3. 动态静力分析；
4. TXT/CSV 数据输出；
5. 曲线图绘制；
6. 本地 Web 页面操作。

程序不再依赖原来的 C 主程序，但计算流程参考了原 `SUBK.C`、`SUBF.C` 以及 `force/11.c` 的运动分析和力分析逻辑。

---

## 目录结构

```text
python_onestop/
├─ mechanism_analysis.py      # 主程序入口：解析命令、调用各模块
├─ analysis_models.py         # 数据模型：配置、状态、结果行
├─ analysis_config.py         # 配置读取、默认配置写出
├─ mechanism_solver.py        # 求解器：运动分析、动态静力分析主流程
├─ analysis_output.py         # 结果输出：TXT/CSV/PNG 曲线图
├─ rod_group_common.py        # 杆组模块通用数组和编号工具
├─ rod_group_kinematics.py    # 杆组运动分析子程序，等价于 Python 版 SUBK
├─ rod_group_force.py         # 杆组动态静力分析子程序，等价于 Python 版 SUBF
├─ mechanism_config.json      # 参数配置文件，集中修改尺寸、质量、阻力、步长等
├─ web_app.py                 # 本地 Web 服务入口
├─ web/
│  ├─ index.html              # Web 页面
│  └─ overall.png             # 机构总图，用于图示点击赋值
├─ requirements.txt           # Python 依赖
├─ README.md                  # 使用说明
└─ python_results/            # 程序运行后自动生成的结果目录
```

说明：

- `mechanism_analysis.py` 已精简为主程序入口，只负责调度，不再堆放大量公式。
- Python 没有 C 语言的 `.h` 头文件，本程序把“头文件/子程序库”拆成多个 `.py` 模块，再由主程序 `import` 调用。
- `rod_group_*.py` 保存底层杆组公式，`analysis_*` 和 `mechanism_solver.py` 保存配置、求解和输出流程。
- `mechanism_config.json` 使用 `_说明`、`_参数名` 字段作为合法 JSON 注释；程序会自动忽略这些说明字段。
- `python_results/` 是自动生成结果，不建议手工修改，重新运行会覆盖同名结果。

---

## 环境准备

进入本目录：

```powershell
cd E:\机械原理课程设计2026\机械原理课程设计2026\code\python_onestop
```

安装依赖：

```powershell
pip install -r requirements.txt
```

目前只需要：

```text
matplotlib
```

---

## 推荐使用方式：Web 页面

启动本地 Web 页面：

```powershell
python .\web_app.py --open
```

如果浏览器没有自动打开，手动访问：

```text
http://127.0.0.1:8000/
```

页面功能：

- 修改机构尺寸、转速、质量、工作阻力、计算步长等参数；
- 左侧显示 `overall.png` 机构总图，右侧显示参数赋值表单，便于边看图边改参数；
- 点击图中的线段或角度弧即可给对应参数赋值，并自动定位到右侧输入框；
- 选择运行内容：
  - 运动分析 + 力分析；
  - 只做运动分析；
  - 只做力分析；
- 一键生成 TXT、CSV 和 PNG 曲线图；
- 在网页中直接预览数据表和曲线；
- 点击“保存当前参数”可把网页参数写回 `mechanism_config.json`。

图示点击赋值对应关系：

- 点击 `l12`：设置 `mechanism.l12_m`，即主动曲柄长度 O1A。
- 点击 `l13`：设置 `mechanism.l13_m`，即固定铰链 O1O2 距离。
- 点击 `l34`：设置 `mechanism.l34_m`，即导杆有效长度 O2B。
- 点击 `l45`：设置 `mechanism.l45_m`，即连杆长度 BC。
- 点击 `h`：设置 `mechanism.h_guide_m`，即水平导轨高度。
- 点击 `n1` 弧线：设置 `mechanism.n1_rpm`，即主动曲柄转速。
- 点击 `θ步长` 弧线：设置 `mechanism.step_deg`，即曲柄转角计算步长。

如果 `8000` 端口被占用，可换端口：

```powershell
python .\web_app.py --port 8001 --open
```

停止服务：在终端按 `Ctrl+C`。

---

## 命令行使用方式

运行完整分析并绘图：

```powershell
python .\mechanism_analysis.py all
```

只做运动分析：

```powershell
python .\mechanism_analysis.py motion
```

只做动态静力分析：

```powershell
python .\mechanism_analysis.py force
```

只输出数据，不生成曲线图：

```powershell
python .\mechanism_analysis.py all --no-plots
```

使用指定配置文件：

```powershell
python .\mechanism_analysis.py all -c .\mechanism_config.json
```

---

## 输出文件

默认输出到：

```text
python_results/motion/file01.txt
python_results/motion/file01.csv
python_results/motion/plots/point5_x_theta.png
python_results/motion/plots/point5_v_theta.png
python_results/motion/plots/point5_a_theta.png

python_results/force/file02.txt
python_results/force/file02.csv
python_results/force/plots_force/FR1_vs_theta.png
python_results/force/plots_force/FR3_vs_theta.png
python_results/force/plots_force/TB_vs_theta.png
python_results/force/plots_force/TB1_vs_theta.png
```

其中：

- `file01.txt`、`file01.csv`：运动分析结果；
- `file02.txt`、`file02.csv`：动态静力分析结果；
- `point5_x_theta.png`：点 5 位移曲线；
- `point5_v_theta.png`：点 5 速度曲线；
- `point5_a_theta.png`：点 5 加速度曲线；
- `FR1_vs_theta.png`：固定铰链 1 反力曲线；
- `FR3_vs_theta.png`：固定铰链 3 反力曲线；
- `TB_vs_theta.png`：力分析法平衡力矩曲线；
- `TB1_vs_theta.png`：功率法平衡力矩曲线。

---

## 参数修改说明

优先修改 `mechanism_config.json`，或直接在 Web 页面中修改后保存。

### 机构参数 `mechanism`

- `l13_m`：机架长度 O1O2，单位 m。
- `l12_m`：主动曲柄长度 O1A，单位 m。
- `l34_m`：导杆有效长度 O2B，单位 m。
- `l45_m`：连杆长度 BC，单位 m。
- `h_guide_m`：水平导轨高度，单位 m。
- `n1_rpm`：主动曲柄转速，单位 r/min。
- `rotation_sign`：主动曲柄转向系数，默认 `-1.0`。
- `step_deg`：曲柄转角计算步长，单位 deg。

### 力分析参数 `force`

- `guide_link_mass_kg`：导杆质量，单位 kg。
- `slider_mass_kg`：输出滑块质量，单位 kg。
- `guide_link_inertia_kg_m2`：导杆质心转动惯量，单位 kg·m²。
- `qmax_n`：工作阻力，单位 N。
- `load_point`：工作阻力施加点，默认点 5。
- `load_when_vx_positive`：点 5 的 x 向速度为正时是否施加载荷。
- `idle_ratio_each_end`：工作行程两端空刀比例。
- `cut_x_min_m`、`cut_x_max_m`：手动指定切削区间；为 `null` 时自动计算。
- `clear_load_when_outside`：离开切削区后是否清零外载荷，建议保持 `true`。

---

## 常见问题

### 1. Web 页面打不开

确认当前终端在 `python_onestop/` 目录下，然后运行：

```powershell
python .\web_app.py --open
```

如果提示端口占用，换端口：

```powershell
python .\web_app.py --port 8001 --open
```

### 2. 曲线图中文字乱码

程序已经设置了常见中文字体：

```text
SimHei
Microsoft YaHei
Arial Unicode MS
DejaVu Sans
```

如果仍乱码，通常是系统缺少中文字体，可安装或启用微软雅黑/黑体。

### 3. 修改 JSON 后程序报错

注意 `mechanism_config.json` 必须是合法 JSON：

- 不能使用 `//` 注释；
- 不能有多余逗号；
- 字符串必须使用英文双引号；
- 空值要写 `null`，不是 `None`。

### 4. 为什么结果文件没有注释

`python_results/` 下的 TXT、CSV、PNG 是自动生成的计算结果，内部不加说明注释，避免破坏数据格式。说明文字集中写在本 README 和源程序注释中。

---

## 文件注释状态

- `mechanism_analysis.py`：已精简为主程序入口，保留中文调度说明。
- `analysis_models.py`：已加中文说明，保存配置和结果数据结构。
- `analysis_config.py`：已加中文说明，保存配置读取和参数转换函数。
- `mechanism_solver.py`：已加中文说明，保存运动分析和力分析求解流程。
- `analysis_output.py`：已加中文说明，保存 TXT/CSV 输出和曲线绘图函数。
- `rod_group_common.py`：已加中文说明，保存杆组模块共用数组工具。
- `rod_group_kinematics.py`：已加中文说明，保存 BAR/RPR/RRP 运动分析子程序。
- `rod_group_force.py`：已加中文说明，保存 RRP/RPR/主动曲柄动态静力分析子程序。
- `mechanism_config.json`：已加中文说明字段。
- `web_app.py`：已加中文注释。
- `web/index.html`：已加中文页面文案和关键脚本注释。
- `requirements.txt`：已说明依赖用途。
- `README.md`：当前文件，即本说明文档。
