---
name: yugioh-cards-scraper-starter
description: Fetch Yu-Gi-Oh card stats and marketplace prices with the Yu-Gi-Oh Cards Scraper Apify Actor. Returns JSON rows with card_id, name, card_type, frame_type, description, attack, defense, level, race, attribute, archetype, image_url, cardmarket_price, tcgplayer_price, ebay_price, source and scraped_at plus derived card_category, is_extra_deck, attack_defense_total, cardmarket_price_value, tcgplayer_price_value, ebay_price_value, ebay_vs_tcgplayer_usd, ebay_vs_tcgplayer_pct, has_price_data and run totals. Use for card catalogues, price comparisons, deck analysis, CSV exports and agent workflows in Python or Node.js. No YGOPRODeck account or API key needed.
---

# Yu-Gi-Oh Cards Scraper Starter

## What this skill does

This skill runs the public [Yu-Gi-Oh Cards Scraper Apify Actor](https://apify.com/benthepythondev/yugioh-cards-scraper) and returns Yu-Gi-Oh cards from YGOPRODeck as structured JSON. Each row carries `card_id`, `name`, `card_type`, `frame_type`, `description`, `attack`, `defense`, `level`, `race`, `attribute`, `archetype`, `image_url`, `cardmarket_price`, `tcgplayer_price`, `ebay_price`, `source` and `scraped_at` plus starter fields `card_category`, `is_extra_deck`, `attack_defense_total`, `cardmarket_price_value`, `tcgplayer_price_value`, `ebay_price_value`, `ebay_vs_tcgplayer_usd`, `ebay_vs_tcgplayer_pct`, `has_price_data` and run totals. Only a free Apify token is needed.

Use it when a task asks for Yu-Gi-Oh card data, card attack and defense stats, archetype lookups, card text, card images or TCGplayer and eBay price comparisons. The Actor calls `https://db.ygoprodeck.com/api/v7/cardinfo.php?fname=<query>` over HTTPS and saves up to `maxResults` rows. The default input `{"query": "dragon", "maxResults": 3}` matched 978 cards on December 17, 2026 and saved the first 3 rows. It does not sign in, require a YGOPRODeck key, paginate, filter by set or archetype, or read the per-set price array.

## Setup

1. Get a free Apify API token from [Apify Console](https://console.apify.com/settings/integrations) and export it as `APIFY_TOKEN`.
2. Run the bundled starter from this repository:

```bash
python3 python/yugioh_cards_cli.py --query dragon --max-results 3 --output cards.json --csv cards.csv
```

3. Or call the Actor directly:

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~yugioh-cards-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.00455&memory=512" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query":"dragon","maxResults":3}'
```

4. Or use the Node.js client with the same flags:

```bash
node node/yugioh_cards_cli.mjs --query "Blue-Eyes" --max-results 5 --output cards.json --csv cards.csv
```

## Inputs

| Field | Type | Notes |
| --- | --- | --- |
| `query` | string | Card name substring sent to YGOPRODeck `fname`. Default and prefill are `dragon`. Empty string returns all cards. |
| `maxResults` | integer | Maximum records saved to the dataset, 1 to 1000. Default and prefill are 3. |

The CLI also accepts `--max-charge`, `--timeout`, `--memory` (512 to 1024), `--token`, `--output`, `--csv` and `--dry-run`.

## Output fields

| Field | Meaning |
| --- | --- |
| `card_id` | YGOPRODeck card passcode. |
| `name` | Card name. |
| `card_type` | Card type such as `Spell Card`, `Fusion Monster` or `Effect Monster`. |
| `frame_type` | Frame type such as `spell`, `fusion` or `effect`. |
| `description` | Card text and effect description. |
| `attack` | Monster ATK or `null`. |
| `defense` | Monster DEF or `null`. |
| `level` | Monster level or rank or `null`. |
| `race` | Monster race or Spell/Trap type. |
| `attribute` | Monster attribute or `null`. |
| `archetype` | Card archetype or `null`. |
| `image_url` | Card image URL on `images.ygoprodeck.com`. |
| `cardmarket_price` | Cardmarket price string (EUR). |
| `tcgplayer_price` | TCGplayer price string (USD). |
| `ebay_price` | eBay price string (USD). |
| `source` | Constant `YGOPRODeck`. |
| `scraped_at` | UTC ISO timestamp with offset. |
| `card_category` | `Monster`, `Spell`, `Trap` or `Other` parsed from `card_type`, else `null`. |
| `is_extra_deck` | `true` for Fusion, Synchro, XYZ and Link monsters. |
| `attack_defense_total` | `attack + defense` when both are numeric, else `null`. |
| `cardmarket_price_value` | Numeric Cardmarket price in EUR, else `null`. |
| `tcgplayer_price_value` | Numeric TCGplayer price in USD, else `null`. |
| `ebay_price_value` | Numeric eBay price in USD, else `null`. |
| `ebay_vs_tcgplayer_usd` | eBay minus TCGplayer in USD, rounded to 2 decimals. |
| `ebay_vs_tcgplayer_pct` | Percent difference from TCGplayer to eBay, rounded to 2 decimals. |
| `has_price_data` | `true` when any numeric price is greater than 0. |
| `records_returned` | Number of rows in the run. |
| `monster_count` | Rows with `card_category` `Monster`. |
| `spell_count` | Rows with `card_category` `Spell`. |
| `trap_count` | Rows with `card_category` `Trap`. |
| `extra_deck_count` | Rows with `is_extra_deck` true. |
| `archetype_count` | Distinct non-empty archetypes in the run. |
| `cards_with_price_data` | Rows with `has_price_data` true. |
| `unique_card_count` | Distinct `card_id` values in the run. |
| `average_tcgplayer_price` | Mean of positive numeric TCGplayer prices, rounded to 2 decimals. |
| `cheapest_tcgplayer_card` | Name of the row with the lowest positive TCGplayer price. |
| `cheapest_tcgplayer_price` | Lowest positive TCGplayer price. |
| `most_expensive_tcgplayer_card` | Name of the row with the highest positive TCGplayer price. |
| `most_expensive_tcgplayer_price` | Highest positive TCGplayer price. |
| `highest_attack_card` | Name of the row with the highest numeric `attack`. |
| `highest_attack` | Highest numeric `attack`. |
| `latest_scraped_at` | Latest valid `scraped_at` timestamp in the run. |

## Cost rule

The Free Apify plan charges `$0.00005` per GB of memory for the Actor Start event (minimum one event) plus `$0.0015` per result (`$1.50` per 1,000 results). Gold plans pay `$0.0012` per result (`$1.20` per 1,000 from the Store page) and `$0.00004` per start event; Diamond is `$0.00105` per result. The starter computes `maxTotalChargeUsd` as `ceil(memory / 1024) * $0.00005 + maxResults * $0.0015`, sets `memory=512` so the start event is charged once, and prints the request with `--dry-run` before spending. The default `maxResults=3` caps at `$0.00455`; `maxResults=20` caps at `$0.03005`; `maxResults=1000` caps at `$1.50005`. Apify charges only for rows actually saved.

## Limits and data quirks

The Actor sends one GET to `https://db.ygoprodeck.com/api/v7/cardinfo.php` with `fname` set to the trimmed `query`, a 90 second timeout, a descriptive User-Agent, redirects enabled and up to 4 attempts with linear backoff (2, 4 and 6 seconds) for connection errors, timeouts and HTTP 408, 425, 429, 500, 502, 503 and 504. HTTP 400 means no matching card; the Actor does not retry it and the run fails with the source error. The query is a fuzzy substring match. On December 17, 2026 `dragon` matched 978 cards and the live run saved the first 3. The Actor maps only `card_prices[0]` (Cardmarket, TCGplayer, eBay) and ignores Amazon, CoolStuffInc and per-set prices. Cardmarket values are EUR while TCGplayer and eBay values are USD; the starter does not mix currencies. YGOPRODeck caps requests at 20 per 1 second and blocks an IP for 1 hour when exceeded; one Actor run makes one request.

## Data rights

The [YGOPRODeck API guide](https://ygoprodeck.com/api-guide/) says the API is free to use, asks callers to cache data locally, applies a 20 requests per 1 second rate limit with a 1 hour block and caches card responses for 2 days. The YGOPRODeck footer says Yu-Gi-Oh! card text, images, symbols and related information are copyright 4K Media Inc, a subsidiary of Konami Digital Entertainment, Inc, and that YGOPRODeck is not affiliated with or endorsed by 4K Media or Konami. Preserve `source`, `scraped_at` and `card_id` with exports, re-host images rather than hotlinking them, label starter derived fields as local calculations and review current YGOPRODeck terms before redistributing. This is an independent MIT-licensed starter, not an official Konami, YGOPRODeck or Apify product.

## Files

- `python/yugioh_cards_cli.py` and `node/yugioh_cards_cli.mjs`: zero-dependency CLIs with `--query`, `--max-results`, `--dry-run`, `--output` and `--csv`
- `examples/sample-input.json` and `examples/sample-output.json`: real input and three rows from live run `PS8IejmK7aN1EfZJt`
- `docs/starter-research.md`: live pricing, adjacent listings, upstream behavior, customer voice and verification notes
- `schema/`: input, dataset, output and actor snapshot JSON
- `llms.txt`: compact repository map
