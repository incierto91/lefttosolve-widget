# lefttosolve-widget

Publishes a ~600-byte `data.json` with live numbers from https://lefttosolve.com every ~15 min,
for a personal Android home-screen widget (KWGT).

- Script: `scripts/fetch.py` (stdlib only). Reads only public, keyless GET endpoints: `/api/stats`, `/api/problems`, `/api/solved`.
  It never calls `/api/desk/*` or `/api/verdict` (disallowed in the site's robots.txt).
- Workflow: `.github/workflows/update.yml` (cron every 15 min, on push, and manual `workflow_dispatch`).
  It force-pushes one commit to the `data` branch each time, so the repo history does not grow.
- Data URL: `https://raw.githubusercontent.com/incierto91/lefttosolve-widget/data/data.json`
