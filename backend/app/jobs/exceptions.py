class JobError(Exception):
    pass


class JobExecutionError(JobError):
    """Job実行中に失敗した場合に送出する。DBは呼び出し元でROLLBACK済みの状態で送出される。"""
