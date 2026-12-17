# Yu-Gi-Oh Cards Scraper starter: research and verification notes

Checked on 2026-12-17 against the live Apify API, the live Actor build, the Actor source, the YGOPRODeck API guide, the public YGOPRODeck card endpoint and live Actor runs.

## Product facts

- Actor: `benthepythondev/yugioh-cards-scraper` (id `6GVCmIIlKMAkNThOc`), page https://apify.com/benthepythondev/yugioh-cards-scraper
- Live title: "Yu-Gi-Oh Cards Scraper - Stats, Sets and Prices"
- Actor stats from the live API on 2026-12-17 before this job's verification runs: 116 total runs, 1 total user, 1 user in the last 7, 30 and 90 days, 29 of 29 public runs succeeded in the last 30 days, 0 ratings, 0 reviews, 0 bookmarks. After the sample run the API showed 117 total runs.
- Created 2026-07-16T15:15:24.759Z, last modified 2026-11-17T19:15:27.863Z; latest build is `1.0.1` (`hzeY92SOYkhuCQDFf`), finished 2026-07-16T15:15:38.306Z, SUCCEEDED
- Default run options on the Actor: build `latest`, timeout 300 seconds, memory 512 MB
- Input schema: `query` (string, default and prefill `dragon`) and `maxResults` (integer 1 to 1000, default and prefill 3). `required` is empty.
- Output: one row per matching card with `card_id`, `name`, `card_type`, `frame_type`, `description`, `attack`, `defense`, `level`, `race`, `attribute`, `archetype`, `image_url`, `cardmarket_price`, `tcgplayer_price`, `ebay_price`, `source` and `scraped_at` (17 fields).
- Live sample run used for example rows: run `PS8IejmK7aN1EfZJt`, dataset `IjUMUSh1l0CORbWgA`, started 2026-12-17T06:52:38.238Z, finished 2026-12-17T06:52:41.158Z, build `1.0.1` (`hzeY92SOYkhuCQDFf`), SUCCEEDED, 3 rows for `{"query": "dragon", "maxResults": 3}`. Charged events were one `apify-actor-start` and three `apify-default-dataset-item`; platform usage total was $0.00014738147894375854.
- Store markdown twin on 2026-12-17 reports "from $1.20 / 1,000 results" and 100.0% runs succeeded.

### Live pricing (pay per event, per plan)

| Event | Free | Bronze | Silver | Gold | Platinum | Diamond |
| --- | --- | --- | --- | --- | --- | --- |
| `apify-actor-start` | $0.00005 | $0.000045 | $0.0000425 | $0.00004 | $0.0000375 | $0.000035 |
| `apify-default-dataset-item` | $0.0015 | $0.00135 | $0.001275 | $0.0012 | $0.001125 | $0.00105 |

The Free plan price is $1.50 per 1,000 results. The Store page offer "from $1.20 / 1,000 results" is the Gold plan rate; the Diamond plan rate is $1.05 per 1,000 results. The start event is charged once per GB of memory, minimum one event. The pricing started on 2026-07-16 and plan tiers were added on 2026-07-18.

## Source behavior verified from yugioh-cards-scraper/apify-actor/src/main.py

- Reads `query` and `maxResults`; clamps `maxResults` to 1 to 1000 with default 3. The input schema accepts no other fields.
- Sends one GET request to `https://db.ygoprodeck.com/api/v7/cardinfo.php` with `fname` set to `query`, a 90 second timeout, a descriptive User-Agent (`benthepythondev Apify Actor/1.0 (+https://apify.com/benthepythondev)`) and redirects enabled. It retries up to 4 attempts with linear backoff (2, 4 and 6 seconds) for connection errors, timeouts and HTTP 408, 425, 429, 500, 502, 503 and 504 responses.
- Maps 17 source paths into output fields: `id` to `card_id`, `name`, `type` to `card_type`, `frameType` to `frame_type`, `desc` to `description`, `atk` to `attack`, `def` to `defense`, `level`, `race`, `attribute`, `archetype`, `card_images.0.image_url` to `image_url`, `card_prices.0.cardmarket_price` to `cardmarket_price`, `card_prices.0.tcgplayer_price` to `tcgplayer_price` and `card_prices.0.ebay_price` to `ebay_price`, then adds `source` (`YGOPRODeck`) and `scraped_at` (UTC ISO timestamp with offset).
- Cleans strings with HTML unescaping and whitespace collapse, keeps numbers as returned and uses `null` when a source field is absent.
- Slices matches to `maxResults` and pushes each row to the default dataset. HTTP 400 (no matching card) is not retried and a missing response or zero parsed rows raises `RuntimeError`, failing the run instead of saving an empty dataset.
- Uses no YGOPRODeck account or key, no proxy, no JavaScript execution, no pagination, no card set filter, no archetype filter, no language parameter and no per-set price array. It maps only `card_prices[0]` and ignores the Amazon, CoolStuffInc and per-set prices.
- The deployed `src/main.py` matches this branch's package. The package's `.actor/actor.json` pointed `dockerfile` and `readme` at `./Dockerfile` and `./README.md`; apify-cli resolves those relative to `.actor/`, so this job fixes them to `../Dockerfile` and `../README.md`. Actor source behavior, Store title, description, README and pricing are unchanged.

## Observed fields on the live sample run

- Row 1: `card_id` 28596933, `name` `A Wingbeat of Giant Dragon`, `card_type` `Spell Card`, `frame_type` `spell`, `attack` null, `defense` null, `level` null, `race` `Normal`, `attribute` null, `archetype` null, `image_url` `https://images.ygoprodeck.com/images/cards/28596933.jpg`, `cardmarket_price` `0.07`, `tcgplayer_price` `0.11`, `ebay_price` `0.99`, `scraped_at` `2026-12-17T06:52:40.816264+00:00`.
- Row 2: `card_id` 65172015, `name` `A-to-Z-Dragon Buster Cannon`, `card_type` `Fusion Monster`, `frame_type` `fusion`, `attack` 4000, `defense` 4000, `level` 10, `race` `Machine`, `attribute` `LIGHT`, `archetype` `ABC`, `cardmarket_price` `0.13`, `tcgplayer_price` `0.66`, `ebay_price` `2.50`.
- Row 3: `card_id` 1561110, `name` `ABC-Dragon Buster`, `card_type` `Fusion Monster`, `frame_type` `fusion`, `attack` 3000, `defense` 2800, `level` 8, `race` `Machine`, `attribute` `LIGHT`, `archetype` `ABC`, `cardmarket_price` `0.15`, `tcgplayer_price` `0.31`, `ebay_price` `4.95`.
- Derived values on the sample: row 1 category `Spell`, not Extra Deck, no stat total, eBay minus TCGplayer $0.88 (800%); row 2 category `Monster`, Extra Deck true, stat total 8000, eBay minus TCGplayer $1.84 (278.79%); row 3 category `Monster`, Extra Deck true, stat total 5800, eBay minus TCGplayer $4.64 (1496.77%).
- Run totals on the sample: 3 records, 2 monsters, 1 spell, 0 traps, 2 Extra Deck cards, 1 archetype (`ABC`), 3 cards with price data, 3 unique card ids, average TCGplayer price $0.36, cheapest `A Wingbeat of Giant Dragon` at $0.11, most expensive `A-to-Z-Dragon Buster Cannon` at $0.66, highest attack 4000 for `A-to-Z-Dragon Buster Cannon`, latest `scraped_at` `2026-12-17T06:52:40.816339+00:00`.
- Card prices change over time and the YGOPRODeck response is cached for 2 days. Preserve the run ID and observation time with every export, and do not treat the sample as a fixed catalog.

## Live upstream probes (2026-12-17)

- `https://db.ygoprodeck.com/api/v7/cardinfo.php?fname=dragon` answered HTTP 200 with 978 card objects. The first row was `A Wingbeat of Giant Dragon` (id 28596933) with `cardmarket_price` `0.07`, `tcgplayer_price` `0.11` and `ebay_price` `0.99`.
- `https://db.ygoprodeck.com/api/v7/cardinfo.php?fname=zzzz-no-card-xyz` answered HTTP 400 with `{"error": "No card matching your query was found in the database. Please see https://db.ygoprodeck.com/api-guide/ for syntax usage."}`.
- `https://ygoprodeck.com/api-guide/` answered HTTP 200. It states the API is free to use, asks callers to download and store data locally, applies a rate limit of 20 requests per 1 second, blocks an IP for 1 hour when exceeded, caches card information responses for 2 days, asks callers not to hotlink images and says older API versions are deprecated. The v7 changelog entry dated 3 September 2026 says `tcgplayer_data` was removed; the live card objects still include `card_prices` with `tcgplayer_price`.
- `https://ygoprodeck.com/terms/` and `https://db.ygoprodeck.com/robots.txt` answered HTTP 404. `https://ygoprodeck.com/` answered HTTP 200; its footer states Yu-Gi-Oh! literal and graphical information, including card images, attribute, level/rank and type symbols and card text, is copyright 4K Media Inc, a subsidiary of Konami Digital Entertainment, Inc, and that the site is not produced by, endorsed by, supported by or affiliated with 4K Media or Konami Digital Entertainment.
- `https://apify.com/benthepythondev/yugioh-cards-scraper`, its `.md` twin and `/api/openapi` endpoint answered HTTP 200; `https://apify.com/benthepythondev` answered HTTP 200; `https://api.apify.com/v2/acts/6GVCmIIlKMAkNThOc` answered HTTP 200 without a token.
- `https://docs.apify.com/legal/store-publishing-terms-and-conditions` answered HTTP 200.
- `https://en.wikipedia.org/wiki/Yu-Gi-Oh!_Trading_Card_Game` answered HTTP 200. It states the game was named the top-selling trading card game in the world by Guinness World Records in 2009 with over 22 billion cards sold worldwide, 25.2 billion cards sold by Konami by 31 March 2011 and an estimate of about 35 billion cards sold as of January 2021.

## Adjacent and competing Store listings (Apify Store API, 2026-12-17)

The Store search for `yugioh` returned 13 listings. The 8 directly compared listings and this Actor had 0 ratings and 0 written reviews on 2026-12-17.

| Actor | Users (total / 30d) | Rating | Price on Free plan | Notes |
| --- | --- | --- | --- | --- |
| https://apify.com/velvety_bedbug/yugioh-scraper | 2 / 1 | No ratings | $0.005 start plus $0.003 per result ($3.00 per 1,000) | 222 total runs |
| https://apify.com/fortuitous_pirate/yugioh-scraper | 2 / 1 | No ratings | $0.005 start plus $0.01 per result ($10.00 per 1,000) | 152 total runs |
| https://apify.com/parseforge/yugioh-card-database-scraper | 2 / 0 | No ratings | $0.016 per result | 213 total runs, no start fee listed |
| https://apify.com/parselab/yugioh-cards-prices-scraper | 2 / 1 | No ratings | $0.001 start plus $0.017 per result | 55 total runs |
| https://apify.com/scrap_them_all/cardmarket-yugioh-trend-scraper | 2 / 1 | No ratings | $0.001 start plus $0.001 per result | 212 total runs, Cardmarket trends |
| https://apify.com/jungle_synthesizer/ygoprodeck-yugioh-cards-api-wrapper | 2 / 1 | No ratings | $0.10 start plus $0.0005 per record | 57 total runs, YGOPRODeck wrapper |
| https://apify.com/trusted_tech_spot/yugioh-tcg-cards-prices-scraper | 1 / 0 | No ratings | $0.0001 start plus $0.002 per result | 1 total run |
| https://apify.com/dotcomsolutions/yugioh-card-prices-database | 1 / 0 | No ratings | $0.002 per card | 11 total runs, YGOPRODeck wrapper |
| https://apify.com/benthepythondev/yugioh-cards-scraper (this Actor) | 1 / 1 | No ratings | $0.00005 start plus $0.0015 per result ($1.50 per 1,000; Gold $1.20) | 117 total runs after the sample, 29 of 29 public runs succeeded in 30 days |

The direct Yu-Gi-Oh listings show small but real usage, 1 to 2 total users each. Our Actor has the cheapest Free-plan result price among the compared direct listings except the Cardmarket trend listing ($0.001 per item plus $0.001 start) and the $0.0005 per record YGOPRODeck wrapper with a $0.10 start fee. The starter's difference is a runnable Python and Node.js CLI with a `--dry-run` preview, a computed worst-case `maxTotalChargeUsd` cap, numeric price values, an eBay vs TCGplayer spread, card category and Extra Deck flags, deck stat totals and run-level price and attack summaries.

## Voice of the customer and market context

- Our Actor has 0 written reviews or ratings. `https://apify.com/api/actor-text-reviews?actorId=6GVCmIIlKMAkNThOc` returned `{"json":{"textReviews":[]}}` on 2026-12-17. The 8 compared Yu-Gi-Oh listings also had no ratings and the text review endpoint returned empty arrays for the checked ids.
- Adjacent trading-card listing review verified through the public Apify actor-text-reviews response on 2026-12-17: "I use it to read individual seller offers from LigaPokemon (name, condition, language, finish, price, quantity) and the data comes through accurately, with proper Brazilian proxy support. Runs are fast and pricing is fair." by Caiosmn, 5 stars, 2026-08-20, on the LigaPokemon Card Price Scraper reviews page https://apify.com/gio21/ligapokemon-scraper/reviews. The same review says: "What really sets it apart is the maintainer: I asked for a per-offer finish/variant field and it was live the same day."
- Apify buyer preferences recorded in the engine playbook: buyers value clean data, per-run spending caps and easy API or n8n use, and dislike costs that climb at scale and runs without a cost estimate. Exact Yu-Gi-Oh category revenue and conversion rates are not public, so this research makes no revenue claim.
- The Actor's own cost is clear before the first run through `--dry-run`, and the starter caps the worst case at `maxResults` rows instead of hiding the price that scales with `maxResults`.

## Data rights and attribution

- The Actor calls the documented public YGOPRODeck endpoint at `https://db.ygoprodeck.com/api/v7/cardinfo.php` without signing in, bypassing access controls or using a YGOPRODeck key. It does not copy competitor code, branding or listing text.
- The YGOPRODeck API guide says the API is free to use, asks callers to cache data locally, sets a rate limit of 20 requests per 1 second with a 1 hour IP block, caches card responses for 2 days and asks callers not to continually hotlink images. One Actor run makes one request, which stays well under the rate limit.
- The YGOPRODeck site footer says Yu-Gi-Oh! literal and graphical information, card images, attribute, level/rank and type symbols and card text are copyright 4K Media Inc, a subsidiary of Konami Digital Entertainment, Inc, and that the site is not affiliated with or endorsed by 4K Media or Konami. All other content is copyright 2016-2026 YGOPRODeck.
- The starter states that Cardmarket prices are in EUR while TCGplayer and eBay prices are in USD per the API guide, preserves `source`, `scraped_at` and `card_id`, labels derived fields as starter calculations and links only to Apify pages, Apify Console, Apify API documentation and YGOPRODeck pages.
- The Actor package metadata paths in `.actor/actor.json` were changed from `./Dockerfile` and `./README.md` to `../Dockerfile` and `../README.md` so apify-cli accepts the package layout. The Actor source and Store listing text were not changed.

## Why a starter for this Actor

- No public starter repository existed for this Actor: `gh api repos/benthepythondev00/starter-yugioh-cards-scraper` returned 404 on 2026-12-17, and no yugioh starter directory existed under `_marketing/ecosystem/`.
- The Actor had 1 monthly user and 1 total user while 29 of 29 public runs succeeded in the last 30 days. The gap is discovery and first-run clarity rather than reliability.
- The default input returns 3 of 978 matching dragon cards. The starter makes the fuzzy `query` and `maxResults` slice behavior explicit, shows `--query ""` for unfiltered rows, adds a cost cap preview and adds derived classification and price spread fields the raw Actor does not return.
- The Actor returns 17 card fields as strings for prices. The starter preserves every field and adds 9 per-row derived fields plus 16 run-level totals so price checks, deck filters and spreadsheet exports need less glue code. It also documents that HTTP 400 for a no-match query fails the run.

## What the starter adds beyond the raw Actor

| Field | Rule |
| --- | --- |
| `card_category` | `Monster`, `Spell`, `Trap` or `Other` parsed from `card_type`, else null |
| `is_extra_deck` | True for Fusion, Synchro, XYZ and Link monsters |
| `attack_defense_total` | `attack + defense` when both are numeric, else null |
| `cardmarket_price_value` | Numeric Cardmarket price in EUR, else null |
| `tcgplayer_price_value` | Numeric TCGplayer price in USD, else null |
| `ebay_price_value` | Numeric eBay price in USD, else null |
| `ebay_vs_tcgplayer_usd` | eBay minus TCGplayer in USD, rounded to 2 decimals, else null |
| `ebay_vs_tcgplayer_pct` | Percent difference from TCGplayer to eBay, rounded to 2 decimals, when TCGplayer is greater than 0, else null |
| `has_price_data` | True when any of the three numeric prices is greater than 0 |
| `records_returned` | Number of card rows in the run |
| `monster_count` | Rows with `card_category` `Monster` |
| `spell_count` | Rows with `card_category` `Spell` |
| `trap_count` | Rows with `card_category` `Trap` |
| `extra_deck_count` | Rows with `is_extra_deck` true |
| `archetype_count` | Distinct non-empty archetypes in the run |
| `cards_with_price_data` | Rows with `has_price_data` true |
| `unique_card_count` | Distinct `card_id` values in the run |
| `average_tcgplayer_price` | Mean of positive numeric TCGplayer prices, rounded to 2 decimals, else null |
| `cheapest_tcgplayer_card` | Name of the row with the lowest positive TCGplayer price, else null |
| `cheapest_tcgplayer_price` | Lowest positive TCGplayer price, else null |
| `most_expensive_tcgplayer_card` | Name of the row with the highest positive TCGplayer price, else null |
| `most_expensive_tcgplayer_price` | Highest positive TCGplayer price, else null |
| `highest_attack_card` | Name of the row with the highest numeric attack, else null |
| `highest_attack` | Highest numeric attack, else null |
| `latest_scraped_at` | Latest valid `scraped_at` timestamp in the run, else null |

The CLIs also clamp `maxResults` to 1 to 1000, default `query` to `dragon`, accept a trimmed query and an empty query, compute the Free-plan worst-case `maxTotalChargeUsd` from `maxResults` and memory, set `memory=512` so the start event is one event, support JSON and CSV output and print the exact request with `--dry-run` without reading `APIFY_TOKEN`.

## Verified commands

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
python3 python/yugioh_cards_cli.py --dry-run
node node/yugioh_cards_cli.mjs --dry-run
python3 python/yugioh_cards_cli.py --query dragon --max-results 3 --output cards.json --csv cards.csv
node node/yugioh_cards_cli.mjs --query "Blue-Eyes" --max-results 2 --output cards.json --csv cards.csv
```

Live CLI verification on 2026-12-17: the Python CLI ran against the live Actor with `--query dragon --max-results 3` and returned the same 3 sample cards with a 42-column CSV row plus header; the Node CLI ran with `--query "Blue-Eyes" --max-results 2` and returned `Blue-Eyes Abyss Dragon` (id 64202399) and `Blue-Eyes Alternative Ultimate Dragon` (id 43228023), TCGplayer range $0.16 to $13.35, average $6.76, and a 42-column CSV with 2 rows plus header. Both wrote JSON and CSV, printed the summary to stderr and exited 0.

## Sources

- https://apify.com/benthepythondev/yugioh-cards-scraper
- https://apify.com/benthepythondev/yugioh-cards-scraper.md
- https://apify.com/benthepythondev/yugioh-cards-scraper/api/openapi
- https://api.apify.com/v2/acts/6GVCmIIlKMAkNThOc
- https://db.ygoprodeck.com/api/v7/cardinfo.php?fname=dragon
- https://db.ygoprodeck.com/api/v7/cardinfo.php?fname=zzzz-no-card-xyz
- https://ygoprodeck.com/api-guide/
- https://ygoprodeck.com/
- https://en.wikipedia.org/wiki/Yu-Gi-Oh!_Trading_Card_Game
- https://docs.apify.com/legal/store-publishing-terms-and-conditions
- https://apify.com/velvety_bedbug/yugioh-scraper
- https://apify.com/fortuitous_pirate/yugioh-scraper
- https://apify.com/parseforge/yugioh-card-database-scraper
- https://apify.com/parselab/yugioh-cards-prices-scraper
- https://apify.com/scrap_them_all/cardmarket-yugioh-trend-scraper
- https://apify.com/jungle_synthesizer/ygoprodeck-yugioh-cards-api-wrapper
- https://apify.com/trusted_tech_spot/yugioh-tcg-cards-prices-scraper
- https://apify.com/dotcomsolutions/yugioh-card-prices-database
- https://apify.com/gio21/ligapokemon-scraper/reviews
- https://apify.com/api/actor-text-reviews?actorId=6GVCmIIlKMAkNThOc
