# LBS CV

Turn a messy CV into a one-page **London Business School** formatted CV, with bullets rewritten
to the LBS C-A-R standard and tailored to the sector you are applying to.

Built for LBS students. Free to use, free to share.

---

## Two ways to use it

### 1. The Claude skill (recommended)

Install once, then just talk to Claude.

> *"Here's my CV — build me an LBS version for private equity."*

Claude reads the LBS rules, rewrites every bullet to the C-A-R standard, applies the sector
guidance, validates against the LBS checklist, and hands you a one-page `.docx` and `.pdf`.

**Install**

| Where | How |
|---|---|
| Claude Desktop / Cowork | Download [`dist/lbs-cv.skill`](dist/lbs-cv.skill) → open it → **Save skill** |
| Claude Code | Unzip [`dist/lbs-cv.zip`](dist/lbs-cv.zip) into `~/.claude/skills/` |
| Claude.ai (Projects) | Upload the contents of [`skill/`](skill/) to a Project's knowledge |

### 2. The intake form

If you would rather fill in boxes than write prose, open
[`index.html`](index.html) in any browser — double-click the file, no install, no server, nothing
leaves your machine. Fill it in, click **Copy JSON for Claude**, paste into Claude and say
*"build my LBS CV"*.

The form checks your input live as you type: bullet length against the 1.5–2 line rule, weak
openers, banned filler, missing numbers, GMAT below 720, Microsoft Office, unlabelled languages,
and a running one-page budget.

---

## What it enforces

The LBS format is not a style preference — it is the specification, agreed with recruiters,
and the CV book has a standard. This tool treats it as non-negotiable.

**Locked format.** Arial, 10pt body, 11pt bold name, black only, bold only where the template
uses it, ALL-CAPS section headings with a bottom rule, symmetric margins, years-only dates,
reverse chronological, one page. No italics, no colour, no size games to squeeze content in.

**Bullet standard.** One continuous sentence, 1.5–2 lines, opening with a past-tense action verb
from the LBS action word list, no verb repeated, C-A-R structure weighted to Action and Result,
quantified wherever possible, no first person, no "responsible for".

**Content rules.** Languages as Native/Fluent/Basic. Never Microsoft Office. No chronological
gaps. Financial shorthand: `m`, `b`, `$`, `EURO`, `Sing$`, `AUD` — and lower-case, so `$54b`
not `$54B`.

**GMAT, done properly.** 720+ to include it, 730+ for banking and PE — but the **Focus Edition
is a different scale** and is checked against its own thresholds (645/655), so a strong Focus
score is not wrongly rejected. It will also tell you to label which exam you sat, because a
recruiter reading a Focus score against the Classic scale will mark you down for nothing.

**Descriptors that actually inform.** For a firm nobody knows, describe the company. For a
firm everybody knows, describe the **team** — recruiters know the bank, not which desk you sat
on or what it invests in. Either way, include scale.

**Consistency, enforced across the whole page.** Descriptors, city/country, internship
durations, company name casing, role-level years, Additional Information labels, terminal
punctuation — each is all-or-nothing. A convention applied to three of your four employers is
worse than not applying it at all: the reader infers you ranked them. The validator fails the
build on partial application, and the intake form flags it live as you type.

**One page, honestly.** The builder tightens vertical spacing to fit, and if it still does not
fit it *fails loudly* and tells Claude to cut content — it will not shrink your font behind
your back.

**No invented facts.** Claude rewrites what you give it. If a bullet needs a number you did not
provide, it leaves the number out and asks you for it.

### Sectors covered

Investment Banking – Advisory · Investment Banking – Global Markets · Private Equity ·
Venture Capital · Asset Management · Hedge Funds · Consulting · plus condensed guidance for
Private Wealth, Real Estate, Technology, FinTech, Consumer Goods, Energy, Healthcare,
Industrials, Media, Retail/Luxury and Social Impact.

Each drives which achievements survive the one-page cut, which vocabulary the bullets use,
the GMAT threshold, and what belongs in Additional Information.

---

## Repository layout

```
.
├── index.html                  # browser intake form (self-contained, no dependencies)
├── skill/                      # the installable Claude skill
│   ├── SKILL.md                #   orchestration: how Claude runs the job
│   ├── reference/
│   │   ├── lbs-rules.md        #   the specification — format + writing rules
│   │   ├── sector-playbooks.md #   per-sector guidance
│   │   └── action-verbs.md     #   LBS action word list
│   ├── scripts/
│   │   ├── build_cv.py         #   JSON -> one-page LBS .docx (format is hard-coded)
│   │   └── validate_cv.py      #   rules checker, errors and warnings
│   └── examples/example_cv.json
├── docs/
│   ├── source/                 # original LBS Career Centre PDFs and template
│   └── extracted/              # plain-text extracts, for diffing when LBS updates guidance
├── tests/test_lbs_cv.py        # format lock, validator, one-page, packaging
├── scripts/package_skill.py    # build dist/lbs-cv.skill
└── dist/                       # packaged skill
```

---

## Command line use

The scripts work standalone if you already have a JSON payload.

```bash
pip install python-docx

# check against the LBS rules
python3 skill/scripts/validate_cv.py cv.json --sector "Private Equity"

# build the document
python3 skill/scripts/build_cv.py cv.json "Alex Moreau - CV.docx" --pdf
```

`--paper A4|Letter` overrides the paper size. PDF export and one-page verification need
LibreOffice on the path; without it the builder falls back to a line-budget estimate and says so.

Run the tests:

```bash
python3 tests/test_lbs_cv.py
```

---

## After you generate

1. Open the `.docx` and read it. You are responsible for what is on it.
2. Run it through **[VMock](https://www.vmock.com/lbs)** — target **75–90%** for the CV book.
   You get 10 uploads a year, so do not burn them on drafts.
3. Book a Career Centre, sector lead or peer leader review.
4. Keep the `.docx` as your master. Tailor per application by mirroring the job description's
   terminology — LBS calls this the last 20%.

---

## Contributing

The LBS Career Centre updates its guidance. When it does:

1. Replace the PDFs in `docs/source/`
2. Regenerate `docs/extracted/` and diff it against the previous version
3. Update `skill/reference/*.md` to match
4. Run `python3 tests/test_lbs_cv.py` and re-package

Pull requests welcome, particularly extra sector vocabulary and validator rules that catch
things a career coach flagged on your CV.

---

## Notes and limits

- The `.docx` is the deliverable. LBS and VMock expect Word; the PDF is for your own review.
- VMock scores presentation against the official template. This generator reproduces that
  template's typography and layout, but VMock is a black box — check your presentation score.
- The template this is built from is the **EC / Graduate Masters** one-page format. Two-page
  EMBA, Sloan and Leadership formats are out of scope.
- This is a student-built tool. It is not produced or endorsed by the LBS Career Centre.

## Licence

Tooling: MIT (see [LICENSE](LICENSE)).
The CV guidance in `docs/source/` and the rules derived from it in `skill/reference/` belong to
the **London Business School Career Centre** and are included here for LBS students' own use.
