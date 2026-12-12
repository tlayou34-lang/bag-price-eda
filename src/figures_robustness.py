"""견고성·예외 점검 그래프 3개 (그림 10~12) (부산 착시, 표본별 상관, 가격 변화)를 저장한다.

실행: python src/figures_robustness.py   (robustness.py, figures.py 다음에 실행)

작성: 심기훈
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from config import COL, GRAY, LIGHT, MARK, NAVY, TAB, TYPES, set_korean_font
from figures import bar_labels, save

set_korean_font()


# 그림 10. 부산 착시: 자치구 장부에 잡힌 처리비 비중 --------------------
def fig_busan():
    g = pd.read_csv(TAB / "gu_disposal_by_sido.csv", index_col=0).sort_values("disposal_share_median")
    fig, ax = plt.subplots(figsize=(8, 3.8))
    colors = [LIGHT if s in ("서울", "인천") else "#2347C9" for s in g.index]
    bars = ax.bar(g.index, g.disposal_share_median, color=colors, width=0.6, edgecolor="white", linewidth=2)
    bar_labels(ax, bars, lambda v: f"{v:.0f}%")
    ax.set_ylabel("수거·처리비 중 처리비 비중 (%, 중앙값)")
    ax.set_ylim(0, 50)
    ax.text(0.01, 0.97, "진한 막대 = 소각·매립을 광역시가 맡는 곳", transform=ax.transAxes,
            va="top", fontsize=9.5, color=GRAY)
    save(fig, "fig10_gu_disposal_share_by_sido")


# 그림 11. 견고성: 표본을 바꿔도 같은가 --------------------------------
def fig_robustness():
    r = pd.read_csv(TAB / "robustness.csv")
    samples = ["전체 229곳", "관측가격 198곳 (환산 31곳 제외)", "6개 시도 제외 187곳"]
    names = ["전체 229곳", "관측가격 198곳", "6개 시도 제외 187곳"]
    xs = ["주민부담률", "교부세·조정교부금 비중", "1인당 수거·처리비"]
    shades = ["#0B1F4D", "#2347C9", "#9DB8F0"]
    fig, ax = plt.subplots(figsize=(8.5, 4))
    x = np.arange(len(xs))
    for i, (s, nm, c) in enumerate(zip(samples, names, shades)):
        v = r[r["sample"] == s].set_index("x").loc[xs, "rho"]
        bars = ax.bar(x + (i - 1) * 0.27, v, 0.25, color=c, label=nm, edgecolor="white", linewidth=1.5)
        for b, val in zip(bars, v):
            ax.text(b.get_x() + b.get_width() / 2, val + (0.02 if val > 0 else -0.02), f"{val:+.2f}",
                    ha="center", va="bottom" if val > 0 else "top", fontsize=8.5, color=NAVY)
    ax.axhline(0, color="#999999", lw=1)
    ax.set_xticks(x)
    ax.set_xticklabels([f"{v}\n↔ 봉투 가격" for v in xs])
    ax.set_ylabel("스피어만 ρ")
    ax.set_ylim(-0.95, 1.0)
    ax.legend(frameon=False, loc="upper right", fontsize=9)
    save(fig, "fig11_robustness")


# 그림 12. 가격 변화 2021~2024 -----------------------------------------
def fig_trend():
    y = pd.read_csv(TAB / "price_by_year.csv", index_col=0)
    years = [2021, 2022, 2023, 2024]
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    for t in TYPES:
        ax.plot(years, y.loc[t].values, color=COL[t], marker=MARK[t], lw=2, ms=7,
                markeredgecolor="white", label=t)
        ax.text(2024.08, y.loc[t].values[-1], f"{t} {y.loc[t].values[-1]:.0f}원", va="center",
                fontsize=9.5, color=NAVY)
    ax.set_xticks(years)
    ax.set_xlim(2020.8, 2024.6)
    ax.set_ylabel("20L 평균단가 중앙값 (원)")
    ax.legend(frameon=False, loc="upper left", ncol=3)
    ax.set_ylim(300, 700)
    save(fig, "fig12_price_trend")


if __name__ == "__main__":
    for f in [fig_busan, fig_robustness, fig_trend]:
        f()
