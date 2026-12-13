"""Persistent preferences and a short note from the previous conversation."""
import re
import sqlite3
from pathlib import Path

TOPICS = {
    "drink": ("饮品", "饮料", "喝", "茶", "咖啡", "drink", "tea", "coffee"),
    "food": ("食物", "吃", "菜", "food", "meal"),
    "color": ("颜色", "color", "colour"),
}
RECALL = ("记得", "我喜欢", "偏好", "上次", "remember", "favorite", "prefer")


def terms(text):
    return set(re.findall(r"[a-z0-9]+|[\u4e00-\u9fff]{2,}", text.casefold()))


def matches(needle, text):
    return needle in text if not needle.isascii() else needle in terms(text)


class MemoryStore:
    def __init__(self, path):
        path = Path(path).expanduser()
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, timeout=3)
        try:
            self.db.executescript("""
                CREATE TABLE IF NOT EXISTS preferences (key TEXT PRIMARY KEY, value TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS summary (id INTEGER PRIMARY KEY CHECK(id=1), text TEXT NOT NULL);
            """)
        except sqlite3.Error:
            self.close()
            raise

    def close(self):
        self.db.close()

    @staticmethod
    def key(text):
        key = text.strip().casefold()
        if not re.fullmatch(r"[\w-]{1,40}", key):
            raise ValueError("偏好名最多 40 个字符，只能含文字、数字、下划线或连字符。")
        return key

    def remember(self, key, value):
        key = self.key(key)
        value = value.strip()
        if not 1 <= len(value) <= 100:
            raise ValueError("偏好值必须有 1 到 100 个字符。")
        with self.db:
            self.db.execute(
                "INSERT INTO preferences VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (key, value),
            )
            self.db.execute("DELETE FROM summary")

    def forget(self, key):
        with self.db:
            count = self.db.execute("DELETE FROM preferences WHERE key=?", (self.key(key),)).rowcount
            self.db.execute("DELETE FROM summary")
        return bool(count)

    def save_summary(self, text):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO summary VALUES (1, ?)", (text[:100],))

    def retrieve(self, query):
        query = query.casefold()
        recall = any(word in query for word in RECALL)
        query_terms = terms(query)
        ranked = []
        for key, value in self.db.execute("SELECT key, value FROM preferences ORDER BY key"):
            key_terms = terms(key)
            topics = [topic for topic, aliases in TOPICS.items()
                      if topic in key_terms or any(alias in key for alias in aliases if not alias.isascii())]
            score = 3 * bool(key_terms & query_terms or key in query)
            score += 2 * any(matches(alias, query) for topic in topics for alias in TOPICS[topic])
            score += bool(value.casefold() in query)
            if score or recall:
                ranked.append((score, key, value))
        preferences = {key: value for _, key, value in sorted(ranked, key=lambda row: -row[0])[:3]}
        row = self.db.execute("SELECT text FROM summary WHERE id=1").fetchone()
        summary = row[0] if row and (recall or bool(terms(row[0]) & query_terms)) else ""
        return preferences, summary
