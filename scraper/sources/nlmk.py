"""Источник: career.nlmk.com — вакансии НЛМК по УР."""
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone
from scraper.filters import is_relevant, is_excluded_company

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; RiskJobMonitor/1.0; +https://github.com)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

BASE_URL = "https://career.nlmk.com"
VACANCIES_URL = "https://career.nlmk.com/vacancy"
FILTER_URL = "https://career.nlmk.com/vacancy/filter/section_code-is-korporativnye-funktsii/specialisation-is-risk_management_and_compliance/apply/"

KEYWORDS = [
    "risk", "риск", "управление рисками", "risk management", "risk manager",
    "risk lead", "head of risk", "портфельный", "portfolio", "credit risk",
    "market risk", "operational risk", "investment risk", "инвестиционный риск",
    "internal audit", "внутренний аудит", "compliance", "комплаенс",
    "internal control", "внутренний контроль", "risk methodology", "методология риск",
    "risk map", "карта риск", "stress test", "стресс-тест", "scenario", "сценарн"
]

def fetch() -> list[dict]:
    results = []
    
    # Сначала пробуем отфильтрованную страницу
    urls_to_check = [FILTER_URL, VACANCIES_URL + "/?search=risk", VACANCIES_URL + "/?search=риск"]
    
    for url in urls_to_check:
        try:
            resp = requests.get(url, headers=HEADERS, timeout=15)
            if resp.status_code != 200:
                continue
            
            soup = BeautifulSoup(resp.text, "lxml")
            
            for card in soup.select("[data-vacancy-id], .vacancy-card, .vacancy-item, [class*='vacancy'], article"):
                try:
                    title_elem = card.select_one("h2, h3, .vacancy-title, a[href*='/vacancy/detail/']")
                    title = title_elem.get_text(strip=True) if title_elem else ""
                    
                    link_elem = card.select_one("a[href*='/vacancy/detail/']")
                    url = link_elem["href"] if link_elem and link_elem.get("href") else ""
                    if url and not url.startswith("http"):
                        url = f"{BASE_URL}{url}"
                    
                    desc_elem = card.select_one("[class*='description'], [class*='content']")
                    description = desc_elem.get_text(strip=True)[:500] if desc_elem else ""
                    
                    location_elem = card.select_one("[class*='city'], [class*='location']")
                    location = location_elem.get_text(strip=True) if location_elem else "Москва"
                    
                    if not title or not url:
                        continue
                    
                    if not is_relevant(title, description):
                        continue
                    
                    if is_excluded_company("НЛМК"):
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
            print(f"[NLMK] Ошибка {url}: {e}")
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
        "name": f"НЛМК: {raw['title']}",
        "url": raw["url"],
        "source": "NLMK",
        "date_found": datetime.now(timezone.utc).date().isoformat(),
        "company": "НЛМК",
        "title": raw["title"],
        "location": raw.get("location", "Москва"),
        "work_format": "Гибрид",
        "description": raw.get("description", ""),
        "keywords": ["risk", "risk_management"]
    }