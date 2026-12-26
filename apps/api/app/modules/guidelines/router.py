import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.db import DbSession
from app.core.deps import Principal, current_principal
from app.core.enums import RuleStatus
from app.core.storage import Storage, get_storage
from app.modules.guidelines import schemas, service, source_service

router = APIRouter(prefix="/admin", tags=["guidelines"])


@router.get("/guidelines", response_model=list[schemas.GuidelineSummary])
def list_guidelines(p: Principal = Depends(current_principal), db: Session = DbSession):
    return service.list_guidelines(db, p.user.id)


@router.post("/guidelines", response_model=schemas.GuidelineOut, status_code=status.HTTP_201_CREATED)
def create_guideline(body: schemas.GuidelineIn, p: Principal = Depends(current_principal),
                     db: Session = DbSession):
    return service.create_guideline(db, body, p.user.id)


@router.get("/guidelines/{guideline_id}", response_model=schemas.GuidelineOut)
def get_guideline(guideline_id: uuid.UUID, p: Principal = Depends(current_principal), db: Session = DbSession):
    g = service.get_guideline(db, guideline_id)
    service.access.require_scope_role(db, p.user.id, service.READERS, service.scope_of(g), "melihat pedoman")
    return g


@router.patch("/guidelines/{guideline_id}", response_model=schemas.GuidelineOut)
def update_guideline(guideline_id: uuid.UUID, body: schemas.GuidelinePatch, p: Principal = Depends(current_principal),
                     db: Session = DbSession):
    return service.update_guideline(db, service.get_guideline(db, guideline_id), body, p.user.id)


@router.get("/guidelines/{guideline_id}/rules", response_model=list[schemas.RuleOut])
def list_rules(guideline_id: uuid.UUID, status: RuleStatus | None = None, rule_key: str | None = None,
               p: Principal = Depends(current_principal), db: Session = DbSession):
    return service.list_rules(db, service.get_guideline(db, guideline_id), p.user.id, status, rule_key)


@router.post("/guidelines/{guideline_id}/rules", response_model=schemas.RuleOut, status_code=status.HTTP_201_CREATED)
def create_rule(guideline_id: uuid.UUID, body: schemas.RuleIn, p: Principal = Depends(current_principal),
                db: Session = DbSession, storage: Storage = Depends(get_storage)):
    g = service.get_guideline(db, guideline_id)
    r = service.create_rule(db, g, body, p.user.id)
    source_service.apply_quote_check(db, storage, g, r)
    return r


@router.patch("/guideline-rules/{rule_id}", response_model=schemas.RuleOut)
def update_rule(rule_id: uuid.UUID, body: schemas.RulePatch, p: Principal = Depends(current_principal),
                db: Session = DbSession, storage: Storage = Depends(get_storage)):
    r, g = service.get_rule(db, rule_id)
    r = service.update_rule(db, r, g, body, p.user.id)
    source_service.apply_quote_check(db, storage, g, r)
    return r


@router.post("/guideline-rules/{rule_id}/decision", response_model=schemas.RuleOut)
def decide_rule(rule_id: uuid.UUID, body: schemas.RuleDecisionIn, p: Principal = Depends(current_principal),
                db: Session = DbSession):
    r, g = service.get_rule(db, rule_id)
    return service.decide_rule(db, r, g, body, p.user.id)


@router.post("/guidelines/{guideline_id}/rules/decision", response_model=schemas.BulkDecisionOut)
def decide_rules_bulk(guideline_id: uuid.UUID, body: schemas.BulkDecisionIn,
                      p: Principal = Depends(current_principal), db: Session = DbSession):
    return service.decide_rules_bulk(db, service.get_guideline(db, guideline_id), body, p.user.id)


@router.get("/guidelines/{guideline_id}/issues", response_model=list[schemas.IssueOut])
def list_issues(guideline_id: uuid.UUID, p: Principal = Depends(current_principal), db: Session = DbSession):
    return service.list_issues(db, service.get_guideline(db, guideline_id), p.user.id)


@router.post("/guidelines/{guideline_id}/issues", response_model=schemas.IssueOut, status_code=status.HTTP_201_CREATED)
def create_issue(guideline_id: uuid.UUID, body: schemas.IssueIn, p: Principal = Depends(current_principal),
                 db: Session = DbSession):
    return service.create_issue(db, service.get_guideline(db, guideline_id), body, p.user.id)


@router.post("/guideline-issues/{issue_id}/decision", response_model=schemas.IssueOut)
def decide_issue(issue_id: uuid.UUID, body: schemas.IssueDecisionIn, p: Principal = Depends(current_principal),
                 db: Session = DbSession):
    return service.decide_issue(db, issue_id, body, p.user.id)
