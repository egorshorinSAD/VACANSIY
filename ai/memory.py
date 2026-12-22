"""Обучение на обратной связи пользователя."""
import json
from pathlib import Path

FEEDBACK_PATH = Path(__file__).parent.parent / "data" / "feedback.json"

def load_feedback() -> dict:
    if FEEDBACK_PATH.exists():
        try:
            return json.loads(FEEDBACK_PATH.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            pass
    return {"positive": [], "negative": []}

def save_feedback(fb: dict):
    FEEDBACK_PATH.parent.mkdir(parents=True, exist_ok=True)
    FEEDBACK_PATH.write_text(json.dumps(fb, ensure_ascii=False, indent=2), encoding="utf-8")

def add_feedback(item_title: str, item_url: str, item_company: str, status: str):
    """Добавить отзыв пользователя. status: 'positive' или 'negative'"""
    fb = load_feedback()
    entry = {
        "title": item_title,
        "url": item_url,
        "company": item_company,
        "date": str(Path(__file__).parent.parent / "data" / "feedback.json")  # placeholder
    }
    from datetime import datetime
    entry["date"] = datetime.now().isoformat()
    
    if status == "positive":
        fb.setdefault("positive", []).append(entry)
    elif status == "negative":
        fb.setdefault("negative", []).append(entry)
    
    # Ограничиваем историю
    max_hist = 50
    fb["positive"] = fb["positive"][-max_hist:]
    fb["negative"] = fb["negative"][-max_hist:]
    
    save_feedback(fb)

def build_preference_prompt(feedback: dict, max_examples: int = 10) -> str:
    """Преобразовать историю в промпт-смещение для AI."""
    lines = []
    if feedback.get("positive"):
        lines.append("# Вакансии, которые пользователю ПОНРАВИЛИСЬ (позитивный сигнал):")
        for e in feedback["positive"][-max_examples:]:
            lines.append(f"- {e['company']}: {e['title']}")
    if feedback.get("negative"):
        lines.append("\n# Вакансии, которые пользователь ОТКЛОНИЛ (негативный сигнал):")
        for e in feedback["negative"][-max_examples:]:
            lines.append(f"- {e['company']}: {e['title']}")
    if lines:
        lines.append("\nИспользуй эти паттерны для смещения скоринга новых вакансий.")
    return "\n".lines(lines) if lines else ""