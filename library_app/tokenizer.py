"""使用 jieba 精确模式分词并保留字符偏移；检索与分析可选择不同停用词策略。"""

from __future__ import annotations

from pathlib import Path

import jieba

# 从当前包的 models 模块导入分词项类型。
from .models import Token


class Tokenizer:
    """按需过滤停用词，查询和建索引时使用同样的分词规则。"""

    def __init__(self, stopwords_path: Path) -> None:
        self.stopwords_path = stopwords_path
        self._stopwords = self._load_stopwords(stopwords_path)

    @staticmethod  # 不接收 self，只用显式传入的参数。
    def _load_stopwords(path: Path) -> set[str]:
        """每行读一个词；跳过空行和以 # 开头的注释。"""
        words: set[str] = set()
        for line in path.read_text(encoding="utf-8").splitlines():
            word = line.strip().casefold()
            if word and not word.startswith("#"):
                words.add(word)
        return words

    def tokenize(self, text: str, keep_stopwords: bool = False) -> list[Token]:
        """返回词和原输入中的字符下标；只有检索传 keep_stopwords=True。

        两种用法都跳过没有字母或数字成分的词项，包括单独的空白和标点。
        casefold 统一比较用的词形，不改变原文字或 start/end 的坐标。
        """
        tokens: list[Token] = []
        for word, start, end in jieba.tokenize(text, mode="default"):
            normalized = word.casefold()
            if not normalized.strip():
                continue
            if not keep_stopwords and normalized in self._stopwords:
                continue
            if not any(character.isalnum() for character in normalized):
                continue
            tokens.append(Token(normalized, start, end))
        return tokens
