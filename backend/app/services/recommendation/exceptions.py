class RecommendationEngineError(Exception):
    pass


class MissingWeightConfigurationError(RecommendationEngineError):
    """recommendation_weightsに必要なmetric_nameの配点が見つからない場合に送出する。"""
