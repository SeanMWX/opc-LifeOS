#!/usr/bin/env python3
"""Chat-style end-to-end smoke test for the local bookkeeping skill."""

from __future__ import annotations

import argparse
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

BOOKKEEPING_SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "bookkeeping.py"
CHAT_SCRIPT = Path(__file__).with_name("chat.py")


def resolve_test_db_path(args):
    if args.db:
        return Path(args.db).expanduser().resolve(), False
    temp_dir = Path(tempfile.mkdtemp(prefix="local-bookkeeping-chat-test-"))
    return temp_dir / "chat-test.db", True


def run_python(script_path, db_path, args):
    command = [sys.executable, str(script_path), "--db", str(db_path), *args]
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
        "stdout": result.stdout.strip(),
        "stderr": result.stderr.strip(),
        "json": payload,
    }


def print_step(label, prompt, result):
    print(f"CHAT: {label}")
    print(f"input: {prompt}")
    print("$", " ".join(result["command"]))
    print(f"exit={result['returncode']}")
    if result["stdout"]:
        print(result["stdout"])
    if result["stderr"]:
        print("stderr:")
        print(result["stderr"])
    print()


def assert_ok(result, message):
    if result["returncode"] != 0:
        raise AssertionError(f"{message}: non-zero exit code {result['returncode']}")
    payload = result["json"]
    if not isinstance(payload, dict) or not payload.get("ok"):
        raise AssertionError(f"{message}: unexpected payload {payload!r}")


def inspect_db(db_path):
    conn = sqlite3.connect(str(db_path))
    try:
        entries = conn.execute(
            """
            SELECT id, category_name_snapshot, description, occurred_on, amount_cents
            FROM entries
            ORDER BY id
            """
        ).fetchall()
        categories = conn.execute(
            """
            SELECT name
            FROM categories
            WHERE is_active = 1
            ORDER BY sort_order ASC, id ASC
            """
        ).fetchall()
    finally:
        conn.close()
    return {
        "entries": entries,
        "active_categories": [row[0] for row in categories],
    }


def remove_temp_db(db_path):
    if db_path.exists():
        db_path.unlink()
    parent = db_path.parent
    if parent.exists():
        parent.rmdir()


def main():
    parser = argparse.ArgumentParser(description="Run a chat-style smoke test for chat.py")
    parser.add_argument("--db", help="Custom database path for the chat test")
    parser.add_argument("--keep-db", action="store_true", help="Keep the database after the test completes")
    parser.add_argument("--reset-db", action="store_true", help="Delete the target database before running the test")
    args = parser.parse_args()

    db_path, is_temp_db = resolve_test_db_path(args)
    if args.reset_db and db_path.exists():
        db_path.unlink()

    transcript = [
        ("\u8bbe\u7f6e\u5206\u7c7b", "\u628a\u5206\u7c7b\u8bbe\u7f6e\u4e3a\u65e5\u5e38\u3001\u5b66\u4e60\u3001\u7535\u5668"),
        ("\u6dfb\u52a0\u5206\u7c7b", "\u6dfb\u52a0\u5206\u7c7b \u65c5\u884c"),
        ("\u663e\u793a\u5206\u7c7b", "\u663e\u793a\u5206\u7c7b"),
        ("\u8bb0\u4e00\u7b14", "\u8bb0\u8d26 \u6211\u559d\u5976\u8336\u7528\u4e8610\u5143"),
        ("\u8bb0\u4e8c\u7b14", "\u8bb0\u8d26 \u4eca\u5929\u4e70\u82f1\u8bed\u6559\u6750\u82b1\u4e8688\u5143"),
        ("\u8bb0\u4e09\u7b14", "\u8bb0\u8d26 \u6628\u5929\u4e70\u4e86\u4e00\u4e2a\u63d2\u7ebf\u677f\u82b1\u4e8635\u5143"),
        ("\u663e\u793a\u6700\u65b0\u4e00\u7b14", "\u663e\u793a\u6700\u8fd1\u7684\u4e00\u7b14\u8d26"),
        ("\u4fee\u6539\u4e00\u7b14", "\u4fee\u6539\u4e00\u7b14\u8d26 1 \u91d1\u989d\u4e3a12\u5143\uff0c\u5206\u7c7b\u4e3a\u5b66\u4e60\uff0c\u63cf\u8ff0\u4e3a\u5976\u8336\u6559\u6750"),
        ("\u6309\u5206\u7c7b\u67e5\u6700\u65b0", "\u6309\u5206\u7c7b \u5b66\u4e60 \u7b5b\u9009\u6700\u65b0\u768410\u4e2a\u8d26\u5355"),
        ("\u5220\u9664\u5206\u7c7b", "\u5220\u9664\u5206\u7c7b \u65c5\u884c"),
        ("\u663e\u793a\u5206\u7c7b\u518d\u67e5", "\u663e\u793a\u5206\u7c7b"),
        ("\u6700\u65b010\u6761", "\u5c55\u793a\u51fa\u6700\u65b0\u768410\u4e2a\u8d26\u5355"),
        ("\u5220\u9664\u4e00\u7b14", "\u5220\u9664\u4e00\u7b14\u8d26 2"),
        ("\u5220\u9664\u6700\u8fd1", "\u5220\u9664\u6700\u8fd1\u7684\u4e00\u7b14\u8d26"),
        ("\u663e\u793a\u6700\u8fd1\u4e00\u7b14", "\u663e\u793a\u6700\u8fd1\u7684\u4e00\u7b14\u8d26"),
        ("\u6309\u5206\u7c7b\u67e5\u6708\u8d26\u5355", "\u6309\u5206\u7c7b \u5b66\u4e60 \u7b5b\u9009\u8fd9\u4e2a\u6708\u7684\u8d26\u5355"),
        ("\u67e5\u6708\u5ea6\u603b\u989d", "\u663e\u793a\u6211\u8fd9\u4e2a\u6708\u7684\u8d26\u5355\u662f\u591a\u5c11"),
    ]

    results = []
    try:
        init_result = run_python(BOOKKEEPING_SCRIPT, db_path, ["init-db"])
        print_step("init-db", "initialize database", init_result)
        assert_ok(init_result, "init-db failed")

        for label, prompt in transcript:
            result = run_python(CHAT_SCRIPT, db_path, [prompt])
            print_step(label, prompt, result)
            assert_ok(result, f"{label} failed")
            results.append(result)

        show_categories = results[2]["json"]
        latest_before_delete = results[6]["json"]
        updated_entry = results[7]["json"]
        filtered_recent = results[8]["json"]
        deleted_category = results[9]["json"]
        show_categories_after_delete = results[10]["json"]
        recent_before_delete = results[11]["json"]
        deleted_by_id = results[12]["json"]
        deleted_latest = results[13]["json"]
        latest_after_delete = results[14]["json"]
        filtered_month = results[15]["json"]
        report = results[16]["json"]
        inspection = inspect_db(db_path)

        assert show_categories["result"]["active_category_names"] == [
            "\u65e5\u5e38",
            "\u5b66\u4e60",
            "\u7535\u5668",
            "\u65c5\u884c",
        ]
        assert latest_before_delete["result"]["entry"]["id"] == 3
        assert updated_entry["parsed"]["entry_id"] == 1
        assert updated_entry["result"]["entry"]["amount"] == "12.00"
        assert updated_entry["result"]["entry"]["category"] == "\u5b66\u4e60"
        assert updated_entry["result"]["entry"]["description"] == "\u5976\u8336\u6559\u6750"
        assert [entry["id"] for entry in filtered_recent["result"]["entries"]] == [2, 1]
        assert deleted_category["result"]["deleted_category"]["name"] == "\u65c5\u884c"
        assert show_categories_after_delete["result"]["active_category_names"] == [
            "\u65e5\u5e38",
            "\u5b66\u4e60",
            "\u7535\u5668",
        ]
        assert [entry["id"] for entry in recent_before_delete["result"]["entries"]] == [3, 2, 1]
        assert deleted_by_id["parsed"]["entry_id"] == 2
        assert deleted_by_id["result"]["deleted_entry"]["id"] == 2
        assert deleted_latest["result"]["deleted_entry"]["id"] == 3
        assert latest_after_delete["result"]["entry"]["id"] == 1
        assert [entry["id"] for entry in filtered_month["result"]["entries"]] == [1]
        assert filtered_month["result"]["entries"][0]["category"] == "\u5b66\u4e60"
        assert report["result"]["expense_total"] == "12.00"
        assert report["result"]["top_expense_category"]["category"] == "\u5b66\u4e60"
        assert inspection["active_categories"] == ["\u65e5\u5e38", "\u5b66\u4e60", "\u7535\u5668"]
        assert inspection["entries"] == [
            (1, "\u5b66\u4e60", "\u5976\u8336\u6559\u6750", "2026-03-15", 1200),
        ]

        summary = {
            "ok": True,
            "db_path": str(db_path),
            "active_categories": inspection["active_categories"],
            "remaining_entries": inspection["entries"],
            "updated_entry_id": updated_entry["result"]["entry"]["id"],
            "deleted_ids": [
                deleted_by_id["result"]["deleted_entry"]["id"],
                deleted_latest["result"]["deleted_entry"]["id"],
            ],
            "expense_total": report["result"]["expense_total"],
            "top_expense_category": report["result"]["top_expense_category"],
        }
        print("Chat assertions passed:")
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    finally:
        if is_temp_db and not args.keep_db:
            remove_temp_db(db_path)


if __name__ == "__main__":
    main()
