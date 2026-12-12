"""공통 설정: 경로, 한글 글꼴, 색상.

작성: 김경택·심기훈 (분석 공통)
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RAW = DATA / "raw_input.csv"
DATASET = DATA / "analysis_dataset.csv"
FIG = ROOT / "outputs" / "figures"
TAB = ROOT / "outputs" / "tables"
FIG.mkdir(parents=True, exist_ok=True)
TAB.mkdir(parents=True, exist_ok=True)

# 유형 순서와 색 (색각이상 검사를 통과한 조합)
TYPES = ["자치구", "시", "군"]
COL = {"자치구": "#2347C9", "시": "#22B5E8", "군": "#A855F7"}
MARK = {"자치구": "o", "시": "s", "군": "^"}
NAVY, GRAY, LIGHT = "#0B1F4D", "#55607A", "#C9D6F5"

# 2024년 최저시급, 부산처럼 소각·매립을 광역 단위에서 맡는 6개 시도
MIN_WAGE_2024 = 9860
METRO_DISPOSAL = ["부산", "대구", "광주", "대전", "울산", "제주"]


def set_korean_font():
    """설치된 한글 글꼴을 찾아 matplotlib에 등록한다."""
    candidates = ["Noto Sans CJK KR", "NanumGothic", "Malgun Gothic", "AppleGothic", "Noto Sans KR"]
    installed = {f.name for f in fm.fontManager.ttflist}
    for name in candidates:
        if name in installed:
            plt.rcParams["font.family"] = name
            break
    else:  # .ttc 파일만 있는 경우
        for path in fm.findSystemFonts():
            if "NotoSansCJK-Regular" in path:
                fm.fontManager.addfont(path)
                plt.rcParams["font.family"] = fm.FontProperties(fname=path).get_name()
                break
    plt.rcParams.update({
        "axes.unicode_minus": False,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#999999",
        "axes.grid": True,
        "grid.color": "#ECEFF5",
        "axes.axisbelow": True,
        "font.size": 11,
        "figure.dpi": 100,
        "savefig.dpi": 200,
        "savefig.bbox": "tight",
    })
