# 个人资料库检索系统｜数据结构课程大作业

本仓库包含一项数据结构课程大作业的代码、样例资料和测试。程序以本地个人资料库为应用场景，读取 Markdown、UTF-8 纯文本和 Word 文档，将数据结构与查找、排序算法用于目录遍历、全文检索、词频统计和文档关联。仓库还提供了从选题、分工到开发和最终汇报的全套课程项目文档。

[选题方案与分工](docs/proposal.md) · [开发阶段的技术设计与接口约定](docs/design.md) · [算法与代码索引](docs/algorithms.md) · [技术问答](docs/qa.md) · [汇报演示](docs/demo.html)（下载仓库后用浏览器打开）

## 界面截图

![资料库概览](screenshot-dashboard.png)

![相关阅读与关联图](screenshot.png)

## 数据结构与算法

| 课程内容 | 实现位置 | 程序中的用途 |
| --- | --- | --- |
| 多叉树与栈 | [tree.py](library_app/structures/tree.py)、[stack.py](library_app/structures/stack.py)、[repository.py](library_app/repository.py) | 多叉树保存目录和文档的层级关系；自实现栈配合深度优先遍历，收集指定目录下的文档。 |
| 拉链法哈希表 | [hash_table.py](library_app/structures/hash_table.py) | 自实现哈希表用桶内列表处理冲突，装载率超过 0.75 时扩容。用于词频计数、倒排索引和词编号映射。 |
| 倒排索引与查找 | [search.py](library_app/search.py)、[searching.py](library_app/algorithms/searching.py) | 倒排列表按文档编号保存词项及其标题、正文位置。多词查询用双指针求编号交集，再用二分查找定位倒排项；短语查询检查分词后的连续词序列。 |
| 最小堆与 Top-K | [heap.py](library_app/structures/heap.py) | 自实现二叉最小堆用于选出前 K 个高频词、推荐候选和关键词。 |
| 快速排序与归并排序 | [sorting.py](library_app/algorithms/sorting.py)、[frequency.py](library_app/frequency.py) | 自实现三路快速排序和稳定归并排序，对同一批全量词频数据排序；次数相同时按词的字典序排列。 |
| 词频矩阵与推荐评分 | [recommendation.py](library_app/recommendation.py) | 二维数组按文档编号和词编号保存正文词频；推荐分由目录关系、正文词频重合度和共同高频词三项按预设权重计算。 |
| 邻接表与图算法 | [relation_graph.py](library_app/relation_graph.py)、[queue.py](library_app/structures/queue.py) | 邻接表记录同目录的双向边和推荐的有向边。自实现队列用于生成两跳子图；程序还用 BFS 查找少跳路径、用并查集划分资料簇，并用标准库 `heapq` 执行 Dijkstra。 |

单词检索查找包含全部查询词的文档，短语检索则要求分词后的词语相邻。文档的相关度评分由推荐模块计算，不与检索命中混为一套排序。全文检索保留“可能”等常用词；停用词表只用于词频和推荐分析。

## 样例资料与测试

随仓库提供 34 篇原创知识说明，按五个主题目录整理，包含 26 篇 Markdown、5 篇纯文本和 3 篇 Word 文档。若样例资料库无法读取，界面会使用内置的 20 篇演示数据。自动化测试使用 Python 标准库 `unittest`，覆盖自实现数据结构、查找与排序、文件读取、检索、词频、推荐、关系图和界面集成。

## 运行与测试

需要 Python 3.13 或兼容版本。安装依赖并启动程序：

```bash
python -m pip install -r requirements.txt
python main.py
```

Windows 下也可以双击 `运行.bat`。运行测试：

```bash
python -m unittest discover -s tests -v
```

## 目录结构

```text
个人资料库检索系统/
├── library_app/
│   ├── algorithms/    # 快速排序、归并排序、二分查找
│   ├── structures/    # 哈希表、堆、栈、队列、多叉树
│   ├── ui/            # PySide6 界面
│   ├── assets/        # 字体和排序演示图案
│   └── ...            # 读取、分词、检索、词频、推荐、关系图与服务
├── tests/             # unittest 单元与集成测试
├── 样例资料库/         # 34 篇样例文档
├── main.py            # 程序入口
├── stopwords.txt      # 词频与推荐分析停用词
├── requirements.txt   # Python 依赖及版本
└── 运行.bat           # Windows 启动脚本
```

## 许可

项目源码和文档采用 [MIT License](LICENSE)。界面字体 Saira 采用 SIL Open Font License 1.1，见 [字体许可证](library_app/assets/fonts/Saira-OFL.txt)。
