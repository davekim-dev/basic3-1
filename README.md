# basic3-1 · VPC 기반 웹 서비스 인프라 (AWS)

서울 리전(ap-northeast-2)에 VPC를 직접 설계하고, Public Subnet의 EC2(Nginx)를 외부에 공개한 뒤,
Security Group과 IAM 최소권한을 적용한 결과물입니다. 실습 절차와 개념 설명은 [GUIDE.md](GUIDE.md)에 있습니다.

| 제출물 | 파일 |
| --- | --- |
| 아키텍처 다이어그램 | [docs/architecture.png](docs/architecture.png) (생성 스크립트: [scripts/draw_architecture.py](scripts/draw_architecture.py)) |
| 외부 접속 증빙 | 이 문서 [외부 접속 검증](#외부-접속-검증) + [screenshots/](screenshots/) |
| 트러블슈팅 보고서 | [docs/troubleshooting.md](docs/troubleshooting.md) |
| 리소스 정리 체크리스트 | [docs/cleanup-checklist.md](docs/cleanup-checklist.md) |
| IAM 최소권한 정책 | [iam/lab-least-privilege-policy.json](iam/lab-least-privilege-policy.json) |
| 서버 구성 스크립트 | [scripts/user-data.sh](scripts/user-data.sh), [scripts/verify.sh](scripts/verify.sh), [scripts/docker-setup.sh](scripts/docker-setup.sh) |

![architecture](docs/architecture.png)

## 구성 요약

| 구분 | 값 |
| --- | --- |
| 리전 / AZ | ap-northeast-2 / ap-northeast-2a |
| VPC | `lab-vpc` 10.0.0.0/16 (DNS hostnames 활성화) |
| Public Subnet | `lab-public-a` 10.0.1.0/24, 퍼블릭 IPv4 자동 할당 ON |
| Internet Gateway | `lab-igw` → `lab-vpc`에 Attach |
| Route Table | `lab-public-rt`: `10.0.0.0/16 → local`, `0.0.0.0/0 → lab-igw`, `lab-public-a`에 연결 |
| EC2 | `lab-web` t3.micro, Ubuntu Server 24.04 LTS, gp3 8GiB, 키페어 `lab-key` |
| 웹 서버 | Nginx (user data로 설치) — `/` 고정 페이지, `/health` → `200 OK` |
| IAM | 사용자 `[lab-user]` + 고객 관리형 정책 `LabEc2VpcLeastPrivilege` (AdministratorAccess 없음) |

### Security Group `web-sg`

| 방향 | 프로토콜 | 포트 | 소스/대상 | 목적 |
| --- | --- | --- | --- | --- |
| Inbound | TCP | 80 | 0.0.0.0/0 | 웹 서비스 공개 |
| Inbound | TCP | 22 | `[내 공인 IP]/32` | 관리용 SSH, 내 IP만 |
| Outbound | All | All | 0.0.0.0/0 | apt 설치, 외부 curl (기본값) |

0.0.0.0/0에 대한 전체 포트(0-65535) 허용 규칙은 만들지 않았습니다.

### IAM 최소권한 정책 설계

| Statement | 허용 범위 | 이유 |
| --- | --- | --- |
| `ReadOnlyInSeoul` | `ec2:Describe*` 등 조회 | 콘솔 화면 표시에 필요 |
| `NetworkVpcSubnetIgwRouteInSeoul` | VPC·Subnet·IGW·Route Table 생성/연결/삭제 | 네트워크 구성과 정리 |
| `SecurityGroupInSeoul` | SG 생성·규칙 추가/회수·삭제 | 접근 제어 |
| `InstanceKeyPairEipVolumeTagInSeoul` | 인스턴스 실행/종료, 키페어, EIP, 볼륨 삭제, 태그 | 컴퓨트 배포와 정리 |
| `DenyNonFreeTierInstanceTypes` | t2.micro / t3.micro 외 **명시적 거부** | 과금 사고 방지 |
| `DecodeAuthorizationErrorForTroubleshooting` | `sts:DecodeAuthorizationMessage` | 권한 오류 원인 분석 |

- 모든 EC2 허용에 `aws:RequestedRegion = ap-northeast-2` 조건 → 다른 리전 사용 불가
- S3, RDS, IAM 관리 등 실습과 무관한 서비스 권한 없음
- 정책 첨부 화면: `screenshots/[iam-policy.png]`

## 외부 접속 검증

**선택한 방식: (B) `GET http://<퍼블릭IP>/health`** — (A) 브라우저 화면도 함께 첨부

| 항목 | 값 |
| --- | --- |
| 퍼블릭 IP | `[x.x.x.x]` (실습 종료 후 반납되어 현재는 접속 불가) |
| 헬스체크 URL | `http://[x.x.x.x]/health` |
| 기대 응답 | `HTTP/1.1 200 OK`, 본문 `OK` |

```bash
# 로컬 PC에서 실행
curl -i http://[x.x.x.x]/health
# HTTP/1.1 200 OK
# Content-Type: text/plain
# ...
# OK
```

| 증빙 | 스크린샷 |
| --- | --- |
| (B) 외부 PC에서 `/health` 200 응답 | `screenshots/[external-health.png]` |
| (A) 브라우저 `http://[x.x.x.x]` | `screenshots/[external-browser.png]` |
| 인스턴스 내부 점검 (`verify.sh`: nginx active, localhost 200, example.com 200) | `screenshots/[instance-verify.png]` |
| Route Table `0.0.0.0/0 → igw` | `screenshots/[route-table.png]` |
| Security Group 인바운드 규칙 | `screenshots/[security-group.png]` |

## 보너스 2 · Docker 컨테이너 배포

| 항목 | 내용 |
| --- | --- |
| 이미지 | `nginx:1.27-alpine` (Docker Hub 공식 이미지) |
| 실행 방식 | [scripts/docker-setup.sh](scripts/docker-setup.sh) — 호스트 Nginx 중지 후 `docker run -d --restart unless-stopped` |
| 포트 매핑 | 호스트 `80` → 컨테이너 `80` (`-p 80:80`), SG 변경 없음 |
| 볼륨 | `/opt/web/html` → `/usr/share/nginx/html`(ro), `/opt/web/default.conf` → `/etc/nginx/conf.d/default.conf`(ro, `/health` 포함) |

```bash
docker run -d --name web --restart unless-stopped -p 80:80 \
  -v /opt/web/html:/usr/share/nginx/html:ro \
  -v /opt/web/default.conf:/etc/nginx/conf.d/default.conf:ro \
  nginx:1.27-alpine
```

| 증빙 | 스크린샷 |
| --- | --- |
| `docker ps` (STATUS `Up`) | `screenshots/[docker-ps.png]` |
| 인스턴스 내부 `curl http://localhost` 200 | `screenshots/[docker-localhost.png]` |
| 외부 `/health` 또는 브라우저 | `screenshots/[docker-external.png]` |

## 리소스 정리

[docs/cleanup-checklist.md](docs/cleanup-checklist.md) 순서대로 EC2 → EBS → EIP → SG → IGW → Subnet/RT → VPC를 삭제하고 화면 근거를 남겼습니다.
