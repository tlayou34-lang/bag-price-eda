"""1단계: 원자료(raw_input.csv)에서 파생변수를 만들어 analysis_dataset.csv로 저장한다.

실행: python src/derive.py

작성: 김경택
"""
import numpy as np
import pandas as pd

from config import DATASET, METRO_DISPOSAL, RAW

DAYS_2024 = 366  # 2024년은 윤년


def derive(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    won = 1_000_000  # 백만원 → 원

    # 인구·면적
    d["density"] = d.population / d.area_km2                        # 인구밀도 (명/㎢)
    d["elderly_pct"] = d.pop65 / d.population * 100                  # 고령인구 비율 (%)

    # 배출량
    d["waste_kg_pc_day"] = d.waste_ton * 1000 / d.population / DAYS_2024  # 1인당 하루 배출량 (kg)

    # 비용과 수입 (주민부담률 burden_pct는 출처 표 1-다의 값을 그대로 쓴다)
    d["cost_per_ton"] = d.cost_mil * won / d.waste_ton               # 톤당 수거·처리비용 (원)
    d["revenue_pc"] = d.bag_revenue_mil * won / d.population         # 1인당 봉투 판매수입 (원/년)
    d["cost_pc"] = d.cost_mil * won / d.population                   # 1인당 수거·처리비 (원/년)
    d["subsidy_pc"] = (d.cost_mil - d.bag_revenue_mil) * won / d.population  # 1인당 세금 보조액 (원)
    d["collect_cost_per_ton"] = d.cost_per_ton * (1 - d.disposal_share_pct / 100)  # 톤당 순수 수거비용

    # 재정
    d["grant_share_pct"] = d.fiscal_autonomy_pct - d.fiscal_indep_pct  # 교부세·조정교부금 비중 (%)

    # 수거 여건
    d["area_per_vehicle"] = d.area_km2 / d.vehicles                  # 차량 1대당 관할 면적 (㎢)

    # 분석용 구분
    d["observed_price"] = d.price_source.eq("20L 평균단가")           # 20L 가격을 직접 관측한 곳
    d["metro_disposal"] = d.sido.isin(METRO_DISPOSAL)                 # 처리비가 구·군 통계에 덜 잡히는 6개 시도

    return d.replace([np.inf, -np.inf], np.nan)


if __name__ == "__main__":
    raw = pd.read_csv(RAW)
    out = derive(raw)
    out.to_csv(DATASET, index=False, encoding="utf-8-sig")
    print(f"저장: {DATASET.name}  ({out.shape[0]}행 × {out.shape[1]}열)")
