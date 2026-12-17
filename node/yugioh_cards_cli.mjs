#!/usr/bin/env node
// Zero-dependency CLI starter for the Yu-Gi-Oh Cards Scraper Apify Actor.
//
// Usage:
//   export APIFY_TOKEN="apify_api_..."
//   node node/yugioh_cards_cli.mjs
//   node node/yugioh_cards_cli.mjs --query dragon --max-results 3
//   node node/yugioh_cards_cli.mjs --output cards.json --csv cards.csv
//   node node/yugioh_cards_cli.mjs --dry-run

import { writeFileSync } from "node:fs";

const ACTOR_ID = "benthepythondev~yugioh-cards-scraper";
const API_BASE = "https://api.apify.com/v2";
const PRODUCT_URL = "https://apify.com/benthepythondev/yugioh-cards-scraper";
const TOKEN_URL = "https://console.apify.com/settings/integrations";
const DEFAULT_QUERY = "dragon";
const DEFAULT_MAX_RESULTS = 3;
const MAX_RESULTS_LIMIT = 1000;
const START_EVENT_USD = 0.00005;
const RESULT_EVENT_USD = 0.0015;
const DEFAULT_MEMORY_MB = 512;
const MIN_MEMORY_MB = 512;
const MAX_MEMORY_MB = 1024;

const ACTOR_FIELDS = [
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
];

const DERIVED_FIELDS = [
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
];

const CSV_COLUMNS = [...ACTOR_FIELDS, ...DERIVED_FIELDS];

const INT_RE = /^[+-]?\d+$/;
const NUM_RE = /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)$/;
const TS_RE = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$/;
const EXTRA_DECK_TOKENS = ["fusion monster", "synchro monster", "xyz monster", "link monster"];

function parseIntStrict(value) {
  if (value === null || value === undefined || typeof value === "boolean") return null;
  if (typeof value === "number" && Number.isFinite(value)) return Math.trunc(value);
  if (typeof value === "string" && INT_RE.test(value.trim())) {
    return Number.parseInt(value.trim(), 10);
  }
  return null;
}

function parseNumber(value) {
  if (value === null || value === undefined || typeof value === "boolean") return null;
  let num;
  if (typeof value === "number") {
    if (!Number.isFinite(value)) return null;
    num = value;
  } else if (typeof value === "string") {
    const text = value.trim();
    if (!NUM_RE.test(text)) return null;
    num = Number(text);
    if (!Number.isFinite(num)) return null;
  } else {
    return null;
  }
  return Number.isInteger(num) ? num : num;
}

function buildInput(query = DEFAULT_QUERY, maxResults = DEFAULT_MAX_RESULTS) {
  const text = typeof query === "string" ? query.trim() : DEFAULT_QUERY;
  const parsed = parseIntStrict(maxResults);
  const maxInt = parsed === null ? DEFAULT_MAX_RESULTS : parsed;
  return { query: text, maxResults: Math.max(1, Math.min(MAX_RESULTS_LIMIT, maxInt)) };
}

function maxRows(actorInput) {
  const limit = parseIntStrict(actorInput.maxResults);
  if (limit === null) return 0;
  return Math.max(0, Math.min(MAX_RESULTS_LIMIT, limit));
}

function estimateCap(actorInput, memoryMb = DEFAULT_MEMORY_MB) {
  const rows = maxRows(actorInput);
  const startEvents = Math.max(1, Math.ceil(Number(memoryMb) / 1024));
  const micros = startEvents * 50 + rows * 1500;
  return Number((micros / 1_000_000).toFixed(5));
}

function buildRunUrl(maxChargeUsd = null, timeoutSecs = null, memoryMb = null, apiBase = API_BASE) {
  const params = new URLSearchParams();
  if (maxChargeUsd !== null) params.set("maxTotalChargeUsd", Number(maxChargeUsd).toFixed(5));
  if (timeoutSecs !== null) params.set("timeout", String(Number.parseInt(timeoutSecs, 10)));
  if (memoryMb !== null) params.set("memory", String(Number.parseInt(memoryMb, 10)));
  const query = params.toString();
  return `${apiBase}/acts/${ACTOR_ID}/run-sync-get-dataset-items${query ? `?${query}` : ""}`;
}

function round2(value) {
  return Math.floor(value * 100 + 0.5) / 100;
}

function cardCategory(value) {
  if (typeof value !== "string") return null;
  const text = value.trim().toLowerCase();
  if (!text) return null;
  if (text.includes("monster")) return "Monster";
  if (text.includes("spell")) return "Spell";
  if (text.includes("trap")) return "Trap";
  return "Other";
}

function isExtraDeck(value) {
  if (typeof value !== "string") return false;
  const text = value.trim().toLowerCase();
  return EXTRA_DECK_TOKENS.some((token) => text.includes(token));
}

function parseTimestamp(value) {
  if (typeof value !== "string") return null;
  const text = value.trim();
  if (!text) return null;
  const match = TS_RE.exec(text);
  if (!match) return null;
  const [year, month, day, hour, minute, second] = match.slice(1, 7).map(Number);
  const check = new Date(Date.UTC(year, month - 1, day, hour, minute, second));
  if (
    check.getUTCFullYear() !== year ||
    check.getUTCMonth() !== month - 1 ||
    check.getUTCDate() !== day ||
    check.getUTCHours() !== hour ||
    check.getUTCMinutes() !== minute ||
    check.getUTCSeconds() !== second
  ) {
    return null;
  }
  const parsed = new Date(text);
  return Number.isNaN(parsed.getTime()) ? null : parsed;
}

function isNumber(value) {
  return typeof value === "number" && Number.isFinite(value);
}

function rowFields(row) {
  const cardmarket = parseNumber(row.cardmarket_price);
  const tcgplayer = parseNumber(row.tcgplayer_price);
  const ebay = parseNumber(row.ebay_price);
  const attack = parseNumber(row.attack);
  const defense = parseNumber(row.defense);
  const difference =
    ebay !== null && tcgplayer !== null ? round2(ebay - tcgplayer) : null;
  const percent =
    ebay !== null && tcgplayer !== null && tcgplayer > 0
      ? round2(((ebay - tcgplayer) / tcgplayer) * 100)
      : null;
  const total = attack !== null && defense !== null ? attack + defense : null;
  return {
    card_category: cardCategory(row.card_type),
    is_extra_deck: isExtraDeck(row.card_type),
    attack_defense_total: total,
    cardmarket_price_value: cardmarket,
    tcgplayer_price_value: tcgplayer,
    ebay_price_value: ebay,
    ebay_vs_tcgplayer_usd: difference,
    ebay_vs_tcgplayer_pct: percent,
    has_price_data: [cardmarket, tcgplayer, ebay].some(
      (value) => value !== null && value > 0,
    ),
  };
}

function runStats(rows) {
  const tcgPrices = rows
    .filter(
      (row) =>
        isNumber(row.tcgplayer_price_value) && row.tcgplayer_price_value > 0,
    )
    .map((row) => [row.name, row.tcgplayer_price_value]);
  let cheapestName = null;
  let cheapestPrice = null;
  let mostExpensiveName = null;
  let mostExpensivePrice = null;
  for (const [name, value] of tcgPrices) {
    if (cheapestPrice === null || value < cheapestPrice) {
      cheapestPrice = value;
      cheapestName = typeof name === "string" ? name : null;
    }
    if (mostExpensivePrice === null || value > mostExpensivePrice) {
      mostExpensivePrice = value;
      mostExpensiveName = typeof name === "string" ? name : null;
    }
  }
  let highestAttackName = null;
  let highestAttack = null;
  for (const row of rows) {
    const attack = parseNumber(row.attack);
    if (attack === null) continue;
    if (highestAttack === null || attack > highestAttack) {
      highestAttack = attack;
      highestAttackName = typeof row.name === "string" ? row.name : null;
    }
  }
  const archetypes = new Set(
    rows
      .map((row) => row.archetype)
      .filter((value) => typeof value === "string" && value.trim())
      .map((value) => value.trim()),
  );
  const cardIds = new Set(
    rows
      .map((row) => row.card_id)
      .filter((value) => value !== null && value !== undefined && String(value).trim())
      .map((value) => String(value).trim()),
  );
  let latestScrapedAt = null;
  let latestScrapedDate = null;
  for (const row of rows) {
    const parsed = parseTimestamp(row.scraped_at);
    if (parsed === null) continue;
    const text = String(row.scraped_at).trim();
    if (
      latestScrapedDate === null ||
      parsed.getTime() > latestScrapedDate.getTime() ||
      (parsed.getTime() === latestScrapedDate.getTime() && text > latestScrapedAt)
    ) {
      latestScrapedDate = parsed;
      latestScrapedAt = text;
    }
  }
  const average =
    tcgPrices.length > 0
      ? round2(tcgPrices.reduce((sum, [, value]) => sum + value, 0) / tcgPrices.length)
      : null;
  return {
    records_returned: rows.length,
    monster_count: rows.filter((row) => row.card_category === "Monster").length,
    spell_count: rows.filter((row) => row.card_category === "Spell").length,
    trap_count: rows.filter((row) => row.card_category === "Trap").length,
    extra_deck_count: rows.filter((row) => row.is_extra_deck === true).length,
    archetype_count: archetypes.size,
    cards_with_price_data: rows.filter((row) => row.has_price_data === true).length,
    unique_card_count: cardIds.size,
    average_tcgplayer_price: average,
    cheapest_tcgplayer_card: cheapestName,
    cheapest_tcgplayer_price: cheapestPrice,
    most_expensive_tcgplayer_card: mostExpensiveName,
    most_expensive_tcgplayer_price: mostExpensivePrice,
    highest_attack_card: highestAttackName,
    highest_attack: highestAttack,
    latest_scraped_at: latestScrapedAt,
  };
}

function normalizeRows(rows) {
  const raw = rows.filter((row) => row !== null && typeof row === "object" && !Array.isArray(row));
  const normalized = raw.map((row) => ({ ...row, ...rowFields(row) }));
  const stats = runStats(normalized);
  return normalized.map((row) => ({ ...row, ...stats }));
}

function csvCell(value) {
  if (value === null || value === undefined) return "";
  if (typeof value === "boolean") return value ? "true" : "false";
  if (Array.isArray(value)) {
    return value
      .filter((item) => item !== null && item !== undefined)
      .map(csvCell)
      .join("; ");
  }
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

function csvValue(text) {
  if (/[",\r\n]/.test(text)) return `"${text.replaceAll('"', '""')}"`;
  return text;
}

function writeCsv(rows, path) {
  const lines = [CSV_COLUMNS.join(",")];
  for (const row of rows) {
    lines.push(CSV_COLUMNS.map((column) => csvValue(csvCell(row[column]))).join(","));
  }
  writeFileSync(path, `${lines.join("\n")}\n`, "utf8");
}

function summarize(rows) {
  if (!rows.length) return "0 card records returned";
  const stats = runStats(rows);
  const parts = [
    `${stats.records_returned} card record(s)`,
    `${stats.monster_count} monster(s)`,
    `${stats.spell_count} spell(s)`,
    `${stats.trap_count} trap(s)`,
  ];
  if (stats.cheapest_tcgplayer_price !== null) {
    parts.push(
      `TCGplayer $${stats.cheapest_tcgplayer_price} to $${stats.most_expensive_tcgplayer_price}`,
    );
  }
  return parts.join(", ");
}

function parseArgs(argv) {
  const args = {
    query: DEFAULT_QUERY,
    maxResults: DEFAULT_MAX_RESULTS,
    maxCharge: null,
    timeout: null,
    memory: DEFAULT_MEMORY_MB,
    token: null,
    output: null,
    csvPath: null,
    dryRun: false,
  };
  const valueFlags = new Map([
    ["--query", "query"],
    ["--max-results", "maxResults"],
    ["--max-charge", "maxCharge"],
    ["--timeout", "timeout"],
    ["--memory", "memory"],
    ["--token", "token"],
    ["--output", "output"],
    ["--csv", "csvPath"],
  ]);
  for (let i = 0; i < argv.length; i += 1) {
    const item = argv[i];
    if (item === "--dry-run") {
      args.dryRun = true;
      continue;
    }
    if (item === "--help" || item === "-h") {
      printHelp();
      process.exit(0);
    }
    if (!valueFlags.has(item)) {
      fail(`unknown option ${item}`);
    }
    const key = valueFlags.get(item);
    i += 1;
    if (i >= argv.length) fail(`${item} requires a value`);
    const raw = argv[i];
    if (["maxResults", "timeout", "memory"].includes(key)) {
      if (!/^-?\d+$/.test(raw)) fail(`${item} requires an integer`);
      args[key] = Number.parseInt(raw, 10);
    } else if (key === "maxCharge") {
      const num = Number(raw);
      if (!Number.isFinite(num)) fail(`${item} requires a number`);
      args[key] = num;
    } else {
      args[key] = raw;
    }
  }
  return args;
}

function printHelp() {
  console.log(
    [
      "Fetch Yu-Gi-Oh card stats and prices with the Yu-Gi-Oh Cards Scraper Apify Actor.",
      "",
      "Options:",
      "  --query TEXT         Card name substring passed to YGOPRODeck fname (default dragon; empty string returns all cards)",
      "  --max-results N      Maximum records saved to the dataset, 1-1000 (default 3)",
      "  --max-charge USD     Apify maxTotalChargeUsd cap; defaults to the computed worst case",
      "  --timeout SECS       Apify run timeout in seconds",
      "  --memory MB          Apify run memory in MB, 512-1024 (default 512)",
      "  --token TOKEN        Apify token (default: APIFY_TOKEN environment variable)",
      "  --output FILE        Write the full JSON rows to this file",
      "  --csv FILE           Write a flat CSV to this file",
      "  --dry-run            Print the request without calling Apify",
      "",
      `Actor page: ${PRODUCT_URL}`,
    ].join("\n"),
  );
}

function fail(message) {
  console.error(`Input error: ${message}`);
  process.exit(2);
}

async function fetchRows(actorInput, token, maxChargeUsd, timeoutSecs, memoryMb) {
  const url = buildRunUrl(maxChargeUsd, timeoutSecs, memoryMb);
  let response;
  try {
    response = await fetch(url, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
        "User-Agent": "starter-yugioh-cards-scraper/1.0",
      },
      body: JSON.stringify(actorInput),
    });
  } catch (error) {
    throw new Error(`Could not reach the Apify API: ${error.message}`);
  }
  const text = await response.text();
  if (!response.ok) {
    throw new Error(`Apify API returned HTTP ${response.status}: ${text.slice(0, 500)}`);
  }
  let payload;
  try {
    payload = JSON.parse(text);
  } catch {
    throw new Error(`Unexpected response from the Apify API: ${text.slice(0, 500)}`);
  }
  if (!Array.isArray(payload)) {
    throw new Error(`Unexpected response from the Apify API: ${text.slice(0, 500)}`);
  }
  return payload;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.memory < MIN_MEMORY_MB || args.memory > MAX_MEMORY_MB) {
    fail(`--memory must be between ${MIN_MEMORY_MB} and ${MAX_MEMORY_MB}`);
  }
  const payload = buildInput(args.query, args.maxResults);
  const computedCap = estimateCap(payload, args.memory);
  const cap = args.maxCharge !== null ? args.maxCharge : computedCap;
  if (!(cap > 0)) fail("--max-charge must be greater than 0");
  const url = buildRunUrl(cap, args.timeout, args.memory);
  if (args.dryRun) {
    console.log(
      JSON.stringify(
        {
          url,
          input: payload,
          max_total_charge_usd: cap,
          estimated_max_charge_usd: computedCap,
          estimated_max_rows: maxRows(payload),
        },
        null,
        2,
      ),
    );
    return;
  }
  const token = args.token || process.env.APIFY_TOKEN || "";
  if (!token) {
    console.error(
      `Missing APIFY_TOKEN. Get a free token at ${TOKEN_URL} and export APIFY_TOKEN.`,
    );
    process.exit(2);
  }
  let rows;
  try {
    rows = await fetchRows(payload, token, cap, args.timeout, args.memory);
  } catch (error) {
    console.error(error.message);
    process.exit(1);
  }
  const normalized = normalizeRows(rows);
  if (args.output) {
    writeFileSync(args.output, `${JSON.stringify(normalized, null, 2)}\n`, "utf8");
  }
  if (args.csvPath) {
    writeCsv(normalized, args.csvPath);
  }
  if (args.output || args.csvPath) {
    console.error(summarize(normalized));
    if (args.output) console.error(`JSON: ${args.output}`);
    if (args.csvPath) console.error(`CSV: ${args.csvPath}`);
  } else {
    console.log(JSON.stringify(normalized, null, 2));
  }
}

await main();
