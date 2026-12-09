"""基于自实现哈希表的有序倒排索引。"""

from __future__ import annotations

from dataclasses import dataclass, field

# 从当前包的 algorithms.searching 模块导入二分查找。
from .algorithms.searching import binary_search
# 从当前包的 algorithms.sorting 模块导入后端排序函数。
from .algorithms.sorting import merge_sort
# 从当前包的 models 模块导入本文件用到的文档和结果类型。
from .models import Document, SearchHit, SearchResult, Span, Token
# 从当前包的 structures.hash_table 模块导入自实现哈希表。
from .structures.hash_table import HashTable
# 从当前包的 tokenizer 模块导入分词器。
from .tokenizer import Tokenizer


@dataclass  # 按字段生成构造方法，记录一个词在一篇文档的命中位置。
class Posting:
    """一个词在一篇文档中的倒排项；标题与正文各存自己的命中区间。"""

    doc_id: int
    title_spans: list[Span] = field(default_factory=list)
    body_spans: list[Span] = field(default_factory=list)


class SearchEngine:
    """单词查询用倒排索引，短语查询检查连续词序列。"""

    def __init__(self) -> None:
        # 词作键；对应的倒排列表按文档编号递增，同一篇只有一条记录。
        self._index: HashTable[str, list[Posting]] = HashTable()
        self._documents: list[Document] = []

    def build(self, documents: list[Document]) -> None:
        """按资料库提供的 doc_id 升序遍历文档，使追加后的倒排列表保持有序。"""
        self._documents = documents
        self._index = HashTable()
        for document in documents:
            self._add_tokens(document, document.title_tokens, "title")
            self._add_tokens(document, document.body_tokens, "body")

    def search(
        self, query: str, tokenizer: Tokenizer, mode: str = "word"
    ) -> list[SearchResult]:
        """单词模式要求文档含全部查询词；短语模式还要求词按顺序相邻。"""
        if mode == "phrase":
            return self._search_phrase(query, tokenizer)

        words: list[str] = []
        for token in tokenizer.tokenize(query, keep_stopwords=True):
            if token.word not in words:
                words.append(token.word)
        if not words:
            return []

        posting_lists: list[list[Posting]] = []
        for word in words:
            postings = self._index.get(word)
            if not postings:
                return []
            posting_lists.append(postings)

        # 先对文档编号求交集，确定哪些文档同时包含所有查询词。
        common_ids = [posting.doc_id for posting in posting_lists[0]]
        for postings in posting_lists[1:]:
            common_ids = self._intersect_ids(common_ids, postings)
            if not common_ids:
                return []

        results: list[SearchResult] = []
        for doc_id in common_ids:
            hits: list[SearchHit] = []
            has_all_postings = True
            for word, postings in zip(words, posting_lists):
                # 交集只含文档编号。二分定位该文档的条目，再取词的具体位置。
                index = binary_search(postings, doc_id, lambda item: item.doc_id)
                if index < 0:
                    has_all_postings = False
                    break
                posting = postings[index]
                hits.extend(
                    SearchHit(word, "title", span) for span in posting.title_spans
                )
                hits.extend(
                    SearchHit(word, "body", span) for span in posting.body_spans
                )
            if not has_all_postings:
                continue
            hits = merge_sort(hits, self._hit_before)
            document = self._documents[doc_id]
            snippet, snippet_spans = self._make_snippet(document, hits)
            results.append(
                SearchResult(
                    doc_id=doc_id,
                    title=document.title,
                    relative_path=document.relative_path,
                    match_count=len(hits),
                    hits=hits,
                    snippet=snippet,
                    snippet_spans=snippet_spans,
                )
            )
        return results

    def _search_phrase(
        self, query: str, tokenizer: Tokenizer
    ) -> list[SearchResult]:
        """逐篇检查标题、正文；短语里的词必须在分词结果中按顺序相邻。"""
        query_tokens = [
            token.word
            for token in tokenizer.tokenize(query, keep_stopwords=True)
        ]
        if not query_tokens:
            return []
        results: list[SearchResult] = []
        for document in self._documents:
            title_tokens = tokenizer.tokenize(document.title, keep_stopwords=True)
            body_tokens = tokenizer.tokenize(document.body, keep_stopwords=True)
            hits = self._phrase_hits(
                query.strip(), title_tokens, "title", query_tokens
            )
            hits.extend(
                self._phrase_hits(query.strip(), body_tokens, "body", query_tokens)
            )
            if not hits:
                continue
            hits = merge_sort(hits, self._hit_before)
            snippet, snippet_spans = self._make_snippet(document, hits)
            results.append(
                SearchResult(
                    doc_id=document.doc_id,
                    title=document.title,
                    relative_path=document.relative_path,
                    match_count=len(hits),
                    hits=hits,
                    snippet=snippet,
                    snippet_spans=snippet_spans,
                )
            )
        return results

    @staticmethod  # 不接收 self，只用显式传入的参数。
    def _phrase_hits(
        phrase: str, tokens: list[Token], field_name: str, query_tokens: list[str]
    ) -> list[SearchHit]:
        """用与查询词数相同的窗口逐段比较；命中范围盖住首词到末词。"""
        hits: list[SearchHit] = []
        window = len(query_tokens)
        for index in range(len(tokens) - window + 1):
            if all(
                tokens[index + offset].word == query_tokens[offset]
                for offset in range(window)
            ):
                start = tokens[index].start
                end = tokens[index + window - 1].end
                hits.append(SearchHit(phrase, field_name, Span(start, end)))
        return hits

    def _add_tokens(
        self, document: Document, tokens: list[Token], field_name: str
    ) -> None:
        """同篇文档的词可出现多次，复用倒排列表最末一项并追加位置。"""
        for token in tokens:
            postings = self._index.get_or_insert(token.word, list)
            if postings and postings[-1].doc_id == document.doc_id:
                posting = postings[-1]
            else:
                posting = Posting(document.doc_id)
                postings.append(posting)
            span = Span(token.start, token.end)
            if field_name == "title":
                posting.title_spans.append(span)
            else:
                posting.body_spans.append(span)

    @staticmethod  # 不接收 self，只用显式传入的参数。
    def _intersect_ids(current: list[int], postings: list[Posting]) -> list[int]:
        """两个有序列表各用一个下标；较小的编号不可能再匹配，先跳过。"""
        common: list[int] = []
        left = 0
        right = 0
        while left < len(current) and right < len(postings):
            current_id = current[left]
            posting_id = postings[right].doc_id
            if current_id == posting_id:
                common.append(current_id)
                left += 1
                right += 1
            elif current_id < posting_id:
                left += 1
            else:
                right += 1
        return common

    @staticmethod  # 不接收 self，只用显式传入的参数。
    def _hit_before(left: SearchHit, right: SearchHit) -> bool:
        left_field = 0 if left.field == "title" else 1
        right_field = 0 if right.field == "title" else 1
        if left_field != right_field:
            return left_field < right_field
        if left.span.start != right.span.start:
            return left.span.start < right.span.start
        if left.span.end != right.span.end:
            return left.span.end < right.span.end
        return left.word < right.word

    @staticmethod  # 不接收 self，只用显式传入的参数。
    def _make_snippet(
        document: Document, hits: list[SearchHit]
    ) -> tuple[str, list[Span]]:
        """围绕首个正文命中取片段，把高亮坐标换算为片段内的坐标。"""
        body_hit: SearchHit | None = None
        for hit in hits:
            if hit.field == "body":
                body_hit = hit
                break
        if body_hit is None:
            return document.title, [hit.span for hit in hits if hit.field == "title"]

        start = max(0, body_hit.span.start - 30)
        end = min(len(document.body), body_hit.span.end + 30)
        snippet = document.body[start:end]
        snippet_spans: list[Span] = []
        for hit in hits:
            if hit.field != "body":
                continue
            hit_start = max(hit.span.start, start)
            hit_end = min(hit.span.end, end)
            if hit_start < hit_end:
                snippet_spans.append(Span(hit_start - start, hit_end - start))
        return snippet, snippet_spans
