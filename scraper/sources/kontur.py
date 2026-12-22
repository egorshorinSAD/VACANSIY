"""Источник: kontur.ru/career — вакансии СКБ Контур по ИБ/УР."""
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone
from scraper.filters import is_relevant, is_excluded_company

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; RiskJobMonitor/1.0; +https://github.com)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

BASE_URL = "https://kontur.ru"
VACANCIES_URL = "https://kontur.ru/career/vacancies"

KEYWORDS = [
    "risk", "риск", "risk management", "управление рисками",
    "information security", "информационная безопасность", "security", "безопасность",
    "compliance", "комплаенс", "audit", "аудит",
    "internal control", "внутренний контроль", "internal audit", "внутренний аудит",
    "iso 27001", "soc 2", "fstec", "фстек", "fsb", "фсб",
    "vulnerability", "уязвимость", "incident", "инцидент",
    "security analyst", "аналитик безопасности", "security engineer", "инженер безопасности"
]

def fetch() -> list[dict]:
    results = []
    
    for kw in KEYWORDS:
        try:
            resp = requests.get(VACANCIES_URL, params={"direction": "security", "search": kw}, headers=HEADERS, timeout=15)
            if resp.status_code != 200:
                # Пробуем без direction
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
                    location = location_elem.get_text(strip=True) if location_elem else "Екатеринбург/Москва"
                    
                    format_elem = card.select_one("[class*='format'], [class*='remote']")
                    work_format = format_elem.get_text(strip=True) if format_elem else "Удаленно/Гибрид/Офис"
                    
                    if not title or not url:
                        continue
                    
                    if not is_relevant(title, description):
                        continue
                    
                    if is_excluded_company("СКБ Контур") or is_excluded_company("Контур"):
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
            print(f"[Kontur] Ошибка поиск '{kw}': {e}")
            continue
    
    seen, deduped = set(), []
    for r in results:
        if r["url"] not in seen:
            seen.add(r["url"])
            deduped.append(r)
    
    return deduped

def _normalise(raw: dict) -> dict:
    return {
        "name": f"СКБ Контур: {raw['title']}",
        "url": raw["url"],
        "source": "Kontur",
        "date_found": datetime.now(timezone.utc).date().isoformat(),
        "company": "СКБ Контур",
        "title": raw["title"],
        "location": raw.get("location", "Екатеринбург/Москва"),
        "work_format": raw.get("work_format", "Удаленно/Гибрид/Офис"),
        "description": raw.get("description", ""),
        "keywords": ["infosec", "compliance", "audit"]
    }