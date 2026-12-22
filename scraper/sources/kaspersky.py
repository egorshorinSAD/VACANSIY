"""Источник: careers.kaspersky.ru — вакансии Лаборатории Касперского по комплаенс/УР/ИБ."""
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone
from scraper.filters import is_relevant, is_excluded_company

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; RiskJobMonitor/1.0; +https://github.com)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

BASE_URL = "https://careers.kaspersky.ru"
VACANCIES_URL = "https://careers.kaspersky.ru/vacancies"

KEYWORDS = [
    "compliance", "комплаенс", "risk", "риск", "risk management", "управление рисками",
    "security compliance", "information security", "информационная безопасность",
    "iso 27001", "soc 2", "nis 2", "cra", "vendor risk", "вендор",
    "audit", "аудит", "internal audit", "внутренний аудит",
    "gap analysis", "гап-анализ", "certification", "сертификац",
    "policy", "политик", "isms", "sms", "bcp", "bcms"
]

def fetch() -> list[dict]:
    results = []
    
    for kw in KEYWORDS:
        try:
            resp = requests.get(VACANCIES_URL, params={"category": "32627", "search": kw}, headers=HEADERS, timeout=15)
            if resp.status_code != 200:
                # Пробуем без категории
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
                    
                    if not title or not url:
                        continue
                    
                    if not is_relevant(title, description):
                        continue
                    
                    if is_excluded_company("Лаборатория Касперского"):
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
            print(f"[Kaspersky] Ошибка поиск '{kw}': {e}")
            continue
    
    seen, deduped = set(), []
    for r in results:
        if r["url"] not in seen:
            seen.add(r["url"])
            deduped.append(r)
    
    return deduped

def _normalise(raw: dict) -> dict:
    return {
        "name": f"Лаборатория Касперского: {raw['title']}",
        "url": raw["url"],
        "source": "Kaspersky",
        "date_found": datetime.now(timezone.utc).date().isoformat(),
        "company": "Лаборатория Касперского",
        "title": raw["title"],
        "location": raw.get("location", "Москва"),
        "work_format": "Офис/Гибрид",
        "description": raw.get("description", ""),
        "keywords": ["compliance", "risk", "infosec", "certification"]
    }