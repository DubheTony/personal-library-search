"""自实现的链式哈希表。"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Generic, TypeVar, cast

K = TypeVar("K", bound=str)
V = TypeVar("V")
_MISSING = object()


class HashTable(Generic[K, V]):
    """字符串作键；外层列表存桶，桶内列表存落入同一桶的 (键, 值)。

    这是分离链接法：哈希冲突的记录并存在同一个桶里。调用者可以把值
    用作计数、倒排项列表或词编号，表本身不需要知道值的用途。
    """

    def __init__(self, initial_capacity: int = 8) -> None:
        if initial_capacity < 2:
            raise ValueError("initial_capacity 至少为 2")
        self._buckets: list[list[tuple[K, V]]] = [
            [] for _ in range(initial_capacity)
        ]
        self._size = 0  # 已存的键数，不是桶数。

    def __len__(self) -> int:
        return self._size

    def _hash_value(self, key: K) -> int:
        """逐个合入字符的码位，把中间结果限制在 32 位无符号整数范围内。"""
        value = 0
        for character in key:
            value = (value * 31 + ord(character)) & 0xFFFFFFFF
        return value

    def _bucket_index(self, key: K) -> int:
        # 除留余数法：用桶数取模，把哈希值映射到合法的桶下标。
        return self._hash_value(key) % len(self._buckets)

    def get(self, key: K, default: V | None = None) -> V | None:
        """只在该键所在桶内查找，没找到就返回 default。"""
        for stored_key, value in self._buckets[self._bucket_index(key)]:
            if stored_key == key:
                return value
        return default

    def put(self, key: K, value: V) -> V | None:
        """更新已有键并返回旧值，或放入新键并返回 None。"""
        bucket = self._buckets[self._bucket_index(key)]
        for index, (stored_key, old_value) in enumerate(bucket):
            if stored_key == key:
                bucket[index] = (key, value)
                return old_value
        bucket.append((key, value))
        self._size += 1
        # 装载率超过 0.75 时增加桶数，减少每个桶要扫描的记录。
        if self._size / len(self._buckets) > 0.75:
            self._resize(len(self._buckets) * 2)
        return None

    def get_or_insert(self, key: K, factory: Callable[[], V]) -> V:
        """有键就用已存值，只有缺键才调用 factory 创建值。"""
        # 用独立标记区分“缺键”和“已经存了 None”；cast 只告诉类型检查器预期类型。
        existing = self.get(key, cast(V, _MISSING))
        if existing is not _MISSING:
            return cast(V, existing)
        value = factory()
        self.put(key, value)
        return value

    def items(self) -> Iterator[tuple[K, V]]:
        """按桶遍历当前的键值对；调用者需要排序时再自行排序。"""
        for bucket in self._buckets:
            for key, value in bucket:
                yield key, value

    def _resize(self, capacity: int) -> None:
        """桶数变了，按新桶数重新定位每个旧键。"""
        old_items = list(self.items())
        self._buckets = [[] for _ in range(capacity)]
        self._size = 0
        for key, value in old_items:
            bucket = self._buckets[self._bucket_index(key)]
            bucket.append((key, value))
            self._size += 1
