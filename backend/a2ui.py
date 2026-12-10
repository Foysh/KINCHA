"""Генерация компактных A2UI 1.0 surfaces для валютных данных."""

from __future__ import annotations

import uuid
from typing import Any

BASIC_CATALOG_ID = "https://a2ui.org/specification/v1_0/catalogs/basic/catalog.json"
CURRENCY_CATALOG_ID = "https://currency-agent.local/catalogs/currency/v1/catalog.json"


def _surface(components: list[dict[str, Any]], data_model: dict[str, Any]) -> dict[str, Any]:
    return {
        "version": "1.0",
        "createSurface": {
            "surfaceId": f"currency_{uuid.uuid4().hex[:12]}",
            "catalogId": BASIC_CATALOG_ID,
            "components": components,
            "dataModel": data_model,
        },
    }


def build_rates_table(data: dict, title: str, summary: str) -> list[dict]:
    rates = data.get("rates", [])
    components = [
        {"id": "root", "component": "Column", "children": ["intro_card", "rates_card", "source_note"]},
        {"id": "intro_card", "component": "Card", "child": "intro_content"},
        {"id": "intro_content", "component": "Column", "children": ["title", "summary", "date"]},
        {"id": "title", "component": "Text", "text": {"@path": "/title"}},
        {"id": "summary", "component": "Text", "text": {"@path": "/summary"}},
        {"id": "date", "component": "Text", "text": {"@path": "/date"}, "variant": "caption"},
        {"id": "rates_card", "component": "Card", "child": "rates_table", "weight": 1},
        {
            "id": "rates_table",
            "component": "CurrencyRatesTable",
            "@catalogId": CURRENCY_CATALOG_ID,
            "rows": {"@path": "/rates"},
        },
        {"id": "source_note", "component": "Text", "text": {"@path": "/source"}, "variant": "caption"},
    ]
    message = _surface(
        components,
        {
            "title": f"**{title or 'Курсы валют'}**",
            "summary": summary or f"Найдено валют: {len(rates)}. Значения приведены за 1 единицу валюты.",
            "date": f"Дата данных: {data.get('date', 'не указана')}",
            "source": f"Источник: {data.get('source', 'Frankfurter API')}. Это справочные курсы, не live-котировки.",
            "rates": rates,
        },
    )
    return [message]


def build_history_chart(data: dict, title: str, summary: str) -> list[dict]:
    points = data.get("points", [])
    heading = title or f"Динамика {data.get('currency', '')}/RUB"
    components = [
        {"id": "root", "component": "Column", "children": ["intro_card", "chart_card", "source_note"]},
        {"id": "intro_card", "component": "Card", "child": "intro_content"},
        {"id": "intro_content", "component": "Column", "children": ["title", "summary", "period"]},
        {"id": "title", "component": "Text", "text": {"@path": "/title"}},
        {"id": "summary", "component": "Text", "text": {"@path": "/summary"}},
        {"id": "period", "component": "Text", "text": {"@path": "/period"}, "variant": "caption"},
        {"id": "chart_card", "component": "Card", "child": "chart_content"},
        {"id": "chart_content", "component": "Column", "children": ["chart_heading", "chart"]},
        {"id": "chart_heading", "component": "Text", "text": {"@path": "/chart_title"}},
        {
            "id": "chart",
            "component": "RateHistoryChart",
            "@catalogId": CURRENCY_CATALOG_ID,
            "points": {"@path": "/points"},
            "currency": {"@path": "/currency"},
        },
        {"id": "source_note", "component": "Text", "text": {"@path": "/source"}, "variant": "caption"},
    ]
    message = _surface(
        components,
        {
            "title": f"**{heading}**",
            "summary": summary or f"Построено точек: {len(points)}.",
            "period": f"Период: {data.get('start_date')} — {data.get('end_date')}",
            "chart_title": f"**Курс {data.get('currency', '')} к рублю**",
            "currency": data.get("currency", ""),
            "points": points,
            "source": f"Источник: {data.get('source', 'Frankfurter API')}. Справочные, не торговые котировки.",
        },
    )
    return [message]


def build_rate_cards(data: dict, title: str, summary: str) -> list[dict]:
    rates = data.get("rates", [])[:6]
    children = ["intro_card"]
    components: list[dict[str, Any]] = [
        {"id": "root", "component": "Column", "children": children},
        {"id": "intro_card", "component": "Card", "child": "intro_content"},
        {"id": "intro_content", "component": "Column", "children": ["title", "summary", "date"]},
        {"id": "title", "component": "Text", "text": {"@path": "/title"}},
        {"id": "summary", "component": "Text", "text": {"@path": "/summary"}},
        {"id": "date", "component": "Text", "text": {"@path": "/date"}, "variant": "caption"},
    ]
    for index, row in enumerate(rates):
        card_id = f"rate_card_{index}"
        content_id = f"rate_content_{index}"
        code_id = f"rate_code_{index}"
        value_id = f"rate_value_{index}"
        children.append(card_id)
        components.extend(
            [
                {"id": card_id, "component": "Card", "child": content_id},
                {"id": content_id, "component": "Column", "children": [code_id, value_id]},
                {"id": code_id, "component": "Text", "text": f"**{row.get('code', '')} · {row.get('name', '')}**"},
                {"id": value_id, "component": "Text", "text": f"{row.get('rate_rub', 0):,.4f} RUB за 1 {row.get('code', '')}"},
            ]
        )
    message = _surface(
        components,
        {
            "title": f"**{title or 'Курсы валют'}**",
            "summary": summary or "Карточки основных валют.",
            "date": f"Дата данных: {data.get('date', 'не указана')}",
        },
    )
    return [message]


def make_a2ui(visualization: str, data: dict, title: str = "", summary: str = "") -> list[dict] | None:
    if data.get("kind") == "latest_rates":
        if visualization == "rate_cards":
            return build_rate_cards(data, title, summary)
        if visualization in {"rates_table", "currency_table"}:
            return build_rates_table(data, title, summary)
    if data.get("kind") == "rate_history" and visualization in {"history_chart", "line_chart"}:
        return build_history_chart(data, title, summary)
    return None
