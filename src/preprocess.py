"""0단계: 통계 자료(collect_stats)와 봉투 가격(collect_price)을 합쳐 시군구 원자료를 만든다.

실행: python src/preprocess.py
출력: data/raw_input.csv (229행 × 30열)

- collect_stats.py (김관률): 인구·면적, 배출량, 비용, 재정, 소득, 65세 이상 인구
- collect_price.py (심기훈): 2021~2024 봉투 가격, 고시가격 대조와 신뢰 등급
- 이 파일 (심기훈): 두 자료를 합치고 유형·수도권·접경지역을 붙인 뒤 열 순서를 정한다.

작성: 심기훈
"""
import numpy as np

from collect_price import build_price
from collect_stats import build_stats
from config import RAW
from regions import KEY

METRO = {"서울", "부산", "대구", "인천", "광주", "대전", "울산"}
CAPITAL = {"서울", "인천", "경기"}
GANGWON_BORDER = ["철원군", "화천군", "양구군", "인제군", "고성군"]  # 접경지역 지원 특별법 시행령 제2조


COLUMNS = ["sido", "sgg", "type", "capital_area", "gangwon_border", "price20", "price_source",
           "price_grade", "price_note", "notice_price20", "notice_date",
           "p20_2021", "p20_2022", "p20_2023", "p20_2024", "population", "area_km2", "pop65",
           "waste_ton", "landfill_pct", "burden_pct", "bag_revenue_mil", "cost_mil",
           "disposal_share_pct", "fiscal_indep_pct", "fiscal_autonomy_pct", "income_avg_10k",
           "vehicles", "clean_own_budget_pct", "clean_fee_pct"]


def build():
    # 가격 표와 통계 표에 모두 있는 229곳
    df = build_price().merge(build_stats(), on=KEY)

    df["type"] = np.where(df.sgg.str.endswith("군"), "군",
                          np.where(df.sido.isin(METRO) & df.sgg.str.endswith("구"), "자치구", "시"))
    df["capital_area"] = df.sido.isin(CAPITAL).astype(int)
    df["gangwon_border"] = ((df.sido == "강원") & df.sgg.isin(GANGWON_BORDER)).astype(int)
    return df[COLUMNS].sort_values(KEY).reset_index(drop=True)


if __name__ == "__main__":
    out = build()
    missing = out.drop(columns=["price_note", "notice_price20", "notice_date",
                                "p20_2021", "p20_2022", "p20_2023", "p20_2024"]).isna().sum()
    if missing.any():
        print("빈 값이 있는 열:\n", missing[missing > 0])
    out.to_csv(RAW, index=False, encoding="utf-8-sig")
    print(f"저장: {RAW.name}  ({out.shape[0]}행 × {out.shape[1]}열)")
    print("유형별:", out.type.value_counts().to_dict())
