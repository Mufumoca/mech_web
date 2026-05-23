from __future__ import annotations

"""
机构运动分析和动态静力分析求解器。

本文件负责把配置参数转换为一圈计算结果。
杆组底层公式来自 rod_group_kinematics.py 和 rod_group_force.py。
"""

import math

from analysis_models import AnalysisConfig, ForceRow, MechanismParams, MotionRow, State
from rod_group_common import link_array, point_array
from rod_group_force import ForceModel
from rod_group_kinematics import bark, rprk, rrpk


def solve_state(theta_deg: float, mech: MechanismParams) -> State:
    """求指定主动曲柄转角下的全机构运动状态。"""
    p = point_array()
    vp = point_array()
    ap = point_array()
    t = link_array()
    w = link_array()
    e = link_array()
    dr = math.pi / 180.0

    # 固定坐标系：点 3 即 O2 为原点，点 1 即 O1 位于其正上方。
    p[3][1] = 0.0
    p[3][2] = 0.0
    p[1][1] = 0.0
    p[1][2] = mech.l13_m
    p[6][1] = 0.0
    p[6][2] = mech.h_guide_m

    # 点 6 表示水平导轨方向，角度、角速度和角加速度均为 0。
    t[6] = 0.0
    w[6] = 0.0
    e[6] = 0.0
    t[1] = mech.rotation_sign * theta_deg * dr
    w[1] = mech.rotation_sign * 2.0 * math.pi * mech.n1_rpm / 60.0
    e[1] = 0.0

    # 运动分析顺序：主动曲柄 -> RPR 导杆组 -> 导杆端点 -> RRP 输出滑块组。
    bark(1, 2, 1, mech.l12_m, 0.0, t, w, e, p, vp, ap)
    rprk(1, 3, 2, 2, 3, 0.0, t, w, e, p, vp, ap)
    bark(3, 4, 2, mech.l34_m, 0.0, t, w, e, p, vp, ap)
    rrpk(1, 4, 6, 5, 4, 5, 6, mech.l45_m, t, w, e, p, vp, ap)

    # 力分析需要构件质心运动：点 7 为导杆质心，点 8 为连杆质心。
    bark(3, 7, 2, 0.5 * mech.l34_m, 0.0, t, w, e, p, vp, ap)
    bark(4, 8, 4, 0.5 * mech.l45_m, 0.0, t, w, e, p, vp, ap)
    return State(p=p, vp=vp, ap=ap, t=t, w=w, e=e)


def compute_motion_rows(cfg: AnalysisConfig) -> list[MotionRow]:
    """按配置步长扫描 0~360 deg，生成运动分析表。"""
    rows: list[MotionRow] = []
    step_count = int(round(360.0 / cfg.mechanism.step_deg))
    for i in range(step_count + 1):
        theta = i * cfg.mechanism.step_deg
        state = solve_state(theta, cfg.mechanism)
        rows.append(MotionRow(i + 1, theta, state.p[5][1], state.vp[5][1], state.ap[5][1]))
    return rows


def compute_cut_window(cfg: AnalysisConfig, mech: MechanismParams) -> tuple[float, float]:
    """确定实际施加工作阻力的 x 坐标区间。

    若配置中给出 cut_x_min_m/cut_x_max_m，则直接使用；
    否则先用很小步长扫描一圈，找出滑块行程极限，再去掉两端空刀距离。
    """
    if cfg.force.cut_x_min_m is not None and cfg.force.cut_x_max_m is not None:
        return cfg.force.cut_x_min_m, cfg.force.cut_x_max_m

    x_min = math.inf
    x_max = -math.inf
    theta = 0.0
    while theta <= 360.0 + 1e-9:
        state = solve_state(theta, mech)
        x = state.p[cfg.force.load_point][1]
        x_min = min(x_min, x)
        x_max = max(x_max, x)
        theta += cfg.force.window_scan_step_deg

    stroke = x_max - x_min
    return x_min + cfg.force.idle_ratio_each_end * stroke, x_max - cfg.force.idle_ratio_each_end * stroke


def compute_force_rows(cfg: AnalysisConfig) -> list[ForceRow]:
    """完成整圈动态静力分析并生成力分析表。"""
    mech = cfg.mechanism
    cut_x_min, cut_x_max = compute_cut_window(cfg, mech)
    model = ForceModel(cfg.force, cut_x_min, cut_x_max)
    rows: list[ForceRow] = []
    step_count = int(round(360.0 / mech.step_deg))
    dr = math.pi / 180.0

    for i in range(step_count + 1):
        theta = i * mech.step_deg
        state = solve_state(theta, mech)
        fr = point_array()
        fk = point_array()

        # 力分析顺序与运动分析相反：先末端 RRP 组，再 RPR 导杆组，最后主动曲柄。
        model.rrpf(4, 10, 5, 8, 5, 0, 5, cfg.force.load_point, 4, 5, state.p, state.vp, state.ap, state.t, state.e, fr)
        model.rprf(3, 2, 7, 2, 4, 0, 0, 2, 3, state.p, state.vp, state.ap, state.t, state.e, fr, fk)
        tb = model.barf(1, 1, 2, 1, state.p, state.ap, state.e, fr)

        # 固定铰链反力大小和方向角。
        fr1 = math.hypot(fr[1][1], fr[1][2])
        bt1 = math.atan2(fr[1][2], fr[1][1]) / dr
        fr3 = math.hypot(fr[3][1], fr[3][2])
        bt3 = math.atan2(fr[3][2], fr[3][1]) / dr

        # 用功率平衡法再计算一次 TB1，用于和静力平衡法 TB 相互校核。
        fe = model.power_load.apply(state.p, state.vp, cfg.force.load_point)
        we2 = (
            -(state.ap[7][1] * state.vp[7][1] + (state.ap[7][2] + 9.81) * state.vp[7][2])
            * model.sm[2]
            - state.e[2] * state.w[2] * model.sj[2]
        )
        we5 = (
            -(state.ap[5][1] * state.vp[5][1] + (state.ap[5][2] + 9.81) * state.vp[5][2])
            * model.sm[5]
            + fe[5][1] * state.vp[5][1]
            + fe[5][2] * state.vp[5][2]
        )
        tb1 = -(we2 + we5) / state.w[1]
        rows.append(ForceRow(i, theta, fr1, bt1, fr3, bt3, tb, tb1))
    return rows
