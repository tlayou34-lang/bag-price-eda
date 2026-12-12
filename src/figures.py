"""기초 분석 그래프 4개 (그림 1~3, 13)를 outputs/figures에 PNG로 저장한다.
그래프 공통 도구(save, scatter_by_type, bar_labels)도 여기에 있다.

실행: python src/figures.py

작성: 김경택
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

from config import COL, DATASET, FIG, GRAY, MARK, NAVY, TAB, TYPES, set_korean_font
from describe import rho

set_korean_font()
d = pd.read_csv(DATASET)
comma = FuncFormatter(lambda v, _: f"{v:,.0f}")


def save(fig, name):
    fig.savefig(FIG / f"{name}.png")
    plt.close(fig)
    print("저장:", name)


def scatter_by_type(ax, x, y, logx=False, logy=False):
    for t in TYPES:
        g = d[d.type == t]
        ax.scatter(g[x], g[y], s=26, c=COL[t], marker=MARK[t], edgecolors="white",
                   linewidths=0.6, alpha=0.9, label=f"{t} ({len(g)}곳)")
    if logx:
        ax.set_xscale("log")
    if logy:
        ax.set_yscale("log")
    r, p, n = rho(d[x], d[y])
    ax.set_title(f"스피어만 ρ = {r:+.2f} ({n}곳)", loc="left", fontsize=10.5, color=NAVY,
                 fontweight="bold")


def bar_labels(ax, bars, fmt):
    for b in bars:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height(), fmt(b.get_height()),
                ha="center", va="bottom", fontsize=10, color=NAVY)


# 그림 1. 시도별 20L 봉투 가격 분포 -------------------------------------
def fig_price_by_sido():
    order = d.groupby("sido").price20.median().sort_values().index
    fig, ax = plt.subplots(figsize=(9, 4.6))
    rng = np.random.default_rng(0)
    for i, s in enumerate(order):
        g = d[d.sido == s]
        for t in TYPES:
            h = g[g.type == t]
            ax.scatter(i + rng.uniform(-0.22, 0.22, len(h)), h.price20, s=20, c=COL[t],
                       marker=MARK[t], edgecolors="white", linewidths=0.5,
                       label=t if i == len(order) - 1 else None)
        ax.plot([i - 0.32, i + 0.32], [g.price20.median()] * 2, color=NAVY, lw=1.6)
    ax.set_xticks(range(len(order)))
    ax.set_xticklabels(order)
    ax.set_ylabel("20L 봉투 가격 (원)")
    ax.yaxis.set_major_formatter(comma)
    ax.legend(frameon=False, ncol=3, loc="upper left", bbox_to_anchor=(0, -0.1))
    ax.text(1, -0.13, "가로선 = 시도 중앙값", transform=ax.transAxes, ha="right", va="top",
            fontsize=9, color=GRAY)
    save(fig, "fig01_price_by_sido")


# 그림 2. 직관 확인: 인구밀도·배출량과 가격 -----------------------------
def fig_intuition():
    fig, axs = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True)
    scatter_by_type(axs[0], "density", "price20", logx=True)
    axs[0].set_xlabel("인구밀도 (명/㎢, 로그 축)")
    axs[0].set_xticks([30, 100, 1000, 10000])
    axs[0].set_xticklabels(["30", "100", "1,000", "10,000"])
    axs[0].minorticks_off()
    axs[0].set_ylabel("20L 봉투 가격 (원)")
    scatter_by_type(axs[1], "waste_kg_pc_day", "price20")
    axs[1].set_xlabel("1인당 하루 배출량 (kg)")
    axs[0].legend(frameon=False, loc="lower right", fontsize=9)
    save(fig, "fig02_density_waste_vs_price")


# 그림 3. 유형별 가격·톤당 처리비·주민부담률 ----------------------------
def fig_type_comparison():
    med = pd.read_csv(TAB / "type_medians.csv", index_col=0).reindex(["군", "시", "자치구"])
    spec = [("price20", "20L 봉투 가격 (원)", lambda v: f"{v:,.0f}원"),
            ("cost_per_ton", "톤당 수거·처리비용 (만원)", lambda v: f"{v:.0f}만"),
            ("burden_pct", "주민부담률 (%)", lambda v: f"{v:.0f}%")]
    fig, axs = plt.subplots(1, 3, figsize=(10, 3.8))
    for ax, (c, title, fmt) in zip(axs, spec):
        v = med[c] / (1e4 if c == "cost_per_ton" else 1)
        bars = ax.bar(med.index, v, color=[COL[t] for t in med.index], width=0.6,
                      edgecolor="white", linewidth=2)
        bar_labels(ax, bars, fmt)
        ax.set_title(title, fontsize=11, color=NAVY, loc="left")
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        ax.grid(False)
        ax.set_ylim(0, v.max() * 1.18)
    save(fig, "fig03_type_comparison")


# 그림 13. 소득과 가격 ---------------------------------------------------
def fig_income():
    fig, ax = plt.subplots(figsize=(8, 4.2))
    scatter_by_type(ax, "income_avg_10k", "price20")
    ax.set_xlabel("1인당 평균 총급여 (만 원)")
    ax.set_ylabel("20L 봉투 가격 (원)")
    ax.xaxis.set_major_formatter(comma)
    ax.legend(frameon=False, loc="lower right", fontsize=9)
    save(fig, "fig13_income_vs_price")


if __name__ == "__main__":
    for f in [fig_price_by_sido, fig_intuition, fig_type_comparison, fig_income]:
        f()
