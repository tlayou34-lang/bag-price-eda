"""2단계: 기초 분석. 가격 현황, 직관 확인(인구밀도·배출량), 유형별 비교.

실행: python src/describe.py
결과: outputs/tables/type_medians.csv, intuition_corr.csv, key_numbers_describe.json

작성: 김경택
"""
import json

import pandas as pd
from scipy.stats import spearmanr

from config import DATASET, MIN_WAGE_2024, TAB, TYPES


def rho(x, y):
    """스피어만 상관계수와 p값 (결측은 짝지어 제외)."""
    ok = x.notna() & y.notna()
    r = spearmanr(x[ok], y[ok])
    return float(r.statistic), float(r.pvalue), int(ok.sum())


def main():
    d = pd.read_csv(DATASET)
    K = {}

    # 1. 기본 현황 -------------------------------------------------------
    K["n_total"] = len(d)
    K["n_by_type"] = d.type.value_counts().reindex(TYPES).to_dict()
    K["n_observed_price"] = int(d.observed_price.sum())
    K["n_converted_price"] = int((~d.observed_price).sum())
    K["n_variables_raw"] = int(pd.read_csv(DATASET.parent / "raw_input.csv").shape[1])

    # 최고·최저가 사례는 20L 가격을 직접 관측했고 고시가격과도 일치한 곳(A등급)에서만 고른다.
    # (김해 959원은 리터당 단가 환산값, 양산 950원은 마대봉투 혼입 의심이라 사례에서 제외)
    cand = d[d.price_grade.str.startswith("A")]
    lo, hi = cand.loc[cand.price20.idxmin()], cand.loc[cand.price20.idxmax()]
    K["price_min"] = {"sgg": f"{lo.sido} {lo.sgg}", "price": int(lo.price20),
                      "bags_per_hour": int(MIN_WAGE_2024 // lo.price20)}
    K["price_max"] = {"sgg": f"{hi.sido} {hi.sgg}", "price": int(hi.price20),
                      "bags_per_hour": int(MIN_WAGE_2024 // hi.price20)}
    K["price_ratio"] = round(hi.price20 / lo.price20, 2)

    # 2. 직관 확인: 사람이 많으면, 많이 버리면 비쌀까 -------------------
    rows = []
    for c, lab in [("density", "인구밀도"), ("waste_kg_pc_day", "1인당 하루 배출량")]:
        r, p, n = rho(d[c], d.price20)
        rows.append({"variable": c, "label": lab, "rho": round(r, 3), "p": p, "n": n})
    intu = pd.DataFrame(rows)
    intu.to_csv(TAB / "intuition_corr.csv", index=False, encoding="utf-8-sig")
    K["intuition_corr"] = {r.label: r.rho for r in intu.itertuples()}

    # 3. 유형별 중앙값 ---------------------------------------------------
    cols = ["price20", "cost_per_ton", "burden_pct", "revenue_pc", "cost_pc",
            "elderly_pct", "grant_share_pct", "density", "waste_kg_pc_day"]
    med = d.groupby("type")[cols].median().reindex(TYPES).round(2)
    med.to_csv(TAB / "type_medians.csv", encoding="utf-8-sig")
    K["type_medians"] = med.to_dict(orient="index")
    K["ratio_cost_per_ton_gun_vs_gu"] = round(med.loc["군", "cost_per_ton"] / med.loc["자치구", "cost_per_ton"], 2)

    with open(TAB / "key_numbers_describe.json", "w", encoding="utf-8") as f:
        json.dump(K, f, ensure_ascii=False, indent=2, default=float)
    print(json.dumps(K, ensure_ascii=False, indent=1, default=float)[:3000])


if __name__ == "__main__":
    main()
