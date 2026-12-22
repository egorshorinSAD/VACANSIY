"""Быстрые rule-based фильтры перед AI — экономят токены и время."""
import yaml
from pathlib import Path

_config = None

def load_config():
    global _config
    if _config is None:
        config_path = Path(__file__).parent.parent.parent / "config.yaml"
        _config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    return _config

def is_relevant(title: str, description: str = "") -> bool:
    """Проверяет вакансию по обязательным/заблокированным ключевым словам."""
    config = load_config()
    text = f"{title} {description}".lower()

    # Блокирующие слова — если есть хоть одно, сразу False
    for kw in config.get("filters", {}).get("blocked_keywords", []):
        if kw.lower() in text:
            return False

    # Обязательные слова — нужно хотя бы одно
    required = config.get("filters", {}).get("required_keywords", [])
    if required:
        for kw in required:
            if kw.lower() in text:
                return True
        return False  # ни одно обязательное слово не найдено

    return True  # если required_keywords пустой — пропускаем всё

def is_excluded_company(company_name: str) -> bool:
    """Проверяет, является ли компания исключённым банком."""
    config = load_config()
    exclusions = config.get("exclusions", {})
    company_lower = company_name.lower()

    for bank in exclusions.get("companies", []):
        if bank.lower() in company_lower:
            # Проверяем, не является ли это дочерней компанией (разрешены)
            if exclusions.get("allow_subsidiaries", True):
                # Простая эвристика: если в названии есть "банк" НО также есть слова-маркеры дочерней структуры
                subsidiary_markers = ["финтех", "fintech", "тех", "tech", "digital", "банк ", "банк-", "bank "]
                # Если это явный банк (Сбербанк, Альфа-Банк и т.д.) — исключаем
                # Если название содержит маркеры дочерней структуры — разрешаем
                is_direct_bank = any(b.lower() == company_lower.strip() for b in ["сбербанк", "альфа-банк", "втб", "газпромбанк", "райффайзен", "тинькофф", "т-банк", "мкб", "уралсиб", "совкомбанк", "промсвязьбанк", "открытие", "россельхозбанк"])
                if is_direct_bank:
                    return True
                # Проверяем маркеры дочерней компании
                for marker in subsidiary_markers:
                    if marker in company_lower:
                        return False
                return True
            return True
    return False