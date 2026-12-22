"""Источник: nmg.ru/job / hh.ru — вакансии Национальной Медиа Группы."""
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone
from scraper.filters import is_relevant, is_excluded_company

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; RiskJobMonitor/1.0; +https://github.com)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

HH_URL = "https://hh.ru/employer/168613"

KEYWORDS = [
    "risk", "риск", "risk management", "управление рисками",
    "compliance", "комплаенс", "audit", "аудит",
    "internal control", "внутренний контроль", "internal audit", "внутренний аудит",
    "financial risk", "финансовый риск", "strategy", "стратегия",
    "strategic planning", "стратегическое планирование"
]

def fetch() -> list[dict]:
    results = []
    
    for kw in KEYWORDS:
        try:
            resp = requests.get(HH_URL, params={"q": kw}, headers=HEADERS, timeout=15)
            if resp.status_code != 200:
                continue
            
            soup = BeautifulSoup(resp.text, "lxml")
            
            for card in soup.select("[data-qa='vacancy-serp__vacancy'], .vacancy-serp-item, .vacancy-card"):
                try:
                    link_elem = card.select_one("a[href*='/vacancy/']")
                    if not link_elem or not link_elem.get("href"):
                        continue
                    
                    url = link_elem["href"]
                    if not url.startswith("http"):
                        url = f"https://hh.ru{url}"
                    
                    title_elem = card.select_one("[data-qa='vacancy-serp__vacancy-title'], .vacancy-title, h3")
                    title = title_elem.get_text(strip=True) if title_elem else ""
                    
                    desc_elem = card.select_one("[data-qa='vacancy-serp__vacancy_snippet_requirement'], .vacancy-snippet")
                    description = desc_elem.get_text(strip=True)[:500] if desc_elem else ""
                    
                    if not title or not url:
                        continue
                    
                    if not is_relevant(title, description):
                        continue
                    
                    if is_excluded_company("Национальная Медиа Группа"):
                        continue
                    
                    results.append(_normalise({
                        "title": title,
                        "url": url,
                        "description": description
                    }))
                except Exception:
                    continue
        except Exception as e:
            print(f"[NMG] Ошибка поиск '{kw}': {e}")
            continue
    
    seen, deduped = set(), []
    for r in results:
        if r["url"] not in seen:
            seen.add(r["url"])
            deduped.append(r)
    
    return deduped

def _normalise(raw: dict) -> dict:
    return {
        "name": f"Национальная Медиа Группа: {raw['title']}",
        "url": raw["url"],
        "source": "NMG",
        "date_found": datetime.now(timezone.utc).date().isoformat(),
        "company": "Национальная Медиа Группа",
        "title": raw["title"],
        "location": "Москва",
        "work_format": "Офис/Гибрид",
        "description": raw.get("description", ""),
        "keywords": ["strategy", "compliance", "finance"]
    }