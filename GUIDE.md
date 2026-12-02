# basic3-1 실습 가이드 (AWS 콘솔, 서울 리전)

> 진행 중 생성하는 리소스 ID는 바로 [docs/cleanup-checklist.md](docs/cleanup-checklist.md) 추적표에 적는다.
> 스크린샷은 `screenshots/`에 저장하고 README의 `[ ]` 자리를 실제 파일명/IP로 바꾼다.

## 0. IAM 사용자 준비 (루트는 이 단계에서 한 번만)

IAM 사용자를 만들 주체가 필요하므로, 계정 소유자(루트 또는 기존 관리자)가 **이 단계만** 수행하고 이후에는 IAM 사용자로만 로그인한다.

1. IAM > Policies > Create policy > JSON 탭에 [iam/lab-least-privilege-policy.json](iam/lab-least-privilege-policy.json) 붙여넣기 → 이름 `LabEc2VpcLeastPrivilege`
2. IAM > Users > Create user `[lab-user]`, 콘솔 접근 허용
3. 권한: `LabEc2VpcLeastPrivilege` 직접 연결 (+ 첫 로그인 비밀번호 변경이 필요하면 AWS 관리형 `IAMUserChangePassword`)
4. 로그인 URL(`https://<계정ID>.signin.aws.amazon.com/console`)로 IAM 사용자 로그인 → **우측 상단 리전 = 서울** 확인
5. 확인: 다른 리전(예: 도쿄)으로 바꾸면 EC2 화면에 권한 오류가 뜨는 것이 정상 (리전 조건이 동작한다는 증거)

## 1. 네트워크 (VPC 콘솔)

"VPC and more" 마법사는 NAT Gateway·Private Subnet까지 만들 수 있으니 **"VPC only"로 하나씩** 만든다. 구성 요소 각각의 역할을 체감하는 것이 목적이다.

| 순서 | 작업 | 설정 |
| --- | --- | --- |
| 1 | Create VPC (VPC only) | Name `lab-vpc`, IPv4 CIDR `10.0.0.0/16` → 생성 후 Actions > Edit VPC settings > DNS hostnames 활성화 |
| 2 | Create subnet | VPC `lab-vpc`, Name `lab-public-a`, AZ `ap-northeast-2a`, CIDR `10.0.1.0/24` → Actions > Edit subnet settings > **Enable auto-assign public IPv4** |
| 3 | Create internet gateway | Name `lab-igw` → Actions > **Attach to VPC** `lab-vpc` |
| 4 | Create route table | Name `lab-public-rt`, VPC `lab-vpc` → Routes 탭 Edit: `0.0.0.0/0` → Target `Internet Gateway / lab-igw` → Subnet associations 탭에서 `lab-public-a` 연결 |

**왜 "Public" 서브넷인가?** 이름 때문이 아니라 연결된 라우트 테이블에 `0.0.0.0/0 → IGW`가 있기 때문이다. 이 경로가 없으면 같은 서브넷도 Private이다.

## 2. 보안 그룹 (EC2 > Security Groups)

`web-sg`, VPC `lab-vpc`

| 인바운드 | 소스 |
| --- | --- |
| HTTP 80 | Anywhere-IPv4 `0.0.0.0/0` |
| SSH 22 | **My IP** (콘솔이 자동으로 `x.x.x.x/32` 입력) |

아웃바운드는 기본값(All → 0.0.0.0/0) 유지. SG는 **상태 저장(stateful)** 이라 인바운드로 들어온 요청의 응답은 아웃바운드 규칙과 관계없이 나간다.

## 3. EC2 생성 (EC2 > Launch instance)

| 항목 | 값 |
| --- | --- |
| Name | `lab-web` |
| AMI | Ubuntu Server 24.04 LTS (Free tier eligible) |
| Instance type | `t3.micro` (또는 t2.micro) |
| Key pair | Create new `lab-key`, RSA, `.pem` → 다운로드 파일은 재발급 불가, 저장소 밖에 보관 |
| Network settings > Edit | VPC `lab-vpc`, Subnet `lab-public-a`, Auto-assign public IP **Enable**, 기존 SG `web-sg` 선택 |
| Storage | 8 GiB gp3, Delete on termination 켜짐 확인 |
| Advanced > User data | [scripts/user-data.sh](scripts/user-data.sh) 내용 전체 붙여넣기 |

2~3분 후 인스턴스 상태 검사 2/2 통과 → Public IPv4 주소 확인.

## 4. SSH 접속과 내부 검증 (Windows PowerShell 기준)

```powershell
# .pem 권한이 너무 열려 있으면 "UNPROTECTED PRIVATE KEY FILE" 오류 → 본인만 읽기로 제한
icacls lab-key.pem /inheritance:r
icacls lab-key.pem /grant:r "$($env:USERNAME):(R)"

ssh -i lab-key.pem ubuntu@<퍼블릭IP>
```

인스턴스 안에서 [scripts/verify.sh](scripts/verify.sh)를 실행(내용 붙여넣기 또는 `scp`로 복사)해 아래를 한 화면에 캡처한다.

- `nginx` = `active`
- `curl http://localhost` → `HTTP 200`
- `curl http://localhost/health` → `200 OK` / `OK`
- `curl https://example.com` → `HTTP 200` (아웃바운드 인터넷 통신)

User data가 실패했다면 `sudo tail -n 50 /var/log/cloud-init-output.log`로 원인을 본다.

## 5. 외부 접속 검증

로컬 PC에서:

```powershell
curl.exe -i http://<퍼블릭IP>/health     # PowerShell의 curl 별칭과 구분하려고 curl.exe
```

브라우저로 `http://<퍼블릭IP>` (**https 아님**, 443은 열지 않았다) 접속 화면도 캡처한다.

## 6. 보너스 2 — Docker

```bash
sudo bash docker-setup.sh   # scripts/docker-setup.sh
docker ps                   # 재접속 후 sudo 없이
```

`docker ps` 화면과 외부 `/health` 응답을 캡처한다. 포트가 이미 사용 중(`address already in use`)이면 호스트 nginx가 아직 떠 있는 것 → `sudo systemctl disable --now nginx`.

## 7. 트러블슈팅 실험

[docs/troubleshooting.md](docs/troubleshooting.md) 사례 1을 직접 재현하면 보고서가 근거를 갖춘다.

1. SG에서 80 규칙 삭제 → 외부 `curl -m 5` 타임아웃 캡처
2. 동시에 SSH 안에서 `curl localhost` 200 캡처 (서버는 정상, 바깥에서 막힘)
3. 80 규칙 복구 → 200 캡처

## 8. 정리

[docs/cleanup-checklist.md](docs/cleanup-checklist.md) 순서대로 삭제하고 화면을 캡처한다.

---

## 개념 정리 (과제 목표 설명용)

### VPC · Subnet · Route Table · IGW

| 구성 요소 | 역할 | 비유 |
| --- | --- | --- |
| VPC | 리전 안의 논리적으로 격리된 사설 네트워크(10.0.0.0/16) | 아파트 단지 |
| Subnet | VPC를 AZ 단위로 나눈 IP 대역(10.0.1.0/24) | 동 |
| Route Table | 서브넷에서 나가는 패킷의 목적지별 다음 경로 | 단지 안내 표지판 |
| Internet Gateway | VPC와 인터넷 사이 관문. 퍼블릭 IP ↔ 프라이빗 IP 1:1 변환 | 정문 |

**외부 → EC2 흐름**: 사용자가 퍼블릭 IP로 요청 → IGW가 받아 인스턴스의 프라이빗 IP로 변환 → VPC `local` 경로로 서브넷 전달 → SG 인바운드 80 허용 확인 → Nginx 응답 → 응답은 라우트 `0.0.0.0/0 → IGW`로 나가며 다시 퍼블릭 IP로 변환.

**외부 접속에 필요한 3가지 (하나라도 없으면 실패)**
1. 퍼블릭 IP(또는 EIP) — 인터넷에서 부를 주소
2. 라우트 `0.0.0.0/0 → IGW` (+ IGW가 VPC에 연결) — 나가고 들어오는 길
3. SG 인바운드 80 허용 — 들어오는 문

### Security Group vs IAM

| | Security Group | IAM |
| --- | --- | --- |
| 통제 대상 | **네트워크 트래픽** (누가 어떤 포트로 인스턴스에 접속하는가) | **AWS API 호출** (누가 어떤 리소스를 만들고/지우는가) |
| 적용 위치 | 인스턴스의 네트워크 인터페이스(ENI) | 사용자/역할 |
| 실패 증상 | 접속 타임아웃 | `UnauthorizedOperation`, `AccessDenied` |
| 이 실습의 최소권한 | 80만 전체 공개, 22는 내 IP만 | EC2/VPC/SG 필요한 Action만, 서울 리전만, micro 타입만 |

**최소권한 원칙**: 사고가 나도 피해 범위를 작게. 키가 유출되거나 실수해도 S3 데이터 삭제·고가 인스턴스 생성·다른 리전 채굴 같은 일이 원천적으로 불가능하게 만든다. 방법은 "필요할 때 하나씩 추가" — 권한 오류가 나면 디코딩해서 그 Action만 넣는다.

### 과금 대표 요인

| 요인 | 함정 |
| --- | --- |
| EC2 실행 시간 | Stop은 컴퓨트만 멈춤 → 반드시 Terminate |
| EBS | 인스턴스가 없어도 볼륨이 남으면 과금 |
| 퍼블릭 IPv4 / Elastic IP | 2024년 2월부터 퍼블릭 IPv4는 시간당 과금(프리티어 750시간 포함), 미연결 EIP는 낭비 |
| NAT Gateway | 프리티어 없음, 시간당 + GB당. 이 실습에선 만들지 않는다 |
| 데이터 전송(아웃) | 대량 다운로드 시 |
| 다른 리전 리소스 | 서울 화면에 보이지 않아 놓치기 쉬움 → 정책으로 리전 제한 |
