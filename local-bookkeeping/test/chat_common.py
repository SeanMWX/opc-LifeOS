#!/usr/bin/env python3
"""Shared chat parsing helpers for local bookkeeping."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta

UNCATEGORIZED = "\u672a\u5206\u7c7b"


@dataclass(frozen=True)
class CategoryRule:
    category: str
    keywords: tuple[str, ...]


CATEGORY_RULES = (
    CategoryRule("\u65e5\u5e38", ("\u5976\u8336", "\u996d", "\u5496\u5561", "\u6c34", "\u96f6\u98df", "\u65e5\u7528")),
    CategoryRule("\u5b66\u4e60", ("\u6559\u6750", "\u4e66", "\u8bfe", "\u82f1\u8bed", "\u5b66\u4e60", "\u8bfe\u7a0b")),
    CategoryRule("\u7535\u5668", ("\u63d2\u7ebf\u677f", "\u9f20\u6807", "\u952e\u76d8", "\u8033\u673a", "\u663e\u793a\u5668", "\u7535\u5668")),
)

SET_CATEGORIES_PATTERNS = (
    r"\u628a\u5206\u7c7b\u8bbe\u7f6e\u4e3a(.+)$",
    r"\u8bbe\u7f6e\u5206\u7c7b\u4e3a(.+)$",
    r"\u5206\u7c7b\u8bbe\u4e3a(.+)$",
    r"\u5206\u7c7b\u6539\u6210(.+)$",
    r"\u5206\u7c7b\u66ff\u6362\u4e3a(.+)$",
)

ADD_CATEGORIES_PATTERNS = (
    r"\u6dfb\u52a0\u5206\u7c7b(.+)$",
    r"\u589e\u52a0\u5206\u7c7b(.+)$",
    r"\u65b0\u589e\u5206\u7c7b(.+)$",
    r"\u52a0\u4e00\u4e2a\u5206\u7c7b(.+)$",
    r"\u628a\u5206\u7c7b\u6dfb\u52a0\u4e3a(.+)$",
)

SHOW_CATEGORIES_KEYWORDS = (
    "\u663e\u793a\u5206\u7c7b",
    "\u5217\u51fa\u5206\u7c7b",
    "\u67e5\u770b\u5206\u7c7b",
    "\u770b\u770b\u5206\u7c7b",
    "\u73b0\u6709\u5206\u7c7b",
)

DELETE_CATEGORY_PATTERNS = (
    r"(?:\u5220\u9664|\u5220\u6389|\u79fb\u9664)(?:\u5206\u7c7b)(.+)$",
    r"(?:\u5206\u7c7b)(.+?)(?:\u5220\u9664|\u5220\u6389|\u79fb\u9664)$",
)

DELETE_LATEST_KEYWORDS = (
    "\u5220\u9664\u6700\u8fd1\u7684\u4e00\u7b14\u8d26",
    "\u5220\u9664\u6700\u65b0\u7684\u4e00\u7b14\u8d26",
    "\u5220\u9664\u6700\u540e\u4e00\u7b14\u8d26",
)

LATEST_ENTRY_KEYWORDS = (
    "\u663e\u793a\u6700\u8fd1\u7684\u4e00\u7b14\u8d26",
    "\u663e\u793a\u6700\u65b0\u7684\u4e00\u7b14\u8d26",
    "\u67e5\u770b\u6700\u8fd1\u7684\u4e00\u7b14\u8d26",
    "\u67e5\u770b\u6700\u65b0\u7684\u4e00\u7b14\u8d26",
    "\u770b\u770b\u6700\u540e\u4e00\u7b14\u8d26",
)

RECENT_BILLS_KEYWORDS = (
    "\u6700\u65b0\u768410\u4e2a\u8d26\u5355",
    "\u6700\u65b0\u768410\u6761\u8d26\u5355",
    "\u6700\u8fd1\u768410\u4e2a\u8d26\u5355",
    "\u6700\u8fd1\u768410\u6761\u8d26\u5355",
    "\u5c55\u793a\u51fa\u6700\u65b0\u768410\u4e2a\u8d26\u5355",
    "\u5c55\u793a\u51fa\u6700\u65b0\u768410\u6761\u8d26\u5355",
)


def normalize_prompt(prompt):
    return re.sub(r"\s+", "", prompt.strip())


def parse_category_list(raw_categories):
    parts = re.split(r"[\u3001,\uff0c/]+", raw_categories)
    categories = []
    seen = set()
    for part in parts:
        name = part.strip()
        if not name:
            continue
        if name not in seen:
            categories.append(name)
            seen.add(name)
    return categories


def parse_set_categories(prompt):
    compact = normalize_prompt(prompt)
    for pattern in SET_CATEGORIES_PATTERNS:
        match = re.search(pattern, compact)
        if not match:
            continue
        categories = parse_category_list(match.group(1))
        if categories:
            return {"intent": "set-categories", "categories": categories, "replace": True}
    return None


def parse_add_categories(prompt):
    compact = normalize_prompt(prompt)
    for pattern in ADD_CATEGORIES_PATTERNS:
        match = re.search(pattern, compact)
        if not match:
            continue
        categories = parse_category_list(match.group(1))
        if categories:
            return {"intent": "add-categories", "categories": categories, "replace": False}
    return None


def wants_show_categories(prompt):
    compact = normalize_prompt(prompt)
    return any(keyword in compact for keyword in SHOW_CATEGORIES_KEYWORDS)


def parse_delete_category(prompt):
    compact = normalize_prompt(prompt)
    for pattern in DELETE_CATEGORY_PATTERNS:
        match = re.search(pattern, compact)
        if not match:
            continue
        categories = parse_category_list(match.group(1))
        if categories:
            return {"intent": "delete-category", "category": categories[0]}
    return None


def wants_delete_latest(prompt):
    compact = normalize_prompt(prompt)
    return any(keyword in compact for keyword in DELETE_LATEST_KEYWORDS)


def wants_latest_entry(prompt):
    compact = normalize_prompt(prompt)
    return any(keyword in compact for keyword in LATEST_ENTRY_KEYWORDS)


def parse_delete_entry(prompt):
    compact = normalize_prompt(prompt)
    if "\u5220\u9664" not in compact and "\u5220\u6389" not in compact:
        return None
    if "\u8d26" not in compact and "\u8d26\u5355" not in compact and "id" not in compact.lower():
        return None
    match = re.search(r"(?:id|ID|\u7f16\u53f7|\u7b2c)?\s*(\d+)", compact)
    if not match:
        return {"intent": "delete-entry", "entry_id": None}
    return {"intent": "delete-entry", "entry_id": int(match.group(1))}


def parse_recent_transactions(prompt):
    compact = normalize_prompt(prompt)
    if any(keyword in compact for keyword in RECENT_BILLS_KEYWORDS):
        return {"intent": "recent-transactions", "limit": 10}
    if ("\u6700\u65b0" in compact or "\u6700\u8fd1" in compact) and ("\u8d26\u5355" in compact or "\u8d26" in compact):
        match = re.search(r"(\d+)(?:\u4e2a|\u6761)?", compact)
        limit = int(match.group(1)) if match else 10
        return {"intent": "recent-transactions", "limit": limit}
    return None


def parse_update_entry(prompt):
    compact = normalize_prompt(prompt)
    if "\u4fee\u6539" not in compact and "\u66f4\u65b0" not in compact:
        return None
    if "\u8d26" not in compact and "\u8d26\u5355" not in compact and "id" not in compact.lower():
        return None

    match = re.search(r"(?:id|ID|\u7f16\u53f7|\u7b2c)?\s*(\d+)", compact)
    entry_id = int(match.group(1)) if match else None
    updates = {}

    type_match = re.search(r"(?:\u7c7b\u578b|(?:\u6539(?:\u6210|\u4e3a)?))(?:\u4e3a)?(\u6536\u5165|\u652f\u51fa)", compact)
    if type_match:
        updates["type"] = "income" if type_match.group(1) == "\u6536\u5165" else "expense"

    amount_match = re.search(r"(?:\u91d1\u989d|\u82b1\u8d39|\u6536\u5165)(?:\u6539\u6210|\u6539\u4e3a|\u4e3a)?(\d+(?:\.\d+)?)", compact)
    if amount_match:
        updates["amount"] = amount_match.group(1)

    category_match = re.search(r"(?:\u5206\u7c7b|\u7c7b\u76ee)(?:\u6539\u6210|\u6539\u4e3a|\u4e3a)([^,\uff0c\s]+)", compact)
    if category_match:
        updates["category"] = category_match.group(1)

    description_match = re.search(r"(?:\u63cf\u8ff0|\u540d\u79f0|\u5185\u5bb9)(?:\u6539\u6210|\u6539\u4e3a|\u4e3a)([^,\uff0c]+)", compact)
    if description_match:
        updates["description"] = description_match.group(1)

    note_match = re.search(r"(?:\u5907\u6ce8)(?:\u6539\u6210|\u6539\u4e3a|\u4e3a)([^,\uff0c]+)", compact)
    if note_match:
        updates["note"] = note_match.group(1)

    date_match = re.search(r"(?:\u65e5\u671f)(?:\u6539\u6210|\u6539\u4e3a|\u4e3a)(20\d{2})[-/\u5e74](\d{1,2})[-/\u6708](\d{1,2})", compact)
    if date_match:
        year = int(date_match.group(1))
        month = int(date_match.group(2))
        day = int(date_match.group(3))
        updates["date"] = date(year, month, day).isoformat()

    return {"intent": "update-entry", "entry_id": entry_id, "updates": updates}


def parse_category_filter(prompt, active_categories):
    compact = normalize_prompt(prompt)
    if not active_categories:
        return None
    if not any(
        keyword in compact
        for keyword in (
            "\u7b5b\u9009",
            "\u5206\u7c7b",
            "\u53ea\u770b",
            "\u53ea\u663e\u793a",
            "\u53ea\u67e5",
        )
    ):
        return None
    for name in sorted(active_categories, key=len, reverse=True):
        if name and name in compact:
            return name
    return None


def wants_filtered_transactions(prompt):
    compact = normalize_prompt(prompt)
    if "\u7b5b\u9009" not in compact and "\u53ea\u770b" not in compact and "\u53ea\u663e\u793a" not in compact:
        return False
    return "\u8d26" in compact or "\u8d26\u5355" in compact or "\u660e\u7ec6" in compact


def detect_intent(prompt):
    compact = normalize_prompt(prompt)
    if not compact:
        raise ValueError("Prompt is empty.")
    if parse_set_categories(compact) is not None:
        return "set-categories"
    if parse_add_categories(compact) is not None:
        return "add-categories"
    if wants_show_categories(compact):
        return "show-categories"
    if parse_delete_category(compact) is not None:
        return "delete-category"
    if wants_latest_entry(compact):
        return "latest-entry"
    if wants_delete_latest(compact):
        return "delete-latest-entry"
    delete_entry = parse_delete_entry(compact)
    if delete_entry is not None:
        return "delete-entry"
    update_entry = parse_update_entry(compact)
    if update_entry is not None:
        return "update-entry"
    recent = parse_recent_transactions(compact)
    if recent is not None:
        return "recent-transactions"
    if wants_filtered_transactions(compact):
        if "\u8fd9\u4e2a\u6708" in compact or "\u672c\u6708" in compact or "\u6708" in compact:
            return "list-transactions"
        return "recent-transactions"
    if "\u5217\u51fa" in compact and ("\u8d26\u5355" in compact or "\u660e\u7ec6" in compact):
        return "list-transactions"
    if "\u82b1\u9500" in compact and ("\u66f4\u591a" in compact or "\u54ea\u91cc" in compact or "\u54ea\u7c7b" in compact):
        return "month-analysis"
    if ("\u8fd9\u4e2a\u6708" in compact or "\u672c\u6708" in compact or "\u6708\u5ea6" in compact) and (
        "\u591a\u5c11" in compact or "\u603b\u989d" in compact or "\u603b\u5171" in compact or "\u8d26\u5355" in compact
    ):
        return "month-report"
    if compact.startswith("\u8bb0\u8d26") or re.search(r"(\d+(?:\.\d+)?)\s*(?:\u5143|\u5757)", compact):
        return "record"
    raise ValueError(f"Unsupported chat intent: {prompt}")


def parse_amount(prompt):
    match = re.search(r"(\d+(?:\.\d+)?)\s*(?:\u5143|\u5757)", prompt)
    if not match:
        raise ValueError(f"Unable to parse amount from prompt: {prompt}")
    return match.group(1)


def infer_entry_type(prompt):
    income_keywords = ("\u5de5\u8d44", "\u5230\u8d26", "\u9000\u6b3e", "\u62a5\u9500", "\u5956\u91d1", "\u6536\u5165")
    if any(keyword in prompt for keyword in income_keywords):
        return "income"
    return "expense"


def infer_date(prompt, reference_today=None):
    today = reference_today or date.today()
    yesterday = today - timedelta(days=1)
    if "\u6628\u5929" in prompt:
        return yesterday.isoformat()
    if "\u4eca\u5929" in prompt or "\u521a\u521a" in prompt:
        return today.isoformat()

    explicit = re.search(r"(20\d{2})[-/\u5e74](\d{1,2})[-/\u6708](\d{1,2})", prompt)
    if explicit:
        year = int(explicit.group(1))
        month = int(explicit.group(2))
        day = int(explicit.group(3))
        return date(year, month, day).isoformat()
    return today.isoformat()


def infer_description(prompt):
    candidates = (
        "\u5976\u8336",
        "\u82f1\u8bed\u6559\u6750",
        "\u63d2\u7ebf\u677f",
        "\u5de5\u8d44",
    )
    for item in candidates:
        if item in prompt:
            return item
    compact = normalize_prompt(prompt)
    compact = re.sub(r"^.*?(?:\u8bb0\u8d26)", "", compact)
    compact = re.sub(r"(?:\u82b1\u4e86|\u7528\u4e86|\u82b1\u8d39|\u652f\u51fa|\u6536\u5165|\u5230\u8d26).*$", "", compact)
    return compact or "\u672a\u77e5\u6761\u76ee"


def infer_category(prompt, active_categories):
    for rule in CATEGORY_RULES:
        if rule.category not in active_categories:
            continue
        if any(keyword in prompt for keyword in rule.keywords):
            return rule.category
    return UNCATEGORIZED


def parse_chat_record(prompt, active_categories, reference_today=None):
    return {
        "intent": "record",
        "entry_type": infer_entry_type(prompt),
        "amount": parse_amount(prompt),
        "date": infer_date(prompt, reference_today=reference_today),
        "description": infer_description(prompt),
        "category": infer_category(prompt, active_categories),
        "source_text": prompt,
    }


def resolve_month(prompt, reference_today=None):
    compact = normalize_prompt(prompt)
    today = reference_today or date.today()
    explicit = re.search(r"(20\d{2})[-/\u5e74](\d{1,2})", compact)
    if explicit:
        year = int(explicit.group(1))
        month = int(explicit.group(2))
        return f"{year:04d}-{month:02d}"
    return f"{today.year:04d}-{today.month:02d}"
