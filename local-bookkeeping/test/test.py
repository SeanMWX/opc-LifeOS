#!/usr/bin/env python3
"""End-to-end CLI smoke test for the local bookkeeping skill."""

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
DEFAULT_MONTH = "2026-03"
CATEGORY_DAILY = "\u65e5\u5e38"
CATEGORY_STUDY = "\u5b66\u4e60"
CATEGORY_ELECTRICAL = "\u7535\u5668"


def resolve_test_db_path(args):
    if args.db:
        return Path(args.db).expanduser().resolve(), False
    if args.use_default_db:
        return (Path.home() / ".local-bookkeeping" / "bookkeeping.db").resolve(), False
    temp_dir = Path(tempfile.mkdtemp(prefix="local-bookkeeping-cli-test-"))
    return temp_dir / "bookkeeping-test.db", True


def run_command(db_path, args):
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
    output = result.stdout.strip()
    parsed = json.loads(output) if output else None
    return {
        "command": command,
        "returncode": result.returncode,
        "stdout": output,
        "stderr": result.stderr.strip(),
        "json": parsed,
    }


def print_step(result):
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
        rows = conn.execute(
            """
            SELECT category_name_snapshot, description, occurred_on, amount_cents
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
        "rows": rows,
        "active_categories": [row[0] for row in categories],
    }


def remove_temp_db(db_path):
    db_parent = db_path.parent
    if db_path.exists():
        db_path.unlink()
    if db_parent.exists():
        db_parent.rmdir()


def main():
    parser = argparse.ArgumentParser(description="Run a CLI smoke test for bookkeeping.py")
    parser.add_argument("--db", help="Custom database path for the test run")
    parser.add_argument("--use-default-db", action="store_true", help="Use the default database path instead of a temp file")
    parser.add_argument("--keep-db", action="store_true", help="Keep the database file after the test completes")
    parser.add_argument("--reset-db", action="store_true", help="Delete the target database before running the test")
    args = parser.parse_args()

    db_path, is_temp_db = resolve_test_db_path(args)
    if args.reset_db and db_path.exists():
        db_path.unlink()
    if db_path.exists() and not args.reset_db and args.use_default_db:
        print("Using existing default database. Pass --reset-db for a clean run.\n")

    steps = [
        ["init-db"],
        ["set-categories", "--replace", CATEGORY_DAILY, CATEGORY_STUDY, CATEGORY_ELECTRICAL],
        ["set-categories", "\u65c5\u884c"],
        ["list-categories"],
        [
            "record",
            "--amount",
            "10",
            "--category",
            CATEGORY_DAILY,
            "--description",
            "\u5976\u8336",
            "--date",
            "2026-03-15",
            "--source-text",
            "\u6211\u559d\u5976\u8336\u7528\u4e8610\u5143",
            "--strict-category",
        ],
        [
            "record",
            "--amount",
            "88",
            "--category",
            CATEGORY_STUDY,
            "--description",
            "\u82f1\u8bed\u6559\u6750",
            "--date",
            "2026-03-15",
            "--source-text",
            "\u4eca\u5929\u4e70\u82f1\u8bed\u6559\u6750\u82b1\u4e8688\u5143",
            "--strict-category",
        ],
        [
            "record",
            "--amount",
            "35",
            "--category",
            CATEGORY_ELECTRICAL,
            "--description",
            "\u63d2\u7ebf\u677f",
            "--date",
            "2026-03-14",
            "--source-text",
            "\u6628\u5929\u4e70\u4e86\u4e00\u4e2a\u63d2\u7ebf\u677f\u82b1\u4e8635\u5143",
            "--strict-category",
        ],
        ["latest-entry"],
        [
            "update-entry",
            "--id",
            "1",
            "--amount",
            "12",
            "--category",
            CATEGORY_STUDY,
            "--description",
            "\u5976\u8336\u6559\u6750",
            "--strict-category",
        ],
        ["recent-transactions", "--limit", "10", "--category", CATEGORY_STUDY],
        ["delete-category", "--name", "\u65c5\u884c"],
        ["list-categories"],
        ["recent-transactions", "--limit", "10"],
        ["delete-entry", "--id", "2"],
        ["delete-latest-entry"],
        ["latest-entry"],
        ["recent-transactions", "--limit", "10"],
        ["list-transactions", "--month", DEFAULT_MONTH, "--category", CATEGORY_STUDY],
        ["month-report", "--month", DEFAULT_MONTH],
    ]

    results = []
    try:
        for step in steps:
            result = run_command(db_path, step)
            print_step(result)
            results.append(result)
            assert_ok(result, f"Command failed: {' '.join(step)}")

        categories_payload = results[3]["json"]
        latest_before_delete = results[7]["json"]
        updated_entry = results[8]["json"]
        filtered_recent = results[9]["json"]
        deleted_category = results[10]["json"]
        categories_after_delete = results[11]["json"]
        first_recent = results[12]["json"]
        deleted_by_id = results[13]["json"]
        deleted_latest = results[14]["json"]
        latest_after_delete = results[15]["json"]
        second_recent = results[16]["json"]
        details = results[17]["json"]
        report = results[18]["json"]
        inspection = inspect_db(db_path)

        assert [item["name"] for item in categories_payload["categories"]] == [
            CATEGORY_DAILY,
            CATEGORY_STUDY,
            CATEGORY_ELECTRICAL,
            "\u65c5\u884c",
        ]
        assert latest_before_delete["entry"]["id"] == 3
        assert updated_entry["entry"]["id"] == 1
        assert updated_entry["entry"]["amount"] == "12.00"
        assert updated_entry["entry"]["category"] == CATEGORY_STUDY
        assert updated_entry["entry"]["description"] == "\u5976\u8336\u6559\u6750"
        assert [entry["id"] for entry in filtered_recent["entries"]] == [2, 1]
        assert deleted_category["deleted_category"]["name"] == "\u65c5\u884c"
        assert deleted_category["active_category_names"] == [CATEGORY_DAILY, CATEGORY_STUDY, CATEGORY_ELECTRICAL]
        assert [item["name"] for item in categories_after_delete["categories"]] == [
            CATEGORY_DAILY,
            CATEGORY_STUDY,
            CATEGORY_ELECTRICAL,
        ]
        assert [entry["id"] for entry in first_recent["entries"]] == [3, 2, 1]
        assert deleted_by_id["deleted_entry"]["id"] == 2
        assert deleted_latest["deleted_entry"]["id"] == 3
        assert latest_after_delete["entry"]["id"] == 1
        assert [entry["id"] for entry in second_recent["entries"]] == [1]
        assert details["entries"][0]["id"] == 1
        assert len(details["entries"]) == 1
        assert details["entries"][0]["category"] == CATEGORY_STUDY
        assert report["expense_total"] == "12.00"
        assert report["top_expense_category"]["category"] == CATEGORY_STUDY
        assert inspection["active_categories"] == [CATEGORY_DAILY, CATEGORY_STUDY, CATEGORY_ELECTRICAL]
        assert inspection["rows"] == [
            (CATEGORY_STUDY, "\u5976\u8336\u6559\u6750", "2026-03-15", 1200),
        ]

        summary = {
            "ok": True,
            "db_path": str(db_path),
            "expense_total": report["expense_total"],
            "top_expense_category": report["top_expense_category"],
            "active_categories": inspection["active_categories"],
            "stored_rows": inspection["rows"],
            "updated_entry_id": updated_entry["entry"]["id"],
            "deleted_ids": [deleted_by_id["deleted_entry"]["id"], deleted_latest["deleted_entry"]["id"]],
        }
        print("Assertions passed:")
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    finally:
        if is_temp_db and not args.keep_db:
            remove_temp_db(db_path)


if __name__ == "__main__":
    main()
