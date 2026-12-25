from datetime import datetime, timezone
import logging
from typing import Dict, Any, Optional
from sqlalchemy import func
from app.db.database import SessionLocal
from app.models.approval import ApprovalRecord
from app.schemas.unified_risk import (
    ApprovalStatus, HumanApprovalDetails, ActionStatus
)

logger = logging.getLogger(__name__)

# In-memory stores for fallback if DB is temporarily offline or uninitialized
_IN_MEMORY_APPROVALS: Dict[str, Dict[str, Any]] = {}
_IN_MEMORY_ACTION_TOGGLES: Dict[str, Dict[str, str]] = {}

class ApprovalService:
    @staticmethod
    def _key(repository: str, release: str) -> str:
        return f"{repository.strip().lower()}::{release.strip().lower()}"

    @classmethod
    def _latest_db_record(cls, db, repository: str, release: str) -> Optional[ApprovalRecord]:
        repo_norm = repository.strip().lower()
        rel_norm = release.strip().lower()
        return db.query(ApprovalRecord).filter(
            func.lower(ApprovalRecord.repository) == repo_norm,
            func.lower(ApprovalRecord.release) == rel_norm
        ).order_by(ApprovalRecord.id.desc()).first()

    @classmethod
    def get_approval(cls, repository: str, release: str) -> HumanApprovalDetails:
        key = cls._key(repository, release)

        # Check DB
        db = None
        try:
            db = SessionLocal()
            rec = cls._latest_db_record(db, repository, release)
            if rec:
                return HumanApprovalDetails(
                    status=ApprovalStatus(rec.status),
                    approver_name=rec.approver_name,
                    approver_role=rec.approver_role,
                    notes=rec.notes,
                    timestamp=rec.created_at.isoformat() if rec.created_at else None,
                    deployment_blocked=(rec.status != ApprovalStatus.APPROVED.value)
                )
        except Exception:
            pass
        finally:
            if db is not None:
                try:
                    db.close()
                except Exception:
                    pass

        # Check in-memory fallback
        if key in _IN_MEMORY_APPROVALS:
            data = _IN_MEMORY_APPROVALS[key]
            return HumanApprovalDetails(
                status=ApprovalStatus(data["status"]),
                approver_name=data.get("approver_name"),
                approver_role=data.get("approver_role"),
                notes=data.get("notes"),
                timestamp=data.get("timestamp"),
                deployment_blocked=(data["status"] != ApprovalStatus.APPROVED.value)
            )

        return HumanApprovalDetails(
            status=ApprovalStatus.PENDING_APPROVAL,
            approver_name=None,
            approver_role=None,
            notes="Release is pending human review and sign-off.",
            timestamp=None,
            deployment_blocked=True
        )

    @classmethod
    def submit_approval(
        cls,
        repository: str,
        release: str,
        status: ApprovalStatus,
        approver_name: str,
        approver_role: str,
        notes: str
    ) -> HumanApprovalDetails:
        key = cls._key(repository, release)
        now_iso = datetime.now(timezone.utc).isoformat()
        actions_map = dict(_IN_MEMORY_ACTION_TOGGLES.get(key, {}))
        previous_approval = _IN_MEMORY_APPROVALS.get(key)

        # Save to memory fallback
        _IN_MEMORY_APPROVALS[key] = {
            "status": status.value,
            "approver_name": approver_name,
            "approver_role": approver_role,
            "notes": notes,
            "timestamp": now_iso
        }

        # Save to DB while preserving any recorded action checklist toggles
        db = None
        try:
            db = SessionLocal()
            existing = cls._latest_db_record(db, repository, release)
            if existing and isinstance(existing.actions_completed, dict):
                actions_map = {**existing.actions_completed, **actions_map}

            rec = ApprovalRecord(
                repository=repository.strip(),
                release=release.strip(),
                status=status.value,
                approver_name=approver_name,
                approver_role=approver_role,
                notes=notes,
                actions_completed=actions_map or None
            )
            db.add(rec)
            db.commit()
            db.refresh(rec)
        except Exception as exc:
            if db is not None:
                try:
                    db.rollback()
                except Exception:
                    pass
            if previous_approval is None:
                _IN_MEMORY_APPROVALS.pop(key, None)
            else:
                _IN_MEMORY_APPROVALS[key] = previous_approval
            logger.error("Could not persist approval sign-off: %s", exc)
            raise RuntimeError("Could not persist approval sign-off") from exc
        finally:
            if db is not None:
                try:
                    db.close()
                except Exception:
                    pass

        return HumanApprovalDetails(
            status=status,
            approver_name=approver_name,
            approver_role=approver_role,
            notes=notes,
            timestamp=now_iso,
            deployment_blocked=(status != ApprovalStatus.APPROVED)
        )

    @classmethod
    def toggle_action(
        cls,
        repository: str,
        release: str,
        action_id: str,
        status: ActionStatus
    ) -> Dict[str, str]:
        """Persist action checklist status to DB (with in-memory fallback)."""
        key = cls._key(repository, release)
        actions_map = dict(_IN_MEMORY_ACTION_TOGGLES.get(key, {}))
        previous_actions = dict(_IN_MEMORY_ACTION_TOGGLES.get(key, {}))
        actions_map[action_id] = status.value
        _IN_MEMORY_ACTION_TOGGLES[key] = actions_map

        db = None
        try:
            db = SessionLocal()
            rec = cls._latest_db_record(db, repository, release)
            if rec:
                merged = {**(rec.actions_completed or {}), action_id: status.value}
                rec.actions_completed = merged
                _IN_MEMORY_ACTION_TOGGLES[key] = dict(merged)
            else:
                rec = ApprovalRecord(
                    repository=repository.strip(),
                    release=release.strip(),
                    status=ApprovalStatus.PENDING_APPROVAL.value,
                    notes="Release is pending human review and sign-off.",
                    actions_completed=actions_map
                )
                db.add(rec)
            db.commit()
        except Exception as exc:
            if db is not None:
                try:
                    db.rollback()
                except Exception:
                    pass
            if previous_actions:
                _IN_MEMORY_ACTION_TOGGLES[key] = previous_actions
            else:
                _IN_MEMORY_ACTION_TOGGLES.pop(key, None)
            logger.error("Could not persist action checklist status: %s", exc)
            raise RuntimeError("Could not persist action checklist status") from exc
        finally:
            if db is not None:
                try:
                    db.close()
                except Exception:
                    pass

        return _IN_MEMORY_ACTION_TOGGLES[key]

    @classmethod
    def get_action_statuses(cls, repository: str, release: str) -> Dict[str, str]:
        """Retrieve persisted action checklist statuses for a repository/release."""
        key = cls._key(repository, release)
        statuses = dict(_IN_MEMORY_ACTION_TOGGLES.get(key, {}))

        db = None
        try:
            db = SessionLocal()
            rec = cls._latest_db_record(db, repository, release)
            if rec and isinstance(rec.actions_completed, dict):
                statuses = {**rec.actions_completed, **statuses}
        except Exception:
            pass
        finally:
            if db is not None:
                try:
                    db.close()
                except Exception:
                    pass

        return statuses
