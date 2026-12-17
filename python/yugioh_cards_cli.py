#!/usr/bin/env python3
"""Zero-dependency CLI starter for the Yu-Gi-Oh Cards Scraper Apify Actor.

Usage:
    export APIFY_TOKEN="apify_api_..."
    python3 python/yugioh_cards_cli.py
    python3 python/yugioh_cards_cli.py --query dragon --max-results 3
    python3 python/yugioh_cards_cli.py --output cards.json --csv cards.csv
    python3 python/yugioh_cards_cli.py --dry-run
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import sys
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ACTOR_ID = "benthepythondev~yugioh-cards-scraper"
API_BASE = "https://api.apify.com/v2"
PRODUCT_URL = "https://apify.com/benthepythondev/yugioh-cards-scraper"
TOKEN_URL = "https://console.apify.com/settings/integrations"
DEFAULT_QUERY = "dragon"
DEFAULT_MAX_RESULTS = 3
MAX_RESULTS_LIMIT = 1000
START_EVENT_USD = 0.00005
RESULT_EVENT_USD = 0.0015
DEFAULT_MEMORY_MB = 512
MIN_MEMORY_MB = 512
MAX_MEMORY_MB = 1024

ACTOR_FIELDS = [
    "card_id",
    "name",
    "card_type",
    "frame_type",
    "description",
    "attack",
    "defense",
    "level",
    "race",
    "attribute",
    "archetype",
    "image_url",
    "cardmarket_price",
    "tcgplayer_price",
    "ebay_price",
    "source",
    "scraped_at",
]

DERIVED_FIELDS = [
    "card_category",
    "is_extra_deck",
    "attack_defense_total",
    "cardmarket_price_value",
    "tcgplayer_price_value",
    "ebay_price_value",
    "ebay_vs_tcgplayer_usd",
    "ebay_vs_tcgplayer_pct",
    "has_price_data",
    "records_returned",
    "monster_count",
    "spell_count",
    "trap_count",
    "extra_deck_count",
    "archetype_count",
    "cards_with_price_data",
    "unique_card_count",
    "average_tcgplayer_price",
    "cheapest_tcgplayer_card",
    "cheapest_tcgplayer_price",
    "most_expensive_tcgplayer_card",
    "most_expensive_tcgplayer_price",
    "highest_attack_card",
    "highest_attack",
    "latest_scraped_at",
]

CSV_COLUMNS = ACTOR_FIELDS + DERIVED_FIELDS

INT_RE = re.compile(r"^[+-]?\d+$")
NUM_RE = re.compile(r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)$")
TS_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$"
)
EXTRA_DECK_TOKENS = (
    "fusion monster",
    "synchro monster",
    "xyz monster",
    "link monster",
)


def parse_int(value: Any) -> Optional[int]:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            return None
        return int(value)
    if isinstance(value, str):
        text = value.strip()
        if INT_RE.match(text):
            return int(text)
    return None


def parse_number(value: Any) -> Optional[Any]:
    """Parse a numeric string or number, returning an int when the value is whole."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
        if math.isnan(number) or math.isinf(number):
            return None
    elif isinstance(value, str):
        text = value.strip()
        if not NUM_RE.match(text):
            return None
        number = float(text)
        if math.isnan(number) or math.isinf(number):
            return None
    else:
        return None
    return int(number) if number.is_integer() else number


def build_input(
    query: Any = DEFAULT_QUERY, max_results: Any = DEFAULT_MAX_RESULTS
) -> Dict[str, Any]:
    """Build the Actor input object, keeping only values the input schema accepts."""
    text = query.strip() if isinstance(query, str) else DEFAULT_QUERY
    parsed = parse_int(max_results)
    max_int = DEFAULT_MAX_RESULTS if parsed is None else parsed
    return {"query": text, "maxResults": max(1, min(MAX_RESULTS_LIMIT, max_int))}


def max_rows(actor_input: Dict[str, Any]) -> int:
    """A run saves at most maxResults rows because the Actor slices matches to it."""
    limit = parse_int(actor_input.get("maxResults"))
    if limit is None:
        limit = 0
    return max(0, min(MAX_RESULTS_LIMIT, limit))


def estimate_cap(actor_input: Dict[str, Any], memory_mb: int = DEFAULT_MEMORY_MB) -> float:
    """Worst-case Free-plan charge: start events plus maxResults result rows."""
    rows = max_rows(actor_input)
    start_events = max(1, math.ceil(int(memory_mb) / 1024))
    micros = start_events * 50 + rows * 1500
    return round(micros / 1_000_000, 5)


def build_run_url(
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
    api_base: str = API_BASE,
) -> str:
    params: Dict[str, Any] = {}
    if max_charge_usd is not None:
        params["maxTotalChargeUsd"] = f"{float(max_charge_usd):.5f}"
    if timeout_secs is not None:
        params["timeout"] = int(timeout_secs)
    if memory_mb is not None:
        params["memory"] = int(memory_mb)
    query = f"?{urlencode(params)}" if params else ""
    return f"{api_base}/acts/{ACTOR_ID}/run-sync-get-dataset-items{query}"


def _round2(value: float) -> Any:
    result = math.floor(value * 100 + 0.5) / 100
    return int(result) if float(result).is_integer() else result


def card_category(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    text = value.strip().lower()
    if not text:
        return None
    if "monster" in text:
        return "Monster"
    if "spell" in text:
        return "Spell"
    if "trap" in text:
        return "Trap"
    return "Other"


def is_extra_deck(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    text = value.strip().lower()
    return any(token in text for token in EXTRA_DECK_TOKENS)


def parse_timestamp(value: Any) -> Optional[datetime]:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or not TS_RE.match(text):
        return None
    normalized = text[:-1] + "+00:00" if text.endswith("Z") else text
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _row_fields(row: Dict[str, Any]) -> Dict[str, Any]:
    cardmarket = parse_number(row.get("cardmarket_price"))
    tcgplayer = parse_number(row.get("tcgplayer_price"))
    ebay = parse_number(row.get("ebay_price"))
    attack = parse_number(row.get("attack"))
    defense = parse_number(row.get("defense"))
    difference = (
        _round2(ebay - tcgplayer)
        if ebay is not None and tcgplayer is not None
        else None
    )
    percent = (
        _round2((ebay - tcgplayer) / tcgplayer * 100)
        if ebay is not None and tcgplayer is not None and tcgplayer > 0
        else None
    )
    total = attack + defense if attack is not None and defense is not None else None
    if isinstance(total, float) and total.is_integer():
        total = int(total)
    return {
        "card_category": card_category(row.get("card_type")),
        "is_extra_deck": is_extra_deck(row.get("card_type")),
        "attack_defense_total": total,
        "cardmarket_price_value": cardmarket,
        "tcgplayer_price_value": tcgplayer,
        "ebay_price_value": ebay,
        "ebay_vs_tcgplayer_usd": difference,
        "ebay_vs_tcgplayer_pct": percent,
        "has_price_data": any(
            value is not None and value > 0
            for value in (cardmarket, tcgplayer, ebay)
        ),
    }


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def run_stats(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    tcg_prices = [
        (row.get("name"), row.get("tcgplayer_price_value"))
        for row in rows
        if _is_number(row.get("tcgplayer_price_value"))
        and row.get("tcgplayer_price_value") > 0
    ]
    cheapest_name = None
    cheapest_price = None
    most_expensive_name = None
    most_expensive_price = None
    for name, value in tcg_prices:
        if cheapest_price is None or value < cheapest_price:
            cheapest_price = value
            cheapest_name = name if isinstance(name, str) else None
        if most_expensive_price is None or value > most_expensive_price:
            most_expensive_price = value
            most_expensive_name = name if isinstance(name, str) else None
    highest_attack_name = None
    highest_attack = None
    for row in rows:
        attack = parse_number(row.get("attack"))
        if attack is None:
            continue
        if highest_attack is None or attack > highest_attack:
            highest_attack = attack
            name = row.get("name")
            highest_attack_name = name if isinstance(name, str) else None
    archetypes = {
        row.get("archetype").strip()
        for row in rows
        if isinstance(row.get("archetype"), str) and row.get("archetype").strip()
    }
    card_ids = {
        str(row.get("card_id")).strip()
        for row in rows
        if row.get("card_id") is not None and str(row.get("card_id")).strip()
    }
    scraped = [
        (parse_timestamp(row.get("scraped_at")), str(row.get("scraped_at")).strip())
        for row in rows
        if parse_timestamp(row.get("scraped_at")) is not None
    ]
    latest_scraped_at = (
        max(scraped, key=lambda pair: (pair[0], pair[1]))[1] if scraped else None
    )
    average = (
        _round2(sum(value for _, value in tcg_prices) / len(tcg_prices))
        if tcg_prices
        else None
    )
    return {
        "records_returned": len(rows),
        "monster_count": sum(1 for row in rows if row.get("card_category") == "Monster"),
        "spell_count": sum(1 for row in rows if row.get("card_category") == "Spell"),
        "trap_count": sum(1 for row in rows if row.get("card_category") == "Trap"),
        "extra_deck_count": sum(1 for row in rows if row.get("is_extra_deck") is True),
        "archetype_count": len(archetypes),
        "cards_with_price_data": sum(
            1 for row in rows if row.get("has_price_data") is True
        ),
        "unique_card_count": len(card_ids),
        "average_tcgplayer_price": average,
        "cheapest_tcgplayer_card": cheapest_name,
        "cheapest_tcgplayer_price": cheapest_price,
        "most_expensive_tcgplayer_card": most_expensive_name,
        "most_expensive_tcgplayer_price": most_expensive_price,
        "highest_attack_card": highest_attack_name,
        "highest_attack": highest_attack,
        "latest_scraped_at": latest_scraped_at,
    }


def normalize_rows(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Keep every Actor field and add derived card fields plus run totals."""
    raw = [row for row in rows if isinstance(row, dict)]
    normalized = [{**row, **_row_fields(row)} for row in raw]
    stats = run_stats(normalized)
    return [{**row, **stats} for row in normalized]


def normalize_row(row: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    rows = normalize_rows([row])
    return rows[0] if rows else None


def _csv_cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (list, tuple)):
        return "; ".join(_csv_cell(item) for item in value if item is not None)
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return str(value)


def write_csv(rows: List[Dict[str, Any]], path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(CSV_COLUMNS)
        for row in rows:
            writer.writerow([_csv_cell(row.get(column)) for column in CSV_COLUMNS])


def fetch(
    actor_input: Dict[str, Any],
    token: str,
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
) -> List[Dict[str, Any]]:
    url = build_run_url(
        max_charge_usd=max_charge_usd,
        timeout_secs=timeout_secs,
        memory_mb=memory_mb,
    )
    body = json.dumps(actor_input).encode("utf-8")
    request = Request(
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "starter-yugioh-cards-scraper/1.0",
        },
    )
    try:
        with urlopen(request, timeout=900) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(f"Apify API returned HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not reach the Apify API: {exc.reason}") from exc
    if not isinstance(payload, list):
        raise RuntimeError(f"Unexpected response from the Apify API: {str(payload)[:500]}")
    return payload


def summarize(rows: List[Dict[str, Any]]) -> str:
    if not rows:
        return "0 card records returned"
    stats = run_stats(rows)
    parts = [
        f"{stats['records_returned']} card record(s)",
        f"{stats['monster_count']} monster(s)",
        f"{stats['spell_count']} spell(s)",
        f"{stats['trap_count']} trap(s)",
    ]
    if stats["cheapest_tcgplayer_price"] is not None:
        parts.append(
            f"TCGplayer ${stats['cheapest_tcgplayer_price']} to "
            f"${stats['most_expensive_tcgplayer_price']}"
        )
    return ", ".join(parts)


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fetch Yu-Gi-Oh card stats and prices with the Yu-Gi-Oh Cards Scraper Apify Actor.",
        epilog=f"Actor page: {PRODUCT_URL}",
    )
    parser.add_argument(
        "--query",
        default=DEFAULT_QUERY,
        help="Card name substring passed to YGOPRODeck fname (default dragon; empty string returns all cards)",
    )
    parser.add_argument(
        "--max-results",
        type=int,
        default=DEFAULT_MAX_RESULTS,
        help="Maximum records saved to the dataset, 1-1000 (default 3)",
    )
    parser.add_argument(
        "--max-charge",
        type=float,
        default=None,
        help="Apify maxTotalChargeUsd cap; defaults to the computed worst case",
    )
    parser.add_argument("--timeout", type=int, default=None, help="Apify run timeout in seconds")
    parser.add_argument(
        "--memory",
        type=int,
        default=DEFAULT_MEMORY_MB,
        help="Apify run memory in MB, 512-1024 (default 512)",
    )
    parser.add_argument(
        "--token",
        default=None,
        help="Apify token (default: APIFY_TOKEN environment variable)",
    )
    parser.add_argument("--output", default=None, help="Write the full JSON rows to this file")
    parser.add_argument("--csv", dest="csv_path", default=None, help="Write a flat CSV to this file")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the request without calling Apify",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    if args.memory < MIN_MEMORY_MB or args.memory > MAX_MEMORY_MB:
        print(
            f"Input error: --memory must be between {MIN_MEMORY_MB} and {MAX_MEMORY_MB}",
            file=sys.stderr,
        )
        return 2
    payload = build_input(query=args.query, max_results=args.max_results)
    computed_cap = estimate_cap(payload, args.memory)
    cap = args.max_charge if args.max_charge is not None else computed_cap
    if cap <= 0:
        print("Input error: --max-charge must be greater than 0", file=sys.stderr)
        return 2
    url = build_run_url(max_charge_usd=cap, timeout_secs=args.timeout, memory_mb=args.memory)
    if args.dry_run:
        print(
            json.dumps(
                {
                    "url": url,
                    "input": payload,
                    "max_total_charge_usd": cap,
                    "estimated_max_charge_usd": computed_cap,
                    "estimated_max_rows": max_rows(payload),
                },
                indent=2,
            )
        )
        return 0
    token = args.token or os.environ.get("APIFY_TOKEN", "")
    if not token:
        print(
            f"Missing APIFY_TOKEN. Get a free token at {TOKEN_URL} and export APIFY_TOKEN.",
            file=sys.stderr,
        )
        return 2
    try:
        rows = fetch(
            payload,
            token,
            max_charge_usd=cap,
            timeout_secs=args.timeout,
            memory_mb=args.memory,
        )
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    normalized = normalize_rows(rows)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            json.dump(normalized, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
    if args.csv_path:
        write_csv(normalized, args.csv_path)
    if args.output or args.csv_path:
        print(summarize(normalized), file=sys.stderr)
        if args.output:
            print(f"JSON: {args.output}", file=sys.stderr)
        if args.csv_path:
            print(f"CSV: {args.csv_path}", file=sys.stderr)
    else:
        print(json.dumps(normalized, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
