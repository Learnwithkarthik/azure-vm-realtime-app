#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP_USER="${SUDO_USER:-$USER}"

echo "Application directory: $APP_DIR"
echo "Application user: $APP_USER"

sudo apt-get update
sudo apt-get install -y python3 python3-venv python3-pip nginx git

cd "$APP_DIR"
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

python -c "from app import init_db; init_db(); print('Database initialized')"

sudo sed \
  -e "s|User=azureuser|User=$APP_USER|" \
  -e "s|WorkingDirectory=/home/azureuser/azure-vm-student-portal|WorkingDirectory=$APP_DIR|" \
  -e "s|/home/azureuser/azure-vm-student-portal/.venv|$APP_DIR/.venv|g" \
  "$APP_DIR/deployment/student-portal.service" \
  | sudo tee /etc/systemd/system/student-portal.service >/dev/null

sudo sed \
  -e "s|/home/azureuser/azure-vm-student-portal/static/|$APP_DIR/static/|" \
  "$APP_DIR/deployment/nginx-student-portal" \
  | sudo tee /etc/nginx/sites-available/student-portal >/dev/null

sudo ln -sf /etc/nginx/sites-available/student-portal /etc/nginx/sites-enabled/student-portal
sudo rm -f /etc/nginx/sites-enabled/default

sudo chown -R "$APP_USER":www-data "$APP_DIR"
sudo chmod -R 755 "$APP_DIR"
sudo chmod 664 "$APP_DIR/student_portal.db" 2>/dev/null || true

sudo nginx -t
sudo systemctl daemon-reload
sudo systemctl enable --now student-portal
sudo systemctl enable --now nginx
sudo systemctl restart nginx

echo
echo "Deployment complete."
echo "Application service:"
sudo systemctl --no-pager --full status student-portal | head -n 12 || true
echo
echo "Test locally with: curl http://127.0.0.1/health"
