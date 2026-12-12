"""4단계: 견고성·예외 점검. 표본을 바꿔 다시 계산하고, 부산 착시와 가격 변화를 확인한다.

실행: python src/robustness.py   (core_analysis.py 다음에 실행)
결과: outputs/tables/robustness.csv, gu_disposal_by_sido.csv, price_by_year.csv,
      outputs/tables/key_numbers_robustness.json

작성: 심기훈
"""
import json

import numpy as np
import pandas as pd

from core_analysis import LABELS
from describe import rho
from config import DATASET, TAB, TYPES


def pct_rank_within(d, col, group="sido"):
    """같은 시도 안에서의 백분위 순위 (동점은 평균 순위)."""
    return d.groupby(group)[col].rank(pct=True, method="average")


def r2_on_dummies(y, groups):
    """시도 더미만 넣은 회귀의 결정계수 R²."""
    X = pd.get_dummies(groups, drop_first=False).astype(float).values
    beta, *_ = np.linalg.lstsq(X, y.values, rcond=None)
    resid = y.values - X @ beta
    return 1 - (resid ** 2).sum() / ((y - y.mean()) ** 2).sum()


def main():
    d = pd.read_csv(DATASET)
    K = {}

    # 6. 견고성 점검 ---------------------------------------------------
    rob = []
    for name, sub in [("전체 229곳", d),
                      ("관측가격 198곳 (환산 31곳 제외)", d[d.observed_price]),
                      ("6개 시도 제외 187곳", d[~d.metro_disposal])]:
        for x in ["burden_pct", "grant_share_pct", "cost_pc"]:
            r, p, n = rho(sub[x], sub.price20)
            rob.append({"sample": name, "x": LABELS[x], "rho": round(r, 3), "p": p, "n": n})
    # 시도 효과: 시도 안 백분위 순위로 다시 계산
    pr = pd.DataFrame({c: pct_rank_within(d, c) for c in ["price20", "burden_pct", "density", "elderly_pct"]})
    for x in ["burden_pct", "density", "elderly_pct"]:
        r, p, n = rho(pr[x], pr.price20)
        rob.append({"sample": "시도 안 백분위 순위", "x": LABELS[x], "rho": round(r, 3), "p": p, "n": n})
    rob = pd.DataFrame(rob)
    rob.to_csv(TAB / "robustness.csv", index=False, encoding="utf-8-sig")
    K["robustness"] = {f"{r.sample}|{r.x}": r.rho for r in rob.itertuples()}
    K["r2_sido_dummies"] = round(float(r2_on_dummies(d.price20, d.sido)), 3)

    # 처리비가 장부에 잡히는 서울·인천 자치구만으로 본 톤당 비용 비교
    si = d[(d.type == "자치구") & d.sido.isin(["서울", "인천"])]
    K["seoul_incheon_gu_n"] = len(si)
    K["ratio_cost_per_ton_gun_vs_seoul_incheon_gu"] = round(
        d[d.type == "군"].cost_per_ton.median() / si.cost_per_ton.median(), 2)

    # 공공데이터포털 고시가격과 일치한 곳 (A등급)
    K["notice_price_match"] = int(d.price_grade.str.startswith("A").sum())

    # 7. 부산 착시: 구 장부에 잡힌 처리비 -------------------------------
    gu = d[d.type == "자치구"].copy()
    gu["disposal_cost_per_ton"] = gu.cost_per_ton * gu.disposal_share_pct / 100
    by_sido = gu.groupby("sido").agg(n=("sgg", "size"),
                                     disposal_share_median=("disposal_share_pct", "median"),
                                     disposal_cost_per_ton_median=("disposal_cost_per_ton", "median"),
                                     burden_median=("burden_pct", "median")).round(1)
    by_sido.sort_values("disposal_share_median").to_csv(TAB / "gu_disposal_by_sido.csv", encoding="utf-8-sig")
    K["gu_disposal_by_sido"] = by_sido.to_dict(orient="index")
    K["busan_over_100"] = d[(d.sido == "부산") & (d.burden_pct > 100)][["sgg", "burden_pct"]].round(1).to_dict(orient="records")

    # 그 밖의 예외: 1인당 배출량 1위
    top = d.loc[d.waste_kg_pc_day.idxmax()]
    K["waste_top"] = {"sgg": f"{top.sido} {top.sgg}", "kg": round(float(top.waste_kg_pc_day), 2)}

    # 8. 가격 변화 2021→2024 (2% 넘게 오르면 인상) ----------------------
    # 4년 모두 20L 단가가 있는 곳만 비교한다.
    both = d.dropna(subset=["p20_2021", "p20_2022", "p20_2023", "p20_2024"])
    chg = both.p20_2024 / both.p20_2021 - 1
    down = both[chg < -0.02]
    K["price_change"] = {"인상": int((chg > 0.02).sum()), "유지": int(chg.between(-0.02, 0.02).sum()),
                         "인하": int(len(down)), "비교 가능": len(both),
                         "인하 지역": (down.sido + " " + down.sgg).tolist()}
    K["rho_change_vs_price2024"] = round(rho(chg, both.price20)[0], 3)
    yearly = d.groupby("type")[["p20_2021", "p20_2022", "p20_2023", "p20_2024"]].median().reindex(TYPES).round(0)
    yearly.to_csv(TAB / "price_by_year.csv", encoding="utf-8-sig")


    with open(TAB / "key_numbers_robustness.json", "w", encoding="utf-8") as f:
        json.dump(K, f, ensure_ascii=False, indent=2, default=float)
    print(json.dumps(K, ensure_ascii=False, indent=1, default=float)[:3000])


if __name__ == "__main__":
    main()
