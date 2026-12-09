"""在有序序列中执行对半查找。"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import TypeVar

T = TypeVar("T")


def binary_search(
    items: Sequence[T], target: int, key: Callable[[T], int]
) -> int:
    """从按 key 升序排好的 items 中找 target，返回下标，找不到返回 -1。

    key 说明比较哪个字段，例如倒排项的 doc_id。每轮舍弃一半区间，
    查找只需 O(log n) 次比较。
    """
    low = 0
    high = len(items) - 1
    while low <= high:
        # [low, high] 是还可能含有目标的区间，两端都在区间内。
        middle = (low + high) // 2
        value = key(items[middle])
        if value == target:
            return middle
        if value < target:
            low = middle + 1
        else:
            high = middle - 1
    return -1
