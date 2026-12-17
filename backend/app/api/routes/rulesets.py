"""Daftar pustaka aturan aktif untuk pemilihan skema."""

from __future__ import annotations

from typing import Any

import sqlalchemy as sa
from fastapi import APIRouter, Query

from app.api.deps import CurrentUser, SessionDep
from app.db.models import ProposalType, Rule, Ruleset, RulesetStatus
from app.services.run_view import deadline_label, to_iso_z

router = APIRouter(prefix="/rulesets", tags=["rulesets"])

DEFAULT_LIMIT = 20
MAX_LIMIT = 100


@router.get("")
async def list_rulesets(
    session: SessionDep,
    _user: CurrentUser,
    scheme_code: str | None = Query(None, max_length=50),
    institution: str | None = Query(None, max_length=160),
    proposal_type: ProposalType | None = None,
    year: int | None = Query(None, ge=2000, le=2100),
    limit: int = Query(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    """Ruleset aktif saja; draft dan arsip tidak pernah tampil di pengusul."""
    filters: list[Any] = [Ruleset.status == RulesetStatus.ACTIVE]
    if scheme_code:
        filters.append(Ruleset.scheme_code == scheme_code.strip())
    if institution:
        filters.append(Ruleset.institution == institution.strip())
    if year is not None:
        filters.append(Ruleset.year == year)
    if proposal_type is not None:
        filters.append(Ruleset.proposal_type == proposal_type)

    rule_count = (
        sa.select(sa.func.count(Rule.id))
        .where(Rule.ruleset_id == Ruleset.id)
        .correlate(Ruleset)
        .scalar_subquery()
    )
    total = await session.scalar(sa.select(sa.func.count()).select_from(Ruleset).where(*filters))
    statement = (
        sa.select(Ruleset, rule_count.label("rule_count"))
        .where(*filters)
        .order_by(
            Ruleset.year.desc(),
            Ruleset.scheme_code,
            Ruleset.institution,
            Ruleset.version.desc(),
            Ruleset.id,
        )
        .offset(offset)
        .limit(limit)
    )
    rows = (await session.execute(statement)).all()
    return {
        "items": [
            {
                "id": str(ruleset.id),
                "scheme_code": ruleset.scheme_code,
                "name": ruleset.name,
                "institution": ruleset.institution,
                "proposal_type": ruleset.proposal_type.value,
                "year": ruleset.year,
                "version": ruleset.version,
                "rule_count": int(count or 0),
                "deadline_at": to_iso_z(ruleset.deadline_at),
                "deadline_label": (
                    deadline_label(ruleset.deadline_at) if ruleset.deadline_at else None
                ),
            }
            for ruleset, count in rows
        ],
        "total": int(total or 0),
        "limit": limit,
        "offset": offset,
    }
