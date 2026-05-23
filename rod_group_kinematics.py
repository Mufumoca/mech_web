from __future__ import annotations

"""
杆组运动分析子程序。

本文件相当于 Python 版的 SUBK.C“头文件/子程序库”，主程序通过 import 调用：

- bark：BAR 单杆组运动分析；
- rprk：RPR 杆组运动分析；
- rrpk：RRP 杆组运动分析。
"""

import math


def bark(
    n1: int,
    n2: int,
    k: int,
    r1: float,
    gam: float,
    t: list[float],
    w: list[float],
    e: list[float],
    p: list[list[float]],
    vp: list[list[float]],
    ap: list[list[float]],
) -> None:
    """BAR 杆组运动分析。

    已知基点 n1、构件 k 的角位移/速度/加速度和杆长 r1，
    求杆端点 n2 的位置、速度、加速度。对应原 SUBK.C 中的 bark()。
    """
    rx2 = r1 * math.cos(t[k] + gam)
    ry2 = r1 * math.sin(t[k] + gam)
    p[n2][1] = p[n1][1] + rx2
    p[n2][2] = p[n1][2] + ry2
    vp[n2][1] = vp[n1][1] - ry2 * w[k]
    vp[n2][2] = vp[n1][2] + rx2 * w[k]
    ap[n2][1] = ap[n1][1] - ry2 * e[k] - rx2 * w[k] * w[k]
    ap[n2][2] = ap[n1][2] + rx2 * e[k] - ry2 * w[k] * w[k]


def rprk(
    m: int,
    n1: int,
    n2: int,
    k1: int,
    k2: int,
    r1: float,
    t: list[float],
    w: list[float],
    e: list[float],
    p: list[list[float]],
    vp: list[list[float]],
    ap: list[list[float]],
) -> tuple[float, float, float]:
    """RPR 杆组运动分析。

    已知两端转动副点 n1、n2 和偏距 r1，求导杆角度、角速度、
    角加速度以及移动副相对位移/速度/加速度。
    """
    dx21 = p[n2][1] - p[n1][1]
    dy21 = p[n2][2] - p[n1][2]
    test = dx21 * dx21 + dy21 * dy21 - r1 * r1
    if test < 0:
        raise ValueError("RPR rod group cannot be assembled.")

    r2 = math.sqrt(test)
    phi = math.atan2(dy21, dx21)
    alpha = math.atan(r1 / r2)
    t[k1] = phi + alpha if m > 0 else phi - alpha
    t[k2] = t[k1]

    ct = math.cos(t[k1])
    st = math.sin(t[k1])
    q = dx21 * ct + dy21 * st
    vx21 = vp[n2][1] - vp[n1][1]
    vy21 = vp[n2][2] - vp[n1][2]
    w[k1] = (vy21 * ct - vx21 * st) / q
    w[k2] = w[k1]
    vr2 = (vy21 * dy21 + vx21 * dx21) / q
    ea = ap[n2][1] - ap[n1][1] + w[k1] * w[k1] * dx21 + 2.0 * w[k1] * vr2 * st
    fa = ap[n2][2] - ap[n1][2] + w[k1] * w[k1] * dy21 - 2.0 * w[k1] * vr2 * ct
    e[k1] = -(ea * st - fa * ct) / q
    e[k2] = e[k1]
    ar2 = (ea * dx21 + fa * dy21) / q
    return r2, vr2, ar2


def rrpk(
    m: int,
    n1: int,
    n2: int,
    n3: int,
    k1: int,
    k2: int,
    k3: int,
    r1: float,
    t: list[float],
    w: list[float],
    e: list[float],
    p: list[list[float]],
    vp: list[list[float]],
    ap: list[list[float]],
) -> tuple[float, float, float]:
    """RRP 杆组运动分析。

    本机构中用于“导杆端点 4 - 连杆 - 水平滑块点 5”的求解。
    已知点 4、水平导轨参考点 6 和连杆长度，求输出滑块点 5。
    """
    t[k2] = t[k3]
    dx12 = p[n1][1] - p[n2][1]
    dy12 = p[n1][2] - p[n2][2]
    ssq = dx12 * dx12 + dy12 * dy12
    phi = math.atan2(dy12, dx12)
    ep = math.sqrt(ssq) * math.cos(phi - t[k3])
    u = math.sqrt(ssq) * math.sin(phi - t[k3])
    if (r1 - abs(u)) < 0:
        raise ValueError("RRP rod group cannot be assembled.")

    fp = math.sqrt(r1 * r1 - u * u)
    r2 = ep + fp if m > 0 else ep - fp
    cb = math.cos(t[k3])
    sb = math.sin(t[k3])
    p[n3][1] = p[n2][1] + r2 * cb
    p[n3][2] = p[n2][2] + r2 * sb

    dx31 = p[n3][1] - p[n1][1]
    dy31 = p[n3][2] - p[n1][2]
    dx32 = p[n3][1] - p[n2][1]
    dy32 = p[n3][2] - p[n2][2]
    t[k1] = math.atan2(dy31, dx31)
    ct = math.cos(t[k1])
    st = math.sin(t[k1])
    q = dy31 * sb + dx31 * cb
    ev = vp[n2][1] - vp[n1][1] - r2 * w[k3] * sb
    fv = vp[n2][2] - vp[n1][2] + r2 * w[k3] * cb
    w[k1] = (-ev * sb + fv * cb) / q
    vr2 = -(ev * dx31 + fv * dy31) / q
    vp[n3][1] = vp[n1][1] - r1 * w[k1] * st
    vp[n3][2] = vp[n1][2] + r1 * w[k1] * ct

    ea = ap[n2][1] - ap[n1][1] + w[k1] * w[k1] * dx31 - w[k3] * w[k3] * r2 * cb
    ea = ea - 2.0 * w[k3] * vr2 * sb - e[k3] * dy32
    fa = ap[n2][2] - ap[n1][2] + w[k1] * w[k1] * dy31 - w[k3] * w[k3] * r2 * sb
    fa = fa + 2.0 * w[k3] * vr2 * cb - e[k3] * dx32
    e[k1] = (-ea * sb + fa * cb) / q
    ar2 = -(ea * dx31 + fa * dy31) / q
    ap[n3][1] = ap[n1][1] - r1 * w[k1] * w[k1] * ct - r1 * e[k1] * st
    ap[n3][2] = ap[n1][2] - r1 * w[k1] * w[k1] * st + r1 * e[k1] * ct
    w[k2] = w[k3]
    e[k2] = e[k3]
    return r2, vr2, ar2
