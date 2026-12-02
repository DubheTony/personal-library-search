"""本机打开记录测试。"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from library_app.usage import UsageStore

TEMP_ROOT = Path(__file__).resolve().parents[1] / "_临时"
TEMP_ROOT.mkdir(exist_ok=True)


class UsageStoreTests(unittest.TestCase):
    def test_record_top_persist_filter_and_clear(self) -> None:
        with tempfile.TemporaryDirectory(dir=TEMP_ROOT) as temp:
            path = Path(temp) / "usage.json"
            store = UsageStore(path)
            self.assertEqual(store.top(), [])
            self.assertIsNone(store.last_opened())

            store.record_open("A/one/aa.txt")
            store.record_open("A/one/aa.txt")
            store.record_open("B/one/dd.txt")
            self.assertEqual(store.stats("A/one/aa.txt")[0], 2)
            self.assertEqual(store.stats("B/one/dd.txt")[0], 1)

            top = store.top(3, {"A/one/aa.txt", "B/one/dd.txt"})
            self.assertEqual(top[0][0], "A/one/aa.txt")
            self.assertEqual(top[0][1], 2)
            self.assertEqual(store.last_opened(), "B/one/dd.txt")

            reloaded = UsageStore(path)
            self.assertEqual(reloaded.stats("A/one/aa.txt")[0], 2)
            filtered = reloaded.top(3, {"B/one/dd.txt"})
            self.assertEqual([item[0] for item in filtered], ["B/one/dd.txt"])
            self.assertEqual(reloaded.last_opened({"A/one/aa.txt"}), "A/one/aa.txt")

            reloaded.clear()
            self.assertEqual(reloaded.top(), [])
            self.assertIsNone(reloaded.last_opened())

    def test_malformed_entries_are_ignored_and_clear_stays_safe(self) -> None:
        with tempfile.TemporaryDirectory(dir=TEMP_ROOT) as temp:
            path = Path(temp) / "usage.json"
            path.write_text(
                '{"version": 1, "documents": {"bad.txt": "oops", '
                '"good.txt": {"count": "2", "last_opened": 123}}}',
                encoding="utf-8",
            )
            store = UsageStore(path)
            self.assertEqual(store.stats("bad.txt"), (0, None))
            self.assertEqual(store.stats("good.txt"), (2, None))
            self.assertEqual(store.top(), [("good.txt", 2, None)])
            store.clear()
            self.assertEqual(store.summary(), (0, 0, None))

    def test_recent_and_summary(self) -> None:
        with tempfile.TemporaryDirectory(dir=TEMP_ROOT) as temp:
            path = Path(temp) / "usage.json"
            store = UsageStore(path)
            store.record_open("A/one/aa.txt")
            store.record_open("B/one/bb.txt")
            store.record_open("B/one/bb.txt")
            store.record_open("C/one/cc.txt")

            recent = store.recent(2)
            self.assertEqual([item[0] for item in recent], ["C/one/cc.txt", "B/one/bb.txt"])
            self.assertEqual(store.recent(5, {"A/one/aa.txt"})[0][0], "A/one/aa.txt")
            self.assertEqual(store.recent(2, {"A/one/aa.txt"}), [("A/one/aa.txt", 1, store.stats("A/one/aa.txt")[1])])

            total, opened, last = store.summary()
            self.assertEqual(total, 4)
            self.assertEqual(opened, 3)
            self.assertEqual(last, store.stats("C/one/cc.txt")[1])
            self.assertEqual(store.summary({"A/one/aa.txt"}), (1, 1, store.stats("A/one/aa.txt")[1]))


if __name__ == "__main__":
    unittest.main()
