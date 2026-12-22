"""Источник: yandex.ru/jobs — вакансии Яндекс Финтех и смежные."""
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone
import json
import re
from scraper.filters import is_relevant, is_excluded_company

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; RiskJobMonitor/1.0; +https://github.com)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

BASE_URL = "https://yandex.ru"
JOBS_URL = "https://yandex.ru/jobs/vacancies"

# Ключевые слова для поиска
KEYWORDS = [
    "risk manager", "risk lead", "head of risk", "risk analyst",
    "portfolio risk", "credit risk", "market risk", "operational risk",
    "anti-fraud", "antifraud", "fraud", "compliance", "compilance",
    "risk management", "управление рисками", "риск-менеджер", "руководитель риск",
    "портфельный риск", "кредитный риск", "антифрод", "комплаенс",
    "internal audit", "внутренний аудит", "risk policy", "risk methodology"
]

SERVICES = ["finances", "fintech", "bank", "cloud", "360", "direct", "market", "taxi", "delivery", "lavka", "eda"]

def fetch() -> list[dict]:
    results = []
    
    for service in SERVICES:
        for kw in KEYWORDS:
            try:
                resp = requests.get(
                    JOBS_URL,
                    params={"text": kw, "services": service},
                    headers=HEADERS,
                    timeout=15
                )
                if resp.status_code != 200:
                    continue
                
                soup = BeautifulSoup(resp.text, "lxml")
                
                # Ищем вакансии в JSON-LD или в карточках
                for card in soup.select("[data-vacancy-id], .vacancy-card, .serp-item, [class*='vacancy']"):
                    try:
                        title_elem = card.select_one("h2, h3, .vacancy-title, a[href*='/vacancies/']")
                        title = title_elem.get_text(strip=True) if title_elem else ""
                        
                        link_elem = card.select_one("a[href*='/vacancies/']")
                        url = link_elem["href"] if link_elem and link_elem.get("href") else ""
                        if url and not url.startswith("http"):
                            url = f"{BASE_URL}{url}"
                        
                        desc_elem = card.select_one("[class*='description'], [class*='snippet']")
                        description = desc_elem.get_text(strip=True)[:500] if desc_elem else ""
                        
                        if not title or not url:
                            continue
                        
                        if not is_relevant(title, description):
                            continue
                        
                        if is_excluded_company("Яндекс"):
                            continue
                        
                        results.append(_normalise({
                            "title": title,
                            "url": url,
                            "description": description,
                            "service": service
                        }))
                    except Exception:
                        continue
                        
            except Exception as e:
                print(f"[Yandex] Ошибка поиск '{kw}' в '{service}': {e}")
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
        "name": f"Яндекс ({raw.get('service', 'fintech')}): {raw['title']}",
        "url": raw["url"],
        "source": "Yandex",
        "date_found": datetime.now(timezone.utc).date().isoformat(),
        "company": "Яндекс",
        "title": raw["title"],
        "location": "Москва",
        "work_format": "Офис/Гибрид",
        "description": raw.get("description", ""),
        "keywords": [raw.get("service", "fintech")]
    }