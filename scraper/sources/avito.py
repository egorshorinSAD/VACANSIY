"""Источник: career.avito.com — парсинг вакансий по УР/финтеч."""
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone
from scraper.filters import is_relevant, is_excluded_company

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; RiskJobMonitor/1.0; +https://github.com)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

BASE_URL = "https://career.avito.com"
SEARCH_URL = "https://career.avito.com/vacancies"

KEYWORDS = [
    "risk", "риск", "compliance", "комплаенс", "fraud", "фрод", "anti-fraud",
    "internal control", "внутренний контроль", "audit", "аудит"
]

def fetch() -> list[dict]:
    results = []
    
    for kw in KEYWORDS:
        try:
            resp = requests.get(
                f"{SEARCH_URL}",
                params={"q": kw, "team": "fintekh"},
                headers=HEADERS,
                timeout=15
            )
            if resp.status_code != 200:
                continue
                
            soup = BeautifulSoup(resp.text, "lxml")
            
            # Парсим карточки вакансий
            for card in soup.select("[data-vacancy-id], .vacancy-card, .vacancy-item, [class*='vacancy']"):
                try:
                    title_elem = card.select_one("h2, h3, .vacancy-title, [class*='title']")
                    title = title_elem.get_text(strip=True) if title_elem else ""
                    
                    link_elem = card.select_one("a[href*='/vacancies/']")
                    url = link_elem["href"] if link_elem and link_elem.get("href") else ""
                    if url and not url.startswith("http"):
                        url = f"{BASE_URL}{url}"
                    
                    desc_elem = card.select_one(".vacancy-description, .description, [class*='description']")
                    description = desc_elem.get_text(strip=True)[:500] if desc_elem else ""
                    
                    location_elem = card.select_one("[class*='location'], [class*='city']")
                    location = location_elem.get_text(strip=True) if location_elem else "Москва"
                    
                    format_elem = card.select_one("[class*='format'], [class*='remote']")
                    work_format = format_elem.get_text(strip=True) if format_elem else "Гибрид"
                    
                    if not title or not url:
                        continue
                    
                    if not is_relevant(title, description):
                        continue
                    
                    if is_excluded_company("Авито"):
                        continue
                    
                    results.append(_normalise({
                        "title": title,
                        "url": url,
                        "description": description,
                        "location": location,
                        "work_format": work_format,
                        "source_keyword": kw
                    }))
                except Exception:
                    continue
                    
        except Exception as e:
            print(f"[Avito] Ошибка поиска '{kw}': {e}")
            continue
    
    # Дубликаты по URL
    seen, deduped = set(), []
    for r in results:
        if r["url"] not in seen:
            seen.add(r["url"])
            deduped.append(r)
    
    return deduped

def _normalise(raw: dict) -> dict:
    return {
        "name": f"Авито: {raw['title']}",
        "url": raw["url"],
        "source": "Avito",
        "date_found": datetime.now(timezone.utc).date().isoformat(),
        "company": "Авито",
        "title": raw["title"],
        "location": raw.get("location", "Москва"),
        "work_format": raw.get("work_format", "Гибрид"),
        "description": raw.get("description", ""),
        "keywords": [raw.get("source_keyword", "risk")]
    }