"""后端保存的文档数据，以及交给界面的查询、词频和推荐结果。

这些类由 dataclass 根据字段生成构造方法。frozen=True 的结果对象
不能重新给字段赋值，但其字段若是列表，列表本身并不会因此变成不可变对象。
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)  # 按字段生成构造方法，记录一个分词项及其原文坐标；字段不能重新赋值。
class Token:
    """分词后的查找键，以及该词在本次输入文字中的字符下标 [start, end)。"""

    word: str
    start: int
    end: int


@dataclass  # 按字段生成构造方法，记录后端文档及其分词结果。
class Document:
    """后端的文档记录；doc_id 也是文档列表的下标。"""

    doc_id: int
    relative_path: str
    title: str
    body: str
    # 建倒排索引时，标题和正文保留停用词；词频和推荐只用过滤后的正文。
    title_tokens: list[Token] = field(default_factory=list)
    body_tokens: list[Token] = field(default_factory=list)
    body_analysis_tokens: list[Token] = field(default_factory=list)


@dataclass(frozen=True)  # 按字段生成构造方法，记录文件或目录的读取错误；字段不能重新赋值。
class LoadIssue:
    relative_path: str
    message: str


@dataclass(frozen=True)  # 按字段生成构造方法，记录资料库的路径、篇数和读取错误；字段不能重新赋值。
class LoadSummary:
    root_path: str
    document_count: int
    issues: list[LoadIssue]


@dataclass(frozen=True)  # 按字段生成构造方法，记录交给界面的一项目录树数据；字段不能重新赋值。
class TreeItem:
    name: str
    relative_path: str
    kind: str
    doc_id: int | None
    children: list[TreeItem]


@dataclass(frozen=True)  # 按字段生成构造方法，记录供界面阅读的一篇文档；字段不能重新赋值。
class DocumentView:
    doc_id: int
    title: str
    relative_path: str
    body: str


@dataclass(frozen=True)  # 按字段生成构造方法，记录字符区间的起点和终点；字段不能重新赋值。
class Span:
    start: int
    end: int


@dataclass(frozen=True)  # 按字段生成构造方法，记录某个词在标题或正文中的一次命中；字段不能重新赋值。
class SearchHit:
    word: str
    field: str
    span: Span


@dataclass(frozen=True)  # 按字段生成构造方法，记录一篇命中文档的片段和位置；字段不能重新赋值。
class SearchResult:
    """一篇匹配文档；hits 用标题或正文坐标，snippet_spans 用片段坐标。"""

    doc_id: int
    title: str
    relative_path: str
    match_count: int
    hits: list[SearchHit]
    snippet: str
    snippet_spans: list[Span]


@dataclass(frozen=True)  # 按字段生成构造方法，记录一个词及其出现次数；字段不能重新赋值。
class WordCount:
    word: str
    count: int


@dataclass(frozen=True)  # 按字段生成构造方法，记录Top-K、全量排序结果和计时；字段不能重新赋值。
class FrequencyReport:
    top_k: list[WordCount]
    quick_sorted: list[WordCount]
    merge_sorted: list[WordCount]
    quick_ms: float
    merge_ms: float


@dataclass(frozen=True)  # 按字段生成构造方法，记录三路推荐分和加权总分；字段不能重新赋值。
class ScoreParts:
    directory: float
    content: float
    keywords: float
    total: float


@dataclass(frozen=True)  # 按字段生成构造方法，记录关联链中的一个文档节点；字段不能重新赋值。
class PathNode:
    doc_id: int
    title: str


@dataclass(frozen=True)  # 按字段生成构造方法，记录关联链的一段及其代价；字段不能重新赋值。
class PathSegment:
    source_id: int
    target_id: int
    basis: str
    cost: float


@dataclass(frozen=True)  # 按字段生成构造方法，记录一条关联链及其跳数和总代价；字段不能重新赋值。
class AssocPath:
    nodes: list[PathNode]
    segments: list[PathSegment]
    total_cost: float
    hops: int


@dataclass(frozen=True)  # 按字段生成构造方法，记录一条推荐及其依据；字段不能重新赋值。
class RecommendationItem:
    doc_id: int
    title: str
    relative_path: str
    scores: ScoreParts
    shared_keywords: list[str]
    reason: str
    paths: dict[str, AssocPath] = field(default_factory=dict)
    cluster_id: int | None = None
    same_cluster: bool = False


@dataclass(frozen=True)  # 按字段生成构造方法，记录关系图中的文档节点；字段不能重新赋值。
class GraphNode:
    doc_id: int
    title: str
    hop: int
    cluster_id: int | None = None


@dataclass(frozen=True)  # 按字段生成构造方法，记录可见节点间一条边的两个方向；字段不能重新赋值。
class GraphEdge:
    low_id: int
    high_id: int
    has_structure: bool
    low_to_high: bool
    high_to_low: bool


@dataclass(frozen=True)  # 按字段生成构造方法，记录一张关系图的可见节点和边；字段不能重新赋值。
class GraphView:
    nodes: list[GraphNode]
    edges: list[GraphEdge]


@dataclass(frozen=True)  # 按字段生成构造方法，记录推荐列表和关系图；字段不能重新赋值。
class RecommendationView:
    items: list[RecommendationItem]
    graph: GraphView
    cluster_sizes: dict[int, int] = field(default_factory=dict)
    center_cluster_id: int | None = None
