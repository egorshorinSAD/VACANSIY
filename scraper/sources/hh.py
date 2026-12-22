"""Источник: hh.ru — общий поиск по приоритетным работодателям (fallback)."""
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone
from scraper.filters import is_relevant, is_excluded_company

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; RiskJobMonitor/1.0; +https://github.com)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

# ID работодателей на hh.ru (проверенные)
EMPLOYER_IDS = {
    "X5 Group": "4233",
    "Яндекс": "1740",
    "Т2": "25908",
    "Северсталь": "6041",
    "НЛМК": "988387",  # НЛМК IT и Диджитал
    "НЛМК Эксперты": "106456",
    "СИБУР": "3809",
    "Аэрофлот": "1373",
    "Лаборатория Касперского": "26624",
    "VK": "15478",
    "СКБ Контур": "41862",
    "Авито": "2180",  # Ozon также 2180, уточнить
    "Ozon": "2180",
    "Национальная Медиа Группа": "168613",
    "Okko": "1375441",
    "Positive Technologies": "26624",
    "Лента": "7172",
    "Магнит": "49357",
}

KEYWORDS = [
    "risk manager", "risk lead", "head of risk", "risk analyst",
    "risk management", "управление рисками", "риск-менеджер", "руководитель риск",
    "portfolio risk", "портфельный риск", "credit risk", "кредитный риск",
    "market risk", "рыночный риск", "operational risk", "операционный риск",
    "anti-fraud", "antifraud", "фрод", "антифрод",
    "compliance", "комплаенс", "audit", "аудит",
    "internal control", "внутренний контроль", "internal audit", "внутренний аудит",
    "risk methodology", "методология риск", "risk register", "реестр риск",
    "stress test", "стресс-тест", "scenario analysis", "сценарный анализ"
]

def fetch() -> list[dict]:
    results = []
    
    for employer_name, employer_id in EMPLOYER_IDS.items():
        if is_excluded_company(employer_name):
            continue
            
        for kw in KEYWORDS:
            try:
                resp = requests.get(
                    "https://hh.ru/search/vacancy",
                    params={"employer_id": employer_id, "text": kw, "area": "1"},  # 1 = Москва
                    headers=HEADERS,
                    timeout=15
                )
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
                        
                        results.append(_normalise({
                            "title": title,
                            "url": url,
                            "description": description,
                            "employer": employer_name
                        }))
                    except Exception:
                        continue
            except Exception as e:
                print(f"[HH] Ошибка {employer_name} '{kw}': {e}")
                continue
    
    seen, deduped = set(), []
    for r in results:
        if r["url"] not in seen:
            seen.add(r["url"])
            deduped.append(r)
    
    return deduped

def _normalise(raw: dict) -> dict:
    return {
        "name": f"{raw.get('employer', 'HH')}: {raw['title']}",
        "url": raw["url"],
        "source": "HeadHunter",
        "date_found": datetime.now(timezone.utc).date().isoformat(),
        "company": raw.get("employer", "Unknown"),
        "title": raw["title"],
        "location": "Москва",
        "work_format": "Офис/Гибрид",
        "description": raw.get("description", ""),
        "keywords": ["hh_fallback"]
    }