from __future__ import annotations

"""
杆组动态静力分析子程序。

本文件相当于 Python 版的 SUBF.C“头文件/子程序库”，主程序通过 import 调用：

- ExternalLoad：工作阻力子程序；
- ForceModel.fiti：惯性力/惯性力矩计算；
- ForceModel.rrpf：RRP 杆组动态静力分析；
- ForceModel.rprf：RPR 杆组动态静力分析；
- ForceModel.barf：主动曲柄单杆动态静力分析。
"""

import math
from typing import Any

from rod_group_common import link_array, point_array


class ExternalLoad:
    """工作阻力子程序。

    对应原 C 程序中的 extf()。只有当滑块处于工作行程方向且位于
    去除两端空刀距离后的切削区间内，才对 load_point 施加 -Qmax。
    """

    def __init__(self, force: Any, cut_x_min: float, cut_x_max: float) -> None:
        self.force = force
        self.cut_x_min = cut_x_min
        self.cut_x_max = cut_x_max
        self.fe = point_array()

    def apply(self, p: list[list[float]], vp: list[list[float]], nexf: int) -> list[list[float]]:
        """计算并返回当前外力数组 fe。"""
        self.fe[nexf][2] = 0.0
        vx = vp[nexf][1]
        moving_work = vx > 0.0 if self.force.load_when_vx_positive else vx < 0.0
        in_window = self.cut_x_min <= p[nexf][1] <= self.cut_x_max

        if moving_work and in_window:
            self.fe[nexf][1] = -abs(self.force.qmax_n)
        elif self.force.clear_load_when_outside or not moving_work:
            self.fe[nexf][1] = 0.0
        return self.fe


class ForceModel:
    """动态静力分析模型。

    该类集中保存构件质量、转动惯量和工作阻力模型，并移植了
    SUBF.C 中本机构实际调用的 fiti、rrpf、rprf、barf。
    """

    def __init__(self, force: Any, cut_x_min: float, cut_x_max: float) -> None:
        self.force = force
        self.sm = link_array()
        self.sj = link_array()
        # 构件质量/转动惯量编号保持与原 C 程序一致：构件 2 为导杆，构件 5 为输出滑块。
        self.sm[2] = force.guide_link_mass_kg
        self.sm[5] = force.slider_mass_kg
        self.sj[2] = force.guide_link_inertia_kg_m2
        self.rrpf_load = ExternalLoad(force, cut_x_min, cut_x_max)
        self.rprf_load = ExternalLoad(force, cut_x_min, cut_x_max)
        self.power_load = ExternalLoad(force, cut_x_min, cut_x_max)

    def fiti(
        self,
        ns1: int,
        ns2: int,
        k1: int,
        k2: int,
        ap: list[list[float]],
        e: list[float],
        fi: list[list[float]],
        ti: list[float],
    ) -> None:
        """计算构件惯性力 fi 和惯性力矩 ti。"""
        if not (ns1 == 0 or k1 == 0):
            fi[ns1][1] = -self.sm[k1] * ap[ns1][1]
            fi[ns1][2] = -self.sm[k1] * (ap[ns1][2] + 9.81)
            ti[k1] = -self.sj[k1] * e[k1]
        if not (ns2 == 0 or k2 == 0):
            fi[ns2][1] = -self.sm[k2] * ap[ns2][1]
            fi[ns2][2] = -self.sm[k2] * (ap[ns2][2] + 9.81)
            ti[k2] = -self.sj[k2] * e[k2]

    def rrpf(
        self,
        n1: int,
        n2: int,
        n3: int,
        ns1: int,
        ns2: int,
        nn1: int,
        nn2: int,
        nexf: int,
        k1: int,
        k2: int,
        p: list[list[float]],
        vp: list[list[float]],
        ap: list[list[float]],
        t: list[float],
        e: list[float],
        fr: list[list[float]],
    ) -> None:
        """RRP 杆组动态静力分析。

        本机构中先从末端输出滑块/连杆组开始反推运动副反力。
        """
        fi = point_array()
        ti = link_array()
        f = point_array()
        fk = point_array()
        pk = point_array()
        self.fiti(ns1, ns2, k1, k2, ap, e, fi, ti)
        fe = self.rrpf_load.apply(p, vp, nexf) if nexf != 0 else point_array()

        # 已知相邻杆组作用力在当前杆组上取反。
        f[nn1][1] = -fr[nn1][1]
        f[nn1][2] = -fr[nn1][2]
        f[nn2][1] = -fr[nn2][1]
        f[nn2][2] = -fr[nn2][2]
        if nexf == nn1:
            f[nn1][1] = fe[nexf][1]
            f[nn1][2] = fe[nexf][2]
        if nexf == nn2:
            f[nn2][1] = fe[nexf][1]
            f[nn2][2] = fe[nexf][2]

        # 以下为由力平衡和力矩平衡整理出的线性方程。
        p13x = p[n1][1] - p[n3][1]
        p13y = p[n1][2] - p[n3][2]
        ps13x = p[ns1][1] - p[n3][1]
        ps13y = p[ns1][2] - p[n3][2]
        pn13x = p[nn1][1] - p[n3][1]
        pn13y = p[nn1][2] - p[n3][2]
        si1 = (fi[ns1][1] + f[nn1][1] + fi[ns2][1] + f[nn2][1]) * math.cos(t[k2])
        si2 = (fi[ns1][2] + f[nn1][2] + fi[ns2][2] + f[nn2][2]) * math.sin(t[k2])
        sgm1 = -(si1 + si2)
        fim13 = ps13x * fi[ns1][2] - ps13y * fi[ns1][1]
        fnm13 = pn13x * f[nn1][2] - pn13y * f[nn1][1]
        sgm2 = -(fim13 + fnm13 + ti[k1])
        ff = p13x * math.cos(t[k2]) + p13y * math.sin(t[k2])
        cc = sgm1 * p13x - sgm2 * math.sin(t[k2])
        dd = sgm1 * p13y + sgm2 * math.cos(t[k2])
        fr[n1][1] = cc / ff
        fr[n1][2] = dd / ff
        fr[n3][1] = fi[ns1][1] + fr[n1][1] + f[nn1][1]
        fr[n3][2] = fi[ns1][2] + fr[n1][2] + f[nn1][2]
        fk[k2][1] = -(fi[ns2][1] + fr[n3][1] + f[nn2][1])
        fk[k2][2] = -(fi[ns2][2] + fr[n3][2] + f[nn2][2])

        ps23x = p[ns2][1] - p[n3][1]
        ps23y = p[ns2][2] - p[n3][2]
        pn23x = p[nn2][1] - p[n3][1]
        pn23y = p[nn2][2] - p[n3][2]
        fim23 = ps23x * fi[ns2][2] - ps23y * fi[ns2][1]
        fnm23 = pn23x * f[nn2][2] - pn23y * f[nn2][1]
        aa = -(fim23 + fnm23 + ti[k2])
        if abs(math.cos(t[k2])) < 1e-12:
            pk[k2][1] = p[n3][1]
            pk[k2][2] = -aa / fk[k2][1]
        else:
            pk3x = aa / (fk[k2][2] - fk[k2][1] * math.sin(t[k2]) / math.cos(t[k2]))
            pk3y = pk3x * math.sin(t[k2]) / math.cos(t[k2])
            pk[k2][1] = pk3x + p[n3][1]
            pk[k2][2] = pk3y + p[n3][2]
        # 移动副反力写入 fr[n2]，其作用点坐标写回 p[n2]，沿用 SUBF.C 的处理。
        fr[n2][1] = fk[k2][1]
        fr[n2][2] = fk[k2][2]
        p[n2][1] = pk[k2][1]
        p[n2][2] = pk[k2][2]

    def rprf(
        self,
        n1: int,
        n2: int,
        ns1: int,
        ns2: int,
        nn1: int,
        nn2: int,
        nexf: int,
        k1: int,
        k2: int,
        p: list[list[float]],
        vp: list[list[float]],
        ap: list[list[float]],
        t: list[float],
        e: list[float],
        fr: list[list[float]],
        fk: list[list[float]],
    ) -> None:
        """RPR 杆组动态静力分析。

        用 RRP 杆组传来的反力，继续求导杆与机架固定铰点处的反力。
        """
        fi = point_array()
        ti = link_array()
        f = point_array()
        self.fiti(ns1, ns2, k1, k2, ap, e, fi, ti)
        fe = self.rprf_load.apply(p, vp, nexf) if nexf != 0 else point_array()

        f[nn1][1] = -fr[nn1][1]
        f[nn1][2] = -fr[nn1][2]
        f[nn2][1] = -fr[nn2][1]
        f[nn2][2] = -fr[nn2][2]
        if nexf == nn1:
            f[nn1][1] = fe[nexf][1]
            f[nn1][2] = fe[nexf][2]
        if nexf == nn2:
            f[nn2][1] = fe[nexf][1]
            f[nn2][2] = fe[nexf][2]

        # 由导杆组受力平衡和力矩平衡求解未知运动副反力。
        p21x = p[n2][1] - p[n1][1]
        p21y = p[n2][2] - p[n1][2]
        ps21x = p[ns2][1] - p[n1][1]
        ps21y = p[ns2][2] - p[n1][2]
        pn21x = p[nn2][1] - p[n1][1]
        pn21y = p[nn2][2] - p[n1][2]
        ps11x = p[ns1][1] - p[n1][1]
        ps11y = p[ns1][2] - p[n1][2]
        pn11x = p[nn1][1] - p[n1][1]
        pn11y = p[nn1][2] - p[n1][2]
        si21 = ps21x * fi[ns2][2] - ps21y * fi[ns2][1]
        si22 = pn21x * f[nn2][2] - pn21y * f[nn2][1] + ti[k2]
        si11 = ps11x * fi[ns1][2] - ps11y * fi[ns1][1]
        si12 = pn11x * f[nn1][2] - pn11y * f[nn1][1] + ti[k1]
        aa = fi[ns2][1] + f[nn2][1]
        bb = fi[ns2][2] + f[nn2][2]
        sgm1 = -(aa * math.cos(t[k1]) + bb * math.sin(t[k1]))
        sgm2 = -(si11 + si12 + si21 + si22)
        ff = p21x * math.cos(t[k1]) + p21y * math.sin(t[k1])
        cc = p21x * sgm1 - sgm2 * math.sin(t[k1])
        dd = p21y * sgm1 + sgm2 * math.cos(t[k1])
        fr[n2][1] = cc / ff
        fr[n2][2] = dd / ff
        fr[n1][1] = -(fi[ns1][1] + f[nn1][1] + aa + fr[n2][1])
        fr[n1][2] = -(fi[ns1][2] + f[nn1][2] + bb + fr[n2][2])
        fk[k2][1] = -(fi[ns2][1] + f[nn2][1] + fr[n2][1])
        fk[k2][2] = -(fi[ns2][2] + f[nn2][2] + fr[n2][2])

    def barf(
        self,
        n1: int,
        ns1: int,
        nn1: int,
        k1: int,
        p: list[list[float]],
        ap: list[list[float]],
        e: list[float],
        fr: list[list[float]],
    ) -> float:
        """主动曲柄单杆动态静力分析，返回加在主动件上的平衡力矩 TB。"""
        fi = point_array()
        ti = link_array()
        f = point_array()
        self.fiti(ns1, 0, k1, 0, ap, e, fi, ti)
        f[nn1][1] = -fr[nn1][1]
        f[nn1][2] = -fr[nn1][2]
        ps11x = p[ns1][1] - p[n1][1]
        ps11y = p[ns1][2] - p[n1][2]
        pn11x = p[nn1][1] - p[n1][1]
        pn11y = p[nn1][2] - p[n1][2]
        fim1 = ps11x * fi[ns1][2] - ps11y * fi[ns1][1]
        fnm1 = pn11x * f[nn1][2] - pn11y * f[nn1][1]
        tb = -(fim1 + fnm1 + ti[k1])
        fr[n1][1] = -(fi[ns1][1] + f[nn1][1])
        fr[n1][2] = -(fi[ns1][2] + f[nn1][2])
        return tb
