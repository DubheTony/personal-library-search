"""不用内置排序函数的快速排序和稳定归并排序。"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import TypeVar

T = TypeVar("T")
Before = Callable[[T, T], bool]


def quick_sort(items: Sequence[T], before: Before[T]) -> list[T]:
    """用三路快速排序返回新列表，不改传入的序列。

    before(a, b) 为真表示 a 应排在 b 前面。例如词频采用次数降序，
    同次数时按词的字典序升序；排序算法不需要知道元素是哪种业务对象。
    """
    result = list(items)
    if len(result) < 2:
        return result

    # 用列表当区间栈，保存待处理的闭区间，不依赖 Python 递归调用。
    ranges = [(0, len(result) - 1)]
    while ranges:
        low, high = ranges.pop()
        if low >= high:
            continue

        pivot = result[(low + high) // 2]
        less_end = low
        current = low
        greater_start = high
        # less_end 左边排在枢轴前，greater_start 右边排在枢轴后；
        # 中间的 [less_end, current) 与枢轴等价，[current, greater_start] 尚未判断。
        while current <= greater_start:
            if before(result[current], pivot):
                result[less_end], result[current] = result[current], result[less_end]
                less_end += 1
                current += 1
            elif before(pivot, result[current]):
                result[current], result[greater_start] = result[greater_start], result[current]
                # 从右端换来的元素未分类，所以不移动 current。
                greater_start -= 1
            else:
                current += 1

        # 与枢轴等价的中段已经就位，只继续处理两侧。
        left = (low, less_end - 1)
        right = (greater_start + 1, high)
        # 较长的区间先压栈，较短的下一轮先处理，以控制区间栈的增长。
        if left[1] - left[0] > right[1] - right[0]:
            ranges.append(left)
            ranges.append(right)
        else:
            ranges.append(right)
            ranges.append(left)

    return result


def merge_sort(items: Sequence[T], before: Before[T]) -> list[T]:
    """从长度为 1 的有序段开始，逐轮两两归并，返回稳定排序的新列表。"""
    result = list(items)
    size = len(result)
    if size < 2:
        return result

    buffer = list(result)
    width = 1
    while width < size:
        start = 0
        while start < size:
            # 两段的范围是 [start, middle) 和 [middle, end)，末段可能不足 width。
            middle = min(start + width, size)
            end = min(start + width * 2, size)
            left = start
            right = middle
            output = start

            while left < middle and right < end:
                if before(result[right], result[left]):
                    buffer[output] = result[right]
                    right += 1
                else:
                    # 比较相等时先取左段，保持相同排序键的原始先后顺序。
                    buffer[output] = result[left]
                    left += 1
                output += 1

            while left < middle:
                buffer[output] = result[left]
                left += 1
                output += 1
            while right < end:
                buffer[output] = result[right]
                right += 1
                output += 1
            start = end

        result, buffer = buffer, result  # 下一轮读本轮结果，原列表副本作缓冲区复用。
        width *= 2

    return result
