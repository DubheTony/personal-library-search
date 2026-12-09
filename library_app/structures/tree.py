"""资料库目录树：一个目录节点可以包含多个子目录或文档。"""

from __future__ import annotations  # TreeNode 的类型标注可以引用尚在定义的 TreeNode。

from dataclasses import dataclass, field
from typing import Iterator

from .stack import Stack  # “.” 指当前包，从同包的 stack 模块导入 Stack 类。


@dataclass  # 由下面的字段生成构造方法，不必逐个写 self.name = name 之类的赋值。
class TreeNode:
    """保存一个目录或文档的名字、相对路径及父子关系。"""

    name: str
    relative_path: str
    kind: str  # "folder" 是目录，"document" 是文档。
    doc_id: int | None = None  # 只有成功读入的文档节点有编号。
    parent: TreeNode | None = None  # 根节点没有父节点。
    children: list[TreeNode] = field(default_factory=list)  # 每个节点各有一份子节点列表。

    def add_child(self, child: TreeNode) -> None:
        """把 child 挂到当前节点下，并让 child 的父节点指向当前节点。"""
        child.parent = self
        self.children.append(child)

    def depth_first(self) -> Iterator[TreeNode]:
        """用栈作前序 DFS：先访问当前节点，再按原顺序遍历各棵子树。"""
        stack: Stack[TreeNode] = Stack()
        stack.push(self)
        while not stack.is_empty():
            node = stack.pop()
            # yield 一次交出一个节点，调用者继续取值时再往下遍历。
            yield node
            # 栈后进先出。子节点若为 A、B，先压 B 再压 A，才会先访问 A。
            for child in reversed(node.children):
                stack.push(child)
