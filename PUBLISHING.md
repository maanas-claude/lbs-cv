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

# 2. commit everything
git add -A
git commit -m "Add sample output, publishing notes, packaging fix"

# 3. create the repo and push
gh repo create lbs-cv --public --source=. --remote=origin --push
```

If you do not have the GitHub CLI, replace step 3 with: create an empty repo on github.com, then

```powershell
git remote add origin https://github.com/<you>/lbs-cv.git
git push -u origin main
```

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

## 5. Before you share it widely

- Run the skill on your own CV end to end and check the output against the LBS annotated example
  in `docs/source/Example CV with comments.pdf`.
- Put the generated `.docx` through VMock and see what presentation score it gets. That is the
  real test of whether the template reproduction is faithful, and it is the one thing I could
  not verify — VMock is a black box.
- Consider showing it to the Career Centre before it circulates. A tool that hard-codes their
  guidance is better received if they have seen it, and they may correct something.
