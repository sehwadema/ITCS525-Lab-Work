import math
from datetime import datetime, timedelta, timezone

from asteval import Interpreter
from fastapi import APIRouter, Depends
from fastapi.encoders import jsonable_encoder
from sqlmodel import Session, select

from app.database import get_session
from app.dependencies import expand_percent
from app.models import CalculationSession, CalculatorLog
from app.schemas import ExpressionIn

router = APIRouter(tags=["calculator"])


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


@router.post("/calculate")
def calculate(
    expr: ExpressionIn,
    code: str = Depends(expand_percent),
    db: Session = Depends(get_session),
):
    try:
        # Each calculation gets its own evaluator and error state.
        aeval = Interpreter(minimal=True, usersyms={"pi": math.pi, "e": math.e})
        result = aeval(code)
        if aeval.error:
            msg = "; ".join(str(e.get_error()) for e in aeval.error)
            return {"ok": False, "expr": expr, "result": "", "error": msg}
        stored_result = jsonable_encoder(result)
    except Exception as exc:
        return {"ok": False, "expr": expr, "error": str(exc)}

    timestamp = utc_now()
    latest = db.exec(
        select(CalculatorLog)
        .order_by(CalculatorLog.timestamp.desc(), CalculatorLog.id.desc())
        .limit(1)
    ).first()

    if latest is not None and timestamp - latest.timestamp <= timedelta(seconds=10):
        calculation_session = latest.session
    else:
        if latest is not None:
            latest.session.ended_at = latest.timestamp
        calculation_session = CalculationSession(started_at=timestamp)

    log = CalculatorLog(
        expr=expr.expr,
        result=stored_result,
        timestamp=timestamp,
        session=calculation_session,
    )
    db.add(log)
    db.commit()
    return {"ok": True, "expr": expr, "result": result, "error": ""}
