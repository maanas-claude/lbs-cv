#!/usr/bin/env python3
"""
validate_cv.py - Check a CV JSON payload against the LBS Career Centre rules.

Usage:
    python3 validate_cv.py input.json [--sector "Private Equity"] [--json]

Exit code 1 if there are ERRORs. WARNs are advisory but should normally be fixed.
This is a rules checker, not a writer: it tells the model what to fix.
"""

import argparse
import json
import re
import sys

# ---------------------------------------------------------------------------
# Rule constants drawn from the LBS FAQ / template / example CV
# ---------------------------------------------------------------------------
BULLET_MIN_CHARS = 105      # ~1.5 lines at 10pt Arial on the LBS measure
BULLET_MAX_CHARS = 205      # ~2.0 lines
BULLETS_MAX_PER_ROLE = 5
BULLETS_SOFT_MAX_TOTAL = 14

FIRST_PERSON = re.compile(r"\b(I|my|me|we|our|us)\b", re.I)
WEAK_OPENERS = {
    "responsible", "worked", "helped", "assisted", "involved", "participated",
    "tasked", "duties", "handled", "supported", "was", "did", "acted",
}
BANNED_PHRASES = [
    "responsible for", "duties included", "in charge of", "tasked with",
    "successfully", "various", "several", "a number of", "team player",
    "hard working", "hard-working", "results-driven", "detail-oriented",
    "proven track record", "utilize", "utilized",
]
US_SPELLINGS = {
    "analyze": "analyse", "analyzed": "analysed", "analyzing": "analysing",
    "organize": "organise", "organized": "organised", "organizing": "organising",
    "optimize": "optimise", "optimized": "optimised",
    "realize": "realise", "realized": "realised",
    "recognize": "recognise", "recognized": "recognised",
    "prioritize": "prioritise", "prioritized": "prioritised",
    "modeling": "modelling", "modeled": "modelled",
    "labor": "labour", "center": "centre", "program": "programme",
    "favorable": "favourable", "behavior": "behaviour", "defense": "defence",
    "maximize": "maximise", "minimize": "minimise", "summarize": "summarise",
    "leveraged": "leveraged",
}
# Financial shorthand: LBS wants m / b, "$" for USD, EURO spelled out,
# other dollars specified (Sing$, AUD).
BAD_SHORTHAND = [
    (r"\b\d[\d,\.]*\s?(million|Million|MM|mn|MN)\b", "use 'm' for million (e.g. $25m)"),
    (r"\b\d[\d,\.]*\s?(billion|Billion|bn|BN)\b", "use 'b' for billion (e.g. $1.2b)"),
    (r"€", "write EURO rather than the euro symbol"),
    (r"\bUSD\b", "use $ for US dollars"),
    (r"\bEUR\b", "write EURO in full"),
    (r"\bK\b|\b\d+k\b", "avoid 'k'; write the number or use m/b"),
]
PAST_TENSE_EXCEPTIONS = {
    "led", "built", "drove", "ran", "won", "grew", "wrote", "sold", "spoke",
    "oversaw", "chose", "made", "held", "took", "began", "brought", "sought",
    "set", "cut", "met", "put", "read", "rebuilt", "withdrew", "undertook",
    "overcame", "shortlisted",
}

SECTOR_HINTS = {
    "investment banking - advisory": ["deal", "model", "valuation", "diligence", "pitch", "client", "m&a", "dcf", "lbo", "comparable"],
    "investment banking - global markets": ["trading", "market", "quant", "risk", "hedge", "client", "pricing", "volatility", "portfolio", "python"],
    "private equity": ["lbo", "diligence", "investment", "portfolio", "moic", "irr", "origination", "memorandum", "value creation", "screening"],
    "venture capital": ["start-up", "founder", "sourcing", "diligence", "portfolio", "growth", "market sizing", "thesis", "cohort", "arr"],
    "asset management": ["research", "valuation", "portfolio", "coverage", "thesis", "pitch", "benchmark", "allocation", "equity", "fixed income"],
    "hedge funds": ["pitch", "thesis", "position", "catalyst", "return", "coverage", "short", "long", "screen", "model"],
    "consulting": ["client", "workstream", "stakeholder", "analysis", "recommendation", "diagnostic", "implementation", "workshop", "hypothesis", "team"],
}


def _sector_key(s):
    if not s:
        return None
    k = s.strip().lower().replace("–", "-").replace("—", "-")
    k = re.sub(r"\s*-\s*", " - ", k)
    aliases = {
        "ib advisory": "investment banking - advisory",
        "ibd": "investment banking - advisory",
        "m&a": "investment banking - advisory",
        "markets": "investment banking - global markets",
        "sales and trading": "investment banking - global markets",
        "s&t": "investment banking - global markets",
        "pe": "private equity",
        "vc": "venture capital",
        "growth equity": "venture capital",
        "am": "asset management",
        "hf": "hedge funds",
    }
    return aliases.get(k, k)


def check(data, sector=None):
    errors, warns, notes = [], [], []
    E, W, N = errors.append, warns.append, notes.append

    # ---- header ----
    if not data.get("name"):
        E("Missing name.")
    if not data.get("email"):
        E("Missing email (LBS format expects your @london.edu address).")
    elif "london.edu" not in str(data["email"]).lower():
        W("Email is not an @london.edu address; the LBS template expects it.")
    if not data.get("linkedin"):
        W("No LinkedIn URL. The LBS format includes a customised LinkedIn URL in the header.")
    elif re.search(r"/in/[^/]*\d{4,}", str(data["linkedin"])):
        W("LinkedIn URL looks like the default one with trailing digits - customise it.")

    # ---- education ----
    edu = data.get("education") or []
    if not edu:
        E("No education section.")
    if edu and "london business school" not in str(edu[0].get("institution", "")).lower():
        W("LBS should normally be the first (most recent) education entry.")
    for e in edu:
        for line in (e.get("lines") or []):
            m = re.search(r"GMAT[:\s]*(\d{3})", str(line))
            if m and int(m.group(1)) < 720:
                E(f"GMAT {m.group(1)} listed. LBS guidance: only include if 720+ (730+ for IB/PE).")
            m = re.search(r"GRE[:\s]", str(line))
            if m:
                N("GRE included - only keep it if the scores are high.")

    # ---- experience ----
    exp = data.get("experience") or []
    if not exp:
        E("No business experience section.")

    total_bullets = 0
    verbs_used = []
    all_years = []

    for c in exp:
        cname = c.get("company", "?")
        if not c.get("start"):
            E(f"{cname}: missing start year.")
        for y in (c.get("start"), c.get("end")):
            if y and re.fullmatch(r"\d{4}", str(y).strip()):
                all_years.append(int(y))
        if re.search(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\w*\b",
                     f"{c.get('start','')} {c.get('end','')}"):
            E(f"{cname}: dates use months. LBS format is years only.")
        roles = c.get("roles") or []
        if not roles:
            E(f"{cname}: no role listed.")
        if len(roles) > 1 and not any(r.get("start") for r in roles):
            W(f"{cname}: multiple roles but no per-role years - add them to show progression.")
        for r in roles:
            title = str(r.get("title", ""))
            if not title:
                E(f"{cname}: a role has no title.")
            bl = [str(b).strip() for b in (r.get("bullets") or []) if str(b).strip()]
            total_bullets += len(bl)
            if not bl:
                E(f"{cname} / {title}: no bullets.")
            if len(bl) > BULLETS_MAX_PER_ROLE:
                W(f"{cname} / {title}: {len(bl)} bullets. LBS guidance is 4-5 per role.")
            for b in bl:
                _check_bullet(b, f"{cname} / {title}", E, W, N, verbs_used)

    if total_bullets > BULLETS_SOFT_MAX_TOTAL:
        W(f"{total_bullets} bullets in total - likely to overflow one page. Aim for 10-14.")

    # verb repetition
    seen = {}
    for v in verbs_used:
        seen[v] = seen.get(v, 0) + 1
    for v, n in seen.items():
        if n > 1:
            W(f"Action verb '{v}' used {n} times. LBS wants a range of verbs across bullets.")

    # chronology gaps
    if all_years:
        yrs = sorted(set(all_years))
        for a, b in zip(yrs, yrs[1:]):
            if b - a > 1:
                W(f"Possible chronological gap between {a} and {b}. LBS: no unaccounted time periods.")
    # reverse chronological order
    starts = [int(c["start"]) for c in exp
              if str(c.get("start", "")).strip().isdigit()]
    if starts != sorted(starts, reverse=True):
        E("Experience is not in reverse chronological order (most recent first).")

    # ---- additional information ----
    add = data.get("additional") or []
    if not add:
        E("No Additional Information section. LBS treats this as a strategic section.")
    add_text = " ".join(
        a if isinstance(a, str) else f"{a.get('label','')} {a.get('text','')}" for a in add
    )
    if add and not re.search(r"\b(native|fluent|basic)\b", add_text, re.I):
        W("Languages not categorised as Native / Fluent / Basic (LBS requires these three labels).")
    if re.search(r"microsoft office|ms office|\bword\b|powerpoint", add_text, re.I):
        E("Remove Microsoft Office from skills - LBS explicitly says not to list it.")
    generic = [g for g in ("reading", "travelling", "traveling", "music", "movies", "films", "cooking", "sports")
               if re.search(rf"\b{g}\b", add_text, re.I)]
    if generic:
        W(f"Generic interests without specificity: {', '.join(generic)}. Make them a talking point "
          f"(achievement, level, scale) or drop them.")

    # ---- sector fit ----
    key = _sector_key(sector or data.get("sector"))
    if key in SECTOR_HINTS:
        corpus = " ".join(
            str(b) for c in exp for r in (c.get("roles") or []) for b in (r.get("bullets") or [])
        ).lower() + " " + add_text.lower()
        hits = [h for h in SECTOR_HINTS[key] if h in corpus]
        if len(hits) < 3:
            W(f"Sector '{sector or data.get('sector')}': only {len(hits)} of the expected "
              f"vocabulary cues appear ({', '.join(hits) or 'none'}). Echo the sector's language more.")
        else:
            N(f"Sector vocabulary present: {', '.join(hits[:8])}.")

    return errors, warns, notes


def _check_bullet(b, where, E, W, N, verbs_used):
    tag = f"{where}: \"{b[:60]}...\"" if len(b) > 60 else f"{where}: \"{b}\""

    if b.endswith("."):
        W(f"{tag} ends with a full stop - LBS bullets do not take terminal punctuation.")
    if len(b) < BULLET_MIN_CHARS:
        W(f"{tag} is short (~{len(b)} chars). LBS wants 1.5-2 full lines; add the result or scale.")
    if len(b) > BULLET_MAX_CHARS:
        E(f"{tag} is long (~{len(b)} chars), over 2 lines. Tighten it.")
    if b.count(";") >= 2 or b.count(" and ") >= 3:
        W(f"{tag} reads as several sentences. LBS wants one continuous sentence.")

    first = re.split(r"[\s,]", b.strip())[0]
    verbs_used.append(first.lower())
    if not first[:1].isupper():
        E(f"{tag} does not start with a capitalised action verb.")
    if first.lower() in WEAK_OPENERS:
        E(f"{tag} starts with a weak opener '{first}'. Use an impactful action verb.")
    elif not (first.lower().endswith("ed") or first.lower() in PAST_TENSE_EXCEPTIONS):
        W(f"{tag} opener '{first}' may not be past tense (use present tense only for a current role).")

    if FIRST_PERSON.search(b):
        E(f"{tag} uses first person. Remove I/my/we/our.")
    for p in BANNED_PHRASES:
        if p in b.lower():
            E(f"{tag} contains banned filler '{p}'.")
    for us, uk in US_SPELLINGS.items():
        if re.search(rf"\b{us}\b", b, re.I):
            W(f"{tag} uses US spelling '{us}' -> '{uk}' (UK English for UK roles).")
    for pat, msg in BAD_SHORTHAND:
        if re.search(pat, b):
            W(f"{tag} financial shorthand: {msg}.")
    if not re.search(r"\d", b):
        W(f"{tag} has no number. LBS wants quantified results wherever possible.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("--sector")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    data = json.load(open(a.input, encoding="utf-8"))
    errors, warns, notes = check(data, a.sector)

    if a.json:
        print(json.dumps({"errors": errors, "warnings": warns, "notes": notes}, indent=2))
    else:
        for label, items in (("ERROR", errors), ("WARN", warns), ("NOTE", notes)):
            for i in items:
                print(f"[{label}] {i}")
        print(f"\n{len(errors)} errors, {len(warns)} warnings.")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
