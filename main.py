import asyncio, uvicorn
from typing import Optional, List, Annotated

from fastapi import FastAPI, Depends, HTTPException, status, Path, Query, Body
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy import select, or_, func, desc, asc
from pydantic import BaseModel, Field, validator
from datetime import datetime

from src.database.models import User, Skill, SkillLevel, UserSkillAssoc, Review, Exchange, ExchangeStatus, ReviewLevel, create_db, get_db


app = FastAPI()

@app.get("/api/stats/top-skills")
async def get_top_skills(session: AsyncSession = Depends(get_db)):
    query = select(Skill.name, func.count(UserSkillAssoc.skill_id).label('count')) \
        .join(UserSkillAssoc) \
        .group_by(Skill.name) \
        .order_by(desc('count')) \
        .limit(10)
    result = await session.execute(query)
    return [{"skill": name, "count": count} for name, count in result]

@app.get("/api/stats/active-users")
async def get_active_users(session: AsyncSession = Depends(get_db)):
    query = select(User.username, func.count(Exchange.id).label('exchanges')) \
        .join(Exchange, or_(User.id == Exchange.initiator_id, User.id == Exchange.recipient_id)) \
        .group_by(User.id) \
        .order_by(desc('exchanges')) \
        .limit(10)
    result = await session.execute(query)
    return [{"username": username, "exchanges": count} for username, count in result]

@app.get("/api/stats/exchange-success-rate")
async def get_exchange_success_rate(session: AsyncSession = Depends(get_db)):
    total_query = select(func.count(Exchange.id))
    success_query = select(func.count(Exchange.id)) \
        .where(Exchange.status == ExchangeStatus.completed)
    
    total = await session.scalar(total_query)
    success = await session.scalar(success_query)
    
    success_rate = (success / total * 100) if total > 0 else 0
    return {"success_rate": round(success_rate, 2)}

@app.get("/api/exchanges")
async def get_exchanges(
    from_date: Optional[datetime] = None,
    to_date: Optional[datetime] = None,
    status: Optional[ExchangeStatus] = None,
    user_id: Optional[int] = None,
    sort: str = Query("desc", regex="^(asc|desc)$"),
    session: AsyncSession = Depends(get_db)
):
    query = select(Exchange)
    
    if from_date:
        query = query.where(Exchange.created_at >= from_date)
    if to_date:
        query = query.where(Exchange.created_at <= to_date)
    if status:
        query = query.where(Exchange.status == status)
    if user_id:
        query = query.where(or_(
            Exchange.initiator_id == user_id,
            Exchange.recipient_id == user_id
        ))
    
    query = query.order_by(
        desc(Exchange.created_at) if sort == "desc" else asc(Exchange.created_at)
    )
    
    result = await session.execute(query)
    exchanges = result.scalars().all()
    return exchanges
