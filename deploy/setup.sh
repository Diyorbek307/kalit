#!/usr/bin/env bash
# Установка 3D-шоурума на чистый сервер Ubuntu 22.04 / 24.04.
# Запуск (под root, код уже распакован в /opt/showroom):
#   bash /opt/showroom/deploy/setup.sh showroom.example.uz
# Повторный запуск безопасен: обновляет сервис и конфиги, данные и .env не трогает.
set -euo pipefail

DOMAIN="${1:?Укажите домен: bash setup.sh showroom.example.uz}"
APP=/opt/showroom
SVC_USER=showroom

[ "$(id -u)" = 0 ] || { echo "Запустите под root"; exit 1; }
[ -f "$APP/server/server.mjs" ] || { echo "Нет $APP/server/server.mjs — сначала распакуйте код в $APP"; exit 1; }

echo "== Пакеты"
apt-get update -y
apt-get install -y curl ca-certificates gnupg debian-keyring debian-archive-keyring apt-transport-https ufw

echo "== Node.js 24"
if ! node --version 2>/dev/null | grep -q '^v2[4-9]'; then
  curl -fsSL https://deb.nodesource.com/setup_24.x | bash -
  apt-get install -y nodejs
fi
node --version

echo "== Caddy (HTTPS-сертификат получит сам)"
if ! command -v caddy >/dev/null; then
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' > /etc/apt/sources.list.d/caddy-stable.list
  apt-get update -y
  apt-get install -y caddy
fi

echo "== Пользователь и права"
id "$SVC_USER" >/dev/null 2>&1 || useradd --system --home "$APP" --shell /usr/sbin/nologin "$SVC_USER"
mkdir -p "$APP/data" /var/backups/showroom
chown -R root:root "$APP"
chown -R "$SVC_USER:$SVC_USER" "$APP/data"
chmod 700 "$APP/data" /var/backups/showroom

echo "== .env"
if [ ! -f "$APP/.env" ]; then
  cat > "$APP/.env" <<EOF
TELEGRAM_BOT_TOKEN=
PUBLIC_URL=https://$DOMAIN
PORT=5173
TRUST_PROXY=1
EOF
else
  sed -i "s#^PUBLIC_URL=.*#PUBLIC_URL=https://$DOMAIN#" "$APP/.env"
  grep -q '^TRUST_PROXY=' "$APP/.env" || echo 'TRUST_PROXY=1' >> "$APP/.env"
fi
chown root:"$SVC_USER" "$APP/.env"
chmod 640 "$APP/.env"

echo "== Сервис systemd"
cat > /etc/systemd/system/showroom.service <<EOF
[Unit]
Description=3D showroom
After=network-online.target
Wants=network-online.target

[Service]
User=$SVC_USER
WorkingDirectory=$APP
ExecStart=/usr/bin/node --disable-warning=ExperimentalWarning server/server.mjs
Restart=always
RestartSec=3
Environment=NODE_ENV=production
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=true
PrivateTmp=true
ReadWritePaths=$APP/data

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable showroom
systemctl restart showroom

echo "== Caddy: $DOMAIN → 127.0.0.1:5173"
cat > /etc/caddy/Caddyfile <<EOF
$DOMAIN {
	encode zstd gzip
	reverse_proxy 127.0.0.1:5173
	header {
		Strict-Transport-Security "max-age=31536000"
		X-Content-Type-Options nosniff
		Referrer-Policy strict-origin-when-cross-origin
	}
}
EOF
systemctl reload caddy || systemctl restart caddy

echo "== Файрвол: только SSH, 80, 443"
ufw allow OpenSSH >/dev/null
ufw allow 80/tcp >/dev/null
ufw allow 443/tcp >/dev/null
ufw --force enable >/dev/null

echo "== Ежедневный бэкап базы (хранится 14 дней)"
cat > /etc/cron.daily/showroom-backup <<'EOF'
#!/bin/sh
f=/var/backups/showroom/app-$(date +%F).db
rm -f "$f"
cd /opt/showroom && /usr/bin/node --disable-warning=ExperimentalWarning -e "
const { DatabaseSync } = require('node:sqlite');
new DatabaseSync('data/app.db').exec(\"VACUUM INTO '$f'\");"
find /var/backups/showroom -name 'app-*.db' -mtime +14 -delete
EOF
chmod 755 /etc/cron.daily/showroom-backup

sleep 2
systemctl --no-pager --lines=5 status showroom || true
echo
echo "Готово."
echo "  3D-сайт:  https://$DOMAIN/?p=demo"
echo "  Админка:  https://$DOMAIN/admin/"
echo "  Пароли админок: $APP/data/credentials.txt  (cat $APP/data/credentials.txt)"
echo "  Telegram: впишите токен в $APP/.env и выполните: systemctl restart showroom"
