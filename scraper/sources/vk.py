"""Источник: team.vk.company — вакансии VK по комплаенс/ИБ/УР."""
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone
from scraper.filters import is_relevant, is_excluded_company

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; RiskJobMonitor/1.0; +https://github.com)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

BASE_URL = "https://team.vk.company"
VACANCIES_URL = "https://team.vk.company/vacancy"

KEYWORDS = [
    "compliance", "комплаенс", "compliance manager", "комплаенс-менеджер",
    "risk", "риск", "risk management", "управление рисками",
    "information security", "информационная безопасность", "infosec",
    "iso 27001", "iso 27017", "iso 27018", "iso 27701",
    "pci dss", "pci-dss", "soc 2", "soc2",
    "fstec", "фстек", "fsb", "фсб", "rkn", "ркн",
    "152-fz", "152 фз", "personal data", "персональные данные",
    "audit", "аудит", "certification", "сертификац",
    "internal control", "внутренний контроль", "security audit", "аудит безопасности"
]

def fetch() -> list[dict]:
    results = []
    
    # VK использует бесконечную прокрутку, пробуем получить через API или парсим страницу
    try:
        resp = requests.get(VACANCIES_URL, headers=HEADERS, timeout=15)
        if resp.status_code == 200:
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
                    
                    if not title or not url:
                        continue
                    
                    if not is_relevant(title, description):
                        continue
                    
                    if is_excluded_company("VK"):
                        continue
                    
                    results.append(_normalise({
                        "title": title,
                        "url": url,
                        "description": description
                    }))
                except Exception:
                    continue
    except Exception as e:
        print(f"[VK] Ошибка: {e}")
    
    # Дополнительный поиск по ключевым словам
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
                    
                    if not title or not url:
                        continue
                    
                    if not is_relevant(title, description):
                        continue
                    
                    if is_excluded_company("VK"):
                        continue
                    
                    results.append(_normalise({
                        "title": title,
                        "url": url,
                        "description": description
                    }))
                except Exception:
                    continue
        except Exception as e:
            print(f"[VK] Ошибка поиск '{kw}': {e}")
            continue
    
    seen, deduped = set(), []
    for r in results:
        if r["url"] not in seen:
            seen.add(r["url"])
            deduped.append(r)
    
    return deduped

def _normalise(raw: dict) -> dict:
    return {
        "name": f"VK: {raw['title']}",
        "url": raw["url"],
        "source": "VK",
        "date_found": datetime.now(timezone.utc).date().isoformat(),
        "company": "VK",
        "title": raw["title"],
        "location": "Москва",
        "work_format": "Офис/Гибрид",
        "description": raw.get("description", ""),
        "keywords": ["compliance", "infosec", "certification", "audit"]
    }