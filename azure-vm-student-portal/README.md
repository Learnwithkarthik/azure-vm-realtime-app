# Azure VM Student Portal

A GitHub-ready Flask application for demonstrating deployment on an Azure Linux VM.

## Features

- User registration
- User login and logout
- Password hashing
- SQLite persistence
- User dashboard
- Activity tracking
- Health endpoint
- Gunicorn production server
- NGINX reverse proxy configuration
- systemd service configuration

## Local run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open: http://localhost:8000

## Health check

```bash
curl http://localhost:8000/health
```

## Production architecture

Internet -> Azure Public IP -> NSG TCP/80 -> NGINX -> Gunicorn -> Flask -> SQLite
