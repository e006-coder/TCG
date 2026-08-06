"""Application Layer: Card分析フロー全体を統合するOrchestrator。

Card Identity → Market → Price → Rule → Confidence → Decision → Explain →
Recommendation → Opportunity の順に各Engineを呼び出し、結果を統合した
AnalysisResultを返す。判定・計算ロジックの追加やEngine内部の変更は行わない。
"""

from sqlalchemy.orm import Session

from app.services.analysis.schemas import AnalysisRequest, AnalysisResult
from app.services.analysis.workflow import run_analysis


def analyze(db: Session, request: AnalysisRequest) -> AnalysisResult:
    return run_analysis(db, request)
