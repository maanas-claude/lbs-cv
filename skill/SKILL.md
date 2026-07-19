---
name: lbs-cv
description: "Build a London Business School formatted CV. USE THIS WHENEVER someone uploads or pastes a CV/resume and wants it in LBS format, asks for an 'LBS CV', mentions the LBS template or CV book, pastes a JSON payload from the LBS CV intake form, or asks to tailor their CV for investment banking, private equity, venture capital, asset management, hedge funds, consulting or another sector as an LBS student. Rewrites bullets to the LBS C-A-R standard, applies sector-specific guidance, and produces a one-page .docx in the locked LBS format."
license: Provided for London Business School students. LBS content belongs to the LBS Career Centre.
---

# LBS CV builder

Turn raw career information into a one-page CV in the London Business School Career Centre
format, with bullets rewritten to the LBS standard and tailored to a target sector.

## The one rule that matters

**The LBS guidance is not advisory. It is the specification.** `reference/lbs-rules.md` is the
authority on every formatting and writing question. Read it before you write a single bullet.
If your judgement and the LBS rules disagree, the LBS rules win — including when the person asks
for something that breaks them. Tell them what the rule is and why, then do it the LBS way.

## Workflow

### Step 0 — read the rules

Read `reference/lbs-rules.md` in full. Then read the sector section of
`reference/sector-playbooks.md` for the person's target sector. Keep `reference/action-verbs.md`
open for verb selection.

### Step 1 — collect the input

Three ways in. Detect which applies.

**(a) They uploaded or pasted an existing CV.** Extract everything: names, dates, employers,
titles, every responsibility and achievement, education, extra-curriculars, languages, skills.
Do not discard detail at this stage — you need the raw material to build C-A-R bullets from.

**(b) They pasted a JSON payload** (from `intake/index.html` — it starts with `{"paper":` or
`{"name":`). Load it directly. It is already in schema.

**(c) They have nothing prepared.** Point them at the intake form:
`intake/index.html` — open it in a browser, fill it in, click "Copy JSON for Claude", paste back.
Or just interview them section by section. Ask for the raw, messy version of each role, including
numbers they think are boring. Boring numbers make good bullets.

### Step 2 — establish the target sector

Ask if it is not already clear, offering: Investment Banking – Advisory, Investment Banking –
Global Markets, Private Equity, Venture Capital, Asset Management, Hedge Funds, Consulting, Other.
Every downstream decision — which achievements survive, which vocabulary is used, what goes in
Additional Information — depends on this.

### Step 3 — rewrite the bullets

This is the work. For each role, take everything they told you and produce **4–5 bullets** that
each satisfy every rule in `lbs-rules.md` §3. In practice, for each bullet:

1. Identify the **Challenge** — what problem or opportunity existed.
2. Identify **your Action** — what *this person* specifically did, not what the team did.
3. Identify the **Result** — quantified. Money, percentage, headcount, time, rank, volume.
4. Compress to one sentence of 1.5–2 lines (~110–200 characters), opening with a past-tense
   action verb not used elsewhere on the CV, in the target sector's vocabulary.

Then generate **three candidate versions of each bullet and pick the strongest** on: does the
result land, is the action specific to this person, does it use sector language, is it the right
length. Do not show the person the candidates — show the winner.

**Never invent numbers.** If a bullet needs quantification and you were not given any, write the
bullet without it and add it to a "questions for you" list at the end: *"Bullet 2 under Meridian
would be much stronger with the deal size — do you have it?"*

Prune ruthlessly. The one-page constraint means the weakest achievement of each role does not
make it. Older and less relevant roles get fewer bullets — two is fine for an internship from
four years ago.

### Step 3a — sweep for consistency

Before you look at anything else, read the whole CV as a shape. Every convention in
`lbs-rules.md` §6a is all-or-nothing: descriptors, city/country, internship durations, company
name casing, role-level years, Additional Information labels, date separators, currency style,
tense. A convention applied to three of four employers is worse than not applying it at all —
it reads as a judgement you made about the fourth.

The usual failure is drift: the first employer is written carefully and the last is rushed.
Check the page bottom-up as well as top-down.

### Step 4 — education and additional information

Apply `lbs-rules.md` §4 and §6 and the sector playbook. Common corrections you should make
without being asked: drop a GMAT below 720; remove Microsoft Office; relabel languages as
Native/Fluent/Basic; make generic interests specific or cut them; add the sector-relevant club,
certification or competition if the person mentioned one in passing.

### Step 5 — validate

Write the payload to `cv.json`, then:

```bash
python3 scripts/validate_cv.py cv.json --sector "Private Equity"
```

**Fix every ERROR.** Fix every WARN unless you have a specific reason not to, and say what it is.
Re-run until clean.

### Step 6 — build

```bash
python3 scripts/build_cv.py cv.json "Firstname Lastname - CV.docx" --pdf
```

The script enforces the locked format and auto-tightens vertical density to reach one page.
Read its output:

- `[ok] one page at density level 0` — ideal.
- `[ok] one page at density level 3+` — it fits but it is cramped. Cut a bullet and rebuild.
- `[FAIL] still 2 pages` — **do not touch the format.** Cut content: drop the weakest bullet,
  shorten the longest ones, trim Additional Information. Rebuild.
- `[warn] LibreOffice not available` — the page count could not be verified. Say so explicitly
  and tell the person to check the page count when they open the file.

### Step 7 — deliver

Give them the .docx (and the PDF if it built). Then, briefly:

- what you changed and why, for the two or three most significant rewrites
- the "questions for you" list — missing numbers, unverifiable claims, gaps in the timeline
- the reminder: run it through **VMock** (vmock.com/lbs), target **75–90%** for the CV book,
  and keep the .docx as the master since Word is what LBS and VMock expect

Do not paste the whole CV back as text unless asked. They have the file.

## Schema

```jsonc
{
  "paper": "A4",                       // or "Letter"
  "sector": "Private Equity",
  "name": "Alex Moreau",
  "email": "amoreau.mfa2026@london.edu",
  "phone": "+44 (0) 7700 900123",
  "linkedin": "linkedin.com/in/alexmoreau",
  "location": "London, UK",              // optional, joins the contact line

  "education": [
    {
      "start": "2025", "end": "2026",
      "institution": "London Business School",
      "city": "London", "country": "UK",
      "lines": ["Reading for Masters in Financial Analysis; GMAT 740", "Electives: ..."]
    }
  ],

  "experience": [
    {
      "start": "2024", "end": "2025",
      "company": "MERIDIAN CAPITAL PARTNERS",
      "city": "London", "country": "UK",
      // descriptor = the company OR the team/desk. For a well-known firm, describe the team:
      // "Infrastructure Debt - EURO 12b AUM across brownfield energy and transport"
      // ALL-OR-NOTHING: every employer gets a descriptor, or none does. See lbs-rules.md 6a.
      "descriptor": "Mid-market private equity firm, EURO 2.4b AUM",
      "roles": [
        {
          // a conversion outcome or selectivity belongs in the title, not in a bullet:
          // "Spring Intern - received summer return offer"
          "title": "Investment Analyst",
          "start": "2024", "end": "2025",    // only when showing progression within one employer
          "duration": "3 months",            // internships only
          "bullets": ["Screened 60+ targets against ...", "..."]
        }
      ]
    }
  ],

  "additional": [
    {"label": "Leadership", "text": "VP Events, LBS PE/VC Club; organised ..."},
    {"label": "Languages",  "text": "English (native), French (fluent), German (basic)"}
  ]
}
```

Company names in CAPS. Dates are four-digit years, never months. Omit `end` for a single-year
role. Omit any field you do not have rather than leaving it empty.

The same employer can appear as **two separate blocks** when the stints were non-continuous
(a spring internship one year, a summer internship the next). That is correct, not a duplication
to merge, and the gap between them is not a CV gap.

An `additional` **label may be a role title** ("Equity Analyst", "Student Ambassador") rather
than a category, when the position itself is the credential. Keep labels short — one that wraps
to a second line costs a whole line of the page.

## What you must not do

- Change fonts, sizes, colours, italics, underline, or asymmetric margins to make content fit
- Let the CV run to two pages
- Invent a number, client, title, date or achievement
- Write a bullet that is one line, or three
- Reuse an action verb
- Leave a GMAT under 720 on the page
- Add a photo, a personal statement, a skills bar, or any section not in the LBS template
