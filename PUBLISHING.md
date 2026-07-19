# Publishing this repo

The repo is initialised locally with one commit on `main`. The rest has to happen on your
machine: the sandbox this was built in cannot delete files on the mounted folder, and it has no
access to your GitHub credentials.

## Do it all in one go

Open PowerShell and paste this:

```powershell
cd "C:\Users\Maanas\Documents\Claude Code\LBS CV Skill"

# 1. clear the stale git locks the sandbox left behind
Remove-Item .git\index.lock, .git\HEAD.lock -ErrorAction SilentlyContinue
Remove-Item lbs-cv -Recurse -Force -ErrorAction SilentlyContinue   # leftover empty folder

# 2. commit the staged changes (the scrub commit could not be finalised in the sandbox)
git add -A
git commit -m "Scrub identifying details from examples"

# 3. push - the remote is already set to github.com/maanas-claude/lbs-cv
git push -u origin main
```

There are three commits waiting locally plus one staged change. The sandbox has no access to
your GitHub credentials, so the push has to happen from your machine.

**Before you push**, check `git status` — there is an unrelated `Privacy_Cleanup_Tracker.xlsx`
sitting in this folder. It is gitignored, but you probably want it somewhere else entirely.

## 3. Turn on GitHub Pages (optional but worth it)

Settings → Pages → Source: **Deploy from a branch** → `main` / `/ (root)`.

`index.html` is at the repo root, so the intake form will be live at
`https://<you>.github.io/lbs-cv/`. That is the single link to share with the cohort —
no install, no account, no data leaving their browser.

Then add the link to the top of `README.md`.

## 4. Distribution to students

Three tiers, easiest first:

1. **The Pages link** — anyone can fill in the form and paste the JSON into any Claude session,
   even without the skill installed. Works for people who have never installed anything.
2. **`dist/lbs-cv.skill`** — attach to a Slack/WhatsApp message or link to the GitHub release.
   Open it in Claude Desktop → **Save skill**. This is the good experience.
3. **The repo itself** — for anyone who wants to run the scripts or contribute rules.

Consider cutting a GitHub Release so `lbs-cv.skill` has a stable download URL:

```powershell
gh release create v1.0.0 dist/lbs-cv.skill --title "LBS CV v1.0.0" --notes "First release"
```

## 5. Decide about `docs/source/` before the repo goes public

That folder contains the LBS Career Centre's own PDFs and the CV template. Redistributing them
on a public GitHub repo is a different thing from a student holding a copy — it is republication
of someone else's material, and LBS may reasonably object.

Three options:

1. **Gitignore `docs/source/` and keep it local.** The skill works without it — everything it
   needs is in `skill/reference/`, which paraphrases rather than reproduces. This is the safe
   default and costs you nothing.
2. **Keep `docs/extracted/` only.** Still a reproduction, still a risk, but smaller.
3. **Ask the Career Centre.** If they are happy, keep both and say so in the README.

I would take option 1 unless you have asked. `skill/reference/` is the part that does the work.

## 6. Before you share it widely

- Run the skill on your own CV end to end and check the output against the LBS annotated example
  in `docs/source/Example CV with comments.pdf`.
- Put the generated `.docx` through VMock and see what presentation score it gets. That is the
  real test of whether the template reproduction is faithful, and it is the one thing I could
  not verify — VMock is a black box.
- Consider showing it to the Career Centre before it circulates. A tool that hard-codes their
  guidance is better received if they have seen it, and they may correct something.
