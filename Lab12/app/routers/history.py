from datetime import timezone

from fastapi import APIRouter, Depends
from sqlmodel import Session, delete, select

from app.database import get_session
from app.models import CalculationSession, CalculatorLog
from app.schemas import ExpressionOut

router = APIRouter(tags=["history"])
HISTORY_LIMIT_MAX = 1000


@router.get("/history")
def read_history(
    limit: int = 50,
    db: Session = Depends(get_session),
) -> list[ExpressionOut]:
    logs = db.exec(
        select(CalculatorLog)
        .order_by(CalculatorLog.timestamp, CalculatorLog.id)
        .limit(max(0, min(limit, HISTORY_LIMIT_MAX)))
    )
    return [
        ExpressionOut(
            expr=log.expr,
            result=log.result,
            timestamp=log.timestamp.astimezone(timezone.utc).isoformat(),
        )
        for log in logs
    ]


@router.delete("/history")
def clear_history(db: Session = Depends(get_session)):
    db.exec(delete(CalculationSession))
    db.commit()
    return {"ok": True, "cleared": True}
