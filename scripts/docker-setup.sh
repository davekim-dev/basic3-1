#!/bin/bash
# 보너스 2: 호스트 Nginx 대신 Docker 컨테이너로 같은 웹 서비스를 실행한다.
# 실행: SSH 접속 후 sudo bash docker-setup.sh
set -euxo pipefail

IMAGE="nginx:1.27-alpine"
NAME="web"

apt-get update -y
apt-get install -y docker.io
systemctl enable --now docker
usermod -aG docker ubuntu   # 재접속 후 sudo 없이 docker 사용 가능

# 호스트 80 포트를 컨테이너에 넘기기 위해 호스트 Nginx 중지
systemctl disable --now nginx || true

mkdir -p /opt/web/html
cat > /opt/web/html/index.html <<'HTML'
<!doctype html>
<html lang="ko">
<head><meta charset="utf-8"><title>Hello Cloud (Docker)</title></head>
<body style="font-family:sans-serif;text-align:center;margin-top:15vh">
  <h1>Hello Cloud from Docker</h1>
  <p>nginx:1.27-alpine · host 80 → container 80</p>
</body>
</html>
HTML

cat > /opt/web/default.conf <<'NGINX'
server {
    listen 80;
    root /usr/share/nginx/html;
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

docker rm -f "$NAME" 2>/dev/null || true
docker run -d --name "$NAME" --restart unless-stopped \
  -p 80:80 \
  -v /opt/web/html:/usr/share/nginx/html:ro \
  -v /opt/web/default.conf:/etc/nginx/conf.d/default.conf:ro \
  "$IMAGE"

docker ps --filter name="$NAME"
curl -s -o /dev/null -w "localhost HTTP %{http_code}\n" http://localhost
curl -s http://localhost/health
