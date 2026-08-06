class RuleEngineError(Exception):
    pass


class UnknownConditionTypeError(RuleEngineError):
    """rules.condition_typeがevaluator.pyの既知の識別子でない場合に送出する。"""
