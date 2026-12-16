# 个人资料库检索系统：技术设计与接口约定

[选题方案](proposal.md)中的模块按以下接口联调。

## 1. 要做什么、做到哪里

在 Windows 上运行一个离线的 Python / PySide6 桌面程序。程序启动时读取项目内固定的“样例资料库”，展示目录树，并提供全文检索、词频分析、文档推荐和两跳关系图。样例库现有 34 篇原创知识说明，按五个主题目录组织，支持 UTF-8 编码的 `.md`、`.txt` 和 `.docx`，总大小约 190 KB。

推荐是主要展示内容。它分别计算目录接近程度、正文词频重合度和共同高频词比例，再按预设权重排序；界面要能显示三项分值与推荐理由，切换预设时列表和关系图同时更新。检索是基础功能，只要求分词后的查询词全部命中，并能看到命中位置与上下文。

不做任意目录导入、联网、数据库、索引落盘、增量更新、后台并发、安装包、大规模性能优化；不处理 `.doc`、PDF、图片及其他格式。Markdown 仅清洗常见标记。样例库的文档只读，程序不修改源文件。当前核心服务、自动化测试、桌面 GUI 和五类主题样例库已进入本地项目；后续联调仍以本文件的公开接口为准。

## 2. 分层和模块

```text
PySide6 界面（只处理事件、展示和高亮）
                 ↓ 调用公开方法
LibraryService（供 GUI 使用的唯一入口）
    ├── LibraryRepository（读取、目录树、编号、分词结果）
    │     ├── readers / tokenizer
    │     └── Tree / Stack
    ├── SearchEngine（HashTable + 倒排表 + 对半查找）
    ├── FrequencyAnalyzer（HashTable + MinHeap + 两种排序）
    └── RecommendationEngine（二维词频表 + 两路比较 + 加权排序）
          └── RelationGraph（有向邻接表 + Queue + BFS）
```

界面不得直接访问哈希桶、词频矩阵或图的邻接表。`LibraryService` 返回普通 Python 数据对象，核心模块不导入 PySide6。每个服务只负责自己的计算，数据结构的实现单独放置，便于独立测试；不要为每一种按钮另建一套算法。

建议文件位置（编码时可调整文件名，公开接口保持一致）：

```text
项目根/
├── 技术设计与接口约定.md
├── main.py                         # GUI 集成阶段补入口：定位样例库并启动窗口
├── library_app/
│   ├── models.py                   # 对外数据类型
│   ├── readers.py                  # 三种格式的读取与清洗
│   ├── tokenizer.py                # jieba 分词、停用词和字符位置
│   ├── repository.py               # 文档加载、编号、目录树
│   ├── search.py                   # 倒排索引与检索
│   ├── frequency.py                # 词频与排序比较
│   ├── recommendation.py           # 三路分值、词频矩阵、推荐理由
│   ├── relation_graph.py           # 图的构建、BFS 和展示数据
│   ├── service.py                  # LibraryService 门面
│   ├── structures/                 # 自实现哈希表、栈、队列、堆、树、图
│   ├── algorithms/                 # 对半查找、快速排序、归并排序
│   └── ui/                         # 只依赖 service/models
├── tests/                          # 人工设计的小型夹具与模块测试
├── requirements.txt                # 依赖版本
├── 运行说明.md                      # 安装依赖、启动 GUI 和运行测试
├── stopwords.txt                   # 项目统一使用的停用词；随代码保存
└── 样例资料库/                    # 34 篇公开原创知识说明，五个主题目录
```

`main.py` 以自身所在目录定位样例库，不依赖命令行的当前工作目录。`models.py` 的对外结果尽量用不可变的 dataclass；算法内部的数据结构可以是可变类。固定样例规模很小，加载和计算先采用同步调用，不预先增加线程与缓存层。

## 3. 数据约定

### 3.1 文档与目录

- 文档按相对于样例库根目录的路径排序后编号，编号为连续的 `0..N-1`；读取失败的文件不分配编号。每次启动重新编号，不把编号保存到磁盘。
- `relative_path` 和 `folder_path` 使用 `/` 分隔；根目录的 `folder_path` 为 `""`。文件名作为路径末段，目录层级比较只看目录部分。
- 内部 `Document` 至少有 `doc_id: int`、`relative_path: str`、`title: str`、`body: str`，另存 `title_tokens`、`body_tokens` 和 `body_analysis_tokens`。前两者用于全文检索并保留常用词；`body_analysis_tokens` 按 `stopwords.txt` 过滤常用词，供词频与推荐分析使用。所有字符偏移以清洗后 Python 字符串的零基索引计，区间统一为左闭右开 `[start, end)`。
- 树节点保存名称、相对路径、文件/目录类型、父节点和有序子节点；文件节点关联 `doc_id`。枚举目录时忽略不支持的文件，不把它们当成读取失败。读取失败的受支持文件保留在错误列表中，不作为可点击文档节点。
- `.md` 的第一条一级标题用作标题，并从正文移除这一行以免重复计数；其他标题、列表、强调、引用、链接和代码围栏只去掉基本标记，保留可读文字。没有一级标题时标题取文件名（去扩展名）。`.txt` 和 `.docx` 也使用文件名作标题；Word 的段落和表格文字按文档阅读顺序取出。文本文件统一以 UTF-8 解码，不猜测编码。

### 3.2 分词与位置

`Tokenizer.tokenize(text: str, keep_stopwords: bool = False) -> list[Token]` 使用 jieba 精确模式并保留原文偏移，统一小写、去掉空白和标点。`keep_stopwords=True` 为检索保留停用词；默认模式过滤 `stopwords.txt` 中的常用词，生成用于词频和推荐的分析词。两种结果的 `start/end` 都指向传入的原字符串，搜索位置不得从分析词表重新推算。

标题和正文分别保存检索词位置；全文检索使用未过滤的检索词，所以用户仍可查询“可能”等常见词。词频分析、推荐词频矩阵和每篇文档的前十关键词只使用正文分析词，避免常用语气词压过主题词。空正文是有效文档；涉及分母为零时按第 5 节处理。

### 3.3 对外结果类型

以下字段名与类型是 GUI 对接约定；实现可使用不可变 dataclass，但不得随意改名或更换字段类型。

| 类型 | 字段 | 用途 |
| --- | --- | --- |
| `LoadIssue` | `relative_path: str`, `message: str` | 单文件读取失败，界面显示可读错误 |
| `LoadSummary` | `root_path: str`（绝对路径）, `document_count: int`, `issues: list[LoadIssue]` | 启动状态栏和错误提示 |
| `TreeItem` | `name: str`, `relative_path: str`, `kind: str` (`folder`/`document`), `doc_id: Optional[int]`（目录为 `None`）, `children: list[TreeItem]` | 画目录树；子节点顺序稳定 |
| `DocumentView` | `doc_id: int`, `title: str`, `relative_path: str`, `body: str` | 右侧正文查看器 |
| `Span` | `start: int`, `end: int` | 标题、正文或片段内的字符范围，依字段说明取坐标系 |
| `SearchHit` | `word: str`, `field: str` (`title`/`body`), `span: Span` | 命中高亮：`span` 相对于对应的标题或正文 |
| `SearchResult` | `doc_id: int`, `title: str`, `relative_path: str`, `match_count: int`, `hits: list[SearchHit]`, `snippet: str`, `snippet_spans: list[Span]` | 结果项；`snippet_spans` 只相对于 `snippet` |
| `WordCount` | `word: str`, `count: int` | 高频词列表行 |
| `FrequencyReport` | `top_k: list[WordCount]`, `quick_sorted: list[WordCount]`, `merge_sorted: list[WordCount]`, `quick_ms: float`, `merge_ms: float` | 同一次计数得到两种全量排序结果及参考耗时 |
| `ScoreParts` | `directory: float`, `content: float`, `keywords: float`, `total: float` | 推荐三路分值和加权总分，均为 `0..1` |
| `RecommendationItem` | `doc_id: int`, `title: str`, `relative_path: str`, `scores: ScoreParts`, `shared_keywords: list[str]`, `reason: str` | 共同词按字典序升序，推荐列表不包含原文档 |
| `GraphNode` | `doc_id: int`, `title: str`, `hop: int` (`0`/`1`/`2`) | 中心节点及两圈节点 |
| `GraphEdge` | `low_id: int`, `high_id: int`, `has_structure: bool`, `low_to_high: bool`, `high_to_low: bool` | 一对节点只画一条线；后两字段表示推荐箭头方向 |
| `GraphView` | `nodes: list[GraphNode]`, `edges: list[GraphEdge]` | 两圈局部图的纯数据，GUI 决定坐标和绘制 |
| `RecommendationView` | `items: list[RecommendationItem]`, `graph: GraphView` | 同一权重预设下，一次返回列表和图 |

`GraphEdge` 的 `low_id < high_id`。结构关系是双向可走的，但图上只需画一条无箭头结构线；如果同一对节点还存在单向或双向推荐，在这条线上增加相应方向的箭头和来源标记。图内部仍用有向邻接表做遍历，不把绘图数据拿回去充当图结构。

## 4. GUI 可直接调用的接口

所有公开方法由 `LibraryService` 提供。`LibraryLoadError` 也定义在 `library_app.service`，GUI 从该模块与 `LibraryService` 一起导入，并直接显示 `str(exc)`。`load()` 成功完成前不调用其余方法；找不到样例库或没有任何成功读取的文档时抛出带有样例库路径及失败原因的 `LibraryLoadError`，GUI 展示启动失败信息，不进入空白主界面。单个文件失败只进入 `LoadSummary.issues`，其他文件继续加载。无效文档编号或目录路径抛出 `ValueError`，GUI 应只传树或结果中获得的标识。

```python
class LibraryService:
    def __init__(self, sample_root: Path) -> None: ...
    def load(self) -> LoadSummary: ...
    def get_tree(self) -> TreeItem: ...
    def list_folder(self, folder_path: str) -> list[DocumentView]: ...
    def get_document(self, doc_id: int) -> DocumentView: ...
    def search(self, query: str) -> list[SearchResult]: ...
    def analyze_frequency(self, *, doc_id: int | None = None,
                          folder_path: str | None = None,
                          k: int = 10) -> FrequencyReport: ...
    def recommend(self, doc_id: int, preset: str = "balanced",
                  limit: int = 10) -> RecommendationView: ...
```

- `list_folder("")` 返回整个库；普通目录返回其所有后代文档，按 `doc_id` 升序排列。点击文件夹只改变界面列表范围，不改全库索引或推荐的候选集合。
- `search(query)` 使用 `Tokenizer` 的 `keep_stopwords=True` 模式分词并去重；所有有效词都须出现，不要求词相邻，也不做模糊或正则匹配。常用停用词仍可检索；空查询或过滤空白、标点后没有词时返回空列表。GUI 可在调用前用 `query.strip()` 提示空输入，对返回的空列表统一显示“没有检索结果，请输入或调整关键词”，不在界面再实现一遍分词规则。结果按 `doc_id` 升序，不承诺相关度排序。`match_count` 是所有查询词在标题与正文中的出现次数之和。
- `SearchResult.hits` 保存该文档中所有查询词的命中范围；`snippet` 取首个正文命中前后各至多 30 字，尽量包含完整命中词；若只命中标题则用标题作片段。`snippet_spans` 是片段中的可高亮区间。点击结果时 GUI 调用 `get_document(doc_id)`，只使用 `field == "body"` 的 `hits` 在正文查看器内高亮，标题命中在标题栏高亮。GUI 不自行推断分词边界。
- `analyze_frequency` 的 `doc_id`、`folder_path` 必须恰好提供一个；目录范围含所有后代文档。`k` 为正整数，超过不同词数量时返回全部词；无词返回空结果。`top_k` 用固定大小的最小堆取出；两份 `*_sorted` 在同一份计数结果的独立副本上分别运行快速排序和归并排序，供界面切换展示。统一按“次数降序，同次数词的字典序升序”排列，切换算法不应改变答案。`*_ms` 为本次计算的参考耗时，不作为严谨性能结论。
- `recommend` 支持 `balanced`、`structure`、`content` 三个预设，其他值报 `ValueError`；`limit` 为正整数，超过候选数时返回全部候选。返回项按总分降序、同分按 `doc_id` 升序；切换预设必须重新取得整个 `RecommendationView`，不能只重排旧列表，因为图中的推荐边也可能变化。中心文档不出现在推荐列表中。

| 界面事件 | 调用 | 展示/状态处理 |
| --- | --- | --- |
| 打开程序 | `load()` → `get_tree()` | 画树；状态栏显示样例路径、成功篇数；有 `issues` 时提示失败文件 |
| 点击目录 | `list_folder(folder_path)` | 显示该目录及子目录的文档；不替换树 |
| 点击文件/检索结果 | `get_document(doc_id)` | 展示正文，记录当前文档供词频、推荐使用 |
| 点击“搜索”或回车 | `search(query)` | 结果列表显示次数、片段和命中高亮；无结果给出普通空状态 |
| 点击“词频分析” | `analyze_frequency(doc_id=...)` 或 `(...folder_path=...)` | 默认 `top_k`；切换“快速/归并”时读取同一报告对应的排序列表和时间 |
| 点击“推荐”、切换预设 | `recommend(doc_id, preset)` | 同时刷新分值/理由列表和图；无当前文档时禁用按钮 |
| 点击推荐项/图节点 | `get_document(doc_id)` | 查看该节点正文；只有主动点“推荐”才重新指定中心文档 |

## 5. 关键数据结构与算法

| 可单独展示的实现 | 承担的任务 | 应当能在测试/报告中展示什么 |
| --- | --- | --- |
| 多叉树 + 自实现栈 | 目录建树；`list_folder()` 用迭代 DFS 收集后代文件 | 父子关系、逆序入栈保证遍历顺序 |
| 自实现哈希表（拉链法） | 词频计数、词到编号、倒排表入口 | 编码折叠压缩、除留余数、冲突时桶内链式查找 |
| 有序倒排表 + 对半查找 | 词到文档及位置、文档定位 | 多词有序求交和对半查找的调用位置 |
| 自实现最小堆 | 高频词与推荐结果取 Top-K | 堆顶维护当前前 K 项，比较并列时确定性次序 |
| 快速排序、归并排序 | 同一词频集合的全量排序 | 正确性、参考耗时；稳定性用单独同频夹具说明 |
| 二维整数数组 + 双指针 | 文档×词计数；前十词求交 | 三路推荐分值可拆开核对 |
| 有向邻接表 + 自实现队列 | 推荐边、BFS 画两圈图 | 出边方向、跳数及限制显示节点的行为 |

哈希表提供 `get(key)`、`put(key, value)`、`get_or_insert(key, factory)` 与 `items()`；数组槽位由压缩后的字符编码整数取模得到，冲突落到同一个桶的链表里。实现和测试需包含碰撞键及扩容后的重散列，不以 Python `dict` 替代上述三处核心词表。允许用 Python 的列表保存顺序数据，用 jieba、python-docx 做文件解析；核心算法中不用 `sorted`、`list.sort`、`heapq` 或 `collections.deque` 偷换需要展示的排序、堆和队列。测试代码可以调用标准库方法核对答案。

目录树从固定根目录递归建立；`list_folder()` 则在树上用自实现栈迭代 DFS 收集目标目录的后代文件，结果复用自实现归并排序按 `doc_id` 排列后返回。索引按 `doc_id` 递增建造：词映射到按 `doc_id` 递增的倒排项，每项保存该词在标题和正文的有序 `Span` 列表；同一词在同一文档不重复建立倒排项。多词查询先对倒排项的文档编号列表做双指针有序求交，再用自实现对半查找在各词倒排表中找到目标文档的倒排项，取出位置和片段。对半查找是取具体位置的明确一步，不要求它替代已经适合顺序扫描的求交。

词频按范围累加每篇文档的 `body_analysis_tokens` 到哈希表。`top_k` 用容量为 K 的最小堆选取；“取 Top-K”是堆选择，不把它误称为对全量数据做堆排序。全量排序分别用自写快速排序与归并排序，比较键一致；另用“只按词频比较”的同频测试展示归并稳定、快速排序不保证稳定，不把本系统的确定性并列规则说成稳定性的证据。

### 5.1 推荐分值和边界情况

预先给词表分配稳定的 `word_id`，用二维整数数组 `term_counts[doc_id][word_id]` 存每篇文档 `body_analysis_tokens` 的词频，词表编号按建库顺序确定。正文分析词总数、前十关键词可由这一组计数得到，不再重复跑分词。搜索用的完整 `body_tokens` 不进入推荐矩阵。候选范围是全库其他成功读取的文档，而不是当前目录。

| 分值 | 计算办法 | 特殊情况 |
| --- | --- | --- |
| 目录 `D` | 同一直接父目录为 `1.0`；父目录不同但同属一个一级目录为 `0.6`；其他情况为 `0.1` | 用目录相对路径的分段数组比较，不算最近公共祖先；当前样例结构以此三级规则为准 |
| 正文 `C` | `2 × Σ min(term_counts[a][w], term_counts[b][w]) / (a 正文词数 + b 正文词数)` | 两篇正文词总数均为零时取 `0` |
| 关键词 `K` | 各取正文词频前十（次数降序、词字典序升序），按 `word_id` 排序后双指针求共同词个数，再除以 `10` | 不足十词仍除以 `10`；无共同词为 `0` |

`total = wD × D + wC × C + wK × K`，三项权重之和固定为 1：

| `preset` | 目录 `wD` | 正文 `wC` | 关键词 `wK` |
| --- | ---: | ---: | ---: |
| `balanced`（均衡） | 0.3 | 0.5 | 0.2 |
| `structure`（结构优先） | 0.6 | 0.3 | 0.1 |
| `content`（内容优先） | 0.1 | 0.7 | 0.2 |

对每个候选计算三项分值与总分，用最小堆取最多十条（或传入的 `limit`），再按统一顺序输出。`shared_keywords` 先按 `word_id` 求交，输出为词的 `list[str]`，使用自实现排序按词字典序升序供 GUI 直接显示。理由只描述实际算出的事实，例如“同一目录；共同高频词：索引、检索”；不把跨一级目录的默认 `0.1` 说成目录相近。`ScoreParts` 保留未乘权重的三项分值和乘权重后的 `total`，供界面逐项展示。

### 5.2 关系图

只有直接父目录相同的两篇文档建立双向结构边；仅同属某个上级目录、但分别位于不同子目录的文档不建立结构边（它们仍可能获得 `0.6` 的目录得分）。对图内的每篇文档，按当前预设分别计算其指向得分最高三篇文档的单向推荐边；切换预设需重建这些边。两种边重合时合并来源，保留方向。

从当前文档出发，用自实现队列沿出边进行 BFS。中心为第 0 跳，直接到达为第 1 跳，再沿出边到达为第 2 跳。处理某节点时，其出邻居按“相对于**当前处理节点**的推荐总分降序、同分 `doc_id` 升序”依次检查；首次发现且该圈未满的邻居占一个名额，最多每圈 10 个。该圈已满时首次发现的邻居标记为“截去”，以后不从别的路径补进第二圈；被截去的节点也不入队展开。已保留的节点只记录首次到达的最小跳数。返回的边取**所有显示节点之间原图中存在的边**，不只取 BFS 首次发现节点时走过的边，再按第 3.3 节合并成 `GraphEdge`。GUI 在中心及两圈上自行安排坐标、画线和箭头；后端不做力导向计算，也不依赖 Qt 图元。

### 5.3 复杂度与讲解边界

记 `N` 为文档数、`T` 为全部正文及标题的词出现次数、`V` 为不同正文词数、`P` 为查询词倒排表长度之和。哈希表单次查找平均 `O(1)`，碰撞严重时退化为桶长的线性时间；建索引约 `O(T)`（平均情况），多词求交扫描约 `O(P)`，随后对命中文档在倒排表内对半定位。词频全量排序为 `O(V log V)`（归并）及平均 `O(V log V)`、最坏 `O(V²)`（快速）。Top-K 为 `O(V log K)`；二维词频表占 `O(NV)` 空间，按稠密表计算所有文档对的内容分值约 `O(N²V)`；出邻居预先按分值排列后，单次 BFS 遍历为 `O(N+E)`，邻居排序本身另计。样例库固定且很小，选稠密表是为了展示二维数组，不据此声称适用于海量文件。

## 6. 验收用例与联调

编码时先用少量专门编写的测试文档或字符串做夹具，再接计划中的完整样例库；这些是测试输入设计，并非已经取得的运行结果。

1. **读取与树**：支持文件正确编号，`.docx` 段落和表格文字可读；不支持的扩展名不进树；一个受支持文件损坏时其余文件仍加载，错误进入 `issues`；从不同工作目录启动仍能找到样例库。
2. **分词与检索**：同一词在标题/正文出现多次时位置都正确；多词有序求交只留全部命中的文档；常用停用词仍可单词检索，但不进入词频分析和推荐关键词；无命中、只命中标题以及中文字符位置都能正常返回；片段高亮区间落在片段文本内。
3. **数据结构**：人为构造哈希碰撞和扩容；栈与队列顺序正确；对半查找处理首项、末项及不存在项；堆对同分值有固定次序；排序与标准库核对元素集合和总顺序。
4. **词频与推荐**：单篇和文件夹范围不混；两种排序对相同计数给出同样结果；分别选同父目录、同一级目录跨子目录、跨一级目录的文档检验目录分；空正文和不足十个关键词不除零；三项分数、预设总分、并列推荐顺序逐一核对。
5. **图和联调**：同父目录文档有结构边、不同子目录文档即使属于同一一级目录也没有结构边；单向推荐只能沿箭头方向遍历，结构边双向可走。构造超过十个一跳邻居，核对截去的节点不回流二跳；核对两个可见节点之间非 BFS 遍历所用的边仍然出现在 `GraphView.edges`。最终图无重复节点，最多两圈且每圈至多十个；切换预设后推荐列表及图都来自同一组权重；GUI 能从返回的 `doc_id` 正确打开正文并按字符区间高亮。

各模块共用相同的字段、路径与排序规则。GUI 根据 `models.py` 和 `LibraryService` 的返回类型搭建事件逻辑，各模块用测试夹具独立验证，再按第 4 节的事件表联调。

## 7. 模块接口与集成测试

### 7.1 内部接口与装配顺序

第 4 节的 `LibraryService` 是 GUI 唯一入口。下面只固定跨模块交接所需的最小接口；模块内部可以拆辅助函数，但不要改变这些输入输出。`models.py` 中的内部 `Document` 在第 3.1 节四个字段之外，还保存 `title_tokens`、`body_tokens` 与 `body_analysis_tokens`：前两者由仓库按 `keep_stopwords=True` 分词，供倒排检索保留词项和位置；后者按停用词表过滤，供词频和推荐构建词频矩阵。各视图复用同一段清洗后正文和字符坐标，不在 GUI 重复分词。`Token` 包含 `word: str`、`start: int`、`end: int`。

```python
class DocumentReader:                    # readers.py 中三种读取器的共同接口
    def read(self, path: Path) -> tuple[str, str]: ...  # (title, cleaned_body)

class Tokenizer:
    def __init__(self, stopwords_path: Path) -> None: ...
    def tokenize(self, text: str, keep_stopwords: bool = False) -> list[Token]: ...

class LibraryRepository:
    def load(self, root: Path, tokenizer: Tokenizer) -> LoadSummary: ...
    @property
    def documents(self) -> list[Document]: ...          # 依 doc_id 排列，只供核心模块
    def get_tree(self) -> TreeItem: ...
    def list_folder(self, folder_path: str) -> list[DocumentView]: ...
    def get_document(self, doc_id: int) -> DocumentView: ...

class SearchEngine:
    def build(self, documents: list[Document]) -> None: ...
    def search(self, query: str, tokenizer: Tokenizer) -> list[SearchResult]: ...

class FrequencyAnalyzer:
    def analyze(self, documents: list[Document], doc_ids: list[int],
                k: int) -> FrequencyReport: ...

class RecommendationEngine:
    def build(self, documents: list[Document]) -> None: ...
    def recommend(self, doc_id: int, preset: str,
                  limit: int) -> RecommendationView: ...

class RelationGraph:
    def build(self, documents: list[Document],
              scores: list[list[float]],
              top_three: list[list[int]]) -> None: ...
    def extract(self, center_id: int) -> GraphView: ...
```

`DocumentReader` 分别由 Markdown、纯文本、Word 三个类实现；仓库按扩展名选读取器，读取失败记 `LoadIssue`。`Tokenizer` 读取项目根的 `stopwords.txt`，文件按 UTF-8 保存、每行一个词，空行和以 `#` 开头的行忽略；该表仅过滤词频与推荐的分析词，倒排索引和用户搜索仍保留这些词。文件缺失时由 `LibraryService.load()` 抛出包含路径的 `LibraryLoadError`。常规文件读取错误可跳过单文件，程序错误不要吞掉。允许用普通 Python 映射选择读取器；不可用它替代第 5 节要求自实现的三个核心词表。

`LibraryService.load()` 依次创建 Tokenizer、让 Repository 加载并分词、让 SearchEngine 建索引、让 RecommendationEngine 建词表和二维数组，再保存 FrequencyAnalyzer；各模块装配完成后才对 GUI 开放其他方法，单文件读取失败已记录在 `issues` 中时仍可完成装配。Repository 中的 `documents[doc_id]` 始终对应本次加载得到的文档。`analyze_frequency()` 将单篇或文件夹范围转换为 `doc_ids` 后调用 FrequencyAnalyzer；所有向 GUI 暴露的数据仍用第 3.3 节的类型，不能把内部 `Document` 或哈希桶直接交给界面。

RecommendationEngine 对当前权重计算所有文档对的 `scores[a][b]`（加权总分，对角线为零），并为每个源文档生成按“分值降序、同分编号升序”的 `top_three[a]`，不包含自身。RelationGraph 由文档路径自行建立同父目录的结构边，结合 `scores` 和 `top_three` 建推荐边、提取两圈图；RecommendationEngine 最后把自身推荐列表和该图组装成 `RecommendationView`。两份数组都按 `doc_id` 索引；图的建造不再自行重复计算三路推荐分值。`limit` 只控制推荐列表长度，图仍按第 5.2 节的每圈十个节点执行。

### 7.2 一组可核对的最小测试输入

以下四个 UTF-8 纯文本文件是**拟编写的测试夹具，不是现成样例库，也不是已跑出的成绩**。测试时确保 `alpha`、`beta`、`gamma` 不在停用词表中；三个连续拉丁字母词应各作为一个词，查询与正文使用同一分词规则。

```text
A/one/aa.txt    alpha alpha beta
A/one/bb.txt    alpha beta beta
A/two/cc.txt    alpha gamma
B/one/dd.txt    alpha beta
```

按相对路径排序，`aa/bb/cc/dd` 的 `doc_id` 依次为 `0/1/2/3`。以 `aa` 为推荐源，手算预期如下；浮点比较使用 `abs(actual - expected) < 1e-9`，不要比较显示时保留的小数位数。

| 候选 | 目录 `D` | 正文 `C` | 关键词 `K` | 均衡总分 | 结构优先总分 | 内容优先总分 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `bb` | `1` | `2/3` | `0.2` | `101/150` | `0.82` | `91/150` |
| `cc` | `0.6` | `0.4` | `0.1` | `0.4` | `0.49` | `0.36` |
| `dd` | `0.1` | `0.8` | `0.2` | `0.47` | `0.32` | `0.61` |

因此 `recommend(0, "balanced")` 的顺序应为 `bb、dd、cc`，切为 `structure` 后是 `bb、cc、dd`，切为 `content` 后是 `dd、bb、cc`。`analyze_frequency(doc_id=0, k=2)` 的前两项为 `alpha: 2`、`beta: 1`，快速排序和归并排序的完整结果相同。`search("alpha beta")` 只返回编号 `0、1、3`，`match_count` 依次为 `3、3、2`；`aa` 正文内的三处命中位置是 `[0,5)`、`[6,11)`、`[12,16)`。以上预期来自规则和输入文本的人工计算，落实为测试后再用真实程序核对。中文字符位置、Markdown 清洗、Word 表格和图的两圈截断仍按第 6 节另设夹具。

### 7.3 运行条件和交付检查

依赖版本见 [requirements.txt](../requirements.txt)，测试使用 Python 标准库 `unittest`。

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python main.py
```

完成条件：单元测试有实际通过记录；第 7.2 节小型夹具得到预期结果；仓库内正式样例资料库通过真实 `LibraryService` 加载，34 篇文档无读取错误；`main.py` 从非项目工作目录启动时仍能定位样例库，GUI 可走完第 4 节的操作链。若某个结果与规则不符，先记录实际输入和输出，再修改测试或实现，不改写预期值来迎合结果。

## 样例规模与评分边界

- 样例库现有 34 篇原创说明文，五个主题目录；格式为 26 篇 Markdown、5 篇 UTF-8 纯文本和 3 篇 Word，文件总大小约 190 KB。
- 目录评分只约定了当前样例库的层级；若以后加入更深层目录或根目录直接放文档，须先明确同一级目录规则，再修改评分与测试，不能在 GUI 中补判断。
