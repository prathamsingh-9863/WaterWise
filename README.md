# WaterWise — Water Usage Monitor

A Tkinter desktop app for recording household water use, tracking targets and wastage, and viewing water-saving suggestions.

## Included

- Tkinter GUI with light/dark themes, animated water imagery, and rounded cards.
- MySQL persistence for usage, wastage, and daily target records.
- Pexels asset credits and sources in `assets/ATTRIBUTION.md`.

## Requirements

- Python 3.10 or newer
- MySQL Server

Install the Python packages:

```powershell
python -m pip install -r requirements.txt
```

## Database setup

Create the database tables using `schema.sql`. Create a dedicated MySQL account for WaterWise with access only to the `waterwise_db` database; avoid using the MySQL root account.

Set these variables in PowerShell before running the app. The values below are names/placeholders, not real credentials:

```powershell
$env:WATERWISE_DB_HOST = "localhost"
$env:WATERWISE_DB_NAME = "waterwise_db"
$env:WATERWISE_DB_USER = "<your dedicated MySQL username>"
$env:WATERWISE_DB_PASSWORD = "<your local MySQL password>"
$env:WATERWISE_USERNAME = "<your WaterWise login name>"
```

Generate a salted password hash locally:

```powershell
python generate_hash.py
```

Enter a new app password when prompted, then set the two printed values in `WATERWISE_PASSWORD_SALT` and `WATERWISE_PASSWORD_HASH`. Keep all credential values out of source files and Git. These environment variables last only for the current PowerShell window.

Run the app:

```powershell
python waterwise_gui.py
```

## Data and privacy

This repository intentionally contains no household usage records or database dump. The app stores records in the configured local MySQL database. Do not commit `.env` files, passwords, hashes, or personal usage exports.

## Licensing

The project source has no license selected yet. Choose a project license before inviting others to reuse or redistribute your code. Third-party package and image terms are documented with their license files and `assets/ATTRIBUTION.md`.
