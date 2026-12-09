"""自实现栈，供多叉树 DFS 使用。"""

from __future__ import annotations

from typing import Generic, TypeVar

T = TypeVar("T")


class Stack(Generic[T]):
    """后进先出；用列表尾端作栈顶，压栈和出栈都不移动前面的元素。

    Generic[T] 表示同一份实现能存不同类型。目录遍历用 Stack[TreeNode]
    注明此处栈里存的是节点；实际的栈对象由 Stack() 创建。
    """

    def __init__(self) -> None:
        self._items: list[T] = []

    def push(self, item: T) -> None:
        """把一个元素放到栈顶。"""
        self._items.append(item)

    def pop(self) -> T:
        """移除并返回最近压入的元素；空栈没有可返回的元素。"""
        if not self._items:
            raise IndexError("从空栈取值")
        return self._items.pop()

    def is_empty(self) -> bool:
        return not self._items

    def __len__(self) -> int:
        """让 len(栈对象) 返回当前元素数。"""
        return len(self._items)
