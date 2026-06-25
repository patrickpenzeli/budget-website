# Budget Website Upload Pack

This folder is the website version of the budget calculator.

## What To Upload

Upload the whole folder to a Python hosting service. Do not upload only `website/`, because the app needs `web_app.py` to save and read the database.

## Start Command

Use this if the host asks for a start command:

```bash
python web_app.py
```

## Build Command

Use this if the host asks for a build command:

```bash
pip install -r requirements.txt
```

If the host says there is nothing to install, that is fine. The project uses only Python's built-in libraries.

## Persistent Storage

If the host lets you add persistent storage, mount it at:

```text
/data
```

Then add this environment variable:

```text
DATA_DIR=/data
```

This stops your saved shifts disappearing after a redeploy/restart.

## Important

This version has no login screen yet. If you put it on the public internet, anyone with the link can view and add data.
