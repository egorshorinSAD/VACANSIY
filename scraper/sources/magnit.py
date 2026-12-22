"""Источник: magnit.tech — вакансии MAGNIT TECH (антифрод, риски, ИБ)."""
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone
from scraper.filters import is_relevant, is_excluded_company

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; RiskJobMonitor/1.0; +https://github.com)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

BASE_URL = "https://magnit.tech"
VACANCIES_URL = "https://magnit.tech/vacancies"

KEYWORDS = [
    "antifraud", "anti-fraud", "fraud", "фрод", "антифрод",
    "risk", "риск", "risk manager", "risk lead", "risk analyst",
    "security", "безопасность", "information security", "информационная безопасность",
    "compliance", "комплаенс", "audit", "аудит",
    "internal control", "внутренний контроль"
]

def fetch() -> list[dict]:
    results = []
    
    try:
        resp = requests.get(VACANCIES_URL, headers=HEADERS, timeout=15)
        if resp.status_code != 200:
            return results
        
        soup = BeautifulSoup(resp.text, "lxml")
        
        # Карточки вакансий на magnit.tech
        for card in soup.select("[data-vacancy-id], .vacancy-card, .vacancy-item, a[href*='/vacancies/']"):
            try:
                # Находим ссылку на вакансию
                link_elem = card if card.name == "a" else card.select_one("a[href*='/vacancies/']")
                if not link_elem or not link_elem.get("href"):
                    continue
                
                url = link_elem["href"]
                if not url.startswith("http"):
                    url = f"{BASE_URL}{url}"
                
                # Заголовок
                title_elem = card.select_one("h2, h3, h4, .vacancy-title, [class*='title']")
                title = title_elem.get_text(strip=True) if title_elem else ""
                
                # Если заголовка нет в карточке, попробуем достать из URL
                if not title:
                    # URL вида /vacancies/3133
                    title = url.split("/")[-1]
                
                # Описание (если есть в карточке)
                desc_elem = card.select_one("[class*='description'], [class*='content'], p")
                description = desc_elem.get_text(strip=True)[:500] if desc_elem else ""
                
                # Локация/формат
                location_elem = card.select_one("[class*='location'], [class*='city'], [class*='format']")
                location = location_elem.get_text(strip=True) if location_elem else "Москва/Краснодар"
                work_format = "Гибрид/Офис/Удаленно" if "удал" in (location_elem.get_text().lower() if location_elem else "") else "Гибрид/Офис"
                
                if not is_relevant(title, description):
                    continue
                
                if is_excluded_company("Магнит"):
                    continue
                
                results.append(_normalise({
                    "title": title,
                    "url": url,
                    "description": description,
                    "location": location,
                    "work_format": work_format
                }))
            except Exception:
                continue
                
    except Exception as e:
        print(f"[Magnit TECH] Ошибка: {e}")
    
    # Дубликаты
    seen, deduped = set(), []
    for r in results:
        if r["url"] not in seen:
            seen.add(r["url"])
            deduped.append(r)
    
    return deduped

def _normalise(raw: dict) -> dict:
    return {
        "name": f"Магнит TECH: {raw['title']}",
        "url": raw["url"],
        "source": "Magnit TECH",
        "date_found": datetime.now(timezone.utc).date().isoformat(),
        "company": "Магнит (MAGNIT TECH)",
        "title": raw["title"],
        "location": raw.get("location", "Москва/Краснодар"),
        "work_format": raw.get("work_format", "Гибрид/Офис/Удаленно"),
        "description": raw.get("description", ""),
        "keywords": ["antifraud", "risk", "security"]
    }