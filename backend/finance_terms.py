"""
finance_terms.py
================
Financial query expansion with:
- 60+ canonical term → synonym mappings across macro, equities, credit,
  commodities, crypto, central banking, corporate actions
- Phrase-aware normalization (runs BEFORE word-level expansion so
  "interest rate" is treated as one unit, not two mismatched words)
- Multi-word synonyms tokenized individually so BM25 sees them correctly
- Deduplication preserving insertion order
"""

from __future__ import annotations
import re
from typing import List

# ── 1. Synonym map ────────────────────────────────────────────────────────────
# Values are individual tokens or short phrases that will each be added as
# separate tokens after phrase-normalization.
FINANCIAL_SYNONYMS: dict[str, List[str]] = {
    # Earnings & profitability
    "earnings":         ["eps", "profit", "net income", "income", "ebitda", "results"],
    "revenue":          ["sales", "turnover", "top line", "net sales", "gross revenue"],
    "profit":           ["net income", "earnings", "surplus", "gain", "margin"],
    "loss":             ["deficit", "shortfall", "write-down", "impairment", "red"],
    "margin":           ["profit margin", "gross margin", "operating margin", "ebitda margin"],
    "ebitda":           ["operating profit", "operating earnings", "core earnings"],
    "guidance":         ["outlook", "forecast", "projection", "forward guidance", "targets"],
    "dividend":         ["payout", "distribution", "yield", "cash dividend"],

    # Growth / decline
    "growth":           ["increase", "expansion", "gain", "uptick", "rise", "surge",
                         "acceleration", "rally", "appreciation", "improvement"],
    "decline":          ["drop", "decrease", "contraction", "fall", "slump", "downturn",
                         "retreat", "pullback", "correction", "sell-off", "plunge"],
    "recovery":         ["rebound", "turnaround", "stabilization", "bounce"],
    "volatility":       ["fluctuation", "swings", "uncertainty", "turbulence", "instability"],

    # Equities / markets
    "stock":            ["equity", "share", "security", "listed share", "common stock"],
    "market":           ["exchange", "bourse", "capital markets", "financial markets"],
    "rally":            ["surge", "advance", "climb", "breakout", "bull run", "upswing"],
    "selloff":          ["sell-off", "dump", "liquidation", "capitulation", "crash", "rout"],
    "ipo":              ["initial public offering", "listing", "flotation", "going public"],
    "merger":           ["acquisition", "takeover", "buyout", "deal", "m&a", "consolidation"],
    "buyback":          ["repurchase", "share buyback", "stock repurchase", "capital return"],
    "valuation":        ["p/e", "price-to-earnings", "multiple", "market cap", "worth"],

    # Macro / economic
    "inflation":        ["cpi", "price pressure", "consumer prices", "pce",
                         "cost of living", "price index", "price increase"],
    "recession":        ["contraction", "downturn", "economic slowdown",
                         "negative growth", "depression", "gdp contraction"],
    "gdp":              ["gross domestic product", "economic output", "economic growth"],
    "unemployment":     ["jobless rate", "job losses", "layoffs", "redundancies",
                         "job cuts", "nonfarm payrolls"],
    "interest_rate":    ["rate", "fed funds rate", "benchmark rate", "policy rate",
                         "borrowing cost", "lending rate", "base rate"],
    "yield":            ["bond yield", "return", "coupon", "spread"],
    "tariff":           ["trade duty", "import tax", "customs duty", "trade barrier"],
    "trade_war":        ["trade dispute", "tariff war", "trade tensions", "trade conflict"],

    # Central banking
    "fed":              ["federal reserve", "fomc", "central bank", "jerome powell"],
    "rate_hike":        ["tightening", "hawkish", "rate increase", "monetary tightening"],
    "rate_cut":         ["easing", "dovish", "rate reduction", "monetary easing", "stimulus"],
    "qe":               ["quantitative easing", "asset purchases", "bond buying",
                         "balance sheet expansion"],
    "qt":               ["quantitative tightening", "balance sheet reduction", "tapering"],

    # Banking / credit
    "bank":             ["lender", "financial institution", "credit institution", "banking group"],
    "loan":             ["credit", "borrowing", "debt", "lending", "facility"],
    "debt":             ["liability", "borrowing", "leverage", "obligation", "bond"],
    "default":          ["bankruptcy", "insolvency", "non-payment", "restructuring", "chapter 11"],
    "liquidity":        ["cash", "funding", "solvency", "cash flow", "capital"],
    "capital":          ["equity", "funding", "reserves", "tier 1", "balance sheet"],

    # Commodities / energy
    "oil":              ["crude", "petroleum", "brent", "wti", "energy", "crude oil"],
    "gold":             ["precious metals", "bullion", "safe haven", "xau"],
    "commodity":        ["raw material", "natural resource", "physical asset"],
    "energy":           ["oil", "gas", "power", "fuel", "utilities"],

    # Crypto
    "bitcoin":          ["btc", "crypto", "cryptocurrency", "digital asset", "blockchain"],
    "crypto":           ["cryptocurrency", "digital currency", "bitcoin", "ethereum",
                         "defi", "blockchain"],

    # Tech / sectors
    "tech":             ["technology", "software", "semiconductor", "ai", "cloud", "saas"],
    "ai":               ["artificial intelligence", "machine learning", "llm",
                         "generative ai", "large language model"],

    # Regulation / policy
    "regulation":       ["rule", "law", "compliance", "oversight", "policy", "governance"],
    "sanctions":        ["penalties", "restrictions", "embargo", "blacklist", "export controls"],

    # Corporate
    "ceo":              ["chief executive", "executive", "leadership", "management"],
    "cash_flow":        ["free cash flow", "fcf", "operating cash flow", "liquidity"],
    "balance_sheet":    ["financial statement", "assets", "liabilities", "net worth"],
    "earnings_call":    ["results call", "investor call", "quarterly call", "conference call"],
}

# ── 2. Phrase → underscore-token map (longest phrases first to avoid overlap) ──
# These phrases are detected in the raw query and replaced with a single token
# BEFORE word-level synonym expansion.
_PHRASE_MAP: list[tuple[str, str]] = sorted(
    [
        ("interest rate",          "interest_rate"),
        ("rate hike",              "rate_hike"),
        ("rate cut",               "rate_cut"),
        ("rate increase",          "rate_hike"),
        ("rate decrease",          "rate_cut"),
        ("trade war",              "trade_war"),
        ("earnings call",          "earnings_call"),
        ("quantitative easing",    "qe"),
        ("quantitative tightening","qt"),
        ("cash flow",              "cash_flow"),
        ("free cash flow",         "cash_flow"),
        ("balance sheet",          "balance_sheet"),
        ("initial public offering","ipo"),
        ("share buyback",          "buyback"),
        ("stock buyback",          "buyback"),
        ("central bank",           "fed"),
        ("federal reserve",        "fed"),
    ],
    key=lambda x: -len(x[0]),          # longest-match first
)


def _normalize_phrases(text: str) -> str:
    """Replace known multi-word financial phrases with single underscore tokens."""
    lower = text.lower()
    for phrase, token in _PHRASE_MAP:
        lower = re.sub(r"\b" + re.escape(phrase) + r"\b", token, lower)
    return lower


def expand_query(query: str, max_synonyms: int = 4) -> str:
    """
    Full pipeline:
      1. Normalize multi-word phrases  → underscore tokens
      2. For each token add up to max_synonyms synonyms
      3. Flatten multi-word synonyms into individual tokens (BM25 needs this)
      4. Deduplicate preserving order

    Returns a single enriched string consumed by both BM25 and the embedder.
    """
    normalized = _normalize_phrases(query)
    tokens = normalized.split()
    expanded: list[str] = []

    for tok in tokens:
        expanded.append(tok)
        if tok in FINANCIAL_SYNONYMS:
            for syn in FINANCIAL_SYNONYMS[tok][:max_synonyms]:
                # flatten "net income" → ["net", "income"] so BM25 indexes both
                expanded.extend(syn.split())

    # deduplicate preserving order
    seen: set[str] = set()
    result: list[str] = []
    for t in expanded:
        if t not in seen:
            seen.add(t)
            result.append(t)

    return " ".join(result)


def get_related_terms(query: str, limit: int = 12) -> list[str]:
    """Return display-friendly related terms for UI hints."""
    normalized = _normalize_phrases(query)
    related: list[str] = []
    for tok in normalized.split():
        if tok in FINANCIAL_SYNONYMS:
            related.extend(FINANCIAL_SYNONYMS[tok])
    # deduplicate, preserve order, cap
    seen: set[str] = set()
    out: list[str] = []
    for t in related:
        if t not in seen:
            seen.add(t)
            out.append(t)
        if len(out) >= limit:
            break
    return out

def normalize_query(query: str) -> str:
    """
    Light normalization for the embedding encoder.
    Only resolves phrase tokens back to readable form — NO synonym stuffing.
    The embedding model understands natural language best when given a clean,
    concise query. Synonym expansion is BM25-only.
    """
    q = query.lower().strip()
    # Reverse phrase normalization so the embedder sees "interest rate" not "interest_rate"
    for phrase, token in _PHRASE_MAP:
        q = q.replace(token, phrase)
    return q