"""Authoritative 7 NLP project categories metadata endpoint."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import CATEGORY_CATALOG, ProjectCategory
from backend.serializers import category_json
from src.nlp.vectorizer import normalize_project_name

router = APIRouter(prefix="/api/categories", tags=["categories"])


def seed_categories(db: Session) -> None:
    """Idempotently ensure all 7 integrated NLP categories exist in project_categories."""
    existing_keys = set(db.scalars(select(ProjectCategory.key)).all())
    added = False
    for entry in CATEGORY_CATALOG:
        if entry["key"] not in existing_keys:
            db.add(ProjectCategory(**entry))
            added = True
    if added:
        db.commit()


@router.get("")
def list_categories(db: Session = Depends(get_db)):
    seed_categories(db)
    rows = db.scalars(select(ProjectCategory).order_by(ProjectCategory.sort_order)).all()
    return [category_json(row) for row in rows]


@router.get("/{key}")
def get_category(key: str, db: Session = Depends(get_db)):
    seed_categories(db)
    try:
        canonical = normalize_project_name(key)
    except ValueError:
        raise HTTPException(404, f"Category '{key}' not found.")
    row = db.get(ProjectCategory, canonical)
    if row is None:
        raise HTTPException(404, f"Category '{key}' not found.")
    return category_json(row)
