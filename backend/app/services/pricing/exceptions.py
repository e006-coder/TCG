class PriceEngineError(Exception):
    pass


class InvalidPriceInputError(PriceEngineError):
    """総投資額が0以下など、計算を継続できない入力値の場合に送出する。"""
