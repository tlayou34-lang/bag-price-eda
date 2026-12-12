"""핵심 분석 그래프 6개 (그림 4~9)를 저장한다: 주민부담률, 분자·분모 분해, 고령인구 4분위,
유형 안 상관, 교부세·조정교부금 비중, 상관계수 요약.

실행: python src/figures_core.py   (core_analysis.py, figures.py 다음에 실행)

작성: 심기훈
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from config import COL, NAVY, TAB, set_korean_font
from figures import bar_labels, save, scatter_by_type

set_korean_font()


# 그림 4. 주민부담률과 가격, 1인당 처리비와 가격 ------------------------
def fig_burden():
    fig, axs = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True)
    scatter_by_type(axs[0], "burden_pct", "price20", logx=True)
    axs[0].set_xlabel("주민부담률 (%, 로그 축)")
    axs[0].set_xticks([3, 10, 30, 100])
    axs[0].set_xticklabels(["3", "10", "30", "100"])
    axs[0].minorticks_off()
    axs[0].set_ylabel("20L 봉투 가격 (원)")
    scatter_by_type(axs[1], "cost_pc", "price20", logx=True)
    axs[1].set_xlabel("1인당 수거·처리비 (원/년, 로그 축)")
    ticks = [10_000, 20_000, 50_000, 100_000, 200_000]
    axs[1].set_xticks(ticks)
    axs[1].set_xticklabels(["1만", "2만", "5만", "10만", "20만"])
    axs[1].minorticks_off()
    axs[0].legend(frameon=False, loc="lower right", fontsize=9)
    save(fig, "fig04_burden_and_cost_vs_price")


# 그림 5. 주민부담률의 분자와 분모: 군 vs 자치구 ------------------------
def fig_numerator_denominator():
    med = pd.read_csv(TAB / "type_medians.csv", index_col=0).loc[["군", "자치구"]]
    fig, ax = plt.subplots(figsize=(7.5, 4))
    x = np.arange(2)
    w = 0.36
    for i, t in enumerate(["군", "자치구"]):
        vals = med.loc[t, ["revenue_pc", "cost_pc"]] / 1e4
        bars = ax.bar(x + (i - 0.5) * (w + 0.02), vals, w, color=COL[t], label=t,
                      edgecolor="white", linewidth=2)
        bar_labels(ax, bars, lambda v: f"{v:.1f}만 원")
    r_rev = med.loc["자치구", "revenue_pc"] / med.loc["군", "revenue_pc"]
    r_cost = med.loc["군", "cost_pc"] / med.loc["자치구", "cost_pc"]
    ax.set_xticks(x)
    ax.set_xticklabels([f"분자: 1인당 봉투 판매수입\n(차이 {r_rev:.1f}배)",
                        f"분모: 1인당 수거·처리비\n(차이 {r_cost:.1f}배)"])
    ax.set_ylabel("만 원 / 년 (중앙값)")
    ax.legend(frameon=False)
    ax.set_ylim(0, 12)
    save(fig, "fig05_numerator_vs_denominator")


# 그림 6. 고령인구 비율 4분위 ------------------------------------------
def fig_elderly_quartiles():
    q = pd.read_csv(TAB / "elderly_quartiles.csv", index_col=0)
    labels = [f"{i}\n{r.range_min:.0f}~{r.range_max:.0f}%" for i, r in q.iterrows()]
    fig, axs = plt.subplots(1, 2, figsize=(10, 4))
    bars = axs[0].bar(labels, q.burden_median, color=["#9DB8F0", "#9DB8F0", "#2347C9", "#2347C9"],
                      width=0.6, edgecolor="white", linewidth=2)
    bar_labels(axs[0], bars, lambda v: f"{v:.0f}%")
    axs[0].set_title("분위별 주민부담률 (중앙값)", fontsize=11, color=NAVY, loc="left")
    axs[0].set_yticks([])
    axs[0].spines["left"].set_visible(False)
    axs[0].grid(False)
    bottom = np.zeros(len(q))
    for t in ["군", "시", "자치구"]:
        axs[1].bar(labels, q[t], bottom=bottom, color=COL[t], label=t, width=0.6,
                   edgecolor="white", linewidth=1.5)
        for i, v in enumerate(q[t]):
            if v >= 6:
                axs[1].text(i, bottom[i] + v / 2, f"{v}", ha="center", va="center", color="white", fontsize=9.5)
        bottom += q[t].values
    axs[1].set_title("분위별 유형 구성 (곳)", fontsize=11, color=NAVY, loc="left")
    axs[1].legend(frameon=False, ncol=3, loc="upper left", bbox_to_anchor=(0, -0.2))
    axs[1].set_ylim(0, 62)
    for ax in axs:
        ax.set_xlabel("65세 이상 인구 비율 4분위")
    save(fig, "fig06_elderly_quartiles")


# 그림 7. 유형 안에서 다시 본 상관 -------------------------------------
def fig_within_type():
    w = pd.read_csv(TAB / "within_type_corr.csv")
    groups = ["전체", "군", "시", "자치구"]
    fig, ax = plt.subplots(figsize=(8.5, 4))
    x = np.arange(len(groups))
    for i, (var, color) in enumerate([("고령인구 비율", "#2347C9"), ("교부세·조정교부금 비중", "#A855F7")]):
        v = w[w.x == var].set_index("group").loc[groups, "rho"]
        bars = ax.bar(x + (i - 0.5) * 0.38, v, 0.36, color=color, label=f"{var} ↔ 주민부담률",
                      edgecolor="white", linewidth=2)
        for b, val in zip(bars, v):
            ax.text(b.get_x() + b.get_width() / 2, val - 0.03, f"{val:+.2f}", ha="center", va="top",
                    fontsize=9.5, color=NAVY)
    ax.axhline(0, color="#999999", lw=1)
    ax.set_xticks(x)
    ax.set_xticklabels(["전체 229곳", "군 82곳", "시 78곳", "자치구 69곳"])
    ax.set_ylabel("스피어만 ρ")
    ax.set_ylim(-1, 0.15)
    ax.legend(frameon=False, loc="lower right", fontsize=9.5)
    save(fig, "fig07_within_type_corr")


# 그림 8. 교부세·조정교부금 비중과 주민부담률 ---------------------------
def fig_grant():
    fig, ax = plt.subplots(figsize=(8, 4.4))
    scatter_by_type(ax, "grant_share_pct", "burden_pct", logy=True)
    ax.set_yticks([3, 5, 10, 20, 50, 100])
    ax.set_yticklabels(["3", "5", "10", "20", "50", "100"])
    ax.minorticks_off()
    ax.set_xlabel("교부세·조정교부금 비중 (예산 대비 %, = 재정자주도 − 재정자립도)")
    ax.set_ylabel("주민부담률 (%, 로그 축)")
    ax.legend(frameon=False, loc="upper right", fontsize=9)
    save(fig, "fig08_grant_vs_burden")


# 그림 9. 가격과 각 변수의 상관 요약 -----------------------------------
def fig_corr_summary():
    c = pd.read_csv(TAB / "corr_with_price.csv").sort_values("rho")
    fig, ax = plt.subplots(figsize=(8, 4.8))
    colors = ["#2347C9" if v > 0 else "#A855F7" for v in c.rho]
    ax.barh(c.label, c.rho, color=colors, height=0.62, edgecolor="white", linewidth=1.5)
    for i, v in enumerate(c.rho):
        ax.text(v + (0.02 if v > 0 else -0.02), i, f"{v:+.2f}", va="center",
                ha="left" if v > 0 else "right", fontsize=9.5, color=NAVY)
    ax.axvline(0, color="#999999", lw=1)
    ax.set_xlim(-1, 1)
    ax.set_xlabel("20L 봉투 가격과의 스피어만 ρ (229곳)")
    ax.grid(axis="y", visible=False)
    save(fig, "fig09_corr_summary")


if __name__ == "__main__":
    for f in [fig_burden, fig_numerator_denominator, fig_elderly_quartiles, fig_within_type,
              fig_grant, fig_corr_summary]:
        f()
