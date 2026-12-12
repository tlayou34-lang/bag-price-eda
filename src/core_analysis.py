"""3단계: 핵심 분석. 주민부담률을 중심으로 가격 차이가 어디서 오는지 찾는다.

1. 가격과 각 변수의 상관: 주민부담률이 가장 강하다는 것을 확인
2. 주민부담률의 분자(1인당 봉투 수입)와 분모(1인당 처리비) 분해: 차이는 비용에서 벌어졌다
3. 주민부담률이 낮은 곳의 공통점: 고령인구 비율, 교부세·조정교부금 비중
4. 유형 안 상관: 군·시·자치구끼리만 비교해도 같은 방향인지
5. 고령인구 비율 4분위별 주민부담률과 유형 구성

실행: python src/core_analysis.py   (describe.py 다음에 실행)
결과: outputs/tables/corr_with_price.csv, within_type_corr.csv, elderly_quartiles.csv,
      outputs/tables/key_numbers_core.json

작성: 심기훈
"""
import json

import pandas as pd

from config import DATASET, TAB, TYPES
from describe import rho

LABELS = {
    "burden_pct": "주민부담률",
    "grant_share_pct": "교부세·조정교부금 비중",
    "fiscal_autonomy_pct": "재정자주도",
    "cost_pc": "1인당 수거·처리비",
    "subsidy_pc": "1인당 세금 보조액",
    "cost_per_ton": "톤당 수거·처리비용",
    "elderly_pct": "고령인구 비율",
    "area_per_vehicle": "차량 1대당 관할 면적",
    "waste_kg_pc_day": "1인당 하루 배출량",
    "income_avg_10k": "1인당 평균 총급여",
    "fiscal_indep_pct": "재정자립도",
    "density": "인구밀도",
}


def main():
    d = pd.read_csv(DATASET)
    K = {}

    # 1. 가격과 각 변수의 상관 -------------------------------------------
    rows = []
    for c, lab in LABELS.items():
        r, p, n = rho(d[c], d.price20)
        rows.append({"variable": c, "label": lab, "rho": round(r, 3), "p": p, "n": n})
    corr = pd.DataFrame(rows).sort_values("rho", ascending=False)
    corr.to_csv(TAB / "corr_with_price.csv", index=False, encoding="utf-8-sig")
    K["corr_with_price"] = {r.label: r.rho for r in corr.itertuples()}

    # 2. 주민부담률 분해: 분자(1인당 봉투 수입)와 분모(1인당 처리비) ------
    med = d.groupby("type")[["revenue_pc", "cost_pc", "grant_share_pct"]].median()
    K["ratio_revenue_pc_gu_vs_gun"] = round(med.loc["자치구", "revenue_pc"] / med.loc["군", "revenue_pc"], 2)
    K["ratio_cost_pc_gun_vs_gu"] = round(med.loc["군", "cost_pc"] / med.loc["자치구", "cost_pc"], 2)
    K["ratio_grant_gun_vs_gu"] = round(med.loc["군", "grant_share_pct"] / med.loc["자치구", "grant_share_pct"], 2)

    # 3~4. 주민부담률과 엮인 변수: 전체·유형 안 ------------------------
    within = []
    for x in ["elderly_pct", "grant_share_pct"]:
        r, p, n = rho(d[x], d.burden_pct)
        within.append({"x": LABELS[x], "group": "전체", "rho": round(r, 3), "p": p, "n": n})
        for t in TYPES:
            g = d[d.type == t]
            r, p, n = rho(g[x], g.burden_pct)
            within.append({"x": LABELS[x], "group": t, "rho": round(r, 3), "p": p, "n": n})
    within = pd.DataFrame(within)
    within.to_csv(TAB / "within_type_corr.csv", index=False, encoding="utf-8-sig")
    K["within_type"] = {f"{r.x}|{r.group}": r.rho for r in within.itertuples()}

    # 5. 고령인구 비율 4분위 -------------------------------------------
    d["elderly_q"] = pd.qcut(d.elderly_pct, 4, labels=["1분위", "2분위", "3분위", "4분위"])
    q = d.groupby("elderly_q", observed=True).agg(
        range_min=("elderly_pct", "min"), range_max=("elderly_pct", "max"),
        burden_median=("burden_pct", "median"), n=("sgg", "size")).round(1)
    comp = pd.crosstab(d.elderly_q, d.type).reindex(columns=TYPES, fill_value=0)
    q = q.join(comp)
    q.to_csv(TAB / "elderly_quartiles.csv", encoding="utf-8-sig")
    K["elderly_quartiles"] = q.reset_index().to_dict(orient="records")

    with open(TAB / "key_numbers_core.json", "w", encoding="utf-8") as f:
        json.dump(K, f, ensure_ascii=False, indent=2, default=float)
    print(json.dumps(K, ensure_ascii=False, indent=1, default=float)[:4000])


if __name__ == "__main__":
    main()
