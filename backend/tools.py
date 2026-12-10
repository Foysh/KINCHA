"""Инструменты ReAct-агента: валюты, справочник стран и данные NASA."""

from __future__ import annotations

import html
import json
import re
from datetime import date, timedelta
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from langchain_core.tools import tool

from backend.config import get_setting

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CURRENCY_FILE = PROJECT_ROOT / "data" / "currencies.json"
FRANKFURTER_API_ROOT = "https://api.frankfurter.dev/v2"
COUNTRIES_API_ROOT = "https://countries.dev"
NASA_APOD_API_ROOT = "https://science.nasa.gov/wp-json/wp/v2/apod-basic"
NASA_API_ROOT = "https://api.nasa.gov"
NASA_EONET_API_ROOT = "https://eonet.gsfc.nasa.gov/api/v3"


def _request_json(base_url: str, path: str = "", params: dict | None = None, *, service: str) -> object:
    """Make a bounded-time JSON GET request and return actionable service errors."""
    url = f"{base_url.rstrip('/')}/{path.lstrip('/')}" if path else base_url.rstrip("/")
    clean_params = {key: value for key, value in (params or {}).items() if value not in (None, "")}
    if clean_params:
        url = f"{url}?{urlencode(clean_params, doseq=True)}"

    request = Request(
        url,
        headers={
            "User-Agent": "KINCHA-General-Assistant/1.0",
            "Accept": "application/json",
        },
    )
    try:
        with urlopen(request, timeout=25) as response:
            body = response.read().decode("utf-8")
            return json.loads(body)
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"{service} вернул HTTP {exc.code}: {body}") from exc
    except URLError as exc:
        raise RuntimeError(f"Не удалось подключиться к {service}: {exc.reason}") from exc
    except TimeoutError as exc:
        raise RuntimeError(f"Истекло время ожидания ответа от {service}.") from exc
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"{service} вернул ответ в неожиданном формате (не JSON).") from exc


def _json_result(payload: dict) -> str:
    return json.dumps(payload, ensure_ascii=False)


def _currency_names() -> dict[str, dict[str, str]]:
    try:
        payload = json.loads(CURRENCY_FILE.read_text(encoding="utf-8"))
        return {item["code"]: item for item in payload.get("currencies", [])}
    except (OSError, json.JSONDecodeError, KeyError, TypeError):
        return {}


def _frankfurter_get(path: str, params: dict[str, str]) -> object:
    return _request_json(FRANKFURTER_API_ROOT, path, params, service="Frankfurter API")


# ---------------------------------------------------------------------------
# Existing currency tools. They remain available, but are only one capability
# of the general-purpose assistant.
# ---------------------------------------------------------------------------

@tool
def get_latest_rates(currency: str = "ALL") -> str:
    """Получает последние справочные курсы валют к российскому рублю.

    Используй только когда пользователь спрашивает про валютные курсы, обменные
    соотношения или текущие справочные значения. Передай ISO-код (USD, EUR, CNY)
    либо ALL для списка всех доступных валют. Источник — provider CBR в Frankfurter.
    Это справочные курсы, не биржевые котировки и не инвестиционная рекомендация.
    """
    code = (currency or "ALL").strip().upper()
    if code != "ALL" and (len(code) != 3 or not code.isalpha()):
        return _json_result({"kind": "error", "message": "Нужен трёхбуквенный ISO-код валюты, например USD."})

    try:
        payload = _frankfurter_get("/providers/cbr/rates", {"base": "RUB"})
        if not isinstance(payload, list):
            raise RuntimeError("API вернул неожиданный формат списка курсов.")

        names = _currency_names()
        rows: list[dict] = []
        for item in payload:
            quote_code = str(item.get("quote", "")).upper()
            raw_rate = item.get("rate")
            if not quote_code or quote_code == "RUB" or not isinstance(raw_rate, (int, float)) or raw_rate <= 0:
                continue
            info = names.get(quote_code, {})
            rows.append(
                {
                    "code": quote_code,
                    "name": info.get("name_ru") or info.get("name_en") or quote_code,
                    "symbol": info.get("symbol", ""),
                    "rate_rub": round(1 / float(raw_rate), 6),
                    "date": str(item.get("date", "")),
                }
            )

        rows.sort(key=lambda row: row["code"])
        if code != "ALL":
            rows = [row for row in rows if row["code"] == code]
        if not rows:
            return _json_result({"kind": "error", "message": f"Курс {code} не найден в последнем наборе данных API."})

        return _json_result(
            {
                "kind": "latest_rates",
                "base": "RUB",
                "date": max((row["date"] for row in rows), default=""),
                "currency_filter": code,
                "count": len(rows),
                "source": "Справочные курсы Банка России через Frankfurter API (provider CBR)",
                "rates": rows,
            }
        )
    except Exception as exc:  # noqa: BLE001 - передаём ошибку модели как результат инструмента
        return _json_result({"kind": "error", "message": str(exc)})


@tool
def get_rate_history(currency: str, start_date: str, end_date: str) -> str:
    """Получает историю справочного курса валюты к RUB за период.

    Аргументы: currency — ISO-код, например USD; start_date и end_date — YYYY-MM-DD.
    Используй только по запросу о динамике или графике валютного курса.
    """
    code = (currency or "").strip().upper()
    if len(code) != 3 or not code.isalpha() or code == "RUB":
        return _json_result({"kind": "error", "message": "Укажи валюту, отличную от RUB, например USD."})
    try:
        start = date.fromisoformat(start_date)
        end = date.fromisoformat(end_date)
        if end < start:
            raise ValueError("Дата окончания не может быть раньше даты начала.")
        if (end - start).days > 730:
            raise ValueError("Для одного графика можно запросить период не более двух лет.")

        payload = _frankfurter_get(
            "/providers/cbr/rates",
            {"base": code, "quotes": "RUB", "from": start.isoformat(), "to": end.isoformat()},
        )
        if not isinstance(payload, list):
            raise RuntimeError("API вернул неожиданный формат временного ряда.")

        points = [
            {"date": str(item.get("date", "")), "rate": float(item["rate"])}
            for item in payload
            if isinstance(item, dict)
            and item.get("quote") == "RUB"
            and isinstance(item.get("rate"), (int, float))
        ]
        points.sort(key=lambda point: point["date"])
        if not points:
            return _json_result({"kind": "error", "message": f"Нет данных по {code} за выбранный период."})

        return _json_result(
            {
                "kind": "rate_history",
                "currency": code,
                "base": code,
                "quote": "RUB",
                "start_date": start.isoformat(),
                "end_date": end.isoformat(),
                "source": "Справочные курсы Банка России через Frankfurter API (provider CBR)",
                "count": len(points),
                "points": points,
            }
        )
    except Exception as exc:  # noqa: BLE001
        return _json_result({"kind": "error", "message": str(exc)})


@tool
def search_currency_directory(query: str) -> str:
    """Ищет валюту в локальном справочнике по ISO-коду, названию или символу.

    Используй для вопросов вроде «что такое PLN», «найди китайский юань» или
    «какой символ у фунта». Это справочная функция, не финансовый совет.
    """
    search = (query or "").strip().casefold()
    if not search:
        return _json_result({"kind": "currency_directory", "results": []})
    try:
        payload = json.loads(CURRENCY_FILE.read_text(encoding="utf-8"))
        matches = []
        for item in payload.get("currencies", []):
            haystack = " ".join(str(item.get(key, "")) for key in ("code", "name_ru", "name_en", "symbol")).casefold()
            if search in haystack:
                matches.append(item)
        return _json_result(
            {
                "kind": "currency_directory",
                "query": query,
                "results": matches[:20],
                "source": "Локальный файл data/currencies.json",
            }
        )
    except (OSError, json.JSONDecodeError) as exc:
        return _json_result({"kind": "error", "message": f"Не удалось прочитать локальный справочник: {exc}"})


# ---------------------------------------------------------------------------
# countries.dev: open country and geography reference data. No API key.
# ---------------------------------------------------------------------------

COUNTRY_FIELDS = (
    "name",
    "nativeName",
    "alpha2Code",
    "alpha3Code",
    "capital",
    "region",
    "subregion",
    "population",
    "area",
    "populationDensity",
    "latlng",
    "timezones",
    "currencies",
    "languages",
    "callingCodes",
    "borders",
    "flag",
    "flags",
)


def _compact_country(record: dict) -> dict:
    return {key: record.get(key) for key in COUNTRY_FIELDS if record.get(key) not in (None, "", [])}


@tool
def get_country_info(country: str) -> str:
    """Получает актуальную справочную информацию о стране через countries.dev.

    Передай английское название страны или ISO-код alpha-2/alpha-3
    (например, Japan, JP или JPN). Если пользователь пишет по-русски, сначала
    преобразуй название в английский вариант или используй известный ISO-код. Возвращает столицу, регион, население,
    площадь, языки, валюты, часовые пояса, флаг и соседние страны. API бесплатный,
    без ключа. Используй для вопросов о странах и сравнений географических данных.
    """
    query = (country or "").strip()
    if not query:
        return _json_result({"kind": "error", "message": "Укажи название страны или ISO-код."})
    try:
        if re.fullmatch(r"[A-Za-z]{2,3}", query):
            payload = _request_json(
                COUNTRIES_API_ROOT,
                f"/alpha/{quote(query.upper(), safe='')}",
                service="countries.dev",
            )
        else:
            payload = _request_json(
                COUNTRIES_API_ROOT,
                f"/name/{quote(query, safe='')}",
                service="countries.dev",
            )

        records = payload if isinstance(payload, list) else [payload]
        countries = [_compact_country(item) for item in records if isinstance(item, dict)]
        if not countries:
            return _json_result({"kind": "error", "message": f"Не удалось найти страну «{query}»."})
        return _json_result(
            {
                "kind": "country_info",
                "query": query,
                "count": len(countries),
                "countries": countries[:8],
                "source": "countries.dev (открытые географические данные GeoNames, CC BY 4.0)",
            }
        )
    except Exception as exc:  # noqa: BLE001
        return _json_result({"kind": "error", "message": str(exc)})


@tool
def list_countries_by_region(region: str) -> str:
    """Перечисляет страны выбранного региона по данным countries.dev.

    Допустимые регионы: Africa, Americas, Asia, Europe, Oceania, Polar.
    Используй, когда пользователь просит перечислить страны региона или сравнить
    географические группы. API не требует ключа.
    """
    region_name = (region or "").strip()
    allowed = {"africa", "americas", "asia", "europe", "oceania", "polar"}
    if region_name.casefold() not in allowed:
        return _json_result(
            {"kind": "error", "message": "Регион должен быть одним из: Africa, Americas, Asia, Europe, Oceania, Polar."}
        )
    try:
        payload = _request_json(
            COUNTRIES_API_ROOT,
            f"/region/{quote(region_name, safe='')}",
            service="countries.dev",
        )
        if not isinstance(payload, list):
            raise RuntimeError("countries.dev вернул неожиданный формат списка стран.")
        rows = [
            {
                key: item.get(key)
                for key in ("name", "alpha2Code", "alpha3Code", "capital", "population", "flag", "currencies", "languages")
                if item.get(key) not in (None, "", [])
            }
            for item in payload
            if isinstance(item, dict)
        ]
        rows.sort(key=lambda item: str(item.get("name", "")))
        return _json_result(
            {
                "kind": "countries_by_region",
                "region": region_name,
                "count": len(rows),
                "countries": rows,
                "source": "countries.dev (открытые географические данные GeoNames, CC BY 4.0)",
            }
        )
    except Exception as exc:  # noqa: BLE001
        return _json_result({"kind": "error", "message": str(exc)})


@tool
def search_cities(query: str, country_code: str = "", limit: int = 10) -> str:
    """Ищет города по названию через countries.dev.

    query — часть названия города; country_code — необязательный ISO alpha-2 код
    страны (например JP, FR); limit — максимум результатов от 1 до 20.
    Возвращает координаты, население и часовой пояс. API без ключа.
    """
    city_query = (query or "").strip()
    if len(city_query) < 2:
        return _json_result({"kind": "error", "message": "Введи не менее двух символов названия города."})
    country = (country_code or "").strip().upper()
    if country and not re.fullmatch(r"[A-Z]{2}", country):
        return _json_result({"kind": "error", "message": "Код страны должен состоять из двух букв, например JP."})
    try:
        count = max(1, min(int(limit), 20))
        payload = _request_json(
            COUNTRIES_API_ROOT,
            "/cities",
            {"q": city_query, "country": country, "limit": count},
            service="countries.dev",
        )
        if not isinstance(payload, list):
            raise RuntimeError("countries.dev вернул неожиданный формат списка городов.")
        cities = [
            {
                key: item.get(key)
                for key in ("name", "asciiName", "countryCode", "latitude", "longitude", "population", "timezone", "featureCode")
                if item.get(key) not in (None, "", [])
            }
            for item in payload
            if isinstance(item, dict)
        ]
        return _json_result(
            {
                "kind": "city_search",
                "query": city_query,
                "country_filter": country or None,
                "count": len(cities),
                "cities": cities,
                "source": "countries.dev / GeoNames",
            }
        )
    except Exception as exc:  # noqa: BLE001
        return _json_result({"kind": "error", "message": str(exc)})


@tool
def search_places(query: str, country_code: str = "", feature_class: str = "", limit: int = 10) -> str:
    """Ищет географические объекты через countries.dev / GeoNames.

    Ищет горы, реки, озёра, достопримечательности, населённые пункты и другие объекты.
    query — название или его часть; country_code — необязательный ISO alpha-2 код;
    feature_class — необязательный тип: A (административные объекты), P (населённые
    пункты), H (водные объекты), T (рельеф), L (территории), S (места/объекты),
    R (дороги), V (растительность), U (подводные объекты); limit — 1–20.
    API не требует ключа.
    """
    place_query = (query or "").strip()
    if len(place_query) < 2:
        return _json_result({"kind": "error", "message": "Введи не менее двух символов названия объекта."})
    country = (country_code or "").strip().upper()
    if country and not re.fullmatch(r"[A-Z]{2}", country):
        return _json_result({"kind": "error", "message": "Код страны должен состоять из двух букв, например TZ."})
    feature = (feature_class or "").strip().upper()
    if feature and feature not in {"A", "P", "H", "T", "L", "S", "R", "V", "U"}:
        return _json_result({"kind": "error", "message": "Неизвестный класс объекта. Допустимы A, P, H, T, L, S, R, V, U."})
    try:
        count = max(1, min(int(limit), 20))
        payload = _request_json(
            COUNTRIES_API_ROOT,
            "/places",
            {"q": place_query, "country": country, "class": feature, "limit": count},
            service="countries.dev",
        )
        if not isinstance(payload, list):
            raise RuntimeError("countries.dev вернул неожиданный формат списка мест.")
        places = [
            {
                key: item.get(key)
                for key in ("geonameId", "name", "asciiName", "featureClass", "featureCode", "countryCode", "latitude", "longitude", "population", "timezone")
                if item.get(key) not in (None, "", [])
            }
            for item in payload
            if isinstance(item, dict)
        ]
        return _json_result(
            {
                "kind": "place_search",
                "query": place_query,
                "country_filter": country or None,
                "feature_class": feature or None,
                "count": len(places),
                "places": places,
                "source": "countries.dev / GeoNames",
            }
        )
    except Exception as exc:  # noqa: BLE001
        return _json_result({"kind": "error", "message": str(exc)})


# ---------------------------------------------------------------------------
# NASA: current APOD endpoint (the legacy api.nasa.gov/planetary/apod was
# archived on 2026-12-01), Near Earth Object Web Service and EONET v3.
# ---------------------------------------------------------------------------

_TAG_RE = re.compile(r"<[^>]+>")


def _plain_text(value: object, max_length: int = 6000) -> str:
    text = html.unescape(str(value or ""))
    text = _TAG_RE.sub(" ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:max_length]


@tool
def get_nasa_apod(apod_date: str = "") -> str:
    """Получает NASA Astronomy Picture of the Day (APOD) — изображение/видео дня и объяснение.

    apod_date — необязательная дата YYYY-MM-DD; без даты возвращается последняя публикация.
    Используй по запросам о фотографии дня NASA, космосе и астрономической картине дня.
    Современный APOD endpoint не требует API-ключа. Возвращает заголовок, дату,
    объяснение, тип медиа, ссылку на изображение и страницу NASA.
    """
    try:
        if apod_date:
            requested = date.fromisoformat(apod_date)
            if requested < date(1995, 6, 16):
                raise ValueError("Архив APOD начинается с 1995-06-16.")
            if requested > date.today():
                raise ValueError("Нельзя запросить APOD за будущую дату.")
            payload = _request_json(
                NASA_APOD_API_ROOT,
                f"/{requested.strftime('%y%m%d')}",
                service="NASA APOD",
            )
        else:
            payload = _request_json(NASA_APOD_API_ROOT, params={"page": 1, "per_page": 1}, service="NASA APOD")

        if isinstance(payload, list):
            record = payload[0] if payload else None
        elif isinstance(payload, dict) and isinstance(payload.get("data"), list):
            record = payload["data"][0] if payload["data"] else None
        else:
            record = payload if isinstance(payload, dict) else None
        if not record:
            return _json_result({"kind": "error", "message": "NASA APOD не вернул публикацию для указанной даты."})

        media_type = str(record.get("media_type") or record.get("mediaType") or "image").lower()
        image_url = record.get("hdurl") or record.get("image_url") or record.get("imageUrl")
        page_url = record.get("permalink") or record.get("url") or "https://science.nasa.gov/"
        result = {
            "kind": "nasa_apod",
            "date": record.get("date"),
            "title": _plain_text(record.get("title"), 300),
            "explanation": _plain_text(record.get("explanation"), 6000),
            "media_type": media_type,
            "image_url": image_url if media_type == "image" else None,
            "media_url": None,
            "page_url": page_url,
            "copyright": _plain_text(record.get("copyright"), 500) or None,
            "source": "NASA Astronomy Picture of the Day (APOD)",
            "note": "Авторские права на отдельные изображения могут принадлежать указанным авторам; сохраняй credit при повторном использовании.",
        }
        return _json_result(result)
    except Exception as exc:  # noqa: BLE001
        return _json_result({"kind": "error", "message": str(exc)})


@tool
def get_nasa_asteroids(start_date: str = "", end_date: str = "") -> str:
    """Получает список околоземных астероидов и данные о сближениях с Землёй через NASA NeoWs.

    start_date и end_date — необязательные даты YYYY-MM-DD; по умолчанию сегодня.
    Диапазон ограничен 7 днями согласно NeoWs. Показывает дату сближения, расстояние,
    относительную скорость и оценку размера, если она есть. Это научные данные о
    пролётах, не индивидуальная оценка опасности. Используй NASA_API_KEY из .env;
    без него используется DEMO_KEY с меньшей квотой.
    """
    try:
        today = date.today()
        start = date.fromisoformat(start_date) if start_date else today
        end = date.fromisoformat(end_date) if end_date else start
        if end < start:
            raise ValueError("Дата окончания не может быть раньше даты начала.")
        if (end - start).days > 7:
            raise ValueError("NeoWs позволяет запросить не более 7 дней в одном диапазоне.")
        if end > today:
            raise ValueError("NeoWs не принимает будущие даты; укажи сегодняшний или прошедший период.")

        api_key = get_setting("NASA_API_KEY", default="DEMO_KEY") or "DEMO_KEY"
        payload = _request_json(
            NASA_API_ROOT,
            "/neo/rest/v1/feed",
            {"start_date": start.isoformat(), "end_date": end.isoformat(), "api_key": api_key},
            service="NASA NeoWs",
        )
        buckets = payload.get("near_earth_objects", {}) if isinstance(payload, dict) else {}
        asteroids = []
        for date_key, records in buckets.items():
            for item in records if isinstance(records, list) else []:
                approaches = item.get("close_approach_data") or [{}]
                for approach in approaches[:1]:
                    asteroids.append(
                        {
                            "id": item.get("id"),
                            "name": item.get("name"),
                            "nasa_jpl_url": item.get("nasa_jpl_url"),
                            "absolute_magnitude_h": item.get("absolute_magnitude_h"),
                            "estimated_diameter_m": (item.get("estimated_diameter", {}).get("meters", {}).get("estimated_diameter_max")),
                            "potentially_hazardous": item.get("is_potentially_hazardous_asteroid"),
                            "approach_date": approach.get("close_approach_date"),
                            "relative_velocity_km_s": (approach.get("relative_velocity", {}).get("kilometers_per_second")),
                            "miss_distance_km": (approach.get("miss_distance", {}).get("kilometers")),
                            "orbiting_body": approach.get("orbiting_body"),
                        }
                    )
        asteroids.sort(key=lambda item: (item.get("approach_date") or "", float(item.get("miss_distance_km") or 0)))
        return _json_result(
            {
                "kind": "nasa_asteroids",
                "start_date": start.isoformat(),
                "end_date": end.isoformat(),
                "count": len(asteroids),
                "asteroids": asteroids[:30],
                "source": "NASA/JPL Near Earth Object Web Service (NeoWs)",
            }
        )
    except Exception as exc:  # noqa: BLE001
        return _json_result({"kind": "error", "message": str(exc)})


@tool
def get_nasa_earth_events(category: str = "all", days: int = 7, limit: int = 15) -> str:
    """Получает открытые природные события, отслеживаемые NASA EONET v3.

    category — all, wildfires, severeStorms, volcanoes, floods, landslides,
    seaLakeIce или dustHaze (ID категории должен соответствовать EONET); days —
    число последних дней (1–90); limit — максимум событий (1–30). API не требует
    ключа. Используй для свежих данных о природных явлениях и событиях на Земле.
    """
    try:
        day_count = max(1, min(int(days), 90))
        result_limit = max(1, min(int(limit), 30))
        category_id = (category or "all").strip()
        params = {"status": "open", "days": day_count, "limit": result_limit}
        if category_id.casefold() != "all":
            params["category"] = category_id
        payload = _request_json(NASA_EONET_API_ROOT, "/events", params, service="NASA EONET")
        events_source = payload.get("events", []) if isinstance(payload, dict) else []
        events = []
        for item in events_source:
            geometries = item.get("geometry") or []
            latest_geometry = geometries[-1] if geometries else {}
            events.append(
                {
                    "id": item.get("id"),
                    "title": item.get("title"),
                    "description": _plain_text(item.get("description"), 700),
                    "categories": [cat.get("title") for cat in item.get("categories", []) if isinstance(cat, dict)],
                    "date": latest_geometry.get("date"),
                    "coordinates": latest_geometry.get("coordinates"),
                    "link": item.get("link"),
                    "sources": [
                        {"title": source.get("id") or source.get("url"), "url": source.get("url") or source.get("source") or source.get("link")}
                        for source in item.get("sources", [])
                        if isinstance(source, dict)
                    ],
                }
            )
        return _json_result(
            {
                "kind": "nasa_earth_events",
                "category": category_id,
                "days": day_count,
                "count": len(events),
                "events": events,
                "source": "NASA Earth Observatory Natural Event Tracker (EONET v3)",
            }
        )
    except Exception as exc:  # noqa: BLE001
        return _json_result({"kind": "error", "message": str(exc)})


TOOLS = [
    get_latest_rates,
    get_rate_history,
    search_currency_directory,
    get_country_info,
    list_countries_by_region,
    search_cities,
    search_places,
    get_nasa_apod,
    get_nasa_asteroids,
    get_nasa_earth_events,
]
