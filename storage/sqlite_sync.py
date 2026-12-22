"""SQLite хранилище для вакансий — просто, бесплатно, работает везде."""
import sqlite3
import json
from pathlib import Path
from datetime import datetime
from contextlib import contextmanager

DB_PATH = Path(__file__).parent.parent / "data" / "vacancies.db"

@contextmanager
def get_conn():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

def init_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS vacancies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                source TEXT,
                company TEXT,
                title TEXT,
                location TEXT,
                work_format TEXT,
                description TEXT,
                keywords TEXT,  -- JSON array
                date_found TEXT,
                ai_score INTEGER,
                ai_summary TEXT,
                ai_notes TEXT,
                status TEXT DEFAULT 'New',  -- New, Saved, Applied, Interview, Skip, Rejected, Closed
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_vacancies_url ON vacancies(url)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_vacancies_status ON vacancies(status)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_vacancies_ai_score ON vacancies(ai_score)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_vacancies_company ON vacancies(company)")
        conn.commit()

def get_existing_urls() -> set[str]:
    with get_conn() as conn:
        rows = conn.execute("SELECT url FROM vacancies").fetchall()
        return {r["url"] for r in rows}

def push_item(item: dict) -> bool:
    """Добавить или обновить вакансию. Возвращает True если новая."""
    with get_conn() as conn:
        now = datetime.now().isoformat()
        try:
            conn.execute("""
                INSERT INTO vacancies (
                    url, name, source, company, title, location, work_format,
                    description, keywords, date_found, ai_score, ai_summary, ai_notes, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'New', ?, ?)
            """, (
                item.get("url"),
                item.get("name"),
                item.get("source"),
                item.get("company"),
                item.get("title"),
                item.get("location"),
                item.get("work_format"),
                item.get("description"),
                json.dumps(item.get("keywords", []), ensure_ascii=False),
                item.get("date_found"),
                item.get("ai_score"),
                item.get("ai_summary"),
                item.get("ai_notes"),
                now, now
            ))
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            # Уже существует — обновляем ai_score/notes если выше
            existing = conn.execute("SELECT ai_score FROM vacancies WHERE url = ?", (item.get("url"),)).fetchone()
            if existing and item.get("ai_score") and item["ai_score"] > (existing["ai_score"] or 0):
                conn.execute("""
                    UPDATE vacancies SET ai_score = ?, ai_summary = ?, ai_notes = ?, updated_at = ?
                    WHERE url = ?
                """, (item.get("ai_score"), item.get("ai_summary"), item.get("ai_notes"), now, item.get("url")))
                conn.commit()
            return False

def sync(items: list[dict]) -> tuple[int, int]:
    """Синхронизация батча. Возвращает (added, skipped)."""
    init_db()
    existing = get_existing_urls()
    added = skipped = 0
    for item in items:
        if item.get("url") in existing:
            skipped += 1
            continue
        if push_item(item):
            added += 1
            existing.add(item["url"])
        else:
            skipped += 1
    return added, skipped

def get_vacancies(status: str = None, min_score: int = None, limit: int = 100) -> list[dict]:
    """Получить вакансии с фильтрами."""
    with get_conn() as conn:
        query = "SELECT * FROM vacancies WHERE 1=1"
        params = []
        if status:
            query += " AND status = ?"
            params.append(status)
        if min_score is not None:
            query += " AND (ai_score IS NULL OR ai_score >= ?)"
            params.append(min_score)
        query += " ORDER BY ai_score DESC NULLS LAST, date_found DESC LIMIT ?"
        params.append(limit)
        rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]

def update_status(url: str, status: str):
    """Обновить статус вакансии (для обратной связи)."""
    with get_conn() as conn:
        conn.execute("UPDATE vacancies SET status = ?, updated_at = ? WHERE url = ?", 
                     (status, datetime.now().isoformat(), url))
        conn.commit()

def export_to_csv(path: str = "vacancies_export.csv"):
    """Экспорт в CSV для просмотра в Excel."""
    import csv
    vacancies = get_vacancies(limit=1000)
    if not vacancies:
        print("Нет данных для экспорта")
        return
    fieldnames = ["url", "name", "source", "company", "title", "location", "work_format",
                  "date_found", "ai_score", "ai_summary", "ai_notes", "status"]
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for v in vacancies:
            writer.writerow({k: v.get(k, "") for k in fieldnames})
    print(f"Экспортировано {len(vacancies)} вакансий в {path}")