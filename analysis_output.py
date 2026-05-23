from __future__ import annotations

"""
结果输出与曲线绘制。

负责写出运动分析/力分析 TXT、CSV，并生成 PNG 曲线图。
"""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from analysis_models import AnalysisConfig, ForceRow, MotionRow


SCRIPT_DIR = Path(__file__).resolve().parent

# 设置中文字体，保证保存的曲线图标题和坐标轴标签不乱码。
plt.rcParams["font.sans-serif"] = [
    "Noto Sans CJK SC",
    "Noto Sans CJK JP",
    "SimHei",
    "Microsoft YaHei",
    "Arial Unicode MS",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False


def write_motion(rows: list[MotionRow], txt_path: Path, csv_path: Path) -> None:
    """写出运动分析 TXT 和 CSV。"""
    txt_path.parent.mkdir(parents=True, exist_ok=True)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with txt_path.open("w", encoding="utf-8", newline="") as file:
        file.write("\n      Kinematic Parameters of Output Slider Point 5\n")
        file.write("No        THETA1          X5          V5          A5\n")
        file.write("             deg           m         m/s       m/s/s\n")
        for row in rows:
            file.write(f"{row.no:2d}  {row.theta1_deg:12.3f}{row.x5_m:12.5f}{row.v5_m_s:12.5f}{row.a5_m_s2:12.5f}\n")

    with csv_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["No", "THETA1_deg", "X5_m", "V5_m_s", "A5_m_s2"])
        for row in rows:
            writer.writerow([row.no, row.theta1_deg, row.x5_m, row.v5_m_s, row.a5_m_s2])


def write_force(rows: list[ForceRow], txt_path: Path, csv_path: Path) -> None:
    """写出力分析 TXT 和 CSV。"""
    txt_path.parent.mkdir(parents=True, exist_ok=True)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with txt_path.open("w", encoding="utf-8", newline="") as file:
        file.write("\n            The Kineto-static Analysis of a Six-bar Linkage\n")
        file.write("   NO  THETA1     FR1        BT1        FR3        BT3         TB        TB1\n")
        file.write("       (deg.)     (N)      (deg.)       (N)      (deg.)      (N.m)      (N.m)\n")
        for row in rows:
            file.write(
                f" {row.no:3d}{row.theta1_deg:6.0f}{row.fr1_n:11.3f}{row.bt1_deg:11.3f}"
                f"{row.fr3_n:11.3f}{row.bt3_deg:11.3f}{row.tb_nm:11.3f}{row.tb1_nm:11.3f}\n"
            )

    with csv_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["NO", "THETA1_deg", "FR1_N", "BT1_deg", "FR3_N", "BT3_deg", "TB_Nm", "TB1_Nm"])
        for row in rows:
            writer.writerow([row.no, row.theta1_deg, row.fr1_n, row.bt1_deg, row.fr3_n, row.bt3_deg, row.tb_nm, row.tb1_nm])


def plot_curve(theta: list[float], y: list[float], title: str, ylabel: str, output_path: Path) -> None:
    """绘制单条曲线并保存为 PNG。"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(8, 5), dpi=150)
    ax.plot(theta, y, color="#1f77b4", linewidth=2.0, marker="o", markersize=3.5)
    ax.set_title(title)
    ax.set_xlabel("主动曲柄转角 theta1 / (deg)")
    ax.set_ylabel(ylabel)
    ax.set_xlim(min(theta), max(theta))
    ax.grid(True, linestyle="--", linewidth=0.6, alpha=0.7)
    fig.tight_layout()
    fig.savefig(output_path)
    plt.close(fig)


def plot_motion(rows: list[MotionRow], output_dir: Path) -> None:
    """绘制位移、速度、加速度三张运动曲线。"""
    theta = [row.theta1_deg for row in rows]
    plot_curve(theta, [row.x5_m for row in rows], "点5位移随主动曲柄转角变化曲线", "X5 / m", output_dir / "point5_x_theta.png")
    plot_curve(theta, [row.v5_m_s for row in rows], "点5速度随主动曲柄转角变化曲线", "V5 / (m/s)", output_dir / "point5_v_theta.png")
    plot_curve(theta, [row.a5_m_s2 for row in rows], "点5加速度随主动曲柄转角变化曲线", "A5 / (m/s^2)", output_dir / "point5_a_theta.png")


def plot_force(rows: list[ForceRow], output_dir: Path) -> None:
    """绘制固定铰链反力和平衡力矩曲线。"""
    theta = [row.theta1_deg for row in rows]
    plot_curve(theta, [row.fr1_n for row in rows], "固定铰链反力 FR1 随主动曲柄转角变化曲线", "FR1 / N", output_dir / "FR1_vs_theta.png")
    plot_curve(theta, [row.fr3_n for row in rows], "固定铰链反力 FR3 随主动曲柄转角变化曲线", "FR3 / N", output_dir / "FR3_vs_theta.png")
    plot_curve(theta, [row.tb_nm for row in rows], "平衡力矩 TB 随主动曲柄转角变化曲线", "TB / (N.m)", output_dir / "TB_vs_theta.png")
    plot_curve(theta, [row.tb1_nm for row in rows], "功率法平衡力矩 TB1 随主动曲柄转角变化曲线", "TB1 / (N.m)", output_dir / "TB1_vs_theta.png")


def output_paths(cfg: AnalysisConfig) -> dict[str, Path]:
    """根据输出配置生成所有结果文件路径。"""
    if cfg.output.write_legacy_files:
        return {
            "motion_txt": SCRIPT_DIR / "motion" / "file01.txt",
            "motion_csv": SCRIPT_DIR / "motion" / "file01.csv",
            "motion_plots": SCRIPT_DIR / "motion" / cfg.output.motion_plot_dir,
            "force_txt": SCRIPT_DIR / "force" / "file02.txt",
            "force_csv": SCRIPT_DIR / "force" / "file02.csv",
            "force_plots": SCRIPT_DIR / "force" / cfg.output.force_plot_dir,
        }

    root = SCRIPT_DIR / cfg.output.output_dir
    return {
        "motion_txt": root / cfg.output.motion_dir / "file01.txt",
        "motion_csv": root / cfg.output.motion_dir / "file01.csv",
        "motion_plots": root / cfg.output.motion_dir / cfg.output.motion_plot_dir,
        "force_txt": root / cfg.output.force_dir / "file02.txt",
        "force_csv": root / cfg.output.force_dir / "file02.csv",
        "force_plots": root / cfg.output.force_dir / cfg.output.force_plot_dir,
    }
