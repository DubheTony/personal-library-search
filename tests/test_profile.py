"""本机资料卡的校验与持久化测试。"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from library_app.profile import (
    MAX_NAME_CHARS,
    Profile,
    ProfileStore,
    validate_name,
)

TEMP_ROOT = Path(__file__).resolve().parents[1] / "_临时"
TEMP_ROOT.mkdir(exist_ok=True)


class ProfileTests(unittest.TestCase):
    def test_validate_name_limits(self) -> None:
        self.assertEqual(validate_name("  ATLAS  ")[:2], (True, "ATLAS"))
        self.assertFalse(validate_name("")[0])
        self.assertFalse(validate_name("一" * (MAX_NAME_CHARS + 1))[0])
        self.assertTrue(validate_name("一" * 8)[0])
        self.assertFalse(validate_name("一" * 9)[0])

    def test_store_round_trip_and_bad_payload(self) -> None:
        with tempfile.TemporaryDirectory(dir=TEMP_ROOT) as temp:
            path = Path(temp) / "profile.json"
            store = ProfileStore(path)
            self.assertEqual(store.load(), Profile())
            self.assertTrue(store.save(Profile("档案员", "orbit")))
            self.assertEqual(store.load(), Profile("档案员", "orbit"))
            path.write_text('{"name": 3, "avatar": "unknown"}', encoding="utf-8")
            self.assertEqual(store.load(), Profile())


if __name__ == "__main__":
    unittest.main()
