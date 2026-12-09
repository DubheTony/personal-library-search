"""自实现二叉最小堆及 Top-K 选择。"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Generic, TypeVar

T = TypeVar("T")


class MinHeap(Generic[T]):
    """用列表保存一棵完全二叉树，堆顶总是比较规则排在最前的元素。

    T 是元素类型。Callable[[T, T], bool] 表示 less 接受两个元素并返回
    布尔值；less(a, b) 为真，就让 a 比 b 更靠近堆顶。
    """

    def __init__(self, less: Callable[[T, T], bool]) -> None:
        self._items: list[T] = []
        self._less = less

    def __len__(self) -> int:
        """让 len(堆对象) 返回元素数。"""
        return len(self._items)

    def is_empty(self) -> bool:
        return not self._items

    def peek(self) -> T:
        """查看堆顶，不移除；空堆抛出 IndexError。"""
        if not self._items:
            raise IndexError("查看空堆")
        return self._items[0]

    def push(self, item: T) -> None:
        """先添到列表末尾，再沿父节点向上交换，恢复堆序。"""
        self._items.append(item)
        child = len(self._items) - 1
        while child > 0:
            parent = (child - 1) // 2  # 根下标为 0，父下标由子下标反推。
            if not self._less(self._items[child], self._items[parent]):
                break
            self._items[child], self._items[parent] = (
                self._items[parent],
                self._items[child],
            )
            child = parent

    def pop(self) -> T:
        """移除堆顶，用末尾元素补位，再让它向下恢复堆序。"""
        if not self._items:
            raise IndexError("从空堆取值")
        root = self._items[0]
        last = self._items.pop()
        if self._items:
            self._items[0] = last
            parent = 0
            size = len(self._items)
            while True:
                left = parent * 2 + 1
                right = left + 1
                smallest = parent
                # 先在父节点和存在的两个孩子之间找应排在最前的那个。
                if left < size and self._less(
                    self._items[left], self._items[smallest]
                ):
                    smallest = left
                if right < size and self._less(
                    self._items[right], self._items[smallest]
                ):
                    smallest = right
                if smallest == parent:
                    break
                self._items[parent], self._items[smallest] = (
                    self._items[smallest],
                    self._items[parent],
                )
                parent = smallest
        return root


def select_top_k(
    items: Iterable[T], k: int, better: Callable[[T, T], bool]
) -> list[T]:
    """按 better 保留最好的 k 项；需要展示顺序时由调用方另行排序。

    扫描过程中堆里最多放 k 项。满了之后，只需要拿新项和当前
    最差的一项比较；例如保留 10、7、4 时，新来的 6 只需和 4 比。
    """
    if k <= 0:
        return []

    def is_worse(left: T, right: T) -> bool:
        return better(right, left)

    heap = MinHeap(is_worse)  # 堆顶放当前入选项中最容易被替换的一项。
    for item in items:
        if len(heap) < k:
            heap.push(item)
        elif better(item, heap.peek()):
            heap.pop()
            heap.push(item)
    chosen: list[T] = []
    while not heap.is_empty():
        chosen.append(heap.pop())
    return chosen
