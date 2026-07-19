# LBS CV rules (non-negotiable)

Distilled from the LBS Career Centre: General CV FAQs, CV Essentials, the EC CV template,
the annotated example CV, the CAR model sheet, and the Additional Information examples.
Where this file and your instinct disagree, this file wins.

## 1. Format (locked)

| Item | Rule |
|---|---|
| Length | **Exactly one page.** No exceptions. |
| Font | Arial only, throughout |
| Body size | 10pt |
| Name | 11pt, bold, centred |
| Colour | Black only |
| Emphasis | Bold only, and only where the template uses it (name, contact line, section headings, dates, institution/company, company descriptor, job title, Additional Information labels). **No italics, no underline, no colour, no size changes.** |
| Section headings | ALL CAPS, bold, with a single thin bottom rule |
| Margins | Left = right, always symmetric. Top/bottom may tighten to fit one page. |
| Dates | Years only, never months. Left column, tab to 2.54cm. |
| Order | Reverse chronological throughout |
| Photo | Never |

The generator (`scripts/build_cv.py`) enforces all of this. Do not hand-edit the .docx.

## 2. Structure

```
Name Surname                          (11pt bold, centred)
xxx@london.edu   +44 (0) xxx   linkedin.com/in/xxx   (10pt bold, centred)

EDUCATION
2025 - 2026    London Business School, London, UK
               Reading for <degree>; GMAT <only if 720+>
               Electives / scholarships / prizes
2021 - 2024    Undergraduate University, City, Country
               Degree, classification, distinctions

BUSINESS EXPERIENCE
2024 - 2025    COMPANY NAME, City, Country
               One-line company descriptor (only if not widely known)
               Job Title
               • bullet
               • bullet
2023           COMPANY NAME, City, Country
               Company descriptor
               Summer Analyst (3 months)
               • bullet

ADDITIONAL INFORMATION
Label          text
Languages      English (native), French (fluent), German (basic)
```

## 3. Bullets — the thing that actually gets marked

**Every bullet is one continuous sentence, 1.5 to 2 lines long. No more, no less.**
That is roughly **110–200 characters**. A one-line bullet is a fail; a three-line bullet is a fail.

Each bullet must:

1. **Start with a past-tense action verb** (present tense only for a current role). Pull from `action-verbs.md`.
2. **Follow C-A-R**, weighted to A and R: what the challenge was → what *you* did → what resulted, quantified.
3. **Contain a number** wherever remotely possible: £/$/EURO, %, headcount, deal size, time saved, rank.
4. **Show achievement, not duty.** "Indicates major tasks through achievements" — not a job description.
5. **Use a different verb from every other bullet.** Repetition is penalised.
6. **Carry no terminal full stop.**
7. **Echo the target sector's vocabulary** (see `sector-playbooks.md`).

Never write: "Responsible for", "Duties included", "In charge of", "Tasked with",
"Successfully", "Various", "Several", "Team player", "Results-driven", "Proven track record".
Never use first person (I, my, we, our).

**4–5 bullets per role** on average. Total across the CV: 10–14 is the realistic one-page budget.

### Worked C-A-R example (from LBS)

> **Challenge:** Group Customer Management needed to implement a new customer management strategy, with people and IT capabilities in place to deliver the benefits.
> **Action:** Defined work plans, milestones and deliverables for two workstreams; mobilised the teams; monitored progress and resolved issues; prepared updates for the Customer Operations Director.
> **Result:** EURO 50m to the bottom line; roadmap delivered; development programme defined for 500 staff.
>
> **Bullet:** *Managed multiple teams to tight deadlines to implement a customer management and development strategy for 500 staff, creating EURO 50m in value*

## 4. Education

- LBS first, then most recent prior degree, reverse chronological.
- **GMAT: include only if above 720.** Above 730 for IB Advisory, Global Markets and PE.
- GRE only if high; state the breakdown (e.g. GRE 164V / 164Q / 4.8AW).
- GPA only if very high or explicitly requested — it is not standardised across countries.
- Academic prizes and scholarships go here, with value or competitiveness where it helps
  (e.g. "Military scholarship, GBP 10,000 towards fees"). Prioritise; do not write a shopping list.
- Only mention specialism or thesis if it is relevant and differentiating.

## 5. Business experience

- Company name in CAPS, then City, Country.
- **Company descriptor**: one line, only for organisations that are not widely recognised.
  Include scale metrics — turnover, AUM, headcount, deal or project size.
- Use a **generic job title** ("Associate") rather than a narrow internal one
  ("Financial Planning Associate"), unless the specific title is relevant to the target role.
- Several roles at one employer: show each title with its own years to demonstrate progression.
  The overall span sits against the company name; do **not** repeat the years on the most recent role.
- Internships: state the duration in brackets — "Summer Analyst (3 months)".
- **No chronological gaps.** Every period must be accounted for; use volunteering, study or travel.
- Name-dropping well-known clients is fine where there is no confidentiality issue.

## 6. Additional Information

This section is strategic, not filler. It is where the recruiter decides you are a person.

- Group similar things under bold labels: Leadership, Investing, Projects, Volunteering,
  Training, Interests, Tech Skills, Languages. Change the labels to fit the story.
- Demonstrate leadership and impact outside the workplace; show drive and achievement even in hobbies.
- Be specific. "Reading, travelling, music" is worthless. "Half marathon, PB 1:38" is a talking point.
- **Languages must be labelled Native, Fluent or Basic.** Nothing else.
- **Never list Microsoft Office.** Do list R, Python, SQL, VBA, Bloomberg, Capital IQ where true.
- Include sector-relevant certifications, courses and conferences — especially if you are switching in.
- Avoid repeating information already in the experience section.

## 7. Financial shorthand

| Meaning | Write |
|---|---|
| Million | `m` (e.g. `$25m`) |
| Billion | `b` (e.g. `$1.2b`) |
| US dollars | `$` |
| Euros | `EURO` (spelled out, not `€` or `EUR`) |
| Other dollar currencies | Specify: `Sing$`, `AUD` |

## 8. Language and spelling

- **UK English** for UK roles: analysed, organised, optimised, modelling, programme, centre.
- No typos. In IB Advisory in particular, a typo is treated as evidence against you.
- Prefer concrete nouns over abstractions. If a phrase could appear on anyone's CV, cut it.

## 9. Truthfulness

Refine wording, sharpen verbs, restructure to C-A-R, and surface numbers the person supplied.
**Never invent a figure, client, deal size, title or date.** If a bullet has no quantification
and the person gave none, flag it and ask — do not fabricate one.

## 10. Self-check before delivering

- [ ] One page, verified (not estimated)
- [ ] Every bullet 1.5–2 lines, one sentence, starts with a distinct past-tense action verb
- [ ] Every bullet has a result; most have a number
- [ ] No banned phrases, no first person, no US spelling
- [ ] Dates are years only, reverse chronological, no gaps
- [ ] GMAT present only if 720+
- [ ] Languages labelled Native / Fluent / Basic
- [ ] No Microsoft Office
- [ ] Sector vocabulary reflected in bullets and Additional Information
- [ ] `validate_cv.py` returns zero errors
