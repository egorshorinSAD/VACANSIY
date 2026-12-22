"""AI пайплайн: батчевый анализ вакансий с учётом профиля и обратной связи."""
import json
import yaml
from pathlib import Path
from ai.client import generate

def analyse_batch(items: list[dict], context: str = "", preference_prompt: str = "") -> list[dict]:
    """Анализирует батч вакансий. Возвращает обогащённые элементы с ai_score/summary/notes."""
    config = yaml.safe_load((Path(__file__).parent.parent / "config.yaml").read_text(encoding="utf-8"))
    ai_cfg = config.get("ai", {})
    model = ai_cfg.get("model", "gemini-2.5-flash")
    rate_limit = ai_cfg.get("rate_limit_seconds", 8.0)
    min_score = ai_cfg.get("min_score", 60)
    batch_size = ai_cfg.get("batch_size", 5)

    # Фильтруем очевидно нерелевантные по required_keywords (быстрый фильтр уже сработал в scraper)
    batches = [items[i:i + batch_size] for i in range(0, len(items), batch_size)]
    print(f"  [AI] {len(items)} вакансий -> {len(batches)} батчей (по {batch_size})")

    enriched = []
    for i, batch in enumerate(batches):
        print(f"  [AI] Батч {i + 1}/{len(batches)}...")
        prompt = _build_prompt(batch, context, preference_prompt, config)
        result = generate(prompt, model=model, rate_limit=rate_limit)

        analyses = result.get("analyses", [])
        for j, item in enumerate(batch):
            ai = analyses[j] if j < len(analyses) else {}
            if ai:
                score = max(0, min(100, int(ai.get("score", 0))))
                if score >= min_score:
                    enriched.append({**item, "ai_score": score, "ai_summary": ai.get("summary", ""), "ai_notes": ai.get("notes", "")})
                else:
                    print(f"    [AI] Отсеяно по минимальному баллу ({score} < {min_score}): {item.get('title', '')[:60]}")
            else:
                enriched.append(item)

    return enriched

def _build_prompt(batch, context, preference_prompt, config):
    priorities = config.get("priorities", [])
    exclusions = config.get("exclusions", {})

    items_text = "\n\n".join(
        f"Вакансия {i+1}:\n"
        f"  Компания: {item.get('company', '')}\n"
        f"  Название: {item.get('title', '')}\n"
        f"  Локация: {item.get('location', '')}\n"
        f"  Формат: {item.get('work_format', '')}\n"
        f"  Описание: {item.get('description', '')[:800]}"
        for i, item in enumerate(batch)
    )

    return f"""Проанализируй эти {len(batch)} вакансий и верни JSON.

# Вакансии
{items_text}

# Профиль кандидата (контекст)
{context[:3000] if context else "Не предоставлен"}

# Приоритеты кандидата (используй для скоринга)
{chr(10).join(f"- {p}" for p in priorities)}

# Исключения
- Не рассматривать банки (Сбербанк, Альфа-Банк, ВТБ, Газпромбанк, Тинькофф/Т-Банк, МКБ, Уралсиб, Совкомбанк, Промсвязьбанк, Открытие, Россельхозбанк и др.)
- Дочерние компании банков — РАЗРЕШЕНО (Ozon Банк, Яндекс Финтех, Т-Банк и т.д.)

{preference_prompt}

# Инструкции
Верни: {{"analyses": [{{"score": <0-100>, "summary": "<2-3 предложения почему подходит/не подходит>", "notes": "<ключевые совпадения/расхождения>"}} для каждой вакансии в порядке]}}

Критерии скоринга:
- 90-100: Идеальный матч — целевая позиция, все ключевые навыки совпадают, приоритетный работодатель
- 80-89: Очень хороший — близко к целевой, 80%+ навыков, хороший работодатель
- 70-79: Хороший — частичное совпадение, смежная позиция, приемлемый работодатель
- 60-69: Слабый — только базовые навыки, нецелевая позиция
- <60: Не подходит — нецелевая позиция, не те навыки, исключённый работодатель

Учитывай:
1. Соответствие целевым позициям (Руководитель УР / Старший менеджер УР / Портфельный риск-менеджер / Антифрод-лид / Комплаенс / Внутренний аудит)
2. Наличие ключевых навыков: количественная оценка, сценарное моделирование, реестр рисков, нормативная документация, работа с ЦБ/регуляторами, отчетность для Правления, SQL/BI, FP&A, скоринг, антифрод, ISO 27001/SOC2, GRC/SGRC
3. Приоритетность работодателя (список в приоритетах)
4. Исключения (банки — ноль баллов, дочерние — ок)
5. Формат работы (гибрид/офис Москва — плюс, удаленно — нейтрально, релокация — минус)
6. Сеньорность (Senior/Lead/Head — плюс, Junior — минус)
"""