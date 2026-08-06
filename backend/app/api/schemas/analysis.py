"""POST /api/v1/analysis のRequest/Response。

Application Layer（app.services.analysis.schemas）で定義済みのAnalysisRequest /
AnalysisResultをそのまま公開APIの契約として使う。API層で新たにフィールドを
定義・変更することはしない（判断ロジック・計算処理をAPI層に持たせないため）。
"""

from app.services.analysis.schemas import AnalysisRequest, AnalysisResult

__all__ = ["AnalysisRequest", "AnalysisResult"]
