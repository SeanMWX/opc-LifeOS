#!/usr/bin/env python3
"""Chat-style command runner for local bookkeeping."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import bookkeeping
from chat_common import (
    detect_intent,
    parse_add_categories,
    parse_category_filter,
    parse_chat_record,
    parse_delete_category,
    parse_delete_entry,
    parse_recent_transactions,
    parse_set_categories,
    parse_update_entry,
    resolve_month,
)

BOOKKEEPING_SCRIPT = SCRIPTS_DIR / "bookkeeping.py"
SKILL_DIR = Path(__file__).resolve().parent.parent
TEST_DIR = Path(__file__).resolve().parent


def emit(payload):
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def run_bookkeeping(db_path, args):
    command = [sys.executable, str(BOOKKEEPING_SCRIPT), "--db", str(db_path), *args]
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        check=False,
    )
    payload = json.loads(result.stdout) if result.stdout.strip() else None
    return {
        "command": command,
        "returncode": result.returncode,
        "stderr": result.stderr.strip(),
        "payload": payload,
    }


def ensure_ok(result):
    payload = result["payload"]
    if result["returncode"] != 0 or not isinstance(payload, dict) or not payload.get("ok"):
        error_payload = payload if isinstance(payload, dict) else {"raw_stderr": result["stderr"]}
        emit(
            {
                "ok": False,
                "command": result["command"],
                "returncode": result["returncode"],
                "error": "bookkeeping command failed",
                "details": error_payload,
            }
        )
        raise SystemExit(1)
    return payload


def load_active_categories(db_path):
    payload = ensure_ok(run_bookkeeping(db_path, ["list-categories"]))
    return payload["active_category_names"], payload


def list_known_dbs(selected_db):
    candidates = []
    seen = set()

    def add_candidate(label, path):
        resolved = Path(path).expanduser().resolve()
        if resolved in seen:
            return
        seen.add(resolved)
        candidates.append(
            {
                "label": label,
                "path": str(resolved),
                "exists": resolved.exists(),
                "size_bytes": resolved.stat().st_size if resolved.exists() else 0,
            }
        )

    add_candidate("selected_db", selected_db)
    add_candidate("default_db", bookkeeping.resolve_db_path(None))
    for pattern in ("*.db", "*.sqlite", "*.sqlite3"):
        for path in sorted(SKILL_DIR.glob(pattern)):
            add_candidate("skill_dir_db", path)
        for path in sorted(TEST_DIR.glob(pattern)):
            add_candidate("test_dir_db", path)
    return candidates


def main():
    parser = argparse.ArgumentParser(description="Run one local-bookkeeping chat-style prompt.")
    parser.add_argument("prompt", nargs="?", help='Natural-language request, for example: "记账 我喝奶茶用了10元"')
    parser.add_argument("--db", help="Custom SQLite database path")
    parser.add_argument("--show-db", action="store_true", help="Print the resolved database path and exit")
    parser.add_argument("--list-dbs", action="store_true", help="List known default and test database files")
    args = parser.parse_args()

    db_path = bookkeeping.resolve_db_path(args.db)

    if args.show_db:
        emit({"ok": True, "command": "show-db", "db_path": str(db_path), "exists": db_path.exists()})
        return

    if args.list_dbs:
        emit({"ok": True, "command": "list-dbs", "dbs": list_known_dbs(db_path)})
        return

    if not args.prompt:
        parser.error("prompt is required unless --show-db or --list-dbs is used")

    prompt = args.prompt.strip()
    intent = detect_intent(prompt)

    init_payload = ensure_ok(run_bookkeeping(db_path, ["init-db"]))

    if intent == "set-categories":
        parsed = parse_set_categories(prompt)
        command_args = ["set-categories", "--replace", *parsed["categories"]]
        result = ensure_ok(run_bookkeeping(db_path, command_args))
        emit(
            {
                "ok": True,
                "intent": intent,
                "prompt": prompt,
                "db_path": str(db_path),
                "db_initialized": init_payload["db_exists"],
                "parsed": parsed,
                "result": result,
            }
        )
        return

    if intent == "add-categories":
        parsed = parse_add_categories(prompt)
        result = ensure_ok(run_bookkeeping(db_path, ["set-categories", *parsed["categories"]]))
        emit(
            {
                "ok": True,
                "intent": intent,
                "prompt": prompt,
                "db_path": str(db_path),
                "db_initialized": init_payload["db_exists"],
                "parsed": parsed,
                "result": result,
            }
        )
        return

    if intent == "show-categories":
        result = ensure_ok(run_bookkeeping(db_path, ["list-categories"]))
        emit(
            {
                "ok": True,
                "intent": intent,
                "prompt": prompt,
                "db_path": str(db_path),
                "db_initialized": init_payload["db_exists"],
                "parsed": {"intent": "show-categories"},
                "result": result,
            }
        )
        return

    if intent == "delete-category":
        parsed = parse_delete_category(prompt)
        result = ensure_ok(run_bookkeeping(db_path, ["delete-category", "--name", parsed["category"]]))
        emit(
            {
                "ok": True,
                "intent": intent,
                "prompt": prompt,
                "db_path": str(db_path),
                "db_initialized": init_payload["db_exists"],
                "parsed": parsed,
                "result": result,
            }
        )
        return

    if intent == "record":
        active_categories, _ = load_active_categories(db_path)
        parsed = parse_chat_record(prompt, active_categories)
        command_args = [
            "record",
            "--type",
            parsed["entry_type"],
            "--amount",
            parsed["amount"],
            "--category",
            parsed["category"],
            "--description",
            parsed["description"],
            "--date",
            parsed["date"],
            "--source-text",
            parsed["source_text"],
        ]
        if parsed["category"] in active_categories:
            command_args.append("--strict-category")
        result = ensure_ok(run_bookkeeping(db_path, command_args))
        emit(
            {
                "ok": True,
                "intent": intent,
                "prompt": prompt,
                "db_path": str(db_path),
                "db_initialized": init_payload["db_exists"],
                "active_categories": active_categories,
                "parsed": parsed,
                "result": result,
            }
        )
        return

    if intent == "update-entry":
        active_categories, _ = load_active_categories(db_path)
        parsed = parse_update_entry(prompt)
        if parsed["entry_id"] is None:
            emit(
                {
                    "ok": False,
                    "intent": intent,
                    "prompt": prompt,
                    "db_path": str(db_path),
                    "error": "missing entry id",
                    "message": "请指定要修改的账单 id，例如：修改一笔账 3 金额为20元。",
                }
            )
            raise SystemExit(1)
        if not parsed["updates"]:
            emit(
                {
                    "ok": False,
                    "intent": intent,
                    "prompt": prompt,
                    "db_path": str(db_path),
                    "error": "missing update fields",
                    "message": "请说明要修改什么，例如金额、分类、描述或日期。",
                }
            )
            raise SystemExit(1)

        command_args = ["update-entry", "--id", str(parsed["entry_id"])]
        if "type" in parsed["updates"]:
            command_args.extend(["--type", parsed["updates"]["type"]])
        if "amount" in parsed["updates"]:
            command_args.extend(["--amount", parsed["updates"]["amount"]])
        if "category" in parsed["updates"]:
            command_args.extend(["--category", parsed["updates"]["category"]])
            if parsed["updates"]["category"] in active_categories:
                command_args.append("--strict-category")
        if "description" in parsed["updates"]:
            command_args.extend(["--description", parsed["updates"]["description"]])
        if "note" in parsed["updates"]:
            command_args.extend(["--note", parsed["updates"]["note"]])
        if "date" in parsed["updates"]:
            command_args.extend(["--date", parsed["updates"]["date"]])

        result = ensure_ok(run_bookkeeping(db_path, command_args))
        emit(
            {
                "ok": True,
                "intent": intent,
                "prompt": prompt,
                "db_path": str(db_path),
                "db_initialized": init_payload["db_exists"],
                "active_categories": active_categories,
                "parsed": parsed,
                "result": result,
            }
        )
        return

    if intent == "delete-entry":
        parsed = parse_delete_entry(prompt)
        if parsed["entry_id"] is None:
            emit(
                {
                    "ok": False,
                    "intent": intent,
                    "prompt": prompt,
                    "db_path": str(db_path),
                    "error": "missing entry id",
                    "message": '请指定要删除的账单 id，例如：删除 id 3 的账单，或者直接说“删除最近的一笔账”。',
                }
            )
            raise SystemExit(1)
        result = ensure_ok(run_bookkeeping(db_path, ["delete-entry", "--id", str(parsed["entry_id"])]))
        emit(
            {
                "ok": True,
                "intent": intent,
                "prompt": prompt,
                "db_path": str(db_path),
                "db_initialized": init_payload["db_exists"],
                "parsed": parsed,
                "result": result,
            }
        )
        return

    if intent == "latest-entry":
        result = ensure_ok(run_bookkeeping(db_path, ["latest-entry"]))
        emit(
            {
                "ok": True,
                "intent": intent,
                "prompt": prompt,
                "db_path": str(db_path),
                "db_initialized": init_payload["db_exists"],
                "parsed": {"intent": "latest-entry"},
                "result": result,
            }
        )
        return

    if intent == "delete-latest-entry":
        result = ensure_ok(run_bookkeeping(db_path, ["delete-latest-entry"]))
        emit(
            {
                "ok": True,
                "intent": intent,
                "prompt": prompt,
                "db_path": str(db_path),
                "db_initialized": init_payload["db_exists"],
                "parsed": {"intent": "delete-latest-entry"},
                "result": result,
            }
        )
        return

    if intent == "recent-transactions":
        parsed = parse_recent_transactions(prompt) or {"intent": "recent-transactions", "limit": 10}
        active_categories, _ = load_active_categories(db_path)
        category_filter = parse_category_filter(prompt, active_categories)
        command_args = ["recent-transactions", "--limit", str(parsed["limit"])]
        if category_filter:
            command_args.extend(["--category", category_filter])
            parsed["category"] = category_filter
        result = ensure_ok(run_bookkeeping(db_path, command_args))
        emit(
            {
                "ok": True,
                "intent": intent,
                "prompt": prompt,
                "db_path": str(db_path),
                "db_initialized": init_payload["db_exists"],
                "parsed": parsed,
                "result": result,
            }
        )
        return

    month = resolve_month(prompt)
    active_categories, _ = load_active_categories(db_path)
    category_filter = parse_category_filter(prompt, active_categories)
    if intent == "list-transactions":
        command_args = ["list-transactions", "--month", month]
        if category_filter:
            command_args.extend(["--category", category_filter])
        result = ensure_ok(run_bookkeeping(db_path, command_args))
    else:
        result = ensure_ok(run_bookkeeping(db_path, ["month-report", "--month", month]))
    emit(
        {
            "ok": True,
            "intent": intent,
            "prompt": prompt,
            "db_path": str(db_path),
            "db_initialized": init_payload["db_exists"],
            "parsed": {"month": month, "category": category_filter},
            "result": result,
        }
    )


if __name__ == "__main__":
    main()
