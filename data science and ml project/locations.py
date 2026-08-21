"""Country → region → city choices used by the desktop app.

Curated entries below provide useful city lists for popular markets.
Every other ISO country gets regions from ``pycountry`` subdivisions so
the State / Region and City dropdowns still populate when you change country.
"""

from __future__ import annotations

import pycountry

LOCATIONS = {
    "Australia": {"New South Wales": ["Sydney", "Newcastle", "Wollongong"], "Victoria": ["Melbourne", "Geelong"], "Queensland": ["Brisbane", "Gold Coast", "Cairns"]},
    "Brazil": {"Sao Paulo": ["Sao Paulo", "Campinas", "Santos"], "Rio de Janeiro": ["Rio de Janeiro", "Niteroi"], "Minas Gerais": ["Belo Horizonte", "Uberlandia"]},
    "Canada": {"Ontario": ["Toronto", "Ottawa", "Mississauga"], "British Columbia": ["Vancouver", "Victoria"], "Quebec": ["Montreal", "Quebec City"], "Alberta": ["Calgary", "Edmonton"]},
    "China": {"Beijing": ["Beijing"], "Shanghai": ["Shanghai"], "Guangdong": ["Guangzhou", "Shenzhen"], "Zhejiang": ["Hangzhou", "Ningbo"]},
    "France": {"Ile-de-France": ["Paris", "Versailles"], "Provence-Alpes-Cote d'Azur": ["Marseille", "Nice"], "Auvergne-Rhone-Alpes": ["Lyon", "Grenoble"]},
    "Germany": {"Berlin": ["Berlin"], "Bavaria": ["Munich", "Nuremberg"], "North Rhine-Westphalia": ["Cologne", "Dusseldorf"], "Hamburg": ["Hamburg"]},
    "India": {"Maharashtra": ["Mumbai", "Pune", "Nagpur"], "Karnataka": ["Bengaluru", "Mysuru"], "Delhi": ["New Delhi"], "Tamil Nadu": ["Chennai", "Coimbatore"], "Telangana": ["Hyderabad"]},
    "Indonesia": {"Jakarta": ["Jakarta"], "West Java": ["Bandung", "Bekasi"], "Bali": ["Denpasar"], "East Java": ["Surabaya", "Malang"]},
    "Italy": {"Lombardy": ["Milan", "Bergamo"], "Lazio": ["Rome"], "Tuscany": ["Florence", "Pisa"]},
    "Japan": {"Tokyo": ["Tokyo"], "Osaka": ["Osaka", "Sakai"], "Kanagawa": ["Yokohama", "Kawasaki"], "Aichi": ["Nagoya"]},
    "Mexico": {"Mexico City": ["Mexico City"], "Jalisco": ["Guadalajara"], "Nuevo Leon": ["Monterrey"], "Quintana Roo": ["Cancun"]},
    "Myanmar": {"Yangon": ["Yangon"], "Mandalay": ["Mandalay"], "Naypyidaw Union Territory": ["Naypyidaw"], "Shan": ["Taunggyi", "Lashio"]},
    "Netherlands": {"North Holland": ["Amsterdam", "Haarlem"], "South Holland": ["Rotterdam", "The Hague"], "Utrecht": ["Utrecht"]},
    "Nigeria": {"Lagos": ["Lagos", "Ikeja"], "Federal Capital Territory": ["Abuja"], "Rivers": ["Port Harcourt"]},
    "Pakistan": {"Punjab": ["Lahore", "Rawalpindi"], "Sindh": ["Karachi", "Hyderabad"], "Islamabad Capital Territory": ["Islamabad"]},
    "Philippines": {"Metro Manila": ["Manila", "Quezon City", "Makati"], "Cebu": ["Cebu City"], "Davao del Sur": ["Davao City"]},
    "Singapore": {"Singapore": ["Singapore"]},
    "South Africa": {"Gauteng": ["Johannesburg", "Pretoria"], "Western Cape": ["Cape Town"], "KwaZulu-Natal": ["Durban"]},
    "South Korea": {"Seoul": ["Seoul"], "Busan": ["Busan"], "Gyeonggi": ["Suwon", "Seongnam"]},
    "Spain": {"Community of Madrid": ["Madrid"], "Catalonia": ["Barcelona"], "Andalusia": ["Seville", "Malaga"]},
    "Thailand": {"Bangkok": ["Bangkok"], "Chiang Mai": ["Chiang Mai"], "Phuket": ["Phuket"]},
    "Turkey": {"Istanbul": ["Istanbul"], "Ankara": ["Ankara"], "Izmir": ["Izmir"]},
    "United Arab Emirates": {"Dubai": ["Dubai"], "Abu Dhabi": ["Abu Dhabi"], "Sharjah": ["Sharjah"]},
    "United Kingdom": {"England": ["London", "Manchester", "Birmingham", "Liverpool"], "Scotland": ["Edinburgh", "Glasgow"], "Wales": ["Cardiff"], "Northern Ireland": ["Belfast"]},
    "United States": {"California": ["Los Angeles", "San Francisco", "San Diego"], "New York": ["New York City", "Buffalo"], "Texas": ["Austin", "Dallas", "Houston"], "Florida": ["Miami", "Orlando", "Tampa"], "Illinois": ["Chicago"], "Washington": ["Seattle"]},
    "Vietnam": {"Ho Chi Minh City": ["Ho Chi Minh City"], "Hanoi": ["Hanoi"], "Da Nang": ["Da Nang"]},
}

# pycountry display names → curated LOCATIONS keys
_NAME_ALIASES = {
    "Korea, Republic of": "South Korea",
    "Türkiye": "Turkey",
    "Viet Nam": "Vietnam",
}

FALLBACK_REGION = "Other / enter city below"
FALLBACK_CITY = "Other city"

_CACHE: dict[str, dict[str, list[str]]] = {}


def country_display_name(country) -> str:
    """Prefer the familiar common name when pycountry provides one."""
    return getattr(country, "common_name", None) or country.name


def all_country_names() -> list[str]:
    return sorted({country_display_name(c) for c in pycountry.countries})


def _lookup_country(name: str):
    """Resolve a dropdown country name to a pycountry country record."""
    for attr in ("common_name", "name", "official_name"):
        match = pycountry.countries.get(**{attr: name})
        if match is not None:
            return match
    for country in pycountry.countries:
        if country_display_name(country) == name:
            return country
    return None


def _regions_from_pycountry(country_name: str) -> dict[str, list[str]]:
    country = _lookup_country(country_name)
    if country is None:
        return {}
    # Prefer top-level subdivisions (no parent) so the list stays readable.
    subs = list(pycountry.subdivisions.get(country_code=country.alpha_2))
    top = [s for s in subs if not s.parent_code] or subs
    regions: dict[str, list[str]] = {}
    for sub in sorted(top, key=lambda s: s.name):
        # Without a city database, use the region name as the primary place,
        # plus a custom-entry option.
        regions[sub.name] = [sub.name, FALLBACK_CITY]
    return regions


def locations_for(country: str) -> dict[str, list[str]]:
    """Return region → cities for a country (curated first, else ISO subdivisions)."""
    if country in _CACHE:
        return _CACHE[country]

    curated_key = _NAME_ALIASES.get(country, country)
    if curated_key in LOCATIONS:
        result = LOCATIONS[curated_key]
    else:
        result = _regions_from_pycountry(country)
        if not result:
            result = {FALLBACK_REGION: [FALLBACK_CITY]}

    _CACHE[country] = result
    return result
