# 리소스 정리 체크리스트

- 리전: **서울(ap-northeast-2)** — 콘솔 우측 상단 리전이 서울인지 먼저 확인한다. 다른 리전에 실수로 만든 리소스는 서울 화면에 보이지 않는다.
- 정리 일시: `[YYYY-MM-DD HH:MM]`
- 작업자(IAM 사용자): `[lab-user]`

## 생성 리소스 추적표 (생성 시점부터 기록)

| 리소스 | 이름(Name 태그) | ID | 생성 | 삭제 |
| --- | --- | --- | --- | --- |
| VPC | `lab-vpc` | `vpc-[ ]` | ☐ | ☐ |
| Subnet | `lab-public-a` | `subnet-[ ]` | ☐ | ☐ |
| Internet Gateway | `lab-igw` | `igw-[ ]` | ☐ | ☐ |
| Route Table | `lab-public-rt` | `rtb-[ ]` | ☐ | ☐ |
| Security Group | `web-sg` | `sg-[ ]` | ☐ | ☐ |
| Key Pair | `lab-key` | `key-[ ]` | ☐ | ☐ |
| EC2 | `lab-web` | `i-[ ]` | ☐ | ☐ |
| EBS (루트 볼륨) | — | `vol-[ ]` | ☐ | ☐ |
| Elastic IP (할당 시) | — | `eipalloc-[ ]` | ☐ | ☐ |

## 정리 순서와 이유

의존 관계의 **바깥쪽(사용하는 쪽)부터** 지운다. 안쪽(VPC)을 먼저 지우려 하면 `DependencyViolation`으로 실패한다.

| # | 작업 | 확인 방법 | 이유 | 완료 |
| --- | --- | --- | --- | --- |
| 1 | EC2 인스턴스 **종료(Terminate)** — 중지(Stop) 아님 | EC2 > Instances 상태 `Terminated` | Stop은 EBS 요금이 계속 나간다 | ☐ |
| 2 | EBS 볼륨 삭제 (미사용 포함) | EC2 > Volumes 목록 비어 있음 (`Available` 상태 볼륨 없음) | 루트 볼륨 "종료 시 삭제"가 꺼져 있으면 남아서 과금 | ☐ |
| 3 | Elastic IP **연결 해제 → 릴리스** (할당했다면) | EC2 > Elastic IPs 목록 비어 있음 | 퍼블릭 IPv4는 연결 여부와 무관하게 시간당 과금, 미연결이면 더 확실히 낭비 | ☐ |
| 4 | (해당 시) NAT Gateway 삭제 | VPC > NAT gateways `Deleted` | 시간당 + 데이터 처리 요금, 프리티어 아님 | ☐ / 해당 없음 |
| 5 | (해당 시) ELB/ALB 삭제 | EC2 > Load Balancers 비어 있음 | 시간당 과금 | ☐ / 해당 없음 |
| 6 | (해당 시) RDS 삭제 | RDS > Databases 비어 있음 | 인스턴스+스토리지 과금 | ☐ / 해당 없음 |
| 7 | Security Group `web-sg` 삭제 | EC2 > Security Groups에 default만 남음 | ENI가 남아 있으면 삭제 불가 → 1번 완료 확인용 | ☐ |
| 8 | Internet Gateway **Detach → Delete** | VPC > Internet gateways 목록에 없음 | 연결된 IGW는 VPC 삭제를 막음 | ☐ |
| 9 | Subnet, Route Table 삭제 | VPC > Subnets / Route tables에 lab 리소스 없음 | VPC 삭제 시 함께 지워지지만 명시적으로 확인 | ☐ |
| 10 | VPC 삭제 | VPC > Your VPCs에 `lab-vpc` 없음 (기본 VPC는 유지) | 최종 정리 | ☐ |
| 11 | Key Pair 삭제 + 로컬 `.pem` 정리 | EC2 > Key pairs 목록 / 로컬 파일 | 과금은 없지만 보안 위생 | ☐ |
| 12 | (권장) Billing 확인 | Billing and Cost Management > Bills / Free Tier 사용량 | 남은 과금 항목이 없는지 최종 확인 | ☐ |

## (선택) CLI로 서울 리전에 남은 리소스 한 번에 확인

```bash
export AWS_REGION=ap-northeast-2
aws ec2 describe-instances --filters Name=instance-state-name,Values=pending,running,stopping,stopped \
  --query 'Reservations[].Instances[].InstanceId'
aws ec2 describe-volumes  --query 'Volumes[].VolumeId'
aws ec2 describe-addresses --query 'Addresses[].PublicIp'
aws ec2 describe-nat-gateways --filter Name=state,Values=available --query 'NatGateways[].NatGatewayId'
aws ec2 describe-internet-gateways --filters Name=tag:Name,Values=lab-igw --query 'InternetGateways[].InternetGatewayId'
aws ec2 describe-vpcs --filters Name=tag:Name,Values=lab-vpc --query 'Vpcs[].VpcId'
```

모든 명령이 `[]`를 출력하면 정리 완료.

## 정리 완료 근거

| 증빙 | 파일 |
| --- | --- |
| EC2 Instances (Terminated 또는 빈 목록) | `../screenshots/[cleanup-ec2.png]` |
| Volumes 빈 목록 | `../screenshots/[cleanup-ebs.png]` |
| Elastic IPs 빈 목록 | `../screenshots/[cleanup-eip.png]` |
| Internet gateways / VPC 목록 | `../screenshots/[cleanup-vpc.png]` |
| (선택) Billing 화면 | `../screenshots/[cleanup-billing.png]` |
