from __future__ import annotations

"""
杆组计算通用工具。

Python 没有 C 语言中的 .h 头文件，这里用独立模块承担“头文件/子程序库”的作用。
主程序和各杆组模块统一从这里取得数组规模和 1 基下标数组创建函数。
"""


# 沿用原 C 程序的编号习惯：点号、构件号都按 1 基下标使用。
POINT_COUNT = 20
LINK_COUNT = 10


def point_array() -> list[list[float]]:
    """创建点数组：arr[i][1] 为 x 坐标，arr[i][2] 为 y 坐标。"""
    return [[0.0, 0.0, 0.0] for _ in range(POINT_COUNT + 1)]


def link_array() -> list[float]:
    """创建构件数组：t/w/e/sm/sj 等均按构件号 1 基下标访问。"""
    return [0.0 for _ in range(LINK_COUNT + 1)]
