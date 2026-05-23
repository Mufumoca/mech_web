from __future__ import annotations

"""
分析程序的数据模型。

这里集中保存配置参数、运动分析结果、力分析结果和机构状态等 dataclass。
主程序只负责调度，具体数据结构统一从本文件导入。
"""

from dataclasses import dataclass, field


@dataclass
class MechanismParams:
    """机构运动学参数，单位统一使用 m、r/min、deg。"""

    # l13 为 O1O2 机架长度；l12 为主动曲柄 O1A 长度。
    l13_m: float = 0.37000
    l12_m: float = 0.11077
    # l34 为 O2B 导杆有效长度；l45 为 B 到输出滑块点 5 的连杆长度。
    l34_m: float = 0.53445
    l45_m: float = 0.13896
    # 水平导轨相对 O2 的高度。
    h_guide_m: float = 0.57890
    n1_rpm: float = 56.0
    # rotation_sign=-1 表示按当前机构图采用顺时针方向作为正的输出角度扫描。
    rotation_sign: float = -1.0
    step_deg: float = 10.0


@dataclass
class ForceParams:
    """动态静力分析参数，质量 kg，转动惯量 kg*m^2，力 N。"""

    guide_link_mass_kg: float = 22.0
    slider_mass_kg: float = 60.0
    guide_link_inertia_kg_m2: float = 1.2
    qmax_n: float = 5500.0
    # 工作阻力施加在输出滑块点 5 上。
    load_point: int = 5
    # True 表示滑块 x 方向速度为正时为工作行程；False 则相反。
    load_when_vx_positive: bool = True
    # 工作行程前后各 0.05H 为空刀距离，中间 0.90H 施加工作阻力。
    idle_ratio_each_end: float = 0.05
    # 若手动给定切削区间，则使用这两个值；为 null 时由滑块极限位置自动计算。
    cut_x_min_m: float | None = None
    cut_x_max_m: float | None = None
    # True 表示离开切削区后外力立即清零，避免旧 C 程序保留上一步外力。
    clear_load_when_outside: bool = True
    window_scan_step_deg: float = 0.1


@dataclass
class OutputParams:
    """输出路径配置。默认写入本目录下 python_results。"""

    output_dir: str = "python_results"
    motion_dir: str = "motion"
    force_dir: str = "force"
    motion_plot_dir: str = "plots"
    force_plot_dir: str = "plots_force"
    write_legacy_files: bool = False


@dataclass
class AnalysisConfig:
    """完整分析配置，由机构参数、力分析参数和输出参数组成。"""

    mechanism: MechanismParams = field(default_factory=MechanismParams)
    force: ForceParams = field(default_factory=ForceParams)
    output: OutputParams = field(default_factory=OutputParams)


@dataclass(frozen=True)
class MotionRow:
    """一行运动分析输出数据。"""

    no: int
    theta1_deg: float
    x5_m: float
    v5_m_s: float
    a5_m_s2: float


@dataclass(frozen=True)
class ForceRow:
    """一行动态静力分析输出数据。"""

    no: int
    theta1_deg: float
    fr1_n: float
    bt1_deg: float
    fr3_n: float
    bt3_deg: float
    tb_nm: float
    tb1_nm: float


@dataclass
class State:
    """某一曲柄转角下全机构的位置、速度和加速度状态。"""

    p: list[list[float]]
    vp: list[list[float]]
    ap: list[list[float]]
    t: list[float]
    w: list[float]
    e: list[float]
