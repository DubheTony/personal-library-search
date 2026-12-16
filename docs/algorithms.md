# 个人资料库检索系统：数据结构与算法双向索引

## 按知识点查代码

| 知识点 | 实现位置 | 项目中的用法 |
| --- | --- | --- |
| 01 多叉树 | [TreeNode](../library_app/structures/tree.py#L12)、[LibraryRepository._collect_tree](../library_app/repository.py#L122) | 一个目录可以有多个子目录和文档。节点保存父节点和子节点；成功读取的文档叶节点另存编号。 |
| 02 自实现栈 | [Stack](../library_app/structures/stack.py#L10) | 列表尾端作栈顶；后进先出，用于保存等待访问的目录树节点。 |
| 03 深度优先遍历（DFS） | [TreeNode.depth_first](../library_app/structures/tree.py#L27)、[LibraryRepository.list_folder](../library_app/repository.py#L107) | 先访问当前节点，再访问子树。子节点逆序压栈，出栈时恢复原顺序。目录查询收集子树内的文档，再按编号排序。 |
| 04 自实现队列 | [Queue](../library_app/structures/queue.py#L10) | 列表配合队头下标，先进先出。达到条件时清掉已消费前缀；两跳关系图用它按层访问节点。 |
| 05 哈希表与冲突处理 | [HashTable](../library_app/structures/hash_table.py#L13)、[扩容](../library_app/structures/hash_table.py#L79) | 字符散列后按桶数取模；冲突项存在同一桶的列表里。装载率超过 0.75 时扩容并重新分桶。用于倒排索引、词频计数、词编号和读取器选择。 |
| 06 二叉最小堆 | [MinHeap](../library_app/structures/heap.py#L11)、[上浮](../library_app/structures/heap.py#L35)、[下沉](../library_app/structures/heap.py#L49) | 用列表表示完全二叉树。插入从末端上浮，删除堆顶把末端移到根后下沉。比较规则由调用方提供。 |
| 07 Top-K 选择 | [select_top_k](../library_app/structures/heap.py#L82) | 堆里至多保留 K 项，堆顶放入选项中最弱的一项。扫描全文词频或推荐候选，仅在新候选更优时替换。取出后的展示顺序由调用方另行排序。 |
| 08 三路快速排序 | [quick_sort](../library_app/algorithms/sorting.py#L12) | 把区间分为排在枢轴之前、等价、排在枢轴之后三段；用区间栈继续处理两侧。用于后端全量词频排序和关系图邻居排序。 |
| 09 稳定归并排序 | [merge_sort](../library_app/algorithms/sorting.py#L61) | 从长度为 1 的有序段开始逐轮合并，相等先取左段。用于文件与文档编号排序、命中位置排序、另一份全量词频排序及推荐结果排序。 |
| 10 二分查找 | [binary_search](../library_app/algorithms/searching.py#L11)、[SearchEngine.search](../library_app/search.py#L44) | 哈希表先按词找到倒排列表；二分再按文档编号定位该文档的倒排项，提取具体命中位置。 |
| 11 文档读取、分词与停用词 | [Repository.load](../library_app/repository.py#L51)、[读取器接口](../library_app/readers.py#L13)、[Tokenizer.tokenize](../library_app/tokenizer.py#L30)、[Document](../library_app/models.py#L22) | 读取 Markdown、TXT、Word，按路径给读成功的文档编号。jieba 提供词和字符位置；建索引和查询保留停用词，词频和推荐使用过滤后的正文词。 |
| 12 倒排索引 | [Posting](../library_app/search.py#L20)、[SearchEngine.build](../library_app/search.py#L36)、[SearchEngine._add_tokens](../library_app/search.py#L161) | 建立「词 → 有序文档列表 → 各自的标题、正文命中位置」。同一个词在一篇文档中可以有多个位置，但只对应一条倒排项。 |
| 13 双指针求交 | [文档编号交集](../library_app/search.py#L179)、[关键词编号交集](../library_app/recommendation.py#L195) | 两个编号有序列表各设一个下标。编号相等就收下，否则移动较小的一侧。前者限制多词检索结果，后者求两篇文章的共同高频词。 |
| 14 短语匹配 | [SearchEngine._search_phrase](../library_app/search.py#L107)、[SearchEngine._phrase_hits](../library_app/search.py#L145) | 按查询词数在标题和正文的词序列上滑动窗口；各词必须相邻且顺序一致。匹配以分词结果为准，独立标点不占词位。 |
| 15 词频分析 | [FrequencyAnalyzer.analyze](../library_app/frequency.py#L20) | 对所选文档的分析词计数。同一次计数分别产生堆选 Top-K、快排全量、归并全量三份结果；同频按词的字典序区分。 |
| 16 文档×词矩阵与三路推荐 | [RecommendationEngine.build](../library_app/recommendation.py#L49)、[RecommendationEngine.recommend](../library_app/recommendation.py#L79) | 为词分配编号，用二维列表存每篇正文的词频。分别算[目录分](../library_app/recommendation.py#L171)、[正文重合分](../library_app/recommendation.py#L183)和[共同高频词分](../library_app/recommendation.py#L195)，再按预设权重求和。 |
| 17 邻接表与建边 | [RelationGraph.build](../library_app/relation_graph.py#L42) | 每篇文档保存自己的出边。同一直接目录建双向结构边；每篇文档的前三个推荐建有向推荐边。 |
| 18 广度优先遍历（BFS） | [两跳子图](../library_app/relation_graph.py#L67)、[少跳关联链](../library_app/relation_graph.py#L224) | 两跳子图用自实现队列，每层最多十个节点，并返回可见节点间的全部边。关联链用标准库 `deque` 沿原图出边找两跳内跳数最少的路径。 |
| 19 Dijkstra 最短路 | [RelationGraph._dijkstra_path](../library_app/relation_graph.py#L267) | 将已有关系转成无向加权图，关联分越高，边代价越低。用标准库 `heapq` 找累计代价最低的路径。 |
| 20 并查集 | [RelationGraph.cluster_map](../library_app/relation_graph.py#L150) | 忽略边的方向，用按秩合并和路径折半求连通分量；每个连通分量是一簇。 |
| 21 命中片段与坐标 | [SearchEngine._make_snippet](../library_app/search.py#L210)、[SearchResult](../library_app/models.py#L79) | 围绕正文命中截取片段，再把命中区间换算为片段内坐标；仅标题命中时用标题作片段。 |
| 22 服务接口与装配 | [LibraryService](../library_app/service.py#L33)、[LibraryService.load](../library_app/service.py#L46) | 先读资料库，再装配倒排索引和推荐矩阵；界面通过服务取得查询、词频和推荐结果。 |

## 按文件查知识点

| 代码位置 | 可以定位的知识点 |
| --- | --- |
| [structures/tree.py](../library_app/structures/tree.py) | 01 多叉树、02 栈的调用、03 迭代 DFS |
| [structures/stack.py](../library_app/structures/stack.py) | 02 自实现栈 |
| [structures/queue.py](../library_app/structures/queue.py) | 04 队头下标实现的 FIFO 队列 |
| [structures/hash_table.py](../library_app/structures/hash_table.py) | 05 字符散列、桶内冲突处理、扩容 |
| [structures/heap.py](../library_app/structures/heap.py) | 06 最小堆、07 Top-K 选择 |
| [algorithms/sorting.py](../library_app/algorithms/sorting.py) | 08 三路快排、09 稳定归并 |
| [algorithms/searching.py](../library_app/algorithms/searching.py) | 10 二分查找 |
| [repository.py](../library_app/repository.py) | 01 建树、03 遍历、05 按扩展名查读取器、09 路径与编号排序、11 读库 |
| [readers.py](../library_app/readers.py)、[tokenizer.py](../library_app/tokenizer.py)、[models.py](../library_app/models.py) | 11 读取与分词、21 区间与结果类型 |
| [search.py](../library_app/search.py) | 05 查词、10 定位倒排项、12 建索引、13 求交、14 短语、21 片段 |
| [frequency.py](../library_app/frequency.py) | 05 计数、07 堆选、08 和 09 排序对比、15 词频流程 |
| [recommendation.py](../library_app/recommendation.py) | 05 词编号、07 关键词与候选选择、13 共同词、16 矩阵和评分 |
| [relation_graph.py](../library_app/relation_graph.py) | 04 队列调用、17 建边、18 BFS、19 Dijkstra、20 并查集 |
| [service.py](../library_app/service.py) | 22 服务接口；从界面的查词、词频、推荐操作进入后端 |

## 界面展示与后端计算

| 界面位置 | 它展示的是什么 | 后端计算位置 |
| --- | --- | --- |
| [HeapView](../library_app/ui/views.py#L1109) | 将已选出的 Top-K 项用 `heapq.heapify` 重新排成堆，用于绘制节点和层序动画。 | [select_top_k](../library_app/structures/heap.py#L82) 才是决定哪些词入选的自实现堆选择。 |
| [SortAnimWidget](../library_app/ui/views.py#L1510) | 对展示数据生成排序画面和步骤；动画里的快排分区与后端三路快排不同，归并画面使用内置排序生成阶段结果。 | [sorting.py](../library_app/algorithms/sorting.py) 生成后端的两份全量排序结果，[frequency.py](../library_app/frequency.py#L20) 单独记录后端排序耗时。 |

## 阅读代码时常见的 Python 写法

| 写法 | 含义 | 例子 |
| --- | --- | --- |
| `from .stack import Stack`、`from ..models import …` | 一个点从当前包找，两个点从上一级包找；导入类不等于创建类的实例。 | [目录树导入栈](../library_app/structures/tree.py#L8)、[界面导入后端类型](../library_app/ui/main_window.py#L29) |
| `@dataclass`、`frozen=True` | 根据字段生成构造方法等常用方法。`frozen=True` 禁止给字段重新赋值，不会把字段内的列表也冻结。 | [TreeNode](../library_app/structures/tree.py#L11)、[Token](../library_app/models.py#L12) |
| `field(default_factory=list)` | 每创建一个实例就调用一次 `list()`，两个实例不会共用同一份默认列表。 | [TreeNode.children](../library_app/structures/tree.py#L20) |
| `self`、`cls` | `self` 是当前实例；`@classmethod` 的 `cls` 是调用方法的类。 | [添加子节点](../library_app/structures/tree.py#L22)、[将内部树转换为界面用的数据](../library_app/repository.py#L193) |
| `Generic[T]`、`Callable[[T, T], bool]` | `T` 表示元素类型；这里的 `Callable` 表示接收两个元素并返回布尔值的比较函数。 | [MinHeap](../library_app/structures/heap.py#L11) |
| `@property`、`@staticmethod` | 前者使外部像读取属性一样调用取值逻辑；后者不接收 `self` 或 `cls`。 | [documents](../library_app/repository.py#L46)、[搜索文档编号交集](../library_app/search.py#L178) |
| `yield` | 一次交出一个值；调用者再取下一个值时，函数从暂停的位置继续。 | [depth_first](../library_app/structures/tree.py#L27) |
