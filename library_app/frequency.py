"""词频计数、堆选 Top-K 与排序算法耗时对比。"""

from __future__ import annotations

from time import perf_counter_ns

# 从当前包的 algorithms.sorting 模块导入后端排序函数。
from .algorithms.sorting import merge_sort, quick_sort
# 从当前包的 models 模块导入本文件用到的文档和结果类型。
from .models import Document, FrequencyReport, WordCount
# 从当前包的 structures.hash_table 模块导入自实现哈希表。
from .structures.hash_table import HashTable
# 从当前包的 structures.heap 模块导入基于最小堆的 Top-K 选择函数。
from .structures.heap import select_top_k


class FrequencyAnalyzer:
    """统计指定文档的正文词频，再分别取 Top-K 和比较全量排序。"""

    def analyze(
        self, documents: list[Document], doc_ids: list[int], k: int
    ) -> FrequencyReport:
        """同一次计数产生三份结果，计时只覆盖快排和归并各自的排序阶段。"""
        if k <= 0:
            raise ValueError("k 必须为正整数")

        counts: HashTable[str, int] = HashTable()
        for doc_id in doc_ids:
            if doc_id < 0 or doc_id >= len(documents):
                raise ValueError(f"无效文档编号：{doc_id}")
            # 每个词项代表一次出现。用分析词而不是检索词，停用词不参与计数。
            for token in documents[doc_id].body_analysis_tokens:
                counts.put(token.word, (counts.get(token.word, 0) or 0) + 1)

        entries = [WordCount(word, count) for word, count in counts.items()]
        top_k = select_top_k(entries, k, self._word_better)
        top_k = merge_sort(top_k, self._word_before)

        # 两个算法从相同的未排序词频开始，避免把已排好的结果交给第二个算法。
        quick_input = list(entries)
        start = perf_counter_ns()
        quick_sorted = quick_sort(quick_input, self._word_before)
        quick_ms = (perf_counter_ns() - start) / 1_000_000

        merge_input = list(entries)
        start = perf_counter_ns()
        merge_sorted = merge_sort(merge_input, self._word_before)
        merge_ms = (perf_counter_ns() - start) / 1_000_000

        return FrequencyReport(
            top_k=top_k,
            quick_sorted=quick_sorted,
            merge_sorted=merge_sorted,
            quick_ms=quick_ms,
            merge_ms=merge_ms,
        )

    @staticmethod  # 不接收 self，只用显式传入的参数。
    def _word_better(left: WordCount, right: WordCount) -> bool:
        if left.count != right.count:
            return left.count > right.count
        return left.word < right.word

    @staticmethod  # 不接收 self，只用显式传入的参数。
    def _word_before(left: WordCount, right: WordCount) -> bool:
        return FrequencyAnalyzer._word_better(left, right)
