#!/bin/bash
# EC2 User data (Ubuntu 24.04 LTS)
# - Nginx 설치 및 실행
# - /        : 고정 문구 HTML (외부 접속 검증 A)
# - /health  : 200 + "OK" (외부 접속 검증 B)
# 실행 로그: /var/log/cloud-init-output.log
set -euxo pipefail

apt-get update -y
apt-get install -y nginx curl

cat > /var/www/html/index.html <<'HTML'
<!doctype html>
<html lang="ko">
<head><meta charset="utf-8"><title>Hello Cloud</title></head>
<body style="font-family:sans-serif;text-align:center;margin-top:15vh">
  <h1>Hello Cloud</h1>
  <p>basic3-1 · VPC Public Subnet · EC2 + Nginx (ap-northeast-2)</p>
</body>
</html>
HTML

cat > /etc/nginx/sites-available/default <<'NGINX'
server {
    listen 80 default_server;
    listen [::]:80 default_server;

    root /var/www/html;
    index index.html;

    location = /health {
        access_log off;
        default_type text/plain;
        return 200 "OK\n";
    }

    location / {
        try_files $uri $uri/ =404;
    }
}
NGINX

nginx -t
systemctl enable nginx
systemctl restart nginx
