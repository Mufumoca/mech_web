from __future__ import annotations

"""
六杆刨床机构一条龙分析主程序。

本文件现在只负责“调度”：
1. 解析命令行参数；
2. 读取配置；
3. 按模式调用运动分析、动态静力分析；
4. 调用输出和绘图模块生成结果。

杆组计算、配置读写、结果输出已经拆到独立模块中，结构更接近 C 程序
“主程序 + 头文件/子程序”的写法。
"""

import argparse
from pathlib import Path

from analysis_config import load_config, update_dataclass, write_default_config
from analysis_models import (
    AnalysisConfig,
    ForceParams,
    ForceRow,
    MechanismParams,
    MotionRow,
    OutputParams,
    State,
)
from analysis_output import output_paths, plot_force, plot_motion, write_force, write_motion
from mechanism_solver import compute_cut_window, compute_force_rows, compute_motion_rows, solve_state


SCRIPT_DIR = Path(__file__).resolve().parent


def parse_args() -> argparse.Namespace:
    """解析命令行参数。"""
    parser = argparse.ArgumentParser(description="六杆刨床机构运动分析、动态静力分析、制图一条龙程序。")
    parser.add_argument("mode", nargs="?", choices=["all", "motion", "force"], default="all", help="运行内容，默认 all。")
    parser.add_argument("-c", "--config", type=Path, default=SCRIPT_DIR / "mechanism_config.json", help="参数配置 JSON。")
    parser.add_argument("--write-default-config", type=Path, help="写出默认配置模板后退出。")
    parser.add_argument("--no-plots", action="store_true", help="只输出数据文件，不生成图片。")
    return parser.parse_args()


def run_motion(cfg: AnalysisConfig, paths: dict[str, Path], no_plots: bool) -> None:
    """执行运动分析，并写出数据和曲线。"""
    motion_rows = compute_motion_rows(cfg)
    write_motion(motion_rows, paths["motion_txt"], paths["motion_csv"])
    if not no_plots:
        plot_motion(motion_rows, paths["motion_plots"])

    print(f"运动分析 TXT: {paths['motion_txt']}")
    print(f"运动分析 CSV: {paths['motion_csv']}")
    if not no_plots:
        print(f"运动分析图像: {paths['motion_plots']}")


def run_force(cfg: AnalysisConfig, paths: dict[str, Path], no_plots: bool) -> None:
    """执行动态静力分析，并写出数据和曲线。"""
    force_rows = compute_force_rows(cfg)
    write_force(force_rows, paths["force_txt"], paths["force_csv"])
    if not no_plots:
        plot_force(force_rows, paths["force_plots"])

    print(f"力分析 TXT: {paths['force_txt']}")
    print(f"力分析 CSV: {paths['force_csv']}")
    if not no_plots:
        print(f"力分析图像: {paths['force_plots']}")


def main() -> int:
    """主入口：读取配置，按模式执行计算、输出和制图。"""
    args = parse_args()
    if args.write_default_config is not None:
        write_default_config(args.write_default_config)
        print(f"已写出默认配置：{args.write_default_config}")
        return 0

    cfg = load_config(args.config)
    paths = output_paths(cfg)

    if args.mode in {"all", "motion"}:
        run_motion(cfg, paths, args.no_plots)
    if args.mode in {"all", "force"}:
        run_force(cfg, paths, args.no_plots)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
