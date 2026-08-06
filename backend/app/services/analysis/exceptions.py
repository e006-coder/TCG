class AnalysisError(Exception):
    pass


class CardNotResolvedError(AnalysisError):
    """Card Identity Engineが単一のcard_idへ解決できなかった場合に送出する
    （AMBIGUOUS/NOT_FOUND）。
    """


class NoMarketDataError(AnalysisError):
    """Market Engineに価格データがなく、かつ呼び出し側からもsell_priceの指定がない場合に送出する。"""
