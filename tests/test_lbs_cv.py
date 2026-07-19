#!/usr/bin/env python3
"""
Test suite for the LBS CV builder. Run from the repo root:

    python3 -m pytest tests/ -q          # if pytest is available
    python3 tests/test_lbs_cv.py         # standalone, no pytest needed
"""
import json
import os
import re
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "skill", "scripts"))

import build_cv  # noqa: E402
import validate_cv  # noqa: E402

EXAMPLE = os.path.join(ROOT, "skill", "examples", "example_cv.json")
DATA = json.load(open(EXAMPLE, encoding="utf-8"))

_failures = []


def check(name, cond, detail=""):
    if cond:
        print(f"  PASS  {name}")
    else:
        print(f"  FAIL  {name}  {detail}")
        _failures.append(name)


def docx_xml(path, part="word/document.xml"):
    with zipfile.ZipFile(path) as z:
        return z.read(part).decode("utf-8")


# ---------------------------------------------------------------------------
def test_example_is_clean():
    print("\nexample payload passes validation")
    errors, warns, _ = validate_cv.check(DATA, DATA.get("sector"))
    check("zero errors", not errors, errors)
    check("zero warnings", not warns, warns)


def test_validator_catches_violations():
    print("\nvalidator catches LBS rule violations")
    bad = {
        "name": "T", "email": "t@gmail.com",
        "education": [{"start": "2025", "end": "2026",
                       "institution": "London Business School",
                       "lines": ["GMAT: 680"]}],
        "experience": [
            {"start": "2019", "end": "2020", "company": "A",
             "roles": [{"title": "Analyst",
                        "bullets": ["Responsible for various things and I helped."]}]},
            {"start": "2023", "company": "B",
             "roles": [{"title": "Intern", "bullets": ["Analyzed the data"]}]},
        ],
        "additional": [{"label": "Skills", "text": "Microsoft Office"}],
    }
    errors, warns, _ = validate_cv.check(bad, "Consulting")
    joined = " ".join(errors + warns).lower()
    for rule, needle in [
        ("low GMAT", "gmat 680"),
        ("weak opener", "weak opener"),
        ("first person", "first person"),
        ("banned filler", "banned filler"),
        ("reverse chronology", "reverse chronological"),
        ("microsoft office", "microsoft office"),
        ("US spelling", "us spelling"),
        ("non-LBS email", "london.edu"),
        ("missing quantification", "no number"),
    ]:
        check(rule, needle in joined, f"'{needle}' not flagged")


def _minimal(**over):
    d = {"name": "A B", "email": "a@london.edu", "linkedin": "linkedin.com/in/ab",
         "education": [{"start": "2025", "end": "2026",
                        "institution": "London Business School", "lines": []}],
         "experience": [{"start": "2025", "company": "X",
                         "roles": [{"title": "Analyst", "bullets": [
                             "Screened 60+ targets against fund criteria and built the framework "
                             "that shortlisted 4 assets, 2 of which reached exclusivity"]}]}],
         "additional": [{"label": "Languages", "text": "English (native)"}]}
    d.update(over)
    return d


def test_gmat_focus_vs_classic():
    print("\nGMAT Focus and Classic use different scales")

    def gmat(line, sector=None):
        d = _minimal(sector=sector)
        d["education"][0]["lines"] = [line]
        e, w, n = validate_cv.check(d, sector)
        return " ".join(e), " ".join(n)

    err, _ = gmat("GMAT Focus: 665")
    check("665 Focus accepted", "GMAT" not in err, err)
    err, _ = gmat("GMAT Focus: 665", "Private Equity")
    check("665 Focus accepted for PE (655 floor)", "GMAT" not in err, err)
    err, _ = gmat("GMAT Focus: 615", "Private Equity")
    check("615 Focus rejected", "615" in err, err)
    err, _ = gmat("GMAT: 690", "Private Equity")
    check("690 Classic rejected for PE", "690" in err, err)
    err, _ = gmat("GMAT: 740", "Private Equity")
    check("740 Classic accepted for PE", "GMAT" not in err, err)
    err, _ = gmat("GMAT: 710", "Consulting")
    check("710 Classic rejected at the 720 floor", "710" in err, err)
    _, note = gmat("GMAT: 675")
    check("unlabelled score ending in 5 read as Focus", "Focus" in note, note)


def test_shorthand_case():
    print("\nfinancial shorthand casing")
    d = _minimal()
    d["experience"][0]["roles"][0]["bullets"] = [
        "Modelled a c.GBP 50M carve-out and sized a 2.8x return case that underpinned "
        "the binding offer submitted by the fund"]
    _, warns, _ = validate_cv.check(d)
    check("capital M flagged", any("lower-case 'm'" in w for w in warns), warns)

    d["experience"][0]["roles"][0]["bullets"] = [
        "Modelled an 11-figure buyout and sized a 2.8x return case that underpinned "
        "the binding offer submitted by the fund to the vendor"]
    _, warns, _ = validate_cv.check(d)
    check("'11-figure' flagged as vague", any("figure" in w for w in warns), warns)


def test_additional_information_rules():
    print("\nAdditional Information rules")
    d = _minimal(additional=[
        {"label": "Investment Society Equity Analyst", "text": "Financial modelling, DCF"},
        {"label": "Skills", "text": "Financial modelling, Python"},
        {"label": "Languages", "text": "English (native)"}])
    _, warns, _ = validate_cv.check(d)
    check("long label flagged", any("will wrap" in w for w in warns), warns)
    check("duplicated skill flagged", any("Merge them" in w for w in warns), warns)


def test_consistency_is_all_or_nothing():
    print("\ncross-CV consistency")
    good_bullet = ("Screened 60+ targets against fund criteria and built the framework that "
                   "shortlisted 4 assets, 2 of which reached exclusivity")

    def two_employers(a_over=None, b_over=None):
        a = {"start": "2025", "company": "ALPHA CAPITAL", "city": "London", "country": "UK",
             "descriptor": "PE firm, EURO 2b AUM",
             "roles": [{"title": "Analyst", "bullets": [good_bullet]}]}
        b = {"start": "2024", "company": "BETA PARTNERS", "city": "Paris", "country": "France",
             "descriptor": "Advisory boutique, 25 bankers",
             "roles": [{"title": "Associate", "bullets": [good_bullet]}]}
        a.update(a_over or {})
        b.update(b_over or {})
        return _minimal(experience=[a, b])

    e, _, _ = validate_cv.check(two_employers())
    check("consistent CV passes", not e, e)

    e, _, _ = validate_cv.check(two_employers(b_over={"descriptor": ""}))
    check("partial descriptors error", any("Descriptor lines are inconsistent" in x for x in e), e)

    e, _, _ = validate_cv.check(two_employers(b_over={"city": "", "country": ""}))
    check("partial locations error", any("City/country shown on" in x for x in e), e)

    e, _, _ = validate_cv.check(two_employers(b_over={"company": "beta partners"}))
    check("mixed name casing errors", any("casing is mixed" in x for x in e), e)

    e, _, _ = validate_cv.check(two_employers(
        b_over={"roles": [{"title": "Associate", "bullets": [good_bullet + "."]}]}))
    check("partial full stops error", any("end with a full stop" in x for x in e), e)

    e, _, _ = validate_cv.check(two_employers(
        a_over={"roles": [{"title": "Summer Intern", "duration": "8 weeks",
                           "bullets": [good_bullet]}]},
        b_over={"roles": [{"title": "Spring Intern", "bullets": [good_bullet]}]}))
    check("partial internship durations error",
          any("Duration in brackets" in x for x in e), e)

    d = _minimal(additional=[{"label": "Leadership", "text": "VP Events, PE/VC Club"},
                             {"text": "Marathon running (PB 3:12)"}])
    _, w, _ = validate_cv.check(d)
    check("partial Additional labels warn", any("have a label" in x for x in w), w)


def test_bullet_length_bounds():
    print("\nbullet length rules")
    short = {"name": "X", "email": "x@london.edu",
             "education": [{"start": "2025", "institution": "London Business School"}],
             "experience": [{"start": "2024", "company": "C",
                             "roles": [{"title": "Analyst", "bullets": ["Led a team of 4"]}]}],
             "additional": [{"label": "Languages", "text": "English (native)"}]}
    _, warns, _ = validate_cv.check(short)
    check("one-line bullet warned", any("short" in w for w in warns))

    long_b = "Led " + ("a very long and rambling description of activity " * 6)
    short["experience"][0]["roles"][0]["bullets"] = [long_b]
    errors, _, _ = validate_cv.check(short)
    check("three-line bullet errored", any("long" in e for e in errors))


def test_build_produces_one_page():
    print("\nbuild produces a single page")
    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, "cv.docx")
        res = build_cv.build(DATA, out, paper="A4", verbose=False)
        check("file written", os.path.exists(out))
        if res.get("pages") is None:
            print("  SKIP  page count (LibreOffice unavailable)")
        else:
            check("exactly one page", res["pages"] == 1, res)
            check("no density compression needed", res["density"] == 0, res)


def test_format_is_locked():
    print("\nformat constraints are enforced in the .docx")
    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, "cv.docx")
        build_cv.build(DATA, out, paper="A4", verbose=False)
        xml = docx_xml(out)

        check("Arial only", "Calibri" not in xml and 'w:ascii="Arial"' in xml)
        check("no italics", "<w:i/>" not in xml)
        underlines = set(re.findall(r'<w:u w:val="(\w+)"', xml))
        check("no active underline", underlines <= {"none"}, underlines)
        colours = set(re.findall(r'<w:color w:val="([0-9A-Fa-f]{6})"', xml))
        check("black text only", colours <= {"000000"}, colours)

        sizes = sorted({int(s) for s in re.findall(r'<w:sz w:val="(\d+)"', xml)})
        check("only 10pt and 11pt used", set(sizes) <= {20, 22}, sizes)

        sect = re.search(r"<w:pgMar[^/]*/>", xml).group(0)
        left = int(re.search(r'w:left="(\d+)"', sect).group(1))
        right = int(re.search(r'w:right="(\d+)"', sect).group(1))
        check("margins symmetric", left == right, f"{left} vs {right}")

        pg = re.search(r"<w:pgSz[^/]*/>", xml).group(0)
        w = int(re.search(r'w:w="(\d+)"', pg).group(1))
        check("A4 width", w == build_cv.PAPER["A4"][0], w)


def test_letter_paper():
    print("\nLetter paper size")
    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, "cv.docx")
        res = build_cv.build(DATA, out, paper="Letter", verbose=False)
        xml = docx_xml(out)
        pg = re.search(r"<w:pgSz[^/]*/>", xml).group(0)
        check("Letter width", f'w:w="{build_cv.PAPER["Letter"][0]}"' in pg)
        if res.get("pages"):
            check("still one page", res["pages"] == 1, res)


def test_autofit_compresses_then_fails_loudly():
    print("\noverflow handling")
    fat = json.loads(json.dumps(DATA))
    role = fat["experience"][0]["roles"][0]
    role["bullets"] = role["bullets"] * 6
    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, "cv.docx")
        res = build_cv.build(fat, out, paper="A4", verbose=False)
        if res.get("pages") is None:
            print("  SKIP  (LibreOffice unavailable)")
        else:
            check("compressed or reported overflow",
                  res.get("overflow") or res["density"] > 0, res)
            check("never silently returns >1 page as ok",
                  res["pages"] == 1 or res.get("overflow"), res)


def test_content_round_trips():
    print("\ncontent appears in the document")
    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, "cv.docx")
        build_cv.build(DATA, out, paper="A4", verbose=False)
        xml = docx_xml(out)
        text = re.sub(r"<[^>]+>", "", xml)
        for probe in [DATA["name"], DATA["email"], "MERIDIAN CAPITAL PARTNERS",
                      "London Business School", "EDUCATION", "BUSINESS EXPERIENCE",
                      "ADDITIONAL INFORMATION", "Languages"]:
            check(f"contains {probe!r}", probe in text)
        first_bullet = DATA["experience"][0]["roles"][0]["bullets"][0][:40]
        check("first bullet present", first_bullet in text)


def test_skill_metadata():
    print("\nskill packaging")
    md = open(os.path.join(ROOT, "skill", "SKILL.md"), encoding="utf-8").read()
    check("has YAML frontmatter", md.startswith("---"))
    fm = md.split("---")[1]
    check("declares name", re.search(r"^name:\s*lbs-cv\s*$", fm, re.M))
    desc = re.search(r"^description:\s*(.+)$", fm, re.M)
    check("declares description", desc)
    if desc:
        check("description mentions trigger words",
              all(w in desc.group(1).lower() for w in ("lbs", "cv")))
    for f in ["reference/lbs-rules.md", "reference/sector-playbooks.md",
              "reference/action-verbs.md", "scripts/build_cv.py",
              "scripts/validate_cv.py", "examples/example_cv.json"]:
        check(f"bundled {f}", os.path.exists(os.path.join(ROOT, "skill", f)))


def test_intake_form():
    print("\nintake form")
    p = os.path.join(ROOT, "index.html")
    check("exists", os.path.exists(p))
    html = open(p, encoding="utf-8").read()
    check("self-contained (no external requests)",
          not re.search(r'(src|href)=["\']https?://', html))
    for field in ["id=\"name\"", "id=\"email\"", "id=\"sector\"", "id=\"paper\"",
                  "id=\"edu\"", "id=\"exp\"", "id=\"add\""]:
        check(f"has {field}", field in html)
    for sector in ["Private Equity", "Venture Capital", "Hedge Funds", "Consulting",
                   "Investment Banking – Advisory", "Investment Banking – Global Markets",
                   "Asset Management"]:
        check(f"sector option {sector}", sector in html)


if __name__ == "__main__":
    for fn in [v for k, v in sorted(globals().items()) if k.startswith("test_")]:
        fn()
    print()
    if _failures:
        print(f"{len(_failures)} FAILED: {', '.join(_failures)}")
        sys.exit(1)
    print("all checks passed")
