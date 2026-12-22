"""Источник: careers.t2.ru — вакансии Т2 (Tele2) по скоринг/риск-политики/фрод."""
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone
from scraper.filters import is_relevant, is_excluded_company

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; RiskJobMonitor/1.0; +https://github.com)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

BASE_URL = "https://careers.t2.ru"
VACANCIES_URL = "https://careers.t2.ru/vacancies"

KEYWORDS = [
    "risk", "риск", "risk manager", "risk lead", "head of risk",
    "scoring", "скоринг", "risk policy", "risk policies", "риск-политик",
    "fraud", "фрод", "antifraud", "anti-fraud", "anti-frod",
    "credit risk", "кредитный риск", "portfolio risk", "портфельный риск",
    "model validation", "валидация моделей", "model calibration", "калибровка моделей",
    "compliance", "комплаенс", "audit", "аудит",
    "internal control", "внутренний контроль"
]

def fetch() -> list[dict]:
    results = []
    
    for kw in KEYWORDS:
        try:
            resp = requests.get(VACANCIES_URL, params={"search": kw}, headers=HEADERS, timeout=15)
            if resp.status_code != 200:
                continue
            
            soup = BeautifulSoup(resp.text, "lxml")
            
            for card in soup.select("[data-vacancy-id], .vacancy-card, .vacancy-item, a[href*='/vacancy/']"):
                try:
                    link_elem = card if card.name == "a" else card.select_one("a[href*='/vacancy/']")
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
                    
                    format_elem = card.select_one("[class*='format'], [class*='remote']")
                    work_format = format_elem.get_text(strip=True) if format_elem else "Гибрид"
                    
                    if not title or not url:
                        continue
                    
                    if not is_relevant(title, description):
                        continue
                    
                    if is_excluded_company("Т2") or is_excluded_company("Tele2"):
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
            print(f"[T2] Ошибка поиск '{kw}': {e}")
            continue
    
    seen, deduped = set(), []
    for r in results:
        if r["url"] not in seen:
            seen.add(r["url"])
            deduped.append(r)
    
    return deduped

def _normalise(raw: dict) -> dict:
    return {
        "name": f"Т2 (Tele2): {raw['title']}",
        "url": raw["url"],
        "source": "T2",
        "date_found": datetime.now(timezone.utc).date().isoformat(),
        "company": "Т2 (Tele2)",
        "title": raw["title"],
        "location": raw.get("location", "Москва"),
        "work_format": raw.get("work_format", "Гибрид"),
        "description": raw.get("description", ""),
        "keywords": ["scoring", "risk_policy", "fraud"]
    }