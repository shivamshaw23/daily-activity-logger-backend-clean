# Daily Activity Logger Backend

Clean project snapshot with source code and Django migrations included.

This repo intentionally does not include:
- local databases
- SQL dump/backup files
- cached model files
- virtual environments
- local log/output artifacts

## Local setup

The default development settings use SQLite.

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

## Optional emotion worker

If you want async journal emotion processing, run this in a second terminal:

```bash
python manage.py process_emotion_jobs
```

## Notes

- Django settings default to `daily_tracker.settings.dev`
- SQLite is enabled by default through `USE_SQLITE=1`
- Migrations are committed in the repo
