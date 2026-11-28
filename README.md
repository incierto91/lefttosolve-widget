# lefttosolve-widget

Publishes a ~600-byte `data.json` with live numbers from https://lefttosolve.com every ~15 min (GitHub Pages artifact, no commits),
for a personal Android home-screen widget (KWGT).

- Script: `scripts/fetch.py` (stdlib only). Reads only public, keyless GET endpoints: `/api/stats`, `/api/problems`, `/api/solved`.
  It never calls `/api/desk/*` or `/api/verdict` (disallowed in the site's robots.txt).
- Workflow: `.github/workflows/update.yml` (cron every 15 min + manual `workflow_dispatch`).
- Data: `https://incierto91.github.io/lefttosolve-widget/data.json`
