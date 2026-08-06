class DecisionEngineError(Exception):
    pass


class MissingWeightConfigurationError(DecisionEngineError):
    """decision_weightsに必要なmetric_nameの配点が見つからない場合に送出する。"""
