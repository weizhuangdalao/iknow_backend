from datetime import datetime
from typing import Annotated
from pydantic import PlainSerializer

def _fmt_dt(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d %H:%M:%S")

# 所有 schema 里想用「年月日 时分秒」的 datetime 字段，都用这个类型
DateTimeStr = Annotated[
    datetime,
    PlainSerializer(_fmt_dt, return_type=str, when_used="json"),
]