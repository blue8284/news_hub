import json
import os
import sqlite3
import tomllib
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

TOPIC_DIR = Path(os.getenv('NEWS_CONFIG_DIR', 'config/topics'))
DB_PATH = Path(os.getenv('NEWS_DB', 'data/news.sqlite3'))


def now():
    return datetime.now(timezone.utc)


def topics():
    configs = []
    for path in sorted(TOPIC_DIR.glob('*.toml')):
        with path.open('rb') as file:
            topic = tomllib.load(file)
        if topic.get('enabled', True):
            configs.append(topic)
    if len({topic['id'] for topic in configs}) != len(configs):
        raise ValueError('Mỗi tệp chủ đề cần có ID riêng.')
    return configs


@contextmanager
def database():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH, timeout=20)
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            connection.executescript("""
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS articles (
                    url TEXT PRIMARY KEY, published TEXT NOT NULL, payload TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS articles_published ON articles (published);
                CREATE TABLE IF NOT EXISTS refresh (
                    id INTEGER PRIMARY KEY CHECK (id = 1), payload TEXT NOT NULL
                );
            """)
            yield connection
    finally:
        connection.close()


def cached_articles(days=30):
    cutoff = (now() - timedelta(days=days)).isoformat()
    with database() as connection:
        rows = connection.execute(
            'SELECT payload FROM articles WHERE published >= ? ORDER BY published DESC', (cutoff,)
        ).fetchall()
    return [json.loads(row['payload']) for row in rows]


def read_dashboard():
    configs = topics()
    with database() as connection:
        row = connection.execute('SELECT payload FROM refresh WHERE id = 1').fetchone()
    status = json.loads(row['payload']) if row else {}
    cutoffs = {
        topic['id']: (now() - timedelta(hours=topic.get('lookback_hours', 168))).isoformat()
        for topic in configs
    }
    articles = cached_articles(max([30, *[topic.get('lookback_hours', 168) / 24 for topic in configs]]))
    for article in articles:
        article['topics'] = [
            key for key in article['topics'] if key in cutoffs and article['published'] >= cutoffs[key]
        ]
        article['topic_tags'] = {key: article['topic_tags'][key] for key in article['topics']}
    return configs, [article for article in articles if article['topics']], status


def save_refresh(articles, status, retention):
    cutoff = (now() - timedelta(days=retention)).isoformat()
    with database() as connection:
        connection.executemany(
            'INSERT OR REPLACE INTO articles VALUES (?, ?, ?)',
            [(article['url'], article['published'], json.dumps(article, ensure_ascii=False)) for article in articles],
        )
        connection.execute('DELETE FROM articles WHERE published < ?', (cutoff,))
        connection.execute('INSERT OR REPLACE INTO refresh VALUES (1, ?)', (json.dumps(status),))
