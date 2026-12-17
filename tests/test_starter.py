import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

import yugioh_cards_cli as cli  # noqa: E402

RAW_ROWS = [{'card_id': 28596933,
  'name': 'A Wingbeat of Giant Dragon',
  'card_type': 'Spell Card',
  'frame_type': 'spell',
  'description': 'Return 1 Level 5 or higher Dragon-Type monster you control to the hand, and if you do, destroy all '
                 'Spell and Trap Cards on the field.',
  'attack': None,
  'defense': None,
  'level': None,
  'race': 'Normal',
  'attribute': None,
  'archetype': None,
  'image_url': 'https://images.ygoprodeck.com/images/cards/28596933.jpg',
  'cardmarket_price': '0.07',
  'tcgplayer_price': '0.11',
  'ebay_price': '0.99',
  'source': 'YGOPRODeck',
  'scraped_at': '2026-12-17T06:52:40.816264+00:00'},
 {'card_id': 65172015,
  'name': 'A-to-Z-Dragon Buster Cannon',
  'card_type': 'Fusion Monster',
  'frame_type': 'fusion',
  'description': '"ABC-Dragon Buster" + "XYZ-Dragon Cannon" Must be Special Summoned (from your Extra Deck) by '
                 'banishing cards you control with the above original names, and cannot be Special Summoned by other '
                 'ways. (You do not use "Polymerization".) During either player\'s turn, when your opponent activates '
                 'a Spell/Trap Card, or monster effect: You can discard 1 card; negate the activation, and if you do, '
                 "destroy that card. During either player's turn: You can banish this card, then target 1 each of your "
                 'banished "ABC-Dragon Buster", and "XYZ-Dragon Cannon"; Special Summon them.',
  'attack': 4000,
  'defense': 4000,
  'level': 10,
  'race': 'Machine',
  'attribute': 'LIGHT',
  'archetype': 'ABC',
  'image_url': 'https://images.ygoprodeck.com/images/cards/65172015.jpg',
  'cardmarket_price': '0.13',
  'tcgplayer_price': '0.66',
  'ebay_price': '2.50',
  'source': 'YGOPRODeck',
  'scraped_at': '2026-12-17T06:52:40.816314+00:00'},
 {'card_id': 1561110,
  'name': 'ABC-Dragon Buster',
  'card_type': 'Fusion Monster',
  'frame_type': 'fusion',
  'description': '"A-Assault Core" + "B-Buster Drake" + "C-Crush Wyvern" Must first be Special Summoned (from your '
                 'Extra Deck) by banishing the above cards you control and/or from your GY. (You do not use '
                 '"Polymerization".) Once per turn (Quick Effect): You can discard 1 card, then target 1 card on the '
                 "field; banish it. During your opponent's turn (Quick Effect): You can Tribute this card, then target "
                 '3 of your banished LIGHT Machine Union monsters with different names; Special Summon them.',
  'attack': 3000,
  'defense': 2800,
  'level': 8,
  'race': 'Machine',
  'attribute': 'LIGHT',
  'archetype': 'ABC',
  'image_url': 'https://images.ygoprodeck.com/images/cards/1561110.jpg',
  'cardmarket_price': '0.15',
  'tcgplayer_price': '0.31',
  'ebay_price': '4.95',
  'source': 'YGOPRODeck',
  'scraped_at': '2026-12-17T06:52:40.816339+00:00'}]

INCOMPLETE_ROW = {
    "card_id": None,
    "name": None,
    "card_type": None,
    "frame_type": "",
    "description": None,
    "attack": "?",
    "defense": None,
    "level": None,
    "race": None,
    "attribute": None,
    "archetype": "  ",
    "image_url": None,
    "cardmarket_price": "N/A",
    "tcgplayer_price": None,
    "ebay_price": "",
    "source": "YGOPRODeck",
    "scraped_at": "not-a-timestamp",
}

ZERO_PRICE_ROW = {
    "card_id": 999,
    "name": "Zero Price Card",
    "card_type": "Normal Trap",
    "frame_type": "trap",
    "description": None,
    "attack": None,
    "defense": None,
    "level": None,
    "race": "Normal",
    "attribute": None,
    "archetype": None,
    "image_url": None,
    "cardmarket_price": "0.00",
    "tcgplayer_price": "0.00",
    "ebay_price": "1.00",
    "source": "YGOPRODeck",
    "scraped_at": "2026-12-17T06:52:40.816264+00:00",
}


class YugiohCardsStarterTests(unittest.TestCase):
    def test_build_input_defaults_and_clamping(self) -> None:
        self.assertEqual(cli.build_input(), {"query": "dragon", "maxResults": 3})
        self.assertEqual(
            cli.build_input("  Blue-Eyes  ", 5000),
            {"query": "Blue-Eyes", "maxResults": 1000},
        )
        self.assertEqual(cli.build_input("", 0), {"query": "", "maxResults": 1})
        self.assertEqual(
            cli.build_input(None, " 20 "), {"query": "dragon", "maxResults": 20}
        )
        self.assertEqual(
            cli.build_input(123, "not-a-number"), {"query": "dragon", "maxResults": 3}
        )
        self.assertEqual(cli.build_input("dragon", "-4")["maxResults"], 1)
        self.assertEqual(cli.build_input("dragon", True)["maxResults"], 3)
        self.assertEqual(cli.build_input("dragon", None)["maxResults"], 3)

    def test_estimate_cap_and_run_url(self) -> None:
        default = cli.build_input()
        self.assertEqual(cli.max_rows(default), 3)
        self.assertAlmostEqual(cli.estimate_cap(default), 0.00455, places=6)
        twenty = cli.build_input("dragon", 20)
        self.assertEqual(cli.max_rows(twenty), 20)
        self.assertAlmostEqual(cli.estimate_cap(twenty), 0.03005, places=6)
        maximum = cli.build_input("dragon", 1000)
        self.assertEqual(cli.max_rows(maximum), 1000)
        self.assertAlmostEqual(cli.estimate_cap(maximum), 1.50005, places=6)
        self.assertAlmostEqual(
            cli.estimate_cap(default, memory_mb=2048), 0.0046, places=6
        )
        url = cli.build_run_url(max_charge_usd=0.00455, memory_mb=512, timeout_secs=120)
        self.assertIn(
            "/acts/benthepythondev~yugioh-cards-scraper/run-sync-get-dataset-items?",
            url,
        )
        self.assertIn("maxTotalChargeUsd=0.00455", url)
        self.assertIn("timeout=120", url)
        self.assertIn("memory=512", url)

    def test_parse_number_and_card_classification(self) -> None:
        self.assertEqual(cli.parse_number("0.07"), 0.07)
        self.assertEqual(cli.parse_number("2.50"), 2.5)
        self.assertEqual(cli.parse_number("0.00"), 0)
        self.assertIsInstance(cli.parse_number("0.00"), int)
        self.assertEqual(cli.parse_number(" 0.11 "), 0.11)
        self.assertEqual(cli.parse_number(4000), 4000)
        for bad in (None, True, False, "", "  ", "nan", "abc", "?", [], {}):
            self.assertIsNone(cli.parse_number(bad), bad)
        self.assertEqual(cli.parse_int(" 20 "), 20)
        self.assertEqual(cli.parse_int(12.0), 12)
        for bad in (None, True, "", "abc", float("nan"), float("inf")):
            self.assertIsNone(cli.parse_int(bad), bad)
        self.assertEqual(cli.card_category("Spell Card"), "Spell")
        self.assertEqual(cli.card_category("Fusion Monster"), "Monster")
        self.assertEqual(cli.card_category("Normal Trap"), "Trap")
        self.assertEqual(cli.card_category("Token"), "Other")
        for bad in (None, "", "   ", 5):
            self.assertIsNone(cli.card_category(bad), bad)
        self.assertTrue(cli.is_extra_deck("Fusion Monster"))
        self.assertTrue(cli.is_extra_deck("Pendulum Effect Fusion Monster"))
        self.assertTrue(cli.is_extra_deck("Synchro Monster"))
        self.assertTrue(cli.is_extra_deck("XYZ Monster"))
        self.assertTrue(cli.is_extra_deck("Link Monster"))
        self.assertFalse(cli.is_extra_deck("Effect Monster"))
        self.assertFalse(cli.is_extra_deck("Spell Card"))
        self.assertFalse(cli.is_extra_deck(None))
        self.assertEqual(
            cli.parse_timestamp("2026-12-17T06:52:40Z").isoformat(),
            "2026-12-17T06:52:40+00:00",
        )
        self.assertEqual(
            cli.parse_timestamp("2026-12-17T08:52:40+02:00").isoformat(),
            "2026-12-17T06:52:40+00:00",
        )
        for bad in (None, "", "Unk", "not-a-timestamp", "2026-02-30T00:00:00Z", 123):
            self.assertIsNone(cli.parse_timestamp(bad), bad)

    def test_normalize_rows_adds_derived_fields(self) -> None:
        rows = cli.normalize_rows(RAW_ROWS)
        self.assertEqual(len(rows), 3)
        first = rows[0]
        self.assertEqual(first["card_category"], "Spell")
        self.assertFalse(first["is_extra_deck"])
        self.assertIsNone(first["attack_defense_total"])
        self.assertAlmostEqual(first["cardmarket_price_value"], 0.07, places=6)
        self.assertAlmostEqual(first["tcgplayer_price_value"], 0.11, places=6)
        self.assertAlmostEqual(first["ebay_price_value"], 0.99, places=6)
        self.assertAlmostEqual(first["ebay_vs_tcgplayer_usd"], 0.88, places=6)
        self.assertEqual(first["ebay_vs_tcgplayer_pct"], 800)
        self.assertTrue(first["has_price_data"])
        second = rows[1]
        self.assertEqual(second["card_category"], "Monster")
        self.assertTrue(second["is_extra_deck"])
        self.assertEqual(second["attack_defense_total"], 8000)
        self.assertAlmostEqual(second["ebay_vs_tcgplayer_usd"], 1.84, places=6)
        self.assertAlmostEqual(second["ebay_vs_tcgplayer_pct"], 278.79, places=6)
        self.assertTrue(second["has_price_data"])
        third = rows[2]
        self.assertEqual(third["card_category"], "Monster")
        self.assertTrue(third["is_extra_deck"])
        self.assertEqual(third["attack_defense_total"], 5800)
        self.assertAlmostEqual(third["ebay_vs_tcgplayer_usd"], 4.64, places=6)
        self.assertAlmostEqual(third["ebay_vs_tcgplayer_pct"], 1496.77, places=6)
        self.assertTrue(third["has_price_data"])

    def test_run_stats(self) -> None:
        rows = cli.normalize_rows(RAW_ROWS)
        first = rows[0]
        self.assertEqual(first["records_returned"], 3)
        self.assertEqual(first["monster_count"], 2)
        self.assertEqual(first["spell_count"], 1)
        self.assertEqual(first["trap_count"], 0)
        self.assertEqual(first["extra_deck_count"], 2)
        self.assertEqual(first["archetype_count"], 1)
        self.assertEqual(first["cards_with_price_data"], 3)
        self.assertEqual(first["unique_card_count"], 3)
        self.assertAlmostEqual(first["average_tcgplayer_price"], 0.36, places=6)
        self.assertEqual(first["cheapest_tcgplayer_card"], "A Wingbeat of Giant Dragon")
        self.assertAlmostEqual(first["cheapest_tcgplayer_price"], 0.11, places=6)
        self.assertEqual(
            first["most_expensive_tcgplayer_card"], "A-to-Z-Dragon Buster Cannon"
        )
        self.assertAlmostEqual(first["most_expensive_tcgplayer_price"], 0.66, places=6)
        self.assertEqual(
            first["highest_attack_card"], "A-to-Z-Dragon Buster Cannon"
        )
        self.assertEqual(first["highest_attack"], 4000)
        self.assertEqual(first["latest_scraped_at"], rows[2]["scraped_at"])
        self.assertEqual(cli.normalize_rows([]), [])

    def test_incomplete_row_degrades_to_nulls(self) -> None:
        edge = cli.normalize_rows([INCOMPLETE_ROW])[0]
        self.assertIsNone(edge["card_category"])
        self.assertFalse(edge["is_extra_deck"])
        self.assertIsNone(edge["attack_defense_total"])
        self.assertIsNone(edge["cardmarket_price_value"])
        self.assertIsNone(edge["tcgplayer_price_value"])
        self.assertIsNone(edge["ebay_price_value"])
        self.assertIsNone(edge["ebay_vs_tcgplayer_usd"])
        self.assertIsNone(edge["ebay_vs_tcgplayer_pct"])
        self.assertFalse(edge["has_price_data"])
        self.assertEqual(edge["records_returned"], 1)
        self.assertEqual(edge["monster_count"], 0)
        self.assertEqual(edge["spell_count"], 0)
        self.assertEqual(edge["trap_count"], 0)
        self.assertEqual(edge["extra_deck_count"], 0)
        self.assertEqual(edge["archetype_count"], 0)
        self.assertEqual(edge["cards_with_price_data"], 0)
        self.assertEqual(edge["unique_card_count"], 0)
        self.assertIsNone(edge["average_tcgplayer_price"])
        self.assertIsNone(edge["cheapest_tcgplayer_card"])
        self.assertIsNone(edge["cheapest_tcgplayer_price"])
        self.assertIsNone(edge["most_expensive_tcgplayer_card"])
        self.assertIsNone(edge["most_expensive_tcgplayer_price"])
        self.assertIsNone(edge["highest_attack_card"])
        self.assertIsNone(edge["highest_attack"])
        self.assertIsNone(edge["latest_scraped_at"])

    def test_zero_prices_are_not_cheapest_or_percent_base(self) -> None:
        edge = cli.normalize_rows([ZERO_PRICE_ROW])[0]
        self.assertEqual(edge["card_category"], "Trap")
        self.assertEqual(edge["cardmarket_price_value"], 0)
        self.assertEqual(edge["tcgplayer_price_value"], 0)
        self.assertEqual(edge["ebay_price_value"], 1)
        self.assertEqual(edge["ebay_vs_tcgplayer_usd"], 1)
        self.assertIsNone(edge["ebay_vs_tcgplayer_pct"])
        self.assertTrue(edge["has_price_data"])
        self.assertEqual(edge["cards_with_price_data"], 1)
        self.assertIsNone(edge["average_tcgplayer_price"])
        self.assertIsNone(edge["cheapest_tcgplayer_card"])
        self.assertIsNone(edge["cheapest_tcgplayer_price"])
        self.assertIsNone(edge["most_expensive_tcgplayer_card"])
        self.assertIsNone(edge["most_expensive_tcgplayer_price"])

    def test_csv_output(self) -> None:
        rows = cli.normalize_rows(RAW_ROWS)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cards.csv"
            cli.write_csv(rows, str(path))
            with path.open(encoding="utf-8", newline="") as handle:
                parsed = list(csv.DictReader(handle))
        self.assertEqual(len(parsed), 3)
        self.assertEqual(list(parsed[0].keys()), cli.ACTOR_FIELDS + cli.DERIVED_FIELDS)
        self.assertEqual(parsed[0]["name"], "A Wingbeat of Giant Dragon")
        self.assertEqual(parsed[0]["card_category"], "Spell")
        self.assertEqual(parsed[0]["is_extra_deck"], "false")
        self.assertEqual(parsed[0]["has_price_data"], "true")
        self.assertEqual(parsed[0]["ebay_vs_tcgplayer_usd"], "0.88")
        self.assertEqual(parsed[0]["ebay_vs_tcgplayer_pct"], "800")
        self.assertEqual(parsed[0]["source"], "YGOPRODeck")
        edge = cli.normalize_rows([INCOMPLETE_ROW])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "edge.csv"
            cli.write_csv(edge, str(path))
            with path.open(encoding="utf-8", newline="") as handle:
                parsed_edge = list(csv.DictReader(handle))
        self.assertEqual(parsed_edge[0]["cardmarket_price_value"], "")
        self.assertEqual(parsed_edge[0]["is_extra_deck"], "false")
        self.assertEqual(parsed_edge[0]["has_price_data"], "false")

    def test_cli_dry_run_matches_python_and_node(self) -> None:
        args = [
            "--query",
            "Blue-Eyes",
            "--max-results",
            "20",
            "--max-charge",
            "0.02",
            "--timeout",
            "120",
            "--dry-run",
        ]
        py = subprocess.run(
            [sys.executable, "python/yugioh_cards_cli.py", *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        node = subprocess.run(
            ["node", "node/yugioh_cards_cli.mjs", *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        py_payload = json.loads(py.stdout)
        node_payload = json.loads(node.stdout)
        self.assertEqual(py_payload, node_payload)
        self.assertEqual(py_payload["input"], {"query": "Blue-Eyes", "maxResults": 20})
        self.assertAlmostEqual(py_payload["max_total_charge_usd"], 0.02, places=6)
        self.assertAlmostEqual(py_payload["estimated_max_charge_usd"], 0.03005, places=6)
        self.assertEqual(py_payload["estimated_max_rows"], 20)
        self.assertIn("memory=512", py_payload["url"])
        self.assertIn("maxTotalChargeUsd=0.02000", py_payload["url"])
        self.assertIn("timeout=120", py_payload["url"])

    def test_cli_default_dry_run_cap_and_invalid_input(self) -> None:
        for cmd in (
            [sys.executable, "python/yugioh_cards_cli.py", "--dry-run"],
            ["node", "node/yugioh_cards_cli.mjs", "--dry-run"],
        ):
            result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, check=True)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["input"], {"query": "dragon", "maxResults": 3})
            self.assertAlmostEqual(payload["max_total_charge_usd"], 0.00455, places=6)
            self.assertEqual(payload["estimated_max_rows"], 3)
        for cmd in (
            [
                sys.executable,
                "python/yugioh_cards_cli.py",
                "--max-results",
                "1000",
                "--dry-run",
            ],
            [
                "node",
                "node/yugioh_cards_cli.mjs",
                "--max-results",
                "1000",
                "--dry-run",
            ],
        ):
            result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, check=True)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["input"], {"query": "dragon", "maxResults": 1000})
            self.assertAlmostEqual(payload["max_total_charge_usd"], 1.50005, places=6)
            self.assertEqual(payload["estimated_max_rows"], 1000)
        for cmd in (
            [sys.executable, "python/yugioh_cards_cli.py", "--query", "", "--dry-run"],
            ["node", "node/yugioh_cards_cli.mjs", "--query", "", "--dry-run"],
        ):
            result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, check=True)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["input"], {"query": "", "maxResults": 3})
        for cmd in (
            [
                sys.executable,
                "python/yugioh_cards_cli.py",
                "--memory",
                "256",
                "--dry-run",
            ],
            ["node", "node/yugioh_cards_cli.mjs", "--memory", "256", "--dry-run"],
            [
                sys.executable,
                "python/yugioh_cards_cli.py",
                "--max-charge",
                "0",
                "--dry-run",
            ],
            ["node", "node/yugioh_cards_cli.mjs", "--max-charge", "0", "--dry-run"],
        ):
            result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("Input error", result.stderr)

    def test_sample_output_and_snapshot_contract(self) -> None:
        sample = json.loads((ROOT / "examples/sample-output.json").read_text(encoding="utf-8"))
        self.assertEqual(sample, cli.normalize_rows(RAW_ROWS))
        sample_input = json.loads((ROOT / "examples/sample-input.json").read_text(encoding="utf-8"))
        self.assertEqual(sample_input, {"query": "dragon", "maxResults": 3})
        snapshot = json.loads((ROOT / "schema/actor-snapshot.json").read_text(encoding="utf-8"))
        self.assertEqual(snapshot["actor"]["id"], "6GVCmIIlKMAkNThOc")
        self.assertEqual(snapshot["actor"]["fullName"], "benthepythondev/yugioh-cards-scraper")
        self.assertEqual(snapshot["actor"]["title"], "Yu-Gi-Oh Cards Scraper - Stats, Sets and Prices")
        self.assertAlmostEqual(snapshot["pricing"]["apify-default-dataset-item"]["FREE"], 0.0015, places=7)
        self.assertAlmostEqual(snapshot["pricing"]["apify-default-dataset-item"]["GOLD"], 0.0012, places=7)
        self.assertAlmostEqual(snapshot["pricing"]["apify-default-dataset-item"]["DIAMOND"], 0.00105, places=7)
        self.assertAlmostEqual(snapshot["pricing"]["apify-actor-start"]["FREE"], 0.00005, places=7)
        self.assertEqual(snapshot["storeOffer"], "from $1.20 / 1,000 results")
        self.assertEqual(snapshot["sampleRun"]["runId"], "PS8IejmK7aN1EfZJt")
        self.assertEqual(snapshot["sampleRun"]["datasetId"], "IjUMUSh1l0CORbWgA")
        self.assertEqual(snapshot["sampleRun"]["rows"], 3)
        self.assertEqual(snapshot["sampleRun"]["buildNumber"], "1.0.1")
        self.assertEqual(snapshot["latestBuild"]["buildId"], "hzeY92SOYkhuCQDFf")
        self.assertEqual(snapshot["defaultRunOptions"]["memoryMbytes"], 512)
        self.assertEqual(snapshot["verifiedAt"], "2026-12-17")

    def test_schema_copies_are_valid(self) -> None:
        input_schema = json.loads((ROOT / "schema/input-schema.json").read_text(encoding="utf-8"))
        self.assertEqual(input_schema["properties"]["query"]["default"], "dragon")
        self.assertEqual(input_schema["properties"]["query"]["prefill"], "dragon")
        self.assertEqual(input_schema["properties"]["maxResults"]["default"], 3)
        self.assertEqual(input_schema["properties"]["maxResults"]["prefill"], 3)
        self.assertEqual(input_schema["properties"]["maxResults"]["minimum"], 1)
        self.assertEqual(input_schema["properties"]["maxResults"]["maximum"], 1000)
        self.assertEqual(input_schema["required"], [])
        dataset_schema = json.loads((ROOT / "schema/dataset-schema.json").read_text(encoding="utf-8"))
        fields = dataset_schema["views"]["overview"]["transformation"]["fields"]
        self.assertEqual(fields, cli.ACTOR_FIELDS)
        output_schema = json.loads((ROOT / "schema/output-schema.json").read_text(encoding="utf-8"))
        self.assertIn("results", output_schema["properties"])

    def test_readme_and_skill_contract(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in (
            "https://apify.com/benthepythondev/yugioh-cards-scraper",
            "python/yugioh_cards_cli.py",
            "node/yugioh_cards_cli.mjs",
            "maxTotalChargeUsd",
            "maxResults",
            "db.ygoprodeck.com/api/v7/cardinfo.php",
            "A Wingbeat of Giant Dragon",
            "A-to-Z-Dragon Buster Cannon",
            "card_category",
            "ebay_vs_tcgplayer_usd",
            "0.00455",
            "0.11",
            "0.66",
            "PS8IejmK7aN1EfZJt",
        ):
            self.assertIn(needle, readme)
        self.assertNotIn("\u2014", readme)
        self.assertNotIn("\u2013", readme)
        skill = (ROOT / "skills/yugioh-cards-scraper-starter/SKILL.md").read_text(
            encoding="utf-8"
        )
        self.assertTrue(skill.startswith("---\nname: yugioh-cards-scraper-starter\n"))
        self.assertIn("Yu-Gi-Oh", skill)
        self.assertIn("card_category", skill)
        self.assertNotIn("\u2014", skill)
        self.assertNotIn("\u2013", skill)
        llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
        self.assertIn("Yu-Gi-Oh", llms)
        self.assertIn("maxResults", llms)
        self.assertIn("card_category", llms)
        self.assertIn("db.ygoprodeck.com", llms)


if __name__ == "__main__":
    unittest.main()
