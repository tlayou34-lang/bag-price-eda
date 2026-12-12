"""통계 자료 수집: 인구·면적, 배출량, 비용, 재정, 소득을 시군구 단위로 모은다.

실행: python src/collect_stats.py
입력: data/raw/ 의 종량제 현황(표 1-다), 폐기물 통계, 지방재정365, 국세통계, 주민등록 인구
출력: data/stats_input.csv (229행)

작성: 김관률
"""
import re

import numpy as np
import pandas as pd
from lxml import etree

from config import DATA
from regions import KEY, SIDO, num, sgg_name, sido_name

R = DATA / "raw"
F = {
    "jr24": R / "2024_쓰레기종량제현황_세부결과.xlsx",
    "waste": R / "2024_생활계폐기물_발생및처리현황.xlsx",
    "indep": R / "2024_지방재정365_재정자립도.xlsx",
    "auto": R / "2024_지방재정365_재정자주도.xlsx",
    "income": R / "2024_국세통계_4-2-15_시군구별_근로소득.xlsx",
    "pop": R / "2024-12_주민등록_시군구_1세별인구.xls",
}


# ---------------------------------------------------------------- 1. 주민부담률·비용
def burden_table():
    """「2024 쓰레기 종량제 현황」 1-다: 주민부담률, 종량제 수입, 수거·처리비용, 처리비."""
    x = pd.read_excel(F["jr24"], sheet_name="1-다) 생활폐기물 주민부담률", header=None)
    i = x.index[x[0].astype(str).str.contains("시군구 상세")]
    x = x.iloc[(i[0] if len(i) else 0):]
    x = x[x[1].notna() & (x[1] != "시·군·구 합계") & x[0].astype(str).str.match(r"^\d+\.")]
    disposal = num(x[11]).fillna(0) + num(x[12]).fillna(0)   # 위탁 처리비 + 자체 처리비
    out = pd.DataFrame({"sido": x[0].map(sido_name), "sgg": x[1].map(sgg_name),
                        "burden_pct": num(x[2]) * 100, "bag_revenue_mil": num(x[3]),
                        "cost_mil": num(x[5])})
    out["disposal_share_pct"] = disposal.values / out.cost_mil.values * 100
    return out.drop_duplicates(KEY)


# ---------------------------------------------------------------- 2. 폐기물 통계
def waste_sheet(name):
    x = pd.read_excel(F["waste"], sheet_name=name, header=None)
    x[0], x[1] = x[0].ffill(), x[1].ffill()
    return x


def waste_tables():
    """「2024 전국 폐기물 발생 및 처리현황」: 면적·인구, 혼합배출량, 수거차량, 청소예산."""
    a = waste_sheet("1-나. (시군구) 생활폐기물관리구역현황").iloc[5:]
    a = a[~a[1].isin(["합계", "소계"])]
    area = pd.DataFrame({"sido": a[0], "sgg": a[1].map(sgg_name),
                         "area_km2": num(a[2]), "population": num(a[3])})

    w = waste_sheet("2-나-1). (시군구) 생활(가정)폐기물 발생량").iloc[6:]
    w[2], w[3] = w[2].ffill(), w[3].astype(str)
    mix = w[(w[2] == "종량제방식 등 혼합배출") & (w[3] == "소계") & ~w[1].isin(["합계", "소계"])]
    waste = pd.DataFrame({"sido": mix[0], "sgg": mix[1].map(sgg_name),
                          "waste_ton": num(mix[5]), "landfill_ton": num(mix[10])})
    waste["landfill_pct"] = waste.landfill_ton / waste.waste_ton * 100

    sheet = [s for s in pd.ExcelFile(F["waste"]).sheet_names if s.startswith("3-나-1")][0]
    t = waste_sheet(sheet).iloc[5:]
    t = t[~t[1].isin(["합계", "소계"])]
    trucks = pd.DataFrame({"sido": t[0], "sgg": t[1].map(sgg_name), "vehicles": num(t[3])})

    b = waste_sheet("4-나-1). (시군구) 생활폐기물관리예산").iloc[6:]
    b = b[~b[1].isin(["합계", "소계"])]
    total, own_sido, own_sgg, fee = num(b[2]), num(b[5]), num(b[7]), num(b[10])
    # 세종은 단층제라 자체예산이 광역(시도) 칸에 적혀 있다
    own = np.where(b[0].eq("세종"), own_sido, own_sgg)
    budget = pd.DataFrame({"sido": b[0], "sgg": b[1].map(sgg_name),
                           "clean_own_budget_pct": own / total * 100,
                           "clean_fee_pct": fee / total * 100})
    return (area.merge(waste.drop(columns="landfill_ton"), on=KEY)
            .merge(trucks, on=KEY, how="left").merge(budget, on=KEY, how="left"))


# ---------------------------------------------------------------- 3. 재정
def fiscal():
    """지방재정365: 재정자립도·재정자주도. 세종·제주시·서귀포시는 본청 값을 쓴다."""
    zone = pd.read_excel(F["indep"])

    def split(name, sido):
        return name[len(sido):] if isinstance(sido, str) and name.startswith(sido) else name

    ind = zone.assign(sido=zone["지역명"], sgg=[split(n, s) for n, s in zip(zone["자치단체명"], zone["지역명"])])
    ind = ind.rename(columns={"재정자립도[최종](개편후)": "fiscal_indep_pct"})
    bon_i = ind[ind["자치단체명"].str.endswith("본청")].set_index("sido").fiscal_indep_pct
    sej_i = ind[ind["자치단체명"].str.contains("세종")].fiscal_indep_pct.iloc[0]
    ind = ind[~ind["자치단체명"].str.endswith("본청")][KEY + ["fiscal_indep_pct"]]

    au = pd.read_excel(F["auto"], sheet_name="데이터", header=None).iloc[3:]
    au.columns = ["name", "own", "auto", "budget", "fiscal_autonomy_pct"]
    au = au.merge(zone[["지역명", "자치단체명"]], left_on="name", right_on="자치단체명", how="left")
    au["sido"] = au["지역명"]
    au["sgg"] = [split(n, s) for n, s in zip(au.name, au.sido)]
    bon_a = au[au.name.str.endswith("본청")].set_index("sido").fiscal_autonomy_pct
    au = au[~au.name.str.endswith("본청")][KEY + ["fiscal_autonomy_pct"]]

    extra = pd.DataFrame([
        {"sido": "세종", "sgg": "세종시", "fiscal_indep_pct": sej_i, "fiscal_autonomy_pct": bon_a["세종"]},
        {"sido": "제주", "sgg": "제주시", "fiscal_indep_pct": bon_i["제주"], "fiscal_autonomy_pct": bon_a["제주"]},
        {"sido": "제주", "sgg": "서귀포시", "fiscal_indep_pct": bon_i["제주"], "fiscal_autonomy_pct": bon_a["제주"]},
    ])
    out = ind.merge(au, on=KEY, how="outer")
    out = pd.concat([out, extra], ignore_index=True)
    out["fiscal_autonomy_pct"] = num(out.fiscal_autonomy_pct)
    return out.drop_duplicates(KEY, keep="last")


# ---------------------------------------------------------------- 4. 소득
def income():
    """국세통계 4-2-15: 주소지 기준 근로소득 총급여 ÷ 인원 (만원)."""
    rows, cur = [], None
    for _, sheet in pd.read_excel(F["income"], sheet_name=None, header=None).items():
        for _, r in sheet.iloc[12:].iterrows():
            n = r[0]
            if pd.isna(n) or pd.isna(num(r[2])):
                continue
            n = str(n)
            if n.strip() == "전국" or n.startswith("기타"):
                continue
            if not n.startswith(" "):           # 들여쓰기가 없으면 시도 행
                cur = n.strip()
                if cur == "세종":
                    rows.append({"sido": "세종", "sgg": "세종시", "n": float(r[2]), "amt": float(r[5])})
                continue
            rows.append({"sido": cur, "sgg": sgg_name(n), "n": float(r[2]), "amt": float(r[5])})
    inc = pd.DataFrame(rows)
    inc["sgg"] = inc.sgg.replace({"미추홀구(남구)": "미추홀구"})
    inc["income_avg_10k"] = inc.amt * 1e6 / inc.n / 1e4   # 백만원 → 만원
    return inc[KEY + ["income_avg_10k"]].drop_duplicates(KEY)


# ---------------------------------------------------------------- 5. 65세 이상 인구
def pop65():
    """주민등록 1세별 인구(KOSIS XML 스프레드시트, EUC-KR): 65세 이상 총인구 합계."""
    raw = F["pop"].read_bytes().decode("euc-kr", errors="replace")
    raw = re.sub(r"^\s*<\?xml[^>]*\?>", "", raw.lstrip())
    root = etree.fromstring(raw.encode("utf-8"), parser=etree.XMLParser(huge_tree=True, recover=True))
    ns = {"ss": "urn:schemas-microsoft-com:office:spreadsheet"}
    idx_attr = "{urn:schemas-microsoft-com:office:spreadsheet}Index"
    sheet = root.findall(".//ss:Worksheet", ns)[0]
    rows = []
    for r in sheet.findall(".//ss:Row", ns):
        vals = []
        for c in r.findall("ss:Cell", ns):
            i = c.get(idx_attr)
            if i:
                vals += [None] * (int(i) - 1 - len(vals))
            d = c.find("ss:Data", ns)
            vals.append(d.text if d is not None else None)
        rows.append(vals)
    p = pd.DataFrame(rows[2:], columns=["region", "age", "item", "unit", "v"])
    p = p[p.item == "총인구수[명]"].copy()
    p["v"] = num(p.v)
    # 표는 지역마다 65세부터 연령별 행이 이어진다: 연속된 같은 지역 행을 합친다
    blocks = p.groupby(p.region.ne(p.region.shift()).cumsum()).agg(region=("region", "first"), v=("v", "sum"))
    recs, cur = [], None
    for _, r in blocks.iterrows():
        n = r.region.strip()
        if n in SIDO:
            cur = SIDO[n]
        if n == "세종특별자치시":
            recs.append({"sido": "세종", "sgg": "세종시", "pop65": r.v})
            continue
        if n in SIDO or n == "전국":
            continue
        recs.append({"sido": cur, "sgg": sgg_name(n), "pop65": r.v})
    out = pd.DataFrame(recs).drop_duplicates(KEY)
    out["sgg"] = out.sgg.replace({"창원시(통합)": "창원시"})
    return out


def build_stats():
    """폐기물 통계의 시군구를 기준으로 나머지 통계를 붙인다."""
    df = waste_tables()
    n = len(df)
    for part in [burden_table(), fiscal(), income(), pop65()]:
        df = df.merge(part, on=KEY, how="left")
    assert len(df) == n, "시군구 이름 맞추기에서 행이 늘었다"
    return df.sort_values(KEY).reset_index(drop=True)


if __name__ == "__main__":
    out = build_stats()
    path = DATA / "stats_input.csv"
    out.to_csv(path, index=False, encoding="utf-8-sig")
    print(f"저장: {path.name}  ({out.shape[0]}행 × {out.shape[1]}열)")
