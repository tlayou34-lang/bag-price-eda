"""봉투 가격 수집과 검증: 2021~2024년 20L 가격을 모으고 고시가격과 대조해 신뢰 등급을 매긴다.

실행: python src/collect_price.py
입력: data/raw/ 의 2021~2024 쓰레기 종량제 현황, 공공데이터포털 고시가격, data/manual/
출력: data/price_input.csv

작성: 심기훈
"""
import numpy as np
import pandas as pd

from config import DATA
from regions import KEY, SIDO, num, sgg_name, sido_name

R = DATA / "raw"
M = DATA / "manual"
F = {
    "jr24": R / "2024_쓰레기종량제현황_세부결과.xlsx",
    "jr23": R / "2023_쓰레기종량제현황.xlsx",
    "jr22": R / "2022_쓰레기종량제현황.xlsx",
    "jr21": R / "2021_쓰레기종량제현황.xlsx",
    "notice": R / "공공데이터포털_종량제봉투가격표준데이터_20L.csv",
}
LITERS = {6: 1, 7: 2, 8: 3, 9: 5, 10: 10, 11: 20, 12: 30, 13: 50, 14: 75}  # 판매 현황 표의 열 → 용량(L)


# ---------------------------------------------------------------- 1. 2024 봉투 가격
def bag_price_2024():
    """「2024 쓰레기 종량제 현황」 3-가: 가정용 20L 평균단가와 리터당 판매단가."""
    d = pd.read_excel(F["jr24"], sheet_name="3-가) 일반용 종량제 봉투 판매 현황", header=None).iloc[5:]
    d = d[d[1] != "시·군·구 합계"].copy()
    d["sido"], d["sgg"] = d[0].map(sido_name), d[1].map(sgg_name)
    d[2], d[3] = d[2].astype(str), d[3].astype(str)
    rows = []
    for (s, g), grp in d.groupby(KEY, sort=False):
        home = grp[grp[2].str.startswith("가정용")]
        if home.empty:
            continue
        unit = home[home[3].str.startswith("평균단가")].iloc[0]
        qty = home[home[3].str.startswith("판매량")].iloc[0]      # 천 매
        amt = home[home[3].str.startswith("판매금액")].iloc[0]    # 백만원
        liters = sum(num(qty[c]) * L for c, L in LITERS.items() if pd.notna(num(qty[c])))
        money = sum(num(amt[c]) for c in LITERS if pd.notna(num(amt[c])))
        won_per_liter = money * 1e6 / (liters * 1e3) if liters else np.nan
        rows.append({"sido": s, "sgg": g, "p20": num(unit[11]), "won_per_liter": won_per_liter})
    p = pd.DataFrame(rows)
    # 20L 판매 기록이 없으면 리터당 판매단가 × 20으로 환산
    p["price20"] = p.p20.fillna(p.won_per_liter * 20)
    p["price_source"] = np.where(p.p20.notna(), "20L 평균단가", "리터당 판매단가×20")
    return p.rename(columns={"p20": "p20_2024"})[KEY + ["price20", "price_source", "p20_2024"]]


# ---------------------------------------------------------------- 2. 과거 가격 2021~2023
def bag_price_2023():
    d = pd.read_excel(F["jr23"], sheet_name="Ⅱ-가-2) 일반용 봉투 판매 현황", header=None)
    c20 = [str(h).replace("\n", "") for h in d.iloc[4]].index("20L")
    d = d.iloc[5:]
    d = d[(d[1] != "시·군·구 합계") & d[0].astype(str).str.match(r"^\d+\.")]
    h = d[d[2].astype(str).str.startswith("가정용") & d[3].astype(str).str.startswith("평균단가")]
    return pd.DataFrame({"sido": h[0].map(sido_name), "sgg": h[1].map(sgg_name),
                         "p20_2023": num(h[c20])}).drop_duplicates(KEY)


def bag_price_old(path, year):
    """2021·2022년 표는 시도·시군구가 첫 열에 번갈아 나오는 옛 양식이다."""
    d = pd.read_excel(path, sheet_name="2-가 ②. 일반용 봉투 판매현황", header=None)
    c20 = [str(h).replace("\n", "") for h in d.iloc[3]].index("20L")
    cur = reg = cat = None
    out = []
    for _, r in d.iloc[4:].iterrows():
        if pd.notna(r[0]):
            n = str(r[0]).strip()
            if n in SIDO:
                cur, reg = SIDO[n], None
            else:
                reg = sgg_name(n)
        if pd.notna(r[1]):
            cat = str(r[1])
        is_unit = cat and cat.startswith("가정용") and str(r[2]).strip() in ("판매단가", "평균단가")
        if is_unit and reg:
            out.append({"sido": cur, "sgg": reg, f"p20_{year}": num(r[c20])})
        elif is_unit and cur == "세종" and reg is None:
            out.append({"sido": "세종", "sgg": "세종시", f"p20_{year}": num(r[c20])})
    p = pd.DataFrame(out).drop_duplicates(KEY)
    p.loc[(p.sido == "인천") & (p.sgg == "남구"), "sgg"] = "미추홀구"
    p.loc[(p.sido == "경북") & (p.sgg == "군위군"), "sido"] = "대구"
    return p


# ---------------------------------------------------------------- 3. 가격 검증
def price_check(df):
    """고시가격(공공데이터포털)과 대조해 가격 신뢰 등급 A~D를 매긴다."""
    notice = pd.read_csv(F["notice"], dtype=str)
    df = df.merge(notice, on=KEY, how="left")

    def matches(row):
        if row.price_source != "20L 평균단가" or pd.isna(row.notice_price20):
            return False
        values = [float(v) for v in str(row.notice_price20).split("/")]
        return round(row.price20) in [round(v) for v in values]

    ok = df.apply(matches, axis=1)
    df["price_grade"] = np.select(
        [df.price_source.ne("20L 평균단가"), ok],
        ["C 환산값", "A 20L 관측 + 현재 고시가격 일치"],
        "B 20L 관측(고시가격 불일치·없음)")
    # 사람이 조례를 확인해 바꾼 등급과 메모
    override = pd.read_csv(M / "price_grade_override.csv")
    for r in override.itertuples():
        df.loc[(df.sido == r.sido) & (df.sgg == r.sgg), "price_grade"] = r.price_grade
    notes = pd.read_csv(M / "price_notes.csv").rename(columns={"note": "price_note"})
    return df.merge(notes, on=KEY, how="left")


def build_price():
    df = bag_price_2024()
    for part in [bag_price_2023(), bag_price_old(F["jr22"], 2022), bag_price_old(F["jr21"], 2021)]:
        df = df.merge(part, on=KEY, how="left")
    return price_check(df).sort_values(KEY).reset_index(drop=True)


if __name__ == "__main__":
    out = build_price()
    path = DATA / "price_input.csv"
    out.to_csv(path, index=False, encoding="utf-8-sig")
    print(f"저장: {path.name}  ({out.shape[0]}행)")
    print("가격 신뢰 등급:", out.price_grade.str[0].value_counts().sort_index().to_dict())
