"""Portfolio management endpoints."""
import uuid
from typing import List, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, and_

from app.api.v1.deps import CurrentUser, DBSession
from app.models.portfolio import Portfolio, Position, PositionSide, PositionStatus

router = APIRouter()


class CreatePortfolioRequest(BaseModel):
    name: str = "My Portfolio"
    description: Optional[str] = None
    currency: str = "USD"
    initial_capital: float = 0.0
    is_paper_trading: bool = True
    risk_profile: str = "medium"


class AddPositionRequest(BaseModel):
    symbol: str
    side: PositionSide
    entry_price: float
    quantity: float
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    notes: Optional[str] = None


@router.get("/")
async def list_portfolios(current_user: CurrentUser, db: DBSession):
    result = await db.execute(
        select(Portfolio).where(Portfolio.user_id == current_user.id)
    )
    portfolios = result.scalars().all()
    return [
        {
            "id": str(p.id), "name": p.name,
            "currency": p.currency, "initial_capital": p.initial_capital,
            "is_paper_trading": p.is_paper_trading, "total_pnl": p.total_pnl,
            "ai_risk_level": p.ai_risk_level, "created_at": p.created_at.isoformat(),
        }
        for p in portfolios
    ]


@router.post("/", status_code=201)
async def create_portfolio(
    request: CreatePortfolioRequest,
    current_user: CurrentUser,
    db: DBSession,
):
    portfolio = Portfolio(
        user_id=current_user.id,
        **request.model_dump(),
    )
    db.add(portfolio)
    await db.commit()
    await db.refresh(portfolio)
    return {"id": str(portfolio.id), "message": "Portfolio created."}


@router.get("/{portfolio_id}/positions")
async def get_positions(
    portfolio_id: uuid.UUID,
    current_user: CurrentUser,
    db: DBSession,
):
    portfolio = await db.get(Portfolio, portfolio_id)
    if not portfolio or portfolio.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Portfolio not found.")

    result = await db.execute(
        select(Position).where(
            and_(
                Position.portfolio_id == portfolio_id,
                Position.status == PositionStatus.OPEN,
            )
        )
    )
    positions = result.scalars().all()
    return [
        {
            "id": str(p.id), "symbol": p.symbol, "side": p.side.value,
            "entry_price": p.entry_price, "quantity": p.quantity,
            "current_price": p.current_price, "unrealized_pnl": p.unrealized_pnl,
            "stop_loss": p.stop_loss, "take_profit": p.take_profit,
        }
        for p in positions
    ]


@router.post("/{portfolio_id}/positions", status_code=201)
async def add_position(
    portfolio_id: uuid.UUID,
    request: AddPositionRequest,
    current_user: CurrentUser,
    db: DBSession,
):
    portfolio = await db.get(Portfolio, portfolio_id)
    if not portfolio or portfolio.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Portfolio not found.")

    position = Position(
        portfolio_id=portfolio_id,
        **request.model_dump(),
        status=PositionStatus.OPEN,
    )
    db.add(position)
    await db.commit()
    return {"message": "Position added.", "id": str(position.id)}
