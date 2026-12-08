from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import models


def purge_workspace_contents(db: Session, workspace_id: str) -> None:
    """Delete all user-owned records without deleting the Workspace row itself."""
    project_ids = list(
        db.scalars(
            select(models.Project.id).where(models.Project.workspace_id == workspace_id)
        )
    )
    job_ids = list(
        db.scalars(
            select(models.Job.id).where(models.Job.workspace_id == workspace_id)
        )
    )
    revision_ids = list(
        db.scalars(
            select(models.JobRevision.id).where(models.JobRevision.job_id.in_(job_ids))
        )
    )
    session_ids = list(
        db.scalars(
            select(models.PracticeSession.id).where(
                models.PracticeSession.workspace_id == workspace_id
            )
        )
    )
    report_ids = list(
        db.scalars(
            select(models.Report.id).where(models.Report.workspace_id == workspace_id)
        )
    )
    if report_ids:
        db.query(models.ActionItem).filter(
            models.ActionItem.report_id.in_(report_ids)
        ).delete(synchronize_session=False)
        db.query(models.Report).filter(
            models.Report.id.in_(report_ids)
        ).delete(synchronize_session=False)
    if session_ids:
        db.query(models.Answer).filter(
            models.Answer.session_id.in_(session_ids)
        ).delete(synchronize_session=False)
        db.query(models.Question).filter(
            models.Question.session_id.in_(session_ids)
        ).delete(synchronize_session=False)
        db.query(models.PracticeSession).filter(
            models.PracticeSession.id.in_(session_ids)
        ).delete(synchronize_session=False)
    if project_ids:
        db.query(models.Evidence).filter(
            models.Evidence.project_id.in_(project_ids)
        ).delete(synchronize_session=False)
        db.query(models.ProjectGap).filter(
            models.ProjectGap.project_id.in_(project_ids)
        ).delete(synchronize_session=False)
        db.query(models.ProjectRevision).filter(
            models.ProjectRevision.project_id.in_(project_ids)
        ).delete(synchronize_session=False)
        db.query(models.Project).filter(
            models.Project.id.in_(project_ids)
        ).delete(synchronize_session=False)
    db.query(models.InterviewConversation).filter(
        models.InterviewConversation.workspace_id == workspace_id
    ).delete(synchronize_session=False)
    if job_ids:
        db.query(models.JobMatch).filter(
            models.JobMatch.job_id.in_(job_ids)
        ).delete(synchronize_session=False)
    if revision_ids:
        db.query(models.JobRequirement).filter(
            models.JobRequirement.job_revision_id.in_(revision_ids)
        ).delete(synchronize_session=False)
    if job_ids:
        db.query(models.JobRevision).filter(
            models.JobRevision.job_id.in_(job_ids)
        ).delete(synchronize_session=False)
        db.query(models.Job).filter(
            models.Job.id.in_(job_ids)
        ).delete(synchronize_session=False)
    for model in (
        models.ResumePolish,
        models.Resume,
        models.AnalyticsEvent,
        models.ModelConfig,
        models.Profile,
    ):
        db.query(model).filter(model.workspace_id == workspace_id).delete(
            synchronize_session=False
        )
