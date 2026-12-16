# Personal Library Search | Data Structures Coursework

This repository contains the code, sample data, and tests for a data structures course project. The program uses a local personal library as its application domain. It reads Markdown, UTF-8 plain text, and Word documents, and applies data structures and search and sorting algorithms to directory traversal, full-text search, word-frequency analysis, and document relationships. The repository also includes the complete course project documentation, from topic selection and task allocation through development and the final presentation.

[Proposal and work breakdown](docs/proposal.md) · [Development design and interfaces](docs/design.md) · [Algorithm index](docs/algorithms.md) · [Technical Q&A](docs/qa.md) · [Interactive presentation](docs/demo.html) (Chinese; open locally after downloading the repository)

## Screenshots

![Library overview](screenshot-dashboard.png)

![Related reading and relationship graph](screenshot.png)

## Data structures and algorithms

| Course topic | Implementation | Use in the program |
| --- | --- | --- |
| Multiway tree and stack | [tree.py](library_app/structures/tree.py), [stack.py](library_app/structures/stack.py), [repository.py](library_app/repository.py) | The multiway tree stores the directory and document hierarchy. A self-implemented stack supports depth-first traversal to collect documents under a directory. |
| Chained hash table | [hash_table.py](library_app/structures/hash_table.py) | A self-implemented hash table stores collisions in bucket lists and resizes when the load factor exceeds 0.75. It is used for word counts, inverted-index lookup, and word IDs. |
| Inverted index and search | [search.py](library_app/search.py), [searching.py](library_app/algorithms/searching.py) | Posting lists are ordered by document ID and store title and body hit positions. Multiword search intersects IDs with two pointers, then uses binary search to locate postings. Phrase search checks consecutive tokens. |
| Min-heap and Top-K | [heap.py](library_app/structures/heap.py) | A self-implemented binary min-heap selects the Top-K frequent words, recommendation candidates, and keywords. |
| Quicksort and merge sort | [sorting.py](library_app/algorithms/sorting.py), [frequency.py](library_app/frequency.py) | A self-implemented three-way quicksort and stable merge sort order the same full set of word counts. Ties are resolved by word order. |
| Term-frequency matrix and recommendation scores | [recommendation.py](library_app/recommendation.py) | A two-dimensional array stores body-word counts by document ID and word ID. Recommendation scores combine directory relationships, body-frequency overlap, and shared high-frequency words using preset weights. |
| Adjacency lists and graph algorithms | [relation_graph.py](library_app/relation_graph.py), [queue.py](library_app/structures/queue.py) | Adjacency lists store bidirectional same-directory edges and directed recommendation edges. A self-implemented queue supports the two-hop subgraph; the program also uses BFS for short paths, disjoint sets for clusters, and the standard-library `heapq` for Dijkstra. |

Word search returns documents containing all query terms; phrase search requires adjacent tokens in order. Relevance scores belong to the recommendation module, not the search results. Full-text search retains common words such as “可能”; the stopword list is used only for frequency and recommendation analysis.

## Sample data and tests

The repository includes 34 original explainers organized into five subject areas: 26 Markdown files, 5 plain-text files, and 3 Word documents. If the sample library cannot be loaded, the interface falls back to 20 built-in demo documents. Automated tests use Python’s standard-library `unittest` and cover the implemented data structures, searching and sorting, file readers, recommendations, graphs, and GUI integration.

## Run and test

Python 3.13 or a compatible version is required. Install dependencies and start the application:

```bash
python -m pip install -r requirements.txt
python main.py
```

On Windows, you can also double-click `运行.bat`. Run the tests with:

```bash
python -m unittest discover -s tests -v
```

## Project structure

```text
personal-library-search/
├── library_app/
│   ├── algorithms/    # quicksort, merge sort, binary search
│   ├── structures/    # hash table, heap, stack, queue, multiway tree
│   ├── ui/            # PySide6 interface
│   ├── assets/        # fonts and sorting-visualization pattern
│   └── ...            # readers, tokenizer, search, frequency, graph, service
├── tests/             # unittest unit and integration tests
├── 样例资料库/         # 34 sample documents
├── main.py            # application entry point
├── stopwords.txt      # analysis stopwords
├── requirements.txt   # pinned Python dependencies
└── 运行.bat           # Windows launcher
```

## License

The source code and project documentation are under the [MIT License](LICENSE). The Saira font uses the SIL Open Font License 1.1; see [the font license](library_app/assets/fonts/Saira-OFL.txt).
