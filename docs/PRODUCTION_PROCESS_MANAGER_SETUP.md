# Production Process Manager Setup

This project now includes ready-to-use templates to keep both processes alive in production:

- API process (Gunicorn)
- Emotion worker (`manage.py process_emotion_jobs`)

Files:

- `deploy/systemd/daily-tracker-api.service`
- `deploy/systemd/daily-tracker-emotion-worker.service`
- `deploy/supervisor/daily-tracker.conf`
- `deploy/env/daily-tracker.env.example`

## Prerequisites

1. Linux server (Ubuntu/Debian/CentOS).
2. Project deployed at `/opt/daily-activity-logger-backend`.
3. Python virtual environment at `/opt/daily-activity-logger-backend/.venv`.
4. Install runtime dependencies in that venv:
   - `pip install -r requirements.txt`
   - `pip install gunicorn`
5. Create runtime env file:
   - `sudo mkdir -p /etc/daily-tracker`
   - `sudo cp deploy/env/daily-tracker.env.example /etc/daily-tracker/daily-tracker.env`
   - edit `/etc/daily-tracker/daily-tracker.env`

## Option A: systemd (recommended)

1. Copy unit files:
   - `sudo cp deploy/systemd/daily-tracker-api.service /etc/systemd/system/`
   - `sudo cp deploy/systemd/daily-tracker-emotion-worker.service /etc/systemd/system/`
2. Reload and enable:
   - `sudo systemctl daemon-reload`
   - `sudo systemctl enable --now daily-tracker-api`
   - `sudo systemctl enable --now daily-tracker-emotion-worker`
3. Verify:
   - `sudo systemctl status daily-tracker-api`
   - `sudo systemctl status daily-tracker-emotion-worker`
4. Tail logs:
   - `sudo journalctl -u daily-tracker-api -f`
   - `sudo journalctl -u daily-tracker-emotion-worker -f`

## Option B: Supervisor

1. Copy config:
   - `sudo cp deploy/supervisor/daily-tracker.conf /etc/supervisor/conf.d/`
2. Create log directory:
   - `sudo mkdir -p /var/log/daily-tracker`
   - `sudo chown -R www-data:www-data /var/log/daily-tracker`
3. Reload supervisor:
   - `sudo supervisorctl reread`
   - `sudo supervisorctl update`
4. Verify:
   - `sudo supervisorctl status daily-tracker-api`
   - `sudo supervisorctl status daily-tracker-emotion-worker`
5. Restart:
   - `sudo supervisorctl restart daily-tracker-api`
   - `sudo supervisorctl restart daily-tracker-emotion-worker`

## Notes

1. Update paths in templates if your deploy path/user differs.
2. These configs are designed to auto-restart on crash.
3. If you use nginx, point it to `127.0.0.1:8000` (Gunicorn bind target).
