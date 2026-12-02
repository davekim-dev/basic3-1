"""docs/architecture.png 를 생성한다.

실행: python scripts/draw_architecture.py   (matplotlib 필요)
퍼블릭 IP 등 실제 값이 정해지면 아래 상수만 바꿔 다시 실행한다.
"""
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

PUBLIC_IP = "x.x.x.x"
MY_IP = "<내 IP>/32"
VPC_CIDR = "10.0.0.0/16"
SUBNET_CIDR = "10.0.1.0/24"
AZ = "ap-northeast-2a"

OUT = Path(__file__).resolve().parent.parent / "docs" / "architecture.png"

# 한글 폰트 (Windows: 맑은 고딕, macOS: AppleGothic)
for name in ("Malgun Gothic", "AppleGothic", "NanumGothic"):
    if any(f.name == name for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = name
        break
plt.rcParams["axes.unicode_minus"] = False

C_VPC, C_SUB, C_EC2, C_SG = "#8C4FFF", "#248814", "#ED7100", "#DD344C"
C_IGW, C_RT, C_IAM, C_TXT = "#8C4FFF", "#5A6B86", "#DD344C", "#232F3E"


def box(ax, x, y, w, h, edge, face="white", lw=2, ls="-", r=0.02):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}",
                                linewidth=lw, edgecolor=edge, facecolor=face, linestyle=ls))


def arrow(ax, p1, p2, color, label=None, lx=0, ly=0, ls="-", both=False):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="<|-|>" if both else "-|>",
                                 mutation_scale=16, linewidth=2.2, color=color, linestyle=ls))
    if label:
        mx, my = (p1[0] + p2[0]) / 2 + lx, (p1[1] + p2[1]) / 2 + ly
        ax.text(mx, my, label, fontsize=9, color=color, ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="none"))


fig, ax = plt.subplots(figsize=(13, 9), dpi=150)
ax.set_xlim(0, 13)
ax.set_ylim(0, 9)
ax.axis("off")

ax.text(6.5, 8.65, "basic3-1 · VPC 기반 웹 서비스 아키텍처 (서울 리전 ap-northeast-2)",
        fontsize=15, weight="bold", ha="center", color=C_TXT)

# 외부: 사용자, 관리자
box(ax, 0.3, 6.6, 2.4, 1.2, "#232F3E", "#F2F3F3")
ax.text(1.5, 7.35, "인터넷 사용자", fontsize=11, weight="bold", ha="center")
ax.text(1.5, 6.9, "브라우저 / curl", fontsize=9, ha="center")

box(ax, 0.3, 4.7, 2.4, 1.2, "#232F3E", "#F2F3F3")
ax.text(1.5, 5.45, "학습자 PC", fontsize=11, weight="bold", ha="center")
ax.text(1.5, 5.0, f"SSH 소스 {MY_IP}", fontsize=9, ha="center")

box(ax, 0.3, 0.6, 2.4, 1.6, C_IAM, "#FDECEE")
ax.text(1.5, 1.75, "IAM 사용자", fontsize=11, weight="bold", ha="center", color=C_IAM)
ax.text(1.5, 1.3, "EC2/VPC/SG 최소권한", fontsize=9, ha="center")
ax.text(1.5, 0.9, "AdministratorAccess 없음", fontsize=9, ha="center")

# AWS 클라우드 / 리전
box(ax, 3.3, 0.3, 9.4, 8.0, "#232F3E", "white", lw=1.5, ls="--")
ax.text(3.45, 8.05, "AWS Cloud · Region ap-northeast-2", fontsize=10, color=C_TXT, weight="bold")

# IGW (VPC 경계)
box(ax, 3.5, 5.55, 1.4, 1.3, C_IGW, "#F1E8FF")
ax.text(4.2, 6.35, "Internet", fontsize=10, weight="bold", ha="center", color=C_IGW)
ax.text(4.2, 5.95, "Gateway", fontsize=10, weight="bold", ha="center", color=C_IGW)

# VPC
box(ax, 5.05, 0.6, 7.4, 7.15, C_VPC, "#FAF7FF", lw=2.5)
ax.text(5.3, 7.35, f"VPC  {VPC_CIDR}", fontsize=12, weight="bold", color=C_VPC)

# Route table
box(ax, 5.3, 5.6, 3.3, 1.45, C_RT, "#EEF1F6")
ax.text(6.95, 6.78, "Public Route Table", fontsize=10, weight="bold", ha="center", color=C_RT)
ax.text(5.45, 6.35, f"{VPC_CIDR}  →  local", fontsize=9)
ax.text(5.45, 5.95, "0.0.0.0/0     →  igw-xxxx", fontsize=9)

# Public subnet
box(ax, 5.3, 0.9, 6.9, 4.4, C_SUB, "#EEF8EC", lw=2.2)
ax.text(5.5, 4.95, f"Public Subnet  {SUBNET_CIDR}  ({AZ})", fontsize=11, weight="bold", color=C_SUB)

# Security group
box(ax, 5.55, 1.15, 6.4, 3.5, C_SG, "none", lw=2, ls="--")
ax.text(5.7, 4.35, "Security Group  web-sg", fontsize=10, weight="bold", color=C_SG)

# EC2
box(ax, 5.85, 1.4, 2.9, 2.7, C_EC2, "#FFF3E8", lw=2.2)
ax.text(7.3, 3.75, "EC2  t3.micro", fontsize=11, weight="bold", ha="center", color=C_EC2)
ax.text(7.3, 3.3, "Ubuntu 24.04 LTS", fontsize=9, ha="center")
ax.text(7.3, 2.9, "Nginx :80  ( / , /health )", fontsize=9, ha="center")
ax.text(7.3, 2.5, "EBS gp3 8GiB", fontsize=9, ha="center")
ax.text(7.3, 2.0, f"Public IP {PUBLIC_IP}", fontsize=9, ha="center", weight="bold")
ax.text(7.3, 1.65, "Private IP 10.0.1.x", fontsize=9, ha="center")

# SG rules table
ax.text(9.25, 3.85, "인바운드 규칙", fontsize=9.5, weight="bold", color=C_SG)
ax.text(9.25, 3.45, "TCP 80   0.0.0.0/0", fontsize=9)
ax.text(9.25, 3.1, f"TCP 22   {MY_IP}", fontsize=9)
ax.text(9.25, 2.75, "그 외    전부 차단", fontsize=9)
ax.text(9.25, 2.25, "아웃바운드 규칙", fontsize=9.5, weight="bold", color=C_SG)
ax.text(9.25, 1.85, "All      0.0.0.0/0", fontsize=9)
ax.text(9.25, 1.5, "(apt, curl 용)", fontsize=8.5)

# 트래픽 흐름
arrow(ax, (2.7, 7.2), (3.55, 6.45), "#1A73E8", "① HTTP :80", lx=-0.15, ly=0.35)
arrow(ax, (4.9, 6.2), (5.3, 6.2), "#1A73E8")
arrow(ax, (8.3, 5.6), (8.3, 4.1), "#1A73E8", "② 0.0.0.0/0 라우팅 → ③ SG 80 허용", lx=1.9, ly=0.6)
arrow(ax, (2.7, 5.3), (3.5, 5.85), "#2E7D32", "SSH :22", lx=-0.1, ly=-0.3, ls="--")
arrow(ax, (5.85, 1.8), (4.2, 5.55), "#7B7B7B", "아웃바운드\n(apt, curl\nexample.com)",
      lx=-0.55, ly=-0.2, ls=":")
arrow(ax, (2.7, 1.4), (5.05, 1.4), C_IAM, "콘솔/API로 구성", ly=0.3, ls="--")

# 범례
ax.text(3.45, 0.42, "범례  파랑 실선: 외부 HTTP 요청 흐름  |  초록 파선: SSH (내 IP만)  |  회색 점선: 아웃바운드  |  빨강 파선: 관리 (IAM)",
        fontsize=8.5, color=C_TXT)

OUT.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT, bbox_inches="tight", facecolor="white")
print(f"saved: {OUT}")
