class ConfidenceEngineError(Exception):
    pass


class MissingWeightConfigurationError(ConfidenceEngineError):
    """confidence_weightsに必要なmetric_nameの配点が見つからない場合に送出する。"""
