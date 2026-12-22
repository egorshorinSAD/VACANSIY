"""Главный оркестратор: собирает -> обогащает AI -> сохраняет в SQLite."""
import os
import sys
import yaml
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Добавляем пути
sys.path.insert(0, str(Path(__file__).parent.parent))

from scraper.sources import SOURCES
from storage.sqlite_sync import sync, init_db, export_to_csv
from ai.pipeline import analyse_batch
from ai.memory import load_feedback, build_preference_prompt

def ai_enabled() -> bool:
    return bool(os.environ.get("GEMINI_API_KEY"))

def main():
    print("=" * 60)
    print("  Vacancy Risk Monitor — запуск сбора")
    print("=" * 60)
    
    config = yaml.safe_load((Path(__file__).parent.parent / "config.yaml").read_text(encoding="utf-8"))
    
    # Инициализация БД
    init_db()
    
    # Сбор со всех источников
    all_items = []
    for name, fetch_fn in SOURCES:
        try:
            items = fetch_fn()
            print(f"[{name}] Найдено: {len(items)}")
            all_items.extend(items)
        except Exception as e:
            print(f"[{name}] ОШИБКА: {e}")
    
    # Дедупликация по URL
    seen, deduped = set(), []
    for item in all_items:
        url = item.get("url", "")
        if url and url not in seen:
            seen.add(url)
            deduped.append(item)
    
    print(f"\nВсего уникальных вакансий: {len(deduped)}")
    
    # AI обогащение
    if ai_enabled() and deduped:
        print("\n[AI] Запуск анализа...")
        feedback = load_feedback()
        preference = build_preference_prompt(feedback)
        context_path = Path(__file__).parent.parent / "profile" / "context.md"
        context = context_path.read_text(encoding="utf-8") if context_path.exists() else ""
        deduped = analyse_batch(deduped, context=context, preference_prompt=preference)
    else:
        print("\n[AI] Пропущено — GEMINI_API_KEY не установлен")
    
    # Сохранение
    added, skipped = sync(deduped)
    print(f"\nГотово: добавлено {added}, пропущено (дубликаты) {skipped}")
    
    # Экспорт в CSV для удобства
    export_to_csv("data/vacancies_latest.csv")
    
    # Статистика
    from storage.sqlite_sync import get_vacancies
    new_items = get_vacancies(status="New", limit=50)
    print(f"\nНовых вакансий к рассмотрению: {len(new_items)}")
    for v in new_items[:10]:
        score = v.get('ai_score', 'N/A')
        print(f"  [{score:>3}] {v['company']}: {v['title'][:60]}")
        print(f"       {v['url']}")

if __name__ == "__main__":
    main()