# Local Bookkeeping Commands

## Runtime

- Python: `3.9+`
- Dependencies: Python standard library only
- Default database path: `~/.local-bookkeeping/bookkeeping.db`
- Runtime script for the actual skill: `scripts/bookkeeping.py`
- Local-only helpers live under `test/`
- Override order:
  1. `--db <path>`
  2. `LOCAL_BOOKKEEPING_DB`
  3. default home-directory path

## Command Summary

All commands print JSON with `ensure_ascii=False`.

### Initialize the database

Create the database file and schema at the resolved path:

```bash
python scripts/bookkeeping.py init-db
python scripts/bookkeeping.py --db ./my-bookkeeping.db init-db
```

Use this when you want to create the default path up front and verify where the local database will live.

### List categories

```bash
python scripts/bookkeeping.py list-categories
python scripts/bookkeeping.py list-categories --all
```

Use this before semantic category mapping unless the active category list is already known in the current conversation.

### Set categories

Replace the active set:

```bash
python scripts/bookkeeping.py set-categories --replace 日常 学习 电器
```

Add new active categories without removing old ones:

```bash
python scripts/bookkeeping.py set-categories 日常 学习 电器
```

Use this form to append categories without clearing the existing active set.

### Record one transaction

Expense example:

```bash
python scripts/bookkeeping.py record --amount 10 --category 日常 --description 奶茶 --date 2026-03-15 --source-text "我喝奶茶用了10元" --strict-category
```

Income example:

```bash
python scripts/bookkeeping.py record --type income --amount 5000 --category 工资 --description 工资到账 --date 2026-03-01 --source-text "这个月工资到账5000元"
```

Notes:

- `--type` defaults to `expense`
- `--date` defaults to today
- `--currency` defaults to `CNY`
- `--category` defaults to `未分类`
- `--strict-category` fails if the category is not an active predefined category

### Monthly report

```bash
python scripts/bookkeeping.py month-report --month 2026-03
```

Key output fields:

- `expense_total`
- `income_total`
- `net_total`
- `expense_by_category`
- `income_by_category`
- `top_expense_category`
- `entry_count`

### List transactions for one month

```bash
python scripts/bookkeeping.py list-transactions --month 2026-03
```

Optional filters:

```bash
python scripts/bookkeeping.py list-transactions --month 2026-03 --type expense --limit 20
python scripts/bookkeeping.py list-transactions --month 2026-03 --category 学习 --limit 20
```

### Recent transactions

List the latest entries across all dates:

```bash
python scripts/bookkeeping.py recent-transactions
python scripts/bookkeeping.py recent-transactions --limit 10
python scripts/bookkeeping.py recent-transactions --limit 10 --category 学习
```

### Show the latest transaction

Return the newest saved entry:

```bash
python scripts/bookkeeping.py latest-entry
```

### Update one transaction

Update a saved entry by id:

```bash
python scripts/bookkeeping.py update-entry --id 1 --amount 12 --category 学习 --description 奶茶教材 --strict-category
```

Use this when the user wants to fix amount, category, description, note, date, type, currency, or the original prompt text.

### Delete one transaction

Delete a specific entry by id:

```bash
python scripts/bookkeeping.py delete-entry --id 3
```

### Delete the latest transaction

Delete the newest saved entry:

```bash
python scripts/bookkeeping.py delete-latest-entry
```

### Delete one category

Deactivate one active category by name:

```bash
python scripts/bookkeeping.py delete-category --name 旅行
```

### CLI smoke test

Run an end-to-end assessment of actual CLI input and JSON output:

```bash
python test/test.py
```

Useful options:

```bash
python test/test.py --keep-db
python test/test.py --db ./test/cli-test.db --reset-db --keep-db
python test/test.py --use-default-db --reset-db --keep-db
```

What it checks:

- database initialization
- category creation
- three example expense records
- latest-entry lookup
- update-entry for amount, category, and description
- category-filtered recent query
- category deletion
- monthly totals
- top spending category
- stored SQLite rows

### Chat-style smoke test

Run a chat-like assessment with natural-language prompts, parser output, and actual CLI execution:

```bash
python test/chat_test.py
```

Useful options:

```bash
python test/chat_test.py --keep-db
python test/chat_test.py --db ./test/chat-test.db --reset-db --keep-db
```

What it checks:

- category setup from a chat-style request
- three natural-language bookkeeping prompts
- category mapping into `日常` / `学习` / `电器`
- latest-entry lookup
- update-entry from a chat-style correction
- category-filtered queries
- category deletion
- monthly total query
- monthly spending-focus query
- final SQLite rows

### Chat command

Run one natural-language prompt directly:

```bash
python test/chat.py "记账 我喝奶茶用了10元"
python test/chat.py "把分类设置为日常、学习、电器"
python test/chat.py "添加分类 旅行"
python test/chat.py "显示分类"
python test/chat.py "删除分类 旅行"
python test/chat.py "显示我这个月的账单是多少"
python test/chat.py "显示我这个月的花销哪里更多"
python test/chat.py "列出我这个月的账单"
python test/chat.py "展示出最新的10个账单"
python test/chat.py "显示最近的一笔账"
python test/chat.py "修改一笔账 1 金额为12元，分类为学习，描述为奶茶教材"
python test/chat.py "按分类 学习 筛选最新的10个账单"
python test/chat.py "按分类 学习 筛选这个月的账单"
python test/chat.py "删除一笔账 3"
python test/chat.py "删除最近的一笔账"
```

Database location helpers:

```bash
python test/chat.py --show-db
python test/chat.py --list-dbs
python test/chat.py --db ./test/chat-run.db --show-db
```

Notes:

- `test/chat.py` auto-initializes the resolved database path before routing the prompt.
- Record requests first load active categories, then try semantic mapping.
- If no active category matches, the entry falls back to `未分类`.
- `添加分类 ...` appends categories without replacing the active set.
- `删除分类 ...` only deactivates the category; historical entries keep their saved category snapshot.
- `修改一笔账 ...` currently supports id plus explicit fields such as amount, category, description, and date.
- Category-filtered queries work best when the category name is already in the active category set.
- `删除一笔账 ...` expects an id, for example `删除一笔账 3`.

## Classification Guidance

When a user says `记账 <prompt>`:

1. Extract the monetary amount.
2. Infer whether it is `expense` or `income`.
3. Resolve the date into `YYYY-MM-DD`.
4. Read active categories.
5. Map the transaction to the closest active category.
6. If the mapping is weak, ask one question instead of inventing a category.
7. Use `未分类` only as an intentional fallback.

## Data Semantics

- Amounts are stored internally as integer cents.
- Date storage uses ISO format `YYYY-MM-DD`.
- Monthly filtering uses half-open ranges:
  - start: first day of the month
  - end: first day of the next month
- Category reports group by the saved category snapshot so historical entries remain readable even if the active category list changes later.
