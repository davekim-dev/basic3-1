# 트러블슈팅 보고서

> 작성 규칙: 추측이 아니라 **관측한 증상·로그**를 근거로 쓴다.
> `[ ]`로 표시한 칸은 실제 실습에서 나온 값(시각, 출력, 스크린샷 파일명)으로 바꿔 넣는다.

## 진단의 기본 틀 — 요청이 어디서 멈췄는가

외부 요청은 아래 순서로 통과한다. 증상을 보고 **어느 단계에서 끊겼는지**부터 좁힌다.

```
클라이언트 → (인터넷) → IGW → Route Table(0.0.0.0/0→igw) → Security Group(인바운드) → EC2 OS → Nginx(:80)
```

| 클라이언트에서 보이는 증상 | 의미 | 의심 구간 |
| --- | --- | --- |
| `Connection timed out` (응답이 아예 없음) | 패킷이 중간에서 **버려짐** | SG 인바운드, 라우트(0.0.0.0/0), 퍼블릭 IP 없음, NACL |
| `Connection refused` (즉시 거절) | 서버까지는 **도달**, 해당 포트에 듣는 프로세스 없음 | Nginx 중지/미설치, 다른 포트로 리슨 |
| `HTTP 404/502` | 웹 서버까지 정상 도달 | Nginx 설정/경로, 업스트림(컨테이너) |
| 콘솔 `UnauthorizedOperation` / `You are not authorized` | 네트워크가 아니라 **IAM 권한** 문제 | IAM 정책 Action/Condition |

---

## 사례 1. 외부에서 `http://<퍼블릭IP>` 접속 시 무한 로딩 후 타임아웃

| 항목 | 내용 |
| --- | --- |
| 증상(문제 상황) | 인스턴스 생성 직후 브라우저에서 `http://[퍼블릭IP]` 접속 시 응답 없이 타임아웃. 로컬 PC에서 `curl -m 5 -v http://[퍼블릭IP]` → `Connection timed out after 5000 ms` (스크린샷: `screenshots/[ts-01-timeout.png]`) |
| 원인 가설 | ① 서버까지 도달 못 함(타임아웃이므로 refused 아님) → SG 인바운드에 80 미허용 / ② 서브넷 라우트에 0.0.0.0/0→IGW 없음 / ③ Nginx 미실행 |
| 검증 방법 | **③ 먼저 배제**: SSH 접속 후 `curl -s -o /dev/null -w "%{http_code}" http://localhost` → `200`, `systemctl is-active nginx` → `active` ⇒ 서버 내부는 정상.<br>**② 배제**: VPC 콘솔 > Route tables > 서브넷 연결 RT의 Routes 탭에 `0.0.0.0/0 → igw-…` 존재, 같은 경로로 SSH가 되므로 라우팅은 정상.<br>**① 확인**: EC2 > Security > `web-sg` 인바운드 규칙에 `TCP 22 [내IP]/32`만 있고 **80 규칙 없음** 확인 (스크린샷: `[ts-01-sg-before.png]`) |
| 조치 내용 | `web-sg` 인바운드에 `HTTP / TCP 80 / 0.0.0.0/0` 규칙 추가 (전체 포트 허용은 하지 않음) |
| 결과 | 로컬 PC `curl -i http://[퍼블릭IP]/health` → `HTTP/1.1 200 OK` + `OK`, 브라우저 정상 표시 (스크린샷: `[ts-01-after.png]`) |
| 재발 방지 | 배포 체크리스트에 "SG 인바운드: 80=0.0.0.0/0, 22=내IP/32" 항목 추가. 증상이 **timeout이면 네트워크/SG, refused면 프로세스**부터 본다는 판단 기준을 기록 |

> 재현 방법(직접 실험): 정상 동작 상태에서 SG의 80 규칙을 잠시 삭제 → 타임아웃 확인 → 규칙 복구. 이때 서버 안의 `curl localhost`는 계속 200인 것을 함께 캡처하면 "SG는 인스턴스 바깥의 방화벽"이라는 근거가 된다.

---

## 사례 2. 집/학교 네트워크를 바꾼 뒤 SSH 접속 타임아웃

| 항목 | 내용 |
| --- | --- |
| 증상(문제 상황) | 전날 되던 `ssh -i lab-key.pem ubuntu@[퍼블릭IP]`가 `Connection timed out`. 웹(80)은 정상 |
| 원인 가설 | 80은 되므로 라우팅·IGW·인스턴스는 정상. SSH만 막힘 → SG 22 규칙의 소스(`[어제 IP]/32`)와 **현재 내 공인 IP가 다름** |
| 검증 방법 | 현재 공인 IP 확인: `curl https://checkip.amazonaws.com` → `[오늘 IP]`. SG 22 규칙 소스 `[어제 IP]/32`와 비교해 불일치 확인 |
| 조치 내용 | SG 22 규칙 소스를 `[오늘 IP]/32`로 **수정**(0.0.0.0/0으로 여는 임시방편은 쓰지 않음) |
| 결과 | SSH 접속 성공 |
| 재발 방지 | 접속 장소가 바뀌면 "내 IP 확인 → SG 22 소스 갱신"을 접속 전 루틴으로 둔다. 규칙 Description에 IP 등록 날짜/장소 기재 |

---

## 사례 3. IAM 사용자로 작업 중 `UnauthorizedOperation`

| 항목 | 내용 |
| --- | --- |
| 증상(문제 상황) | IAM 사용자 `[lab-user]`로 `[작업명, 예: t3.small 인스턴스 시작 / 다른 리전에서 조회]` 시 콘솔에 `You are not authorized to perform this operation. Encoded authorization failure message: …` |
| 원인 가설 | 최소권한 정책의 ① 허용 Action 목록에 없음 ② `aws:RequestedRegion=ap-northeast-2` 조건 불일치 ③ 프리티어 외 인스턴스 타입 명시적 Deny |
| 검증 방법 | 메시지의 encoded 부분을 디코딩: `aws sts decode-authorization-message --encoded-message <msg> --query DecodedMessage --output text` → `"explicitDeny": true`, `"action":"ec2:RunInstances"`, `"ec2:InstanceType":"t3.small"` 등 어느 문장에 막혔는지 확인. [실제 디코딩 결과 붙이기] |
| 조치 내용 | 정책이 의도대로 동작한 것이면 **권한을 늘리지 않고** 요청을 고친다(t3.micro로 변경 / 리전을 서울로 변경). 실습에 꼭 필요한 Action이 빠진 경우에만 해당 Action 1개를 정책에 추가 |
| 결과 | [조치 후 결과] |
| 재발 방지 | 권한 오류 시 AdministratorAccess를 붙이는 대신 디코딩 → 필요한 Action만 추가하는 절차를 문서화. 정책 변경 이력은 `iam/` 파일 커밋으로 남김 |

> 참고: EC2 콘솔의 모니터링 탭, Compute Optimizer 배너 등은 CloudWatch 등 다른 서비스 권한이 없어 오류 문구가 보일 수 있다. 실습 기능(생성·조회·연결·삭제)과 무관하므로 권한을 추가하지 않는다.
