"""本机打开记录：用于目录概览的“继续上次”“上次访问”和“阅读足迹”。

记录只保存在本机，不上传；按相对路径保存，文档改名/删除后旧记录会被忽略。
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Iterable


def default_usage_path() -> Path:
    return Path(__file__).resolve().parents[1] / ".atlas_usage.json"


class UsageStore:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self._documents: dict[str, dict] = {}
        self._load()

    def _load(self) -> None:
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self._documents = {}
            return
        documents = payload.get("documents") if isinstance(payload, dict) else None
        if not isinstance(documents, dict):
            self._documents = {}
            return
        # 旧版本或手工改坏的文件里，值可能不是对象；这里先清洗，
        # 避免“清除记录”在读取统计时因为 entry.get 崩溃。
        cleaned: dict[str, dict] = {}
        for relative_path, entry in documents.items():
            if not isinstance(relative_path, str) or not isinstance(entry, dict):
                continue
            try:
                count = int(entry.get("count", 0))
            except (TypeError, ValueError):
                count = 0
            last = entry.get("last_opened")
            cleaned[relative_path] = {
                "count": max(0, count),
                "last_opened": last if isinstance(last, str) else None,
            }
        self._documents = cleaned

    def _save(self) -> None:
        payload = {"version": 1, "documents": self._documents}
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_name(self.path.name + ".tmp")
            temporary.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            temporary.replace(self.path)
        except OSError:
            pass

    def record_open(self, relative_path: str) -> None:
        if not relative_path:
            return
        entry = self._documents.get(relative_path)
        if not isinstance(entry, dict):
            entry = {}
        try:
            count = int(entry.get("count", 0))
        except (TypeError, ValueError):
            count = 0
        self._documents[relative_path] = {
            "count": count + 1,
            "last_opened": datetime.now().isoformat(timespec="microseconds"),
        }
        self._save()

    def stats(self, relative_path: str) -> tuple[int, str | None]:
        entry = self._documents.get(relative_path)
        if not isinstance(entry, dict):
            return 0, None
        try:
            count = max(0, int(entry.get("count", 0)))
        except (TypeError, ValueError):
            count = 0
        last = entry.get("last_opened")
        return count, last if isinstance(last, str) else None

    def top(
        self,
        limit: int = 3,
        existing_paths: Iterable[str] | None = None,
    ) -> list[tuple[str, int, str | None]]:
        allowed = set(existing_paths) if existing_paths is not None else None
        items: list[tuple[str, int, str | None]] = []
        for relative_path in self._documents:
            if allowed is not None and relative_path not in allowed:
                continue
            count, last = self.stats(relative_path)
            items.append((relative_path, count, last))
        items.sort(key=lambda item: item[0])
        items.sort(key=lambda item: item[2] or "", reverse=True)
        items.sort(key=lambda item: item[1], reverse=True)
        return items[:limit]

    def recent(
        self,
        limit: int = 3,
        existing_paths: Iterable[str] | None = None,
    ) -> list[tuple[str, int, str | None]]:
        """按最近打开时间倒序，用于“上次访问”。"""
        allowed = set(existing_paths) if existing_paths is not None else None
        items: list[tuple[str, int, str | None]] = []
        for relative_path in self._documents:
            if allowed is not None and relative_path not in allowed:
                continue
            count, last = self.stats(relative_path)
            if last:
                items.append((relative_path, count, last))
        items.sort(key=lambda item: (item[2] or "", item[0]), reverse=True)
        return items[:limit]

    def summary(
        self,
        existing_paths: Iterable[str] | None = None,
    ) -> tuple[int, int, str | None]:
        """返回累计打开次数、已读文档数、最近一次打开时间。"""
        allowed = set(existing_paths) if existing_paths is not None else None
        total = 0
        opened = 0
        latest: str | None = None
        for relative_path in self._documents:
            if allowed is not None and relative_path not in allowed:
                continue
            count, last = self.stats(relative_path)
            total += count
            opened += 1
            if last and (latest is None or last > latest):
                latest = last
        return total, opened, latest

    def last_opened(self, existing_paths: Iterable[str] | None = None) -> str | None:
        allowed = set(existing_paths) if existing_paths is not None else None
        latest_path = None
        latest_time = ""
        for relative_path in self._documents:
            if allowed is not None and relative_path not in allowed:
                continue
            _, last = self.stats(relative_path)
            if last and last >= latest_time:
                latest_time = last
                latest_path = relative_path
        return latest_path

    def clear(self) -> None:
        self._documents = {}
        self._save()
