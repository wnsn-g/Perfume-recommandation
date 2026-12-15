# -*- coding: utf-8 -*-
"""Merge price from perfume-master (Basenotes.net) into perfume.csv,
matched on normalized brand + title (same approach validated for Parfumo)."""
import json
import re
import unicodedata
from collections import Counter, defaultdict
import pandas as pd

BASE = r"perfume-master\data\json"  # perfume-master 데이터셋을 받은 경로로 바꿔서 사용
STOPWORDS = {"and", "by", "the"}


def strip_accents(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def fix_apostrophe_artifacts(s):
    tokens = s.split()
    out = []
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if t in ("l", "d") and i + 1 < len(tokens):
            out.append(t + tokens[i + 1])
            i += 2
            continue
        if t == "s" and out:
            out[-1] = out[-1] + t
            i += 1
            continue
        out.append(t)
        i += 1
    return " ".join(out)


def normalize(s):
    if s is None:
        return ""
    s = strip_accents(str(s)).lower()
    s = re.sub(r"[\u2019']", "", s)
    s = re.sub(r"\b(19|20)\d{2}\b", "", s)
    s = re.sub(r"[^a-z0-9]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    s = " ".join(t for t in s.split() if t not in STOPWORDS)
    return fix_apostrophe_artifacts(s)


with open(BASE + r"\perfumes.json", encoding="utf-8") as f:
    perfumes = json.load(f)
with open(BASE + r"\brand.json", encoding="utf-8") as f:
    brands = json.load(f)
with open(BASE + r"\reviews.json", encoding="utf-8") as f:
    reviews = json.load(f)

brand_map = {b["pk"]: b["fields"]["name"] for b in brands}
review_count = Counter()
for r in reviews:
    review_count[r["fields"]["perfume"]] += 1

# prefer the candidate with more reviews when several perfume-master rows share a name+brand
pm_lookup = {}
for p in perfumes:
    pid = p["pk"]
    fields = p["fields"]
    key = (normalize(fields["name"]), normalize(brand_map.get(fields["brand"], "")))
    price = fields.get("price")
    if price == 0:  # Django default placeholder for "no price recorded", not a real $0 item
        price = None
    rc = review_count.get(pid, 0)
    candidate = (price, rc)
    if key not in pm_lookup:
        pm_lookup[key] = candidate
    else:
        prev_price, prev_rc = pm_lookup[key]
        # prefer a real (non-null) price first, then more reviews
        if (prev_price is None and price is not None) or \
           ((prev_price is None) == (price is None) and rc > prev_rc):
            pm_lookup[key] = candidate

perfume = pd.read_csv("perfume.csv")
perfume["title_norm"] = perfume["title"].map(normalize)
perfume["brand_norm"] = perfume["brand"].map(normalize)

prices = []
for _, row in perfume.iterrows():
    hit = pm_lookup.get((row["title_norm"], row["brand_norm"]))
    prices.append(hit[0] if hit else None)

perfume["price_usd"] = prices
perfume = perfume.drop(columns=["title_norm", "brand_norm"])

n = len(perfume)
matched = perfume["price_usd"].notna().sum()
print(f"price_usd 매칭: {matched}/{n} ({matched/n:.1%})")

perfume.to_csv("perfume.csv", index=False)
print("updated: perfume.csv")

# propagate into perfume_enriched.csv too
enriched = pd.read_csv("perfume_enriched.csv")
enriched = enriched.merge(perfume[["perfume_id", "price_usd"]], on="perfume_id", how="left")
enriched.to_csv("perfume_enriched.csv", index=False)
print("updated: perfume_enriched.csv")

# sanity check: Tam Dao
check = perfume[perfume["perfume_id"].isin([3956, 49104, 32365 if False else 32365])]
print()
print(perfume[perfume["title"].str.contains("Tam Dao", na=False)][["title", "brand", "price_usd"]].to_string())
