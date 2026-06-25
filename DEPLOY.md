# Deploying the Budget Website

Your original `budget_calculator.py` can stay untouched. The deployable website is run by `web_app.py`.

## Easiest Hosting Choice

Use a Python web host that supports:

- a public web URL
- Python apps
- persistent file storage for the SQLite database
- the `PORT` environment variable

Good beginner-friendly options are Render, Railway, PythonAnywhere, or a small VPS. Render/Railway-style hosts work well with the files already in this folder.

## Important Database Setting

The website uses this database file:

```text
Patrik's_Budget_Calculator_DB.db
```

For a real hosted version, set a persistent storage folder and add this environment variable:

```text
DATA_DIR=/data
```

Then mount persistent disk/storage at `/data`. Without persistent storage, some hosts may wipe your saved shifts when the app restarts or redeploys.

## Start Command

Use:

```bash
python3 web_app.py
```

The app automatically uses the host's `PORT` environment variable. Locally, it still uses port `8000`.

## Files To Upload

Upload/deploy these files and folders:

```text
web_app.py
website/
requirements.txt
Procfile
Patrik's_Budget_Calculator_DB.db
```

## Private Warning

Right now there is no login screen. If you publish this to the internet, anyone with the link can view and add shift data. Add a password before sharing the link widely.
