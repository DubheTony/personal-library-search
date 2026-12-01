# Personal Library Search

[中文](README.md) | [English](README.en.md)

An offline document search and recommendation tool for Windows. It reads local Markdown files, UTF-8 plain text, and Word documents to help you find material by content and discover related documents.

## Screenshot

![Startup screen](screenshot-splash.png)

![Directory overview: preview, last accessed, reading footprint, and format distribution (demo data)](screenshot-dashboard.png)

![Related reading, last read, and recommendation reasons (demo data)](screenshot.png)

## Features

- Browse documents by directory, with a preview, continue-reading, last-accessed documents, reading footprint, and format distribution in the overview.
- Search full text with multiple keywords and see matching documents, locations, and context; phrase search is also available.
- Count word frequencies for a document or directory and compare the results of two sorting algorithms.
- Recommend documents based on directory relationships, text frequencies, and shared high-frequency words; lead with a related-reading list and one reason, with the graph as an optional view.
- Process documents locally without uploading them.

## Current status

The repository includes document readers, tokenization, inverted-index search, word-frequency analysis, related-document recommendations, a shared service interface, automated tests, and a PySide6 desktop interface. Its sample library contains 34 original knowledge explainers organized into five subject areas.

## Desktop interface

Install dependencies and start the application:

```bash
python -m pip install -r requirements.txt
python main.py
```

On Windows, you can also double-click `运行.bat`.

The interface prefers the real `LibraryService`. If there is no `样例资料库/` directory in the project root or the real service fails to load, it falls back to 20 built-in demo documents. The window title and the top bar mark “演示数据” (demo data) so you can try the interface immediately. Add real documents to `样例资料库/` to use the real backend automatically.

The interface has three sections: directory, word frequency, and recommendations. The top search box supports word search and exact phrase search; submitting it opens a separate results view with snippets, hit positions, highlights, and document opening. The directory view shows a combined folder/document tree and a dashboard with a document preview, continue reading, last-accessed documents, reading footprint, and format distribution; usage is stored locally only. The word-frequency view shows the 20 most frequent words in two columns, an animated word-frequency word cloud, the Top-10 min-heap, and count-height bar animations for quick/merge sort (auto-played on first selection, hatch-filled bars, black borders while sorting and yellow borders when complete, about 5–7 seconds). The recommendation view leads with five related documents, last-read context, and one reason per item; weight switching, association paths, clusters, and the two-hop graph remain available in the optional graph view. Documents open in a separate reading view with a collapsible directory and can be set as the recommendation start. The recommendation graph uses soft monochrome convex hulls to group clusters; the word cloud keeps the 20-word list. Demo data does not show sort timings; the real service shows measured times. A startup screen appears first and leads into a full-screen main window once the library is loaded; F11 toggles full screen, and Esc leaves it when no back/close action is pending. The interface uses Saira with a Chinese sans for text, and one acid-yellow accent used only for current, actionable, and alert fills; text and rules stay ink. Switching between directory, word frequency, and recommendations uses a yellow mask: cover the old page, switch underneath, then reveal. The left rail is wider for easier targets. The word cloud and format bar use short mechanical motion. Buttons and clickable cards keep a 7 px bottom-right cut corner; text links, tree rows, and content cards stay square. No English eyebrow labels were added. In the top-right corner, you can switch between the “纸质档案”, “观察台”, and “制图台” visual themes. The `− / percentage / +` controls at the top zoom the entire page from 85% to 150% (125% by default). You can also use `Ctrl + mouse wheel`, `Ctrl+=`, `Ctrl+-`, or `Ctrl+0`.

The sample library is included in the repository in Markdown, plain-text, and Word formats.

## Install and test

Requires Python 3.13 or a compatible version.

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

Current tests cover core data structures, readers, service integration, and smoke tests using the GUI's demo data.

## Dependencies

PySide6, jieba, and python-docx. See `requirements.txt` for specific versions.

## License

Original source code and documentation in this repository are under the [MIT License](LICENSE).
