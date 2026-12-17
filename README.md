# Yu-Gi-Oh Cards Scraper Starter: Python and Node.js CLI for YGOPRODeck Card Stats and Prices

Fetch Yu-Gi-Oh card text, gameplay stats and marketplace prices with the [Yu-Gi-Oh Cards Scraper Apify Actor](https://apify.com/benthepythondev/yugioh-cards-scraper) in one terminal command. Each row returns `card_id`, `name`, `card_type`, `frame_type`, `description`, `attack`, `defense`, `level`, `race`, `attribute`, `archetype`, `image_url`, `cardmarket_price`, `tcgplayer_price`, `ebay_price`, `source` and `scraped_at`, plus starter fields for card category, Extra Deck detection, numeric prices, the eBay vs TCGplayer spread and run totals. Python 3.9+ and Node.js 18+ clients share the same flags and have no third-party dependencies. You need only a free Apify API token; the YGOPRODeck endpoint is public and keyless.

The Actor reads `https://db.ygoprodeck.com/api/v7/cardinfo.php?fname=<query>` with no login or YGOPRODeck key. The default input `{"query": "dragon", "maxResults": 3}` matched 978 cards on December 17, 2026 and saved the first 3: `A Wingbeat of Giant Dragon` (Spell Card, TCGplayer $0.11, eBay $0.99), `A-to-Z-Dragon Buster Cannon` (Fusion Monster, 4000 ATK, 4000 DEF, archetype ABC, TCGplayer $0.66, eBay $2.50) and `ABC-Dragon Buster` (Fusion Monster, 3000 ATK, 2800 DEF, archetype ABC, TCGplayer $0.31, eBay $4.95).

Last verified: December 17, 2026 against live Actor `6GVCmIIlKMAkNThOc`, build `1.0.1`, run `PS8IejmK7aN1EfZJt` (3 rows, dataset `IjUMUSh1l0CORbWgA`).

## Quick start

1. Create a free Apify account and copy an API token from [Apify Console - API and Integrations](https://console.apify.com/settings/integrations). The Free plan includes $5 of monthly platform usage.
2. Export the token in your shell:

```bash
export APIFY_TOKEN="apify_api_..."
```

3. Fetch dragon cards with Python or Node.js:

```bash
python3 python/yugioh_cards_cli.py
node node/yugioh_cards_cli.mjs
```

4. Search another card name and write JSON plus CSV:

```bash
python3 python/yugioh_cards_cli.py --query blue-eyes --max-results 5 --output cards.json --csv cards.csv
```

5. Preview the request and worst-case charge without calling Apify or reading a token:

```bash
node node/yugioh_cards_cli.mjs --query dragon --max-results 20 --dry-run
```

Both commands print a JSON array of card rows. Add `--output cards.json` to save the full rows or `--csv cards.csv` to write a flat table for a spreadsheet, database or join.

### curl equivalent

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~yugioh-cards-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.00455&memory=512" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query":"dragon","maxResults":3}'
```

The computed cap is `$0.00455` on the Free plan for `maxResults=3`. Use `--dry-run` to inspect the exact request before spending.

## What is included

| File | Purpose |
| --- | --- |
| `python/yugioh_cards_cli.py` | Zero-dependency Python 3.9+ CLI for `run-sync-get-dataset-items`, with `--query`, `--max-results`, dry-run preview, computed charge cap, JSON and CSV output |
| `node/yugioh_cards_cli.mjs` | Zero-dependency Node.js 18+ ESM CLI with the same flags, validation, charge cap and dry-run output |
| `examples/sample-input.json` | Ready input for the default dragon search |
| `examples/sample-output.json` | Three real rows from live Actor run `PS8IejmK7aN1EfZJt` on December 17, 2026 (dataset `IjUMUSh1l0CORbWgA`), plus starter derived fields |
| `tests/test_starter.py` | Offline unit tests for input clamping, cost caps, price parsing, card categories, derived fields, CSV output, sample contracts and both CLIs in dry-run mode |
| `docs/starter-research.md` | Live pricing, adjacent Yu-Gi-Oh listings, upstream behavior, customer voice, data rights and verification notes |
| `schema/input-schema.json` | Input schema copied from the Actor package |
| `schema/dataset-schema.json` | Dataset view schema copied from the Actor package |
| `schema/output-schema.json` | Output schema copied from the Actor package |
| `schema/actor-snapshot.json` | Live Actor identity, per-plan pricing, latest build and sample run snapshot |
| `skills/yugioh-cards-scraper-starter/SKILL.md` | Agent Skill for coding assistants |
| `llms.txt` | Short machine-readable map for coding agents |

## CLI options

| Option | Python | Node.js | Description |
| --- | --- | --- | --- |
| Card query | `--query dragon` | `--query dragon` | Card name substring sent to YGOPRODeck `fname` (default `dragon`). An empty string returns all cards. |
| Max results | `--max-results 3` | `--max-results 3` | Maximum records saved to the dataset, 1 to 1000 (default 3). The Actor slices matches to this limit. |
| Spending cap | `--max-charge 0.01` | `--max-charge 0.01` | Sent as Apify `maxTotalChargeUsd`. Default: computed worst case from row count and memory. |
| Timeout | `--timeout 300` | `--timeout 300` | Apify run timeout in seconds. |
| Memory | `--memory 512` | `--memory 512` | Apify run memory in MB, 512 to 1024 (default 512, keeps `apify-actor-start` at one event). |
| Token | `--token ...` | `--token ...` | Apify token. Default: `APIFY_TOKEN` environment variable. |
| JSON file | `--output cards.json` | `--output cards.json` | Write full rows to a file. |
| CSV file | `--csv cards.csv` | `--csv cards.csv` | Write the flat card table. |
| Dry run | `--dry-run` | `--dry-run` | Print the exact request, input and charge cap without calling Apify. |

Examples:

```bash
# Preview the request and spending cap before running
python3 python/yugioh_cards_cli.py --dry-run

# Search a card archetype and write JSON plus CSV
node node/yugioh_cards_cli.mjs --query "Blue-Eyes" --max-results 10 --output cards.json --csv cards.csv

# Set a lower spending ceiling than the computed worst case
python3 python/yugioh_cards_cli.py --query dragon --max-results 20 --max-charge 0.01
```

`--max-results` is clamped to 1 to 1000 before calling the Actor. `--query` is trimmed; the YGOPRODeck `fname` parameter is a fuzzy substring search, so `dragon` matches card names containing "Dragon" without regard to case.

## Output fields

Every row keeps the 17 Actor fields observed on live runs:

| Field | Meaning |
| --- | --- |
| `card_id` | YGOPRODeck card passcode, an integer such as `28596933`. |
| `name` | Card name, such as `A Wingbeat of Giant Dragon`. |
| `card_type` | Card type, such as `Spell Card`, `Fusion Monster` or `Effect Monster`. |
| `frame_type` | Frame type, such as `spell`, `fusion` or `effect`. |
| `description` | Card text and effect description. |
| `attack` | Monster ATK, or `null` for Spell and Trap cards. |
| `defense` | Monster DEF, or `null` for Link monsters and Spell and Trap cards. |
| `level` | Monster level or rank, or `null` when the source does not return it. |
| `race` | Monster race or Spell/Trap type, such as `Machine` or `Normal`. |
| `attribute` | Monster attribute, such as `LIGHT`, or `null` for Spell and Trap cards. |
| `archetype` | Card archetype, such as `ABC`, or `null` when the card is not in one. |
| `image_url` | Full card image URL on `images.ygoprodeck.com`. |
| `cardmarket_price` | Cardmarket price string from YGOPRODeck (Cardmarket uses EUR). |
| `tcgplayer_price` | TCGplayer price string from YGOPRODeck (USD). |
| `ebay_price` | eBay price string from YGOPRODeck (USD). |
| `source` | Constant `YGOPRODeck`. |
| `scraped_at` | UTC ISO timestamp with offset, such as `2026-12-17T06:52:40.816264+00:00`. |

The Actor stores price fields as strings because YGOPRODeck returns strings. The starter preserves every Actor field and adds fields that make a card record easier to classify, compare and load into a spreadsheet or database:

| Field | Meaning |
| --- | --- |
| `card_category` | `Monster`, `Spell`, `Trap` or `Other` parsed from `card_type`, else `null`. |
| `is_extra_deck` | `true` for Fusion, Synchro, XYZ and Link monsters; otherwise `false`. |
| `attack_defense_total` | `attack + defense` when both are numeric, else `null`. |
| `cardmarket_price_value` | Numeric Cardmarket price in EUR, else `null`. |
| `tcgplayer_price_value` | Numeric TCGplayer price in USD, else `null`. |
| `ebay_price_value` | Numeric eBay price in USD, else `null`. |
| `ebay_vs_tcgplayer_usd` | eBay minus TCGplayer in USD, rounded to 2 decimals, when both are numeric, else `null`. |
| `ebay_vs_tcgplayer_pct` | Percent difference from TCGplayer to eBay, rounded to 2 decimals, when TCGplayer is greater than 0, else `null`. |
| `has_price_data` | `true` when any of the three numeric prices is greater than 0. |
| `records_returned` | Number of card rows in the run. |
| `monster_count` | Rows with `card_category` equal to `Monster`. |
| `spell_count` | Rows with `card_category` equal to `Spell`. |
| `trap_count` | Rows with `card_category` equal to `Trap`. |
| `extra_deck_count` | Rows with `is_extra_deck` true. |
| `archetype_count` | Number of distinct non-empty archetypes in the run. |
| `cards_with_price_data` | Rows with `has_price_data` true. |
| `unique_card_count` | Number of distinct `card_id` values in the run. |
| `average_tcgplayer_price` | Mean of positive numeric TCGplayer prices, rounded to 2 decimals, else `null`. |
| `cheapest_tcgplayer_card` | Name of the row with the lowest positive TCGplayer price, else `null`. |
| `cheapest_tcgplayer_price` | Lowest positive TCGplayer price, else `null`. |
| `most_expensive_tcgplayer_card` | Name of the row with the highest positive TCGplayer price, else `null`. |
| `most_expensive_tcgplayer_price` | Highest positive TCGplayer price, else `null`. |
| `highest_attack_card` | Name of the row with the highest numeric `attack`, else `null`. |
| `highest_attack` | Highest numeric `attack`, else `null`. |
| `latest_scraped_at` | Latest valid `scraped_at` timestamp in the run, else `null`. |

Derived fields are starter calculations, not values from YGOPRODeck. The default sample run returns 3 records, 2 monsters, 1 spell, 2 Extra Deck monsters, 1 archetype (`ABC`), an average TCGplayer price of `$0.36`, cheapest `A Wingbeat of Giant Dragon` at `$0.11`, most expensive `A-to-Z-Dragon Buster Cannon` at `$0.66` and highest attack `4000` for `A-to-Z-Dragon Buster Cannon`.

## Cost formula

The Actor uses pay-per-event pricing with no monthly fee:

- `apify-actor-start`: `$0.00005` per GB of memory on the Free plan, minimum one event. At `512` MB the start event is charged once.
- `apify-default-dataset-item`: `$0.0015` per result on the Free plan (`$1.50` per 1,000 results). Bronze `$0.00135`, Silver `$0.001275`, Gold `$0.0012` (`$1.20` per 1,000 results, the Store page "from $1.20 / 1,000 results"), Platinum `$0.001125`, Diamond `$0.00105`.

The starter computes the Free-plan worst-case cap as:

```text
maxTotalChargeUsd = ceil(memory / 1024) * 0.00005 + maxResults * 0.0015
```

| Input | Worst-case cap |
| --- | --- |
| `maxResults=3` (default) | `$0.00455` |
| `maxResults=20` | `$0.03005` |
| `maxResults=1000` | `$1.50005` |

Apify charges only for rows actually saved. A query that matches fewer cards than `maxResults` costs less than the cap. The live default run saved 3 rows and was charged one `apify-actor-start` event and three `apify-default-dataset-item` events.

## How the Actor handles queries and limits

- One run sends one GET request to `https://db.ygoprodeck.com/api/v7/cardinfo.php` with `fname` set to the trimmed `query`. It uses a descriptive User-Agent (`benthepythondev Apify Actor/1.0 (+https://apify.com/benthepythondev)`), a 90 second timeout, redirects enabled and up to 4 attempts with linear backoff (2, 4 and 6 seconds) for connection errors, timeouts and HTTP 408, 425, 429, 500, 502, 503 and 504 responses.
- The query is fuzzy: `dragon` returned 978 matching cards on December 17, 2026. The Actor slices the matches to `maxResults` and saves one row per card.
- YGOPRODeck returns HTTP 400 with `{"error": "No card matching your query was found in the database..."}` when nothing matches. The Actor does not retry HTTP 400 and the run fails with the source error instead of saving an empty dataset.
- There is no pagination, card set filter, archetype filter, price filter or language parameter in the Actor input. It maps one `card_prices[0]` entry per card and ignores the other vendor prices and the per-set price array.
- Cardmarket prices are in EUR while TCGplayer and eBay prices are in USD per the YGOPRODeck API guide. The starter parses each value separately and computes only the USD spread between eBay and TCGplayer.

## FAQ

### Do I need a YGOPRODeck API key or account?

No. The YGOPRODeck card information endpoint is public and keyless. You need a free Apify account token to run the Actor, because Apify executes the request and stores the dataset.

### How many cards can one run return?

Set `maxResults` from 1 to 1000. The default is 3. The Actor slices the YGOPRODeck matches to that limit. A broader query matches more cards on the source, but only `maxResults` rows are saved and charged.

### Why did my run fail with a YGOPRODeck error?

YGOPRODeck answers HTTP 400 when no card matches the query and may return 429 or 5xx when rate limited or unavailable. The Actor retries transient statuses up to 4 times and fails on HTTP 400. Check the card name spelling, broaden the query, and review the Actor log for the upstream message.

### Can I export the results to CSV or Excel?

Yes. Both CLIs accept `--csv cards.csv` for a flat table and `--output cards.json` for full JSON rows. In the Apify Console you can also download JSON, CSV, Excel, XML, RSS or JSONL from the default dataset tab.

### Are the prices live?

YGOPRODeck caches card information responses for 2 days according to its API guide and manually clears the cache when new cards are added. The `scraped_at` timestamp records when the Actor built the row, not when a marketplace last changed a price. Treat prices as source snapshots and verify high-value decisions against the linked marketplace.

### How do I track card prices over time?

Run the Actor on a schedule with a fixed `query` list and keep `card_id`, `scraped_at` and the price fields in your own store. Upsert by `card_id` plus run time, or diff consecutive runs by `card_id`. The starter's `--dry-run` and computed cap show the cost of each run before it starts.

### Is this an official Konami, YGOPRODeck or Apify product?

No. This is an independent MIT-licensed starter that calls the public YGOPRODeck API through the Apify Actor. Yu-Gi-Oh! and related marks belong to their owners; names are used only to describe compatibility. The Actor and starter are not produced by, endorsed by or affiliated with 4K Media, Konami Digital Entertainment or YGOPRODeck.

### How do I get support?

Open an issue with the run ID, a redacted input example and the field you expected. Do not post API tokens or personal credentials in a public issue.

## Data rights and attribution

The [YGOPRODeck API guide](https://ygoprodeck.com/api-guide/) says the API is free to use, asks callers to download and store data locally to keep API calls to a minimum, applies a rate limit of 20 requests per 1 second, blocks an IP for 1 hour when the limit is exceeded and caches card information responses for 2 days. It also says not to continually hotlink card images and to download and re-host them instead.

The YGOPRODeck site footer states that the literal and graphical information about Yu-Gi-Oh!, including card images, attribute, level/rank and type symbols and card text, is copyright 4K Media Inc, a subsidiary of Konami Digital Entertainment, Inc, and that the site is not produced by, endorsed by, supported by or affiliated with 4K Media or Konami Digital Entertainment. All other content is copyright 2016-2026 YGOPRODeck.

Preserve `source`, `scraped_at` and `card_id` with exports, re-host images if you display them at scale, label starter derived fields as local calculations and review current YGOPRODeck terms before redistributing rows. The starter links only to Apify, Apify Console, Apify API documentation and YGOPRODeck pages.

## Attribution

Product: [https://apify.com/benthepythondev/yugioh-cards-scraper](https://apify.com/benthepythondev/yugioh-cards-scraper). Data source: [https://db.ygoprodeck.com/api/v7/cardinfo.php](https://db.ygoprodeck.com/api/v7/cardinfo.php) and [https://ygoprodeck.com/api-guide/](https://ygoprodeck.com/api-guide/). Independent MIT-licensed starter, not an official Konami, YGOPRODeck or Apify product.
