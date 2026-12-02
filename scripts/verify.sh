#!/bin/bash
# 인스턴스 안에서 실행하는 요구사항 점검 스크립트 (SSH 접속 후: bash verify.sh)
# 출력 전체를 스크린샷으로 남기면 README 증빙으로 쓸 수 있다.

echo "== 1. 웹 서버 실행 상태 =="
systemctl is-active nginx || docker ps --filter name=web --format '{{.Names}} {{.Status}}'

echo; echo "== 2. curl http://localhost (200 기대) =="
curl -s -o /dev/null -w "HTTP %{http_code}\n" http://localhost

echo; echo "== 3. curl http://localhost/health (200 + OK 기대) =="
curl -s -i http://localhost/health | sed -n '1p;$p'

echo; echo "== 4. 아웃바운드 인터넷 통신: curl https://example.com =="
curl -s -o /dev/null -w "HTTP %{http_code}\n" --max-time 10 https://example.com

echo; echo "== 5. 80 포트 리스닝 =="
sudo ss -ltnp | grep ':80 ' || echo "80 포트 리스닝 없음"
