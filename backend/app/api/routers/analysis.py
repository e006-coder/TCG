from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api import repository as api_repository
from app.api.schemas.analysis import AnalysisRequest, AnalysisResult
from app.api.schemas.common import ErrorResponse
from app.core.database import get_db
from app.services.analysis.exceptions import CardNotResolvedError, NoMarketDataError
from app.services.analysis.service import analyze

router = APIRouter(prefix="/analysis", tags=["analysis"])


@router.post(
    "",
    response_model=AnalysisResult,
    responses={
        404: {"model": ErrorResponse, "description": "カードを一意に解決できなかった"},
        422: {"model": ErrorResponse, "description": "市場データが不足している"},
    },
)
def create_analysis(request: AnalysisRequest, db: Session = Depends(get_db)) -> AnalysisResult:
    """Analysis Orchestrator（app.services.analysis.service.analyze）を呼び出すだけ。
    判断ロジック・計算処理はここに書かない。

    分析結果はRepository経由でanalysis_runsに保存し（監査用の履歴）、
    recommendation_results / opportunity_alertsはそのanalysis_idに紐付けて保存する。
    """
    try:
        result = analyze(db, request)
    except CardNotResolvedError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"カードを一意に解決できませんでした: {e}"
        )
    except NoMarketDataError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"市場データが不足しています: {e}",
        )

    analysis_run = api_repository.save_analysis_run(
        db,
        card_id=result.card.card_id,
        executed_at=datetime.now(timezone.utc),
        decision=result.decision_result.decision.value,
        score=result.decision_result.score,
        confidence_score=result.confidence_result.confidence_score,
    )
    api_repository.save_recommendation_result(
        db, analysis_run.analysis_id, result.recommendation_result
    )
    api_repository.save_opportunity_results(
        db, analysis_run.analysis_id, result.opportunity_results
    )
    db.commit()

    return result
