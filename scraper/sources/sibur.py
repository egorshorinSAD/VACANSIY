"""Источник: career.sibur.ru — вакансии СИБУР по финконтроль/УР."""
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone
from scraper.filters import is_relevant, is_excluded_company

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; RiskJobMonitor/1.0; +https://github.com)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

BASE_URL = "https://career.sibur.ru"
VACANCIES_URL = "https://career.sibur.ru/vacancies"

KEYWORDS = [
    "risk", "риск", "risk management", "управление рисками",
    "financial control", "финансовый контрол", "financial controller", "финансовый контролер",
    "budget", "бюджет", "budgeting", "бюджетирован",
    "forecast", "прогноз", "forecasting", "прогнозирован",
    "planning", "планирован", "fp&a", "fp&a",
    "compliance", "комплаенс", "audit", "аудит",
    "internal control", "внутренний контроль", "internal audit", "внутренний аудит",
    "transfer pricing", "трансфертное ценообразование", "tp", "тп"
]

def fetch() -> list[dict]:
    results = []
    
    for kw in KEYWORDS:
        try:
            resp = requests.get(VACANCIES_URL, params={"search": kw}, headers=HEADERS, timeout=15)
            if resp.status_code != 200:
                continue
            
            soup = BeautifulSoup(resp.text, "lxml")
            
            for card in soup.select("[data-vacancy-id], .vacancy-card, .vacancy-item, a[href*='/vacancies/']"):
                try:
                    link_elem = card if card.name == "a" else card.select_one("a[href*='/vacancies/']")
                    if not link_elem or not link_elem.get("href"):
                        continue
                    
                    url = link_elem["href"]
                    if not url.startswith("http"):
                        url = f"{BASE_URL}{url}"
                    
                    title_elem = card.select_one("h2, h3, h4, .vacancy-title, [class*='title']")
                    title = title_elem.get_text(strip=True) if title_elem else ""
                    
                    desc_elem = card.select_one("[class*='description'], [class*='content']")
                    description = desc_elem.get_text(strip=True)[:500] if desc_elem else ""
                    
                    location_elem = card.select_one("[class*='city'], [class*='location']")
                    location = location_elem.get_text(strip=True) if location_elem else "Москва"
                    
                    if not title or not url:
                        continue
                    
                    if not is_relevant(title, description):
                        continue
                    
                    if is_excluded_company("СИБУР") or is_excluded_company("SIBUR"):
                        continue
                    
                    results.append(_normalise({
                        "title": title,
                        "url": url,
                        "description": description,
                        "location": location
                    }))
                except Exception:
                    continue
        except Exception as e:
            print(f"[SIBUR] Ошибка поиск '{kw}': {e}")
            continue
    
    seen, deduped = set(), []
    for r in results:
        if r["url"] not in seen:
            seen.add(r["url"])
            deduped.append(r)
    
    return deduped

def _normalise(raw: dict) -> dict:
    return {
        "name": f"СИБУР: {raw['title']}",
        "url": raw["url"],
        "source": "SIBUR",
        "date_found": datetime.now(timezone.utc).date().isoformat(),
        "company": "СИБУР",
        "title": raw["title"],
        "location": raw.get("location", "Москва"),
        "work_format": "Офис/Гибрид",
        "description": raw.get("description", ""),
        "keywords": ["financial_control", "budgeting", "fp&a", "compliance"]
    }