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
BULLET_MAX_CHARS = 205      # ~2.0 lines - LBS says "no more, no less"
BULLET_HARD_MAX = 240       # beyond this it is unambiguously 3 lines
BULLETS_MAX_PER_ROLE = 5
BULLETS_SOFT_MAX_TOTAL = 14

# GMAT thresholds. The Focus Edition uses a different scale to the Classic exam:
# 655 Focus is roughly 720 Classic, 685 Focus is roughly 750 Classic. Applying the
# Classic 720/730 cut-off to a Focus score wrongly rejects strong candidates.
GMAT_CLASSIC_MIN = 720
GMAT_CLASSIC_MIN_STRICT = 730     # IB Advisory, Global Markets, PE
GMAT_FOCUS_MIN = 645
GMAT_FOCUS_MIN_STRICT = 655
STRICT_GMAT_SECTORS = {
    "investment banking - advisory",
    "investment banking - global markets",
    "private equity",
}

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
    (r"\d[\d,\.]*\s?M\b", "LBS shorthand for million is lower-case 'm' (e.g. GBP 50m, not 50M)"),
    (r"\d[\d,\.]*\s?B\b", "LBS shorthand for billion is lower-case 'b' (e.g. $54b, not $54B)"),
    (r"€", "write EURO rather than the euro symbol"),
    (r"\bUSD\b", "use $ for US dollars"),
    (r"\bEUR\b", "write EURO in full"),
    (r"\bK\b|\b\d+k\b", "avoid 'k'; write the number or use m/b"),
    (r"\b\d{1,2}-figure\b", "vague scale ('11-figure'). Give a range or band instead"),
]
PAST_TENSE_EXCEPTIONS = {
    "led", "built", "drove", "ran", "won", "grew", "wrote", "sold", "spoke",
    "oversaw", "chose", "made", "held", "took", "began", "brought", "sought",
    "set", "cut", "met", "put", "read", "rebuilt", "withdrew", "undertook",
    "overcame", "shortlisted",
}

SECTOR_HINTS = {
    "investment banking - advisory": [
        "deal", "model", "valuation", "diligence", "pitch", "client", "m&a", "dcf", "lbo",
        "comparable", "precedent", "sell-side", "buy-side", "mandate", "memorandum",
        "management presentation", "synergies", "acquisition", "merger", "accretion",
    ],
    "investment banking - global markets": [
        "trading", "market", "quant", "risk", "hedge", "client", "pricing", "volatility",
        "portfolio", "python", "benchmark", "execution", "liquidity", "spread", "derivative",
        "fixed income", "simulation", "p&l",
    ],
    "private equity": [
        "lbo", "diligence", "investment", "portfolio", "moic", "irr", "origination",
        "memorandum", "value creation", "screening", "buyout", "exclusivity", "sponsor",
        "carve-out", "bolt-on", "take-private", "investment committee", "returns", "exit",
        "portco", "co-investment", "leverage", "entry multiple",
    ],
    "venture capital": [
        "start-up", "founder", "sourcing", "diligence", "portfolio", "growth", "market sizing",
        "thesis", "cohort", "arr", "term sheet", "cap table", "series", "unit economics",
        "churn", "ecosystem", "scaling",
    ],
    "asset management": [
        "research", "valuation", "portfolio", "coverage", "thesis", "pitch", "benchmark",
        "allocation", "equity", "fixed income", "dcf", "comparables", "recommendation",
        "screen", "conviction", "stock",
    ],
    "hedge funds": [
        "pitch", "thesis", "position", "catalyst", "return", "coverage", "short", "long",
        "screen", "model", "downside", "sizing", "drawdown", "idea", "conviction", "trade",
    ],
    "consulting": [
        "client", "workstream", "stakeholder", "analysis", "recommendation", "diagnostic",
        "implementation", "workshop", "hypothesis", "team", "steering", "roadmap",
        "prioritis", "engagement", "initiative", "benchmarking", "operating model",
    ],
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
    strict = _sector_key(sector or data.get("sector")) in STRICT_GMAT_SECTORS
    for e in edu:
        for line in (e.get("lines") or []):
            _check_gmat(str(line), strict, E, W, N)
            if re.search(r"GRE[:\s]", str(line)):
                N("GRE included - only keep it if the scores are high.")
            if re.search(r"\bGPA\b", str(line), re.I):
                N("GPA included. LBS: GPA is not standardised across countries - "
                  "keep it only if very high or explicitly asked for.")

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
    # a label that wraps costs a whole line of a one-page CV
    for a in add:
        if isinstance(a, dict) and len(str(a.get("label", ""))) > 18:
            W(f"Additional Information label '{a['label']}' is long and will wrap onto a "
              f"second line. Shorten it.")

    # duplicated skills across labels waste space
    tokens = {}
    for a in add:
        if not isinstance(a, dict):
            continue
        for t in re.split(r"[,;/]", str(a.get("text", ""))):
            t = t.strip().lower()
            if 3 < len(t) < 30:
                tokens.setdefault(t, []).append(a.get("label", "?"))
    for t, labels in tokens.items():
        if len(set(labels)) > 1:
            W(f"'{t}' appears under both {' and '.join(sorted(set(labels)))}. Merge them.")

    generic = [g for g in ("reading", "travelling", "traveling", "music", "movies", "films", "cooking", "sports")
               if re.search(rf"\b{g}\b", add_text, re.I)]
    if generic:
        W(f"Generic interests without specificity: {', '.join(generic)}. Make them a talking point "
          f"(achievement, level, scale) or drop them.")

    # ---- cross-CV consistency ----
    _check_consistency(data, E, W, N)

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


def _check_consistency(data, E, W, N):
    """
    A CV is read as a whole. Anything applied to some entries but not others reads as an
    oversight at best, and as a ranking of your own employers at worst. Every one of these
    is all-or-nothing.
    """
    exp = data.get("experience") or []
    edu = data.get("education") or []

    def allnone(items, pred, label, fix, severity=E):
        present = [i for i in items if pred(i)]
        if items and present and len(present) != len(items):
            missing = [i for i in items if not pred(i)]
            severity(f"Inconsistent {label}: {len(present)} of {len(items)} have it. {fix} "
                     f"Missing on: {', '.join(missing) if isinstance(missing[0], str) else ''}"
                     .strip())

    # --- descriptors: the big one ---
    names = [str(c.get("company", "?")) for c in exp]
    have = [n for n, c in zip(names, exp) if str(c.get("descriptor", "")).strip()]
    if exp and have and len(have) != len(exp):
        without = [n for n, c in zip(names, exp) if not str(c.get("descriptor", "")).strip()]
        E(f"Descriptor lines are inconsistent: {len(have)} of {len(exp)} employers have one "
          f"(missing on {', '.join(without)}). Give every employer a descriptor or none at all "
          f"- a partial set reads as a ranking of your own employers. If a firm is too well "
          f"known to need one, describe the team or desk instead.")

    # --- company location ---
    loc = [n for n, c in zip(names, exp) if c.get("city") or c.get("country")]
    if exp and loc and len(loc) != len(exp):
        E(f"City/country shown on {len(loc)} of {len(exp)} employers. Show it on all or none.")

    # --- education location ---
    enames = [str(e.get("institution", "?")) for e in edu]
    eloc = [n for n, e in zip(enames, edu) if e.get("city") or e.get("country")]
    if edu and eloc and len(eloc) != len(edu):
        W(f"City/country shown on {len(eloc)} of {len(edu)} education entries. "
          f"Show it on all or none.")

    # --- internship durations ---
    roles = [r for c in exp for r in (c.get("roles") or [])]
    interns = [r for r in roles
               if re.search(r"intern|summer|spring|placement", str(r.get("title", "")), re.I)]
    withdur = [r for r in interns if str(r.get("duration", "")).strip()]
    if interns and withdur and len(withdur) != len(interns):
        E(f"Duration in brackets on {len(withdur)} of {len(interns)} internships. "
          f"LBS wants it on internships - apply it to all of them.")

    # --- company name casing ---
    caps = [n for n in names if n and n.upper() == n]
    if names and caps and len(caps) != len(names):
        E(f"Company name casing is mixed: {len(caps)} of {len(names)} are in CAPS. "
          f"Pick one and apply it throughout.")

    # --- Additional Information labels ---
    add = data.get("additional") or []
    labelled = [a for a in add if isinstance(a, dict) and str(a.get("label", "")).strip()]
    if add and labelled and len(labelled) != len(add):
        W(f"{len(labelled)} of {len(add)} Additional Information entries have a label. "
          f"Label all of them or none - the two-column layout breaks otherwise.")

    # --- bullet terminal punctuation ---
    bullets = [str(b).strip() for r in roles for b in (r.get("bullets") or []) if str(b).strip()]
    stops = [b for b in bullets if b.endswith(".")]
    if bullets and stops and len(stops) != len(bullets):
        E(f"{len(stops)} of {len(bullets)} bullets end with a full stop. "
          f"LBS bullets take none - remove them all.")

    # --- role-level dates within a multi-role employer ---
    for c in exp:
        rs = c.get("roles") or []
        if len(rs) > 1:
            dated = [r for r in rs if str(r.get("start", "")).strip()]
            if dated and len(dated) != len(rs) - 1 and len(dated) != len(rs):
                W(f"{c.get('company','?')}: some roles carry years and others do not. "
                  f"Date every role except the most recent (its dates are implied by the "
                  f"employer line), or date them all.")

    # --- date range style ---
    spans = [(c.get("start"), c.get("end")) for c in exp if c.get("start")]
    ranged = [s for s in spans if s[1] and s[1] != s[0]]
    single = [s for s in spans if not s[1] or s[1] == s[0]]
    if ranged and single:
        N(f"{len(single)} single-year and {len(ranged)} multi-year entries. That is fine if "
          f"the short roles really were within one year - just check it is accurate.")


def _check_gmat(line, strict, E, W, N):
    """Handle both GMAT Classic and GMAT Focus Edition, which use different scales."""
    found = False
    for m in re.finditer(r"GMAT(?:\s+(Focus|Classic))?[^0-9]{0,12}(\d{3})", line, re.I):
        found = True
        variant = (m.group(1) or "").lower()
        score = int(m.group(2))
        # Focus Edition scores end in 5 (205-805); Classic scores end in 0 (200-800).
        is_focus = variant == "focus" or (not variant and score % 10 == 5)
        if is_focus:
            floor = GMAT_FOCUS_MIN_STRICT if strict else GMAT_FOCUS_MIN
            label = "GMAT Focus"
            if not variant:
                N(f"Score {score} looks like GMAT Focus (Focus scores end in 5, Classic in 0). "
                  f"Label it explicitly - 'GMAT Focus: {score}' - so recruiters do not "
                  f"misread it against the Classic scale.")
        else:
            floor = GMAT_CLASSIC_MIN_STRICT if strict else GMAT_CLASSIC_MIN
            label = "GMAT"
        if score < floor:
            E(f"{label} {score} listed, below the {floor} threshold"
              f"{' for this sector' if strict else ''}. LBS: leave it off.")

    # Two scores from the same sitting shown together is fine, but only if both clear the bar
    if found and len(re.findall(r"GMAT", line, re.I)) > 1:
        N("Two GMAT scores shown. Keep both only if both are above threshold and the "
          "line still fits; otherwise show the stronger one.")

    if re.search(r"\bpercentile\b", line, re.I) and not found:
        N("Percentile quoted without the score it belongs to - make the pairing explicit.")


def _check_bullet(b, where, E, W, N, verbs_used):
    tag = f"{where}: \"{b[:60]}...\"" if len(b) > 60 else f"{where}: \"{b}\""

    if b.endswith("."):
        W(f"{tag} ends with a full stop - LBS bullets do not take terminal punctuation.")
    if len(b) < BULLET_MIN_CHARS:
        W(f"{tag} is short (~{len(b)} chars). LBS wants 1.5-2 full lines; add the result or scale.")
    elif len(b) > BULLET_HARD_MAX:
        E(f"{tag} is ~{len(b)} chars, which runs to 3+ lines. LBS is explicit: 1.5-2 lines, "
          f"no more. Split the achievement or cut the weakest clause.")
    elif len(b) > BULLET_MAX_CHARS:
        W(f"{tag} is ~{len(b)} chars, slightly over 2 lines. Trim to under {BULLET_MAX_CHARS}.")
    if b.count(";") >= 2 or b.count(" and ") >= 3:
        W(f"{tag} reads as several sentences. LBS wants one continuous sentence.")
    if b.count(",") >= 6:
        W(f"{tag} is a comma-chained list of tasks. LBS wants one achievement per bullet, "
          f"not everything you did.")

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
