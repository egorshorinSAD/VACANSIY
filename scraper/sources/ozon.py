"""Источник: career.ozon.ru — вакансии Ozon Банк и финтех."""
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone
from scraper.filters import is_relevant, is_excluded_company

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; RiskJobMonitor/1.0; +https://github.com)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

BASE_URL = "https://career.ozon.ru"
FINTECH_URL = "https://career.ozon.ru/fintech/vacancies"
SEARCH_URL = "https://career.ozon.ru/vacancy"

KEYWORDS = [
    "risk", "риск", "risk manager", "risk lead", "head of risk", "risk analyst",
    "portfolio risk", "портфельный риск", "credit risk", "кредитный риск",
    "anti-fraud", "antifraud", "фрод", "антифрод", "fraud",
    "compliance", "комплаенс", "audit", "аудит",
    "internal control", "внутренний контроль", "monitoring", "мониторинг",
    "insurance", "страхование", "modeling", "моделирование", "scoring", "скоринг"
]

def fetch() -> list[dict]:
    results = []
    
    # Парсим fintech вакансии
    try:
        resp = requests.get(FINTECH_URL, headers=HEADERS, timeout=15)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "lxml")
            
            for card in soup.select("[data-vacancy-id], .vacancy-card, .vacancy-item, a[href*='/fintech/vacancy/']"):
                try:
                    link_elem = card if card.name == "a" else card.select_one("a[href*='/fintech/vacancy/']")
                    if not link_elem or not link_elem.get("href"):
                        continue
                    
                    url = link_elem["href"]
                    if not url.startswith("http"):
                        url = f"{BASE_URL}{url}"
                    
                    title_elem = card.select_one("h2, h3, h4, .vacancy-title, [class*='title']")
                    title = title_elem.get_text(strip=True) if title_elem else ""
                    
                    desc_elem = card.select_one("[class*='description'], [class*='content']")
                    description = desc_elem.get_text(strip=True)[:500] if desc_elem else ""
                    
                    if not title or not url:
                        continue
                    
                    if not is_relevant(title, description):
                        continue
                    
                    if is_excluded_company("Ozon"):
                        continue
                    
                    results.append(_normalise({
                        "title": title,
                        "url": url,
                        "description": description,
                        "division": "Ozon Банк"
                    }))
                except Exception:
                    continue
    except Exception as e:
        print(f"[Ozon] Ошибка fintech: {e}")
    
    # Поиск по ключевым словам
    for kw in KEYWORDS[:10]:  # Ограничиваем количество запросов
        try:
            resp = requests.get(SEARCH_URL, params={"q": kw}, headers=HEADERS, timeout=15)
            if resp.status_code != 200:
                continue
            
            soup = BeautifulSoup(resp.text, "lxml")
            
            for card in soup.select("[data-vacancy-id], .vacancy-card, .vacancy-item"):
                try:
                    link_elem = card.select_one("a[href*='/vacancy/']")
                    if not link_elem or not link_elem.get("href"):
                        continue
                    
                    url = link_elem["href"]
                    if not url.startswith("http"):
                        url = f"{BASE_URL}{url}"
                    
                    title_elem = card.select_one("h2, h3, .vacancy-title")
                    title = title_elem.get_text(strip=True) if title_elem else ""
                    
                    desc_elem = card.select_one("[class*='description']")
                    description = desc_elem.get_text(strip=True)[:500] if desc_elem else ""
                    
                    if not title or not url:
                        continue
                    
                    if not is_relevant(title, description):
                        continue
                    
                    if is_excluded_company("Ozon"):
                        continue
                    
                    results.append(_normalise({
                        "title": title,
                        "url": url,
                        "description": description,
                        "division": "Ozon"
                    }))
                except Exception:
                    continue
        except Exception as e:
            print(f"[Ozon] Ошибка поиск '{kw}': {e}")
            continue
    
    # Дубликаты
    seen, deduped = set(), []
    for r in results:
        if r["url"] not in seen:
            seen.add(r["url"])
            deduped.append(r)
    
    return deduped

def _normalise(raw: dict) -> dict:
    return {
        "name": f"Ozon ({raw.get('division', 'Fintech')}): {raw['title']}",
        "url": raw["url"],
        "source": "Ozon",
        "date_found": datetime.now(timezone.utc).date().isoformat(),
        "company": "Ozon (Ozon Банк)",
        "title": raw["title"],
        "location": "Москва",
        "work_format": "Офис/Гибрид",
        "description": raw.get("description", ""),
        "keywords": [raw.get("division", "fintech").lower().replace(" ", "_")]
    }