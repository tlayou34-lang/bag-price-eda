"""2단계: 모은 통계 자료(stats_input.csv)의 품질을 점검한다.

실행: python src/check_data.py
출력: outputs/data_check/data_check_columns.csv  (열마다 빈 칸 수, 최솟값, 중앙값, 최댓값)
      outputs/data_check/data_check_summary.txt  (지역 수, 빈 칸, 값의 앞뒤, 눈에 띄는 값)

작성: 김관률
"""
import pandas as pd

from config import DATA, ROOT

OUT = ROOT / "outputs" / "data_check"
OUT.mkdir(parents=True, exist_ok=True)

EXPECTED_N = 229  # 2024년 시군구 수


def main():
    d = pd.read_csv(DATA / "stats_input.csv")
    lines = []

    # 1. 지역 수
    dup = d.duplicated(["sido", "sgg"]).sum()
    lines.append(f"지역 수: {len(d)}곳 (기대값 {EXPECTED_N}곳, 중복 {dup}건)")
    lines.append(f"시도 수: {d.sido.nunique()}개")
    n_gun = d.sgg.str.endswith("군").sum()
    lines.append(f"군: {n_gun}곳")

    # 2. 열마다 빈 칸과 범위
    num = d.select_dtypes("number")
    cols = pd.DataFrame({"빈 칸": d.isna().sum(), "최솟값": num.min(),
                         "중앙값": num.median(), "최댓값": num.max()}).round(2)
    cols.to_csv(OUT / "data_check_columns.csv", encoding="utf-8-sig")
    empty = d.isna().sum()
    lines.append("빈 칸이 있는 열: " + ("없음" if empty.sum() == 0 else str(empty[empty > 0].to_dict())))

    # 3. 값의 앞뒤가 맞는지
    lines.append(f"65세 이상 인구가 전체 인구보다 많은 곳: {(d.pop65 > d.population).sum()}곳")
    lines.append(f"매립비율이 0~100%를 벗어난 곳: {(~d.landfill_pct.between(0, 100)).sum()}곳")
    lines.append(f"재정자립도가 재정자주도보다 큰 곳: {(d.fiscal_indep_pct > d.fiscal_autonomy_pct).sum()}곳")
    over = d[d.burden_pct > 100]
    lines.append(f"주민부담률 100% 초과: {len(over)}곳 → "
                 + ", ".join(f"{r.sido} {r.sgg} {r.burden_pct:.0f}%" for r in over.itertuples()))

    # 4. 눈에 띄는 값 (지우지 않고 기록만 한다)
    kg = d.waste_ton * 1000 / d.population / 366
    w = d.loc[kg.idxmax()]
    lines.append(f"1인당 하루 배출량 1위: {w.sido} {w.sgg} {kg.max():.2f}kg")
    low = d.loc[d.disposal_share_pct.idxmin()]
    lines.append(f"처리비 비중 최저: {low.sido} {low.sgg} {low.disposal_share_pct:.1f}%")

    text = "\n".join(lines)
    (OUT / "data_check_summary.txt").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
