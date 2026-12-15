"""Checks for Cartwise landing files.

A check never raises on bad data: it records errors (the file must not load)
and warnings (the file can load, but someone should look) in a CheckResult.
"""

from __future__ import annotations

import csv
import json
import logging
import re
from dataclasses import asdict, dataclass, field
from importlib import resources
from pathlib import Path

log = logging.getLogger("cartwise_validator")

DATE_IN_NAME = re.compile(r"(\d{4}-\d{2}-\d{2})")
MAX_LISTED = 20


@dataclass
class CheckResult:
    file: str
    dataset: str
    rows: int = 0
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def status(self) -> str:
        return "PASS" if not self.errors else "FAIL"

    def to_dict(self) -> dict:
        d = asdict(self)
        d["status"] = self.status
        return d


def load_rules() -> dict:
    text = resources.files("cartwise_validator").joinpath("rules.json").read_text(encoding="utf-8")
    return json.loads(text)


def _listed(numbers: list[int]) -> str:
    shown = ", ".join(str(n) for n in numbers[:MAX_LISTED])
    return shown + (" ..." if len(numbers) > MAX_LISTED else "")


def _is_number(value: str) -> bool:
    try:
        float(value)
        return True
    except ValueError:
        return False


def _file_date(path: Path) -> str | None:
    m = DATE_IN_NAME.search(path.name)
    return m.group(1) if m else None


def check_csv(path: Path, dataset: str, rule: dict) -> CheckResult:
    result = CheckResult(path.name, dataset)
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        header = reader.fieldnames or []
        missing = [c for c in rule["columns"] if c not in header]
        extra = [c for c in header if c not in rule["columns"]]
        if missing:
            result.errors.append(f"missing columns: {', '.join(missing)}")
        if extra:
            result.warnings.append(f"unexpected columns: {', '.join(extra)}")
        if missing:
            return result

        bad_numbers: dict[str, list[int]] = {}
        negative: dict[str, list[int]] = {}
        not_positive: dict[str, list[int]] = {}
        not_allowed: dict[str, list[int]] = {}
        keys: dict[str, int] = {}
        dup_keys: list[int] = []
        wrong_date: list[int] = []
        file_date = _file_date(path) if rule.get("date_column") else None

        for n, row in enumerate(reader, start=2):  # line 1 is the header
            result.rows += 1
            for col in rule.get("numeric", []):
                v = row[col]
                if v not in ("", None) and not _is_number(v):
                    bad_numbers.setdefault(col, []).append(n)
            for col in rule.get("non_negative", []):
                v = row[col]
                if v and _is_number(v) and float(v) < 0:
                    negative.setdefault(col, []).append(n)
            for col in rule.get("positive", []):
                v = row[col]
                if v and _is_number(v) and float(v) <= 0:
                    not_positive.setdefault(col, []).append(n)
            for col, allowed in rule.get("allowed", {}).items():
                if row[col] not in allowed:
                    not_allowed.setdefault(col, []).append(n)
            key = rule.get("key")
            if key:
                if row[key] in keys:
                    dup_keys.append(n)
                keys[row[key]] = n
            if file_date and not row[rule["date_column"]].startswith(file_date):
                wrong_date.append(n)

    if result.rows == 0:
        result.errors.append("file has a header but no rows")
    for col, lines in bad_numbers.items():
        result.errors.append(f"{len(lines)} non-numeric values in {col}: lines {_listed(lines)}")
    for col, lines in not_allowed.items():
        result.errors.append(f"{len(lines)} unexpected values in {col}: lines {_listed(lines)}")
    if dup_keys:
        result.errors.append(f"{len(dup_keys)} duplicate {rule['key']} values: lines {_listed(dup_keys)}")
    for col, lines in negative.items():
        result.warnings.append(f"{len(lines)} negative values in {col}: lines {_listed(lines)}")
    for col, lines in not_positive.items():
        result.warnings.append(f"{len(lines)} zero or negative values in {col}: lines {_listed(lines)}")
    if wrong_date:
        result.warnings.append(
            f"{len(wrong_date)} rows dated before {file_date} (late arrivals): lines {_listed(wrong_date)}"
        )
    return result


def check_json_lines(path: Path, dataset: str = "jsonl", rule: dict | None = None) -> CheckResult:
    rule = rule or {"keys": []}
    result = CheckResult(path.name, dataset)
    malformed: list[int] = []
    missing_keys: list[int] = []
    seen: set[str] = set()
    duplicates: list[int] = []
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, start=1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                malformed.append(n)
                continue
            result.rows += 1
            if any(k not in record for k in rule.get("keys", [])):
                missing_keys.append(n)
            key = rule.get("key")
            if key and key in record:
                if record[key] in seen:
                    duplicates.append(n)
                seen.add(record[key])
    if malformed:
        result.errors.append(f"{len(malformed)} malformed lines: {_listed(malformed)}")
    if missing_keys:
        result.errors.append(
            f"{len(missing_keys)} records missing required keys: lines {_listed(missing_keys)}"
        )
    if duplicates:
        result.warnings.append(
            f"{len(duplicates)} duplicate {rule['key']} values: lines {_listed(duplicates)}"
        )
    if result.rows == 0 and not malformed:
        result.errors.append("file has no records")
    return result


def check_json(path: Path, dataset: str, rule: dict) -> CheckResult:
    result = CheckResult(path.name, dataset)
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as err:
        result.errors.append(f"invalid JSON: {err}")
        return result
    missing = [k for k in rule.get("keys", []) if k not in doc]
    if missing:
        result.errors.append(f"missing keys: {', '.join(missing)}")
    result.rows = len(doc.get("data", [])) if isinstance(doc, dict) else 0
    return result


def check_parquet(path: Path, dataset: str, rule: dict) -> CheckResult:
    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.parquet as pq

    result = CheckResult(path.name, dataset)
    try:
        table = pq.read_table(path)
    except (OSError, pa.ArrowException) as err:
        result.errors.append(f"cannot read Parquet: {err}")
        return result
    missing = [c for c in rule["columns"] if c not in table.column_names]
    if missing:
        result.errors.append(f"missing columns: {', '.join(missing)}")
        return result
    result.rows = table.num_rows
    for col in rule.get("non_negative", []):
        negatives = pc.sum(pc.less(table[col], 0)).as_py() or 0
        if negatives:
            result.warnings.append(f"{negatives} negative values in {col}")
    if result.rows == 0:
        result.errors.append("file has no rows")
    return result


def validate(path: str | Path, dataset: str, rules: dict | None = None) -> CheckResult:
    path = Path(path)
    rules = rules or load_rules()
    if dataset not in rules:
        return CheckResult(path.name, dataset, errors=[f"unknown dataset '{dataset}'"])
    if not path.exists():
        return CheckResult(path.name, dataset, errors=["file not found"])
    rule = rules[dataset]
    log.info("checking %s as %s", path.name, dataset)
    fmt = rule["format"]
    if fmt == "csv":
        result = check_csv(path, dataset, rule)
    elif fmt == "jsonl":
        result = check_json_lines(path, dataset, rule)
    elif fmt == "json":
        result = check_json(path, dataset, rule)
    elif fmt == "parquet":
        result = check_parquet(path, dataset, rule)
    else:
        result = CheckResult(path.name, dataset, errors=[f"unsupported format '{fmt}'"])
    for msg in result.errors:
        log.warning("%s: %s", path.name, msg)
    return result
