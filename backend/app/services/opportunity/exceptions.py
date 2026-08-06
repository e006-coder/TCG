class OpportunityEngineError(Exception):
    pass


class MissingThresholdConfigurationError(OpportunityEngineError):
    """opportunity_rulesに必要なopportunity_typeの閾値が見つからない場合に送出する。"""
