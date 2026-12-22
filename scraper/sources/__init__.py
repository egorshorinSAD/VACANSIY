"""Пакет источников вакансий."""
from .avito import fetch as fetch_avito
from .yandex import fetch as fetch_yandex
from .nlmk import fetch as fetch_nlmk
from .magnit import fetch as fetch_magnit
from .ozon import fetch as fetch_ozon
from .x5 import fetch as fetch_x5
from .severstal import fetch as fetch_severstal
from .kaspersky import fetch as fetch_kaspersky
from .t2 import fetch as fetch_t2
from .aeroflot import fetch as fetch_aeroflot
from .vk import fetch as fetch_vk
from .ptsecurity import fetch as fetch_ptsecurity
from .sibur import fetch as fetch_sibur
from .lenta import fetch as fetch_lenta
from .magnit_retail import fetch as fetch_magnit_retail
from .nmg import fetch as fetch_nmg
from .okko import fetch as fetch_okko
from .hh import fetch as fetch_hh
from .kontur import fetch as fetch_kontur

SOURCES = [
    ("Avito", fetch_avito),
    ("Yandex", fetch_yandex),
    ("NLMK", fetch_nlmk),
    ("Magnit TECH", fetch_magnit),
    ("Ozon Bank", fetch_ozon),
    ("X5 Group", fetch_x5),
    ("Severstal", fetch_severstal),
    ("Kaspersky", fetch_kaspersky),
    ("T2", fetch_t2),
    ("Aeroflot", fetch_aeroflot),
    ("VK", fetch_vk),
    ("Positive Technologies", fetch_ptsecurity),
    ("SIBUR", fetch_sibur),
    ("Lenta", fetch_lenta),
    ("Magnit Retail", fetch_magnit_retail),
    ("NMG", fetch_nmg),
    ("Okko", fetch_okko),
    ("HeadHunter", fetch_hh),
    ("Kontur", fetch_kontur),
]

__all__ = ["SOURCES"]