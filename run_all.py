"""전체 파이프라인 실행: 데이터 수집 → 원자료 통합 → 분석 → 견고성 점검 → 그래프.

실행: python run_all.py
"""
import runpy
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent / "src"
sys.path.insert(0, str(SRC))

STEPS = [
    ("collect_stats.py", "통계 자료 수집 (김관률)"),
    ("check_data.py", "통계 자료 품질 점검 (김관률)"),
    ("collect_price.py", "봉투 가격 수집·검증 (심기훈)"),
    ("preprocess.py", "원자료 통합 (심기훈)"),
    ("derive.py", "파생변수 (김경택)"),
    ("describe.py", "기초 분석 (김경택)"),
    ("core_analysis.py", "핵심 분석: 주민부담률 (심기훈)"),
    ("robustness.py", "견고성·예외 점검 (심기훈)"),
    ("figures.py", "기초 분석 그래프 (김경택)"),
    ("figures_core.py", "핵심 분석 그래프 (심기훈)"),
    ("figures_robustness.py", "견고성 그래프 (심기훈)"),
]

for step, title in STEPS:
    print(f"\n=== {step}: {title} ===")
    runpy.run_path(str(SRC / step), run_name="__main__")
