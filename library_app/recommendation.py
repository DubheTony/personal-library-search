"""教材范围内的三路文档关联评分与推荐。"""

from __future__ import annotations

from dataclasses import dataclass, replace

# 从当前包的 algorithms.sorting 模块导入后端排序函数。
from .algorithms.sorting import merge_sort
# 从当前包的 models 模块导入本文件用到的文档和结果类型。
from .models import (
    Document,
    RecommendationItem,
    RecommendationView,
    ScoreParts,
    WordCount,
)
# 从当前包的 relation_graph 模块导入文档关系图。
from .relation_graph import RelationGraph
# 从当前包的 structures.hash_table 模块导入自实现哈希表。
from .structures.hash_table import HashTable
# 从当前包的 structures.heap 模块导入基于最小堆的 Top-K 选择函数。
from .structures.heap import select_top_k

_PRESETS = {
    "balanced": (0.3, 0.5, 0.2),
    "structure": (0.6, 0.3, 0.1),
    "content": (0.1, 0.7, 0.2),
}


@dataclass(frozen=True)  # 按字段生成构造方法，记录推荐候选的文档编号及得分；字段不能重新赋值。
class _Candidate:
    doc_id: int
    score: float


class RecommendationEngine:
    """准备正文的词频和关键词，再由所选预设计算推荐分数和关系图。"""

    def __init__(self) -> None:
        self._documents: list[Document] = []
        self._word_to_id: HashTable[str, int] = HashTable()
        self._words: list[str] = []
        self._term_counts: list[list[int]] = []  # [doc_id][word_id] 是某词在某篇正文的次数。
        self._word_totals: list[int] = []
        self._top_word_ids: list[list[int]] = []
        self._graph = RelationGraph()

    def build(self, documents: list[Document]) -> None:
        """第一遍给词编号，第二遍用词编号定位矩阵的列并累加词频。"""
        self._documents = documents
        self._word_to_id = HashTable()
        self._words = []
        for document in documents:
            for token in document.body_analysis_tokens:
                if self._word_to_id.get(token.word, -1) == -1:
                    word_id = len(self._words)
                    self._word_to_id.put(token.word, word_id)
                    self._words.append(token.word)

        vocabulary_size = len(self._words)
        # 每篇文档各建独立的一行，更新某篇的计数不会改到其他文档。
        self._term_counts = [
            [0] * vocabulary_size for _ in range(len(documents))
        ]
        self._word_totals = [0] * len(documents)
        self._top_word_ids = [[] for _ in documents]

        for document in documents:
            vector = self._term_counts[document.doc_id]
            for token in document.body_analysis_tokens:
                word_id = self._word_to_id.get(token.word)
                if word_id is None:
                    continue
                vector[word_id] += 1
            self._word_totals[document.doc_id] = sum(vector)
            self._top_word_ids[document.doc_id] = self._find_top_word_ids(vector)

    def recommend(
        self, doc_id: int, preset: str, limit: int
    ) -> RecommendationView:
        """按预设权重计算推荐；返回指定起点的候选列表和局部关系图。"""
        if doc_id < 0 or doc_id >= len(self._documents):
            raise ValueError(f"无效文档编号：{doc_id}")
        if preset not in _PRESETS:
            raise ValueError(f"未知推荐预设：{preset}")
        if limit <= 0:
            raise ValueError("limit 必须为正整数")

        directory_weight, content_weight, keyword_weight = _PRESETS[preset]
        size = len(self._documents)
        # 推荐列表只显示一个起点，但要给每篇文档建边，所以为所有文档对算分。
        scores = [[0.0] * size for _ in range(size)]
        all_items: list[RecommendationItem] = []
        for source_id in range(size):
            for candidate_id in range(size):
                if source_id == candidate_id:
                    continue
                directory = self._directory_score(source_id, candidate_id)
                content = self._content_score(source_id, candidate_id)
                keywords, shared_ids = self._keyword_score(source_id, candidate_id)
                total = (
                    directory_weight * directory
                    + content_weight * content
                    + keyword_weight * keywords
                )
                scores[source_id][candidate_id] = total
                if source_id == doc_id:
                    shared_words = [self._words[word_id] for word_id in shared_ids]
                    shared_words = merge_sort(shared_words, lambda left, right: left < right)
                    reason = self._reason(directory, content, shared_words)
                    all_items.append(
                        RecommendationItem(
                            doc_id=candidate_id,
                            title=self._documents[candidate_id].title,
                            relative_path=self._documents[candidate_id].relative_path,
                            scores=ScoreParts(directory, content, keywords, total),
                            shared_keywords=shared_words,
                            reason=reason,
                        )
                    )

        top_three: list[list[int]] = [[] for _ in range(size)]  # 图用前三项，和列表的 limit 无关。
        for source_id in range(size):
            candidates = [
                _Candidate(target_id, scores[source_id][target_id])
                for target_id in range(size)
                if target_id != source_id
            ]
            selected = select_top_k(candidates, 3, self._candidate_better)
            selected = merge_sort(selected, self._candidate_before)
            top_three[source_id] = [item.doc_id for item in selected]

        self._graph.build(self._documents, scores, top_three)
        items = select_top_k(all_items, limit, self._item_better)
        items = merge_sort(items, self._item_before)
        clusters = self._graph.cluster_map()
        center_cluster = clusters.get(doc_id)
        # replace 返回新结果对象，把关联链和资料簇补进去；原候选对象不变。
        enriched = [
            replace(
                item,
                paths=self._graph.paths(doc_id, item.doc_id),
                cluster_id=clusters.get(item.doc_id),
                same_cluster=clusters.get(item.doc_id) == center_cluster,
            )
            for item in items
        ]
        return RecommendationView(
            items=enriched,
            graph=self._graph.extract(doc_id),
            cluster_sizes=self._graph.cluster_sizes(),
            center_cluster_id=center_cluster,
        )

    def _find_top_word_ids(self, vector: list[int]) -> list[int]:
        """按出现次数取至多十个词，再按词编号排序，供双指针求交。"""
        entries = [
            WordCount(self._words[word_id], count)
            for word_id, count in enumerate(vector)
            if count > 0
        ]
        top = select_top_k(entries, 10, self._word_better)
        ids: list[int] = []
        for entry in top:
            word_id = self._word_to_id.get(entry.word)
            if word_id is not None:
                ids.append(word_id)
        return merge_sort(ids, lambda left, right: left < right)

    def _directory_score(self, left_id: int, right_id: int) -> float:
        """按同一直接目录、同一一级目录、其余三个档位给结构分。"""
        left_folder = self._documents[left_id].relative_path.rpartition("/")[0]
        right_folder = self._documents[right_id].relative_path.rpartition("/")[0]
        if left_folder == right_folder:
            return 1.0
        left_parts = left_folder.split("/") if left_folder else []
        right_parts = right_folder.split("/") if right_folder else []
        if left_parts and right_parts and left_parts[0] == right_parts[0]:
            return 0.6
        return 0.1

    def _content_score(self, left_id: int, right_id: int) -> float:
        """对每个词取两篇中的较小次数，重合总数乘 2 后除以两篇的词项总数。"""
        denominator = self._word_totals[left_id] + self._word_totals[right_id]
        if denominator == 0:
            return 0.0
        left = self._term_counts[left_id]
        right = self._term_counts[right_id]
        overlap = 0
        for word_id in range(len(self._words)):
            overlap += min(left[word_id], right[word_id])
        return 2.0 * overlap / denominator

    def _keyword_score(self, left_id: int, right_id: int) -> tuple[float, list[int]]:
        """求两份有序关键词编号的交集；即使关键词不足十个，也固定除以十。"""
        left = self._top_word_ids[left_id]
        right = self._top_word_ids[right_id]
        common: list[int] = []
        left_index = 0
        right_index = 0
        while left_index < len(left) and right_index < len(right):
            if left[left_index] == right[right_index]:
                common.append(left[left_index])
                left_index += 1
                right_index += 1
            elif left[left_index] < right[right_index]:
                left_index += 1
            else:
                right_index += 1
        return len(common) / 10.0, common

    @staticmethod  # 不接收 self，只用显式传入的参数。
    def _reason(directory: float, content: float, shared_words: list[str]) -> str:
        if directory == 1.0:
            directory_text = "同一直接父目录"
        elif directory == 0.6:
            directory_text = "同属一个一级目录"
        else:
            directory_text = "不属同一一级目录"
        shared_text = "、".join(shared_words) if shared_words else "无共同高频词"
        return f"{directory_text}；正文词频重合度 {content:.2f}；共同高频词：{shared_text}"

    @staticmethod  # 不接收 self，只用显式传入的参数。
    def _word_better(left: WordCount, right: WordCount) -> bool:
        if left.count != right.count:
            return left.count > right.count
        return left.word < right.word

    @classmethod  # 第一个参数 cls 是调用该方法的类。
    def _candidate_better(cls, left: _Candidate, right: _Candidate) -> bool:
        if left.score != right.score:
            return left.score > right.score
        return left.doc_id < right.doc_id

    @classmethod  # 第一个参数 cls 是调用该方法的类。
    def _candidate_before(cls, left: _Candidate, right: _Candidate) -> bool:
        return cls._candidate_better(left, right)

    @staticmethod  # 不接收 self，只用显式传入的参数。
    def _item_better(left: RecommendationItem, right: RecommendationItem) -> bool:
        if left.scores.total != right.scores.total:
            return left.scores.total > right.scores.total
        return left.doc_id < right.doc_id

    @classmethod  # 第一个参数 cls 是调用该方法的类。
    def _item_before(cls, left: RecommendationItem, right: RecommendationItem) -> bool:
        return cls._item_better(left, right)
