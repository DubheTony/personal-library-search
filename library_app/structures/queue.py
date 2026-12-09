"""用列表和队头下标实现的先进先出队列，供两跳关系图的 BFS 使用。"""

from __future__ import annotations

from typing import Generic, TypeVar

T = TypeVar("T")


class Queue(Generic[T]):
    """有效区间从 _head 到列表末尾，_head 之前的槽位已经出队。"""

    def __init__(self) -> None:
        self._items: list[T | None] = []
        self._head = 0

    def enqueue(self, item: T) -> None:
        """从队尾加入元素。"""
        self._items.append(item)

    def dequeue(self) -> T:
        """取出最早入队的元素；空队列抛出 IndexError。"""
        if self.is_empty():
            raise IndexError("从空队列取值")
        item = self._items[self._head]
        # 清掉队列对该对象的引用，再移动队头，避免每次出队都搬动其余元素。
        self._items[self._head] = None
        self._head += 1
        # 已消费至少 32 个槽位且达到列表的一半时，才一次性丢掉空前缀。
        if self._head >= 32 and self._head * 2 >= len(self._items):
            self._items = self._items[self._head :]
            self._head = 0
        return item  # type: ignore[return-value]

    def is_empty(self) -> bool:
        return self._head >= len(self._items)

    def __len__(self) -> int:
        """只数还未出队的元素，不把前面空出的槽位算进去。"""
        return len(self._items) - self._head
