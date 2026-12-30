"""LASAK Increment 4 models: AI tutor, workflow builder, prompt
library, admin settings + audit log.

Tables are namespaced ``lasak_*``. Importing this module registers them
on ``models.db.metadata`` (app.create_app and migrations/env.py import
it) so Alembic and dev/test ``create_all`` see them.

Design notes:
- Tutor usage rows are the quota source of truth: one row per answered
  message with ``counts_toward_quota`` so guardrail refusals and
  demo/unavailable fallbacks are logged for visibility but never
  consume a student's daily quota.
- Workflow graphs and run step logs are JSON documents; execution is
  simulated only (see lasak_workflow.py) — no external calls, no code.
- Prompt/workflow ``owner_student_id`` is nullable for seeded/system
  rows; ``is_seed`` marks starter content students may read/copy but
  never edit in place.
- Audit rows are append-only; ``actor_id`` is an ``admin`` table id
  (staff/admin identity), never a student id.
"""
from datetime import datetime

from models import db


def _now():
    return datetime.utcnow()


# ------------------------------------------------------------ AI tutor
class LasakTutorConversation(db.Model):
    __tablename__ = 'lasak_tutor_conversations'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'),
                           nullable=False, index=True)
    title = db.Column(db.String(200), default='Tutor chat',
                      nullable=False)
    module_id = db.Column(db.Integer, db.ForeignKey('lasak_modules.id'),
                          index=True)
    topic_id = db.Column(db.Integer, db.ForeignKey('lasak_topics.id'),
                         index=True)
    mode = db.Column(db.String(20), default='standard', nullable=False)
    created_at = db.Column(db.DateTime, default=_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=_now, onupdate=_now,
                           nullable=False)
    messages = db.relationship('LasakTutorMessage',
                               backref='conversation', lazy=True,
                               cascade='all, delete-orphan',
                               order_by='LasakTutorMessage.id')


class LasakTutorMessage(db.Model):
    __tablename__ = 'lasak_tutor_messages'
    id = db.Column(db.Integer, primary_key=True)
    conversation_id = db.Column(
        db.Integer, db.ForeignKey('lasak_tutor_conversations.id'),
        nullable=False, index=True)
    # 'student' | 'assistant'
    role = db.Column(db.String(20), nullable=False)
    body = db.Column(db.Text, nullable=False)
    # Assistant provenance: 'ai' | 'guardrail' | 'demo_lesson' |
    # 'unavailable'. Null for student messages. Never label a canned
    # or fallback reply as AI.
    source = db.Column(db.String(20))
    mode = db.Column(db.String(20))
    module_id = db.Column(db.Integer, db.ForeignKey('lasak_modules.id'))
    topic_id = db.Column(db.Integer, db.ForeignKey('lasak_topics.id'))
    attempt_id = db.Column(
        db.Integer, db.ForeignKey('lasak_activity_attempts.id'))
    created_at = db.Column(db.DateTime, default=_now, nullable=False,
                           index=True)


class LasakTutorUsage(db.Model):
    """One row per tutor reply attempt (quota + cost visibility)."""
    __tablename__ = 'lasak_tutor_usage'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'),
                           nullable=False, index=True)
    conversation_id = db.Column(
        db.Integer, db.ForeignKey('lasak_tutor_conversations.id'),
        index=True)
    provider = db.Column(db.String(40))   # e.g. 'groq'; null if none
    model = db.Column(db.String(120))
    # Estimated tokens (chars/4 heuristic when the provider does not
    # report usage; provider-reported totals when it does).
    tokens_estimated = db.Column(db.Integer, default=0, nullable=False)
    mode = db.Column(db.String(20), default='standard', nullable=False)
    # 'ai' | 'guardrail' | 'demo_lesson' | 'unavailable' | 'error'
    source = db.Column(db.String(20), nullable=False, index=True)
    counts_toward_quota = db.Column(db.Boolean, default=True,
                                    nullable=False)
    created_at = db.Column(db.DateTime, default=_now, nullable=False,
                           index=True)


# ------------------------------------------------------- workflow builder
class LasakWorkflow(db.Model):
    __tablename__ = 'lasak_workflows'
    id = db.Column(db.Integer, primary_key=True)
    # Null owner = seeded system example (read/copy only).
    owner_student_id = db.Column(db.Integer,
                                 db.ForeignKey('students.id'),
                                 index=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    # {nodes: [{id,type,label,config,x,y}], edges: [{id,source,target,label?}]}
    graph = db.Column(db.JSON, default=dict, nullable=False)
    status = db.Column(db.String(20), default='draft', nullable=False)
    is_seed = db.Column(db.Boolean, default=False, nullable=False,
                        index=True)
    seed_key = db.Column(db.String(120), unique=True, index=True)
    created_at = db.Column(db.DateTime, default=_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=_now, onupdate=_now,
                           nullable=False)
    runs = db.relationship('LasakWorkflowRun', backref='workflow',
                           lazy=True, cascade='all, delete-orphan',
                           order_by='LasakWorkflowRun.id.desc()')


class LasakWorkflowRun(db.Model):
    __tablename__ = 'lasak_workflow_runs'
    id = db.Column(db.Integer, primary_key=True)
    workflow_id = db.Column(db.Integer,
                            db.ForeignKey('lasak_workflows.id'),
                            nullable=False, index=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'),
                           nullable=False, index=True)
    # running | awaiting_approval | completed | rejected | failed
    status = db.Column(db.String(30), default='running', nullable=False,
                       index=True)
    # Ordered simulated step log: [{nodeId,type,label,status,output}]
    steps = db.Column(db.JSON, default=list, nullable=False)
    # Node ids still to execute after an approval pause.
    pending_node_ids = db.Column(db.JSON, default=list, nullable=False)
    # Snapshot of the graph at run start, so later edits to the
    # workflow cannot change a paused run's remaining steps.
    graph_snapshot = db.Column(db.JSON, default=dict, nullable=False)
    awaiting_node_id = db.Column(db.String(120))
    created_at = db.Column(db.DateTime, default=_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=_now, onupdate=_now,
                           nullable=False)
    completed_at = db.Column(db.DateTime)


# --------------------------------------------------------- prompt library
class LasakPrompt(db.Model):
    __tablename__ = 'lasak_prompts'
    id = db.Column(db.Integer, primary_key=True)
    # Null owner = seeded starter prompt.
    owner_student_id = db.Column(db.Integer,
                                 db.ForeignKey('students.id'),
                                 index=True)
    title = db.Column(db.String(200), nullable=False)
    body = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(60), default='general',
                         nullable=False, index=True)
    tags = db.Column(db.JSON, default=list, nullable=False)
    # Derived {{variable}} names, recomputed on every write.
    variables = db.Column(db.JSON, default=list, nullable=False)
    shared = db.Column(db.Boolean, default=False, nullable=False,
                       index=True)
    is_seed = db.Column(db.Boolean, default=False, nullable=False,
                        index=True)
    seed_key = db.Column(db.String(120), unique=True, index=True)
    created_at = db.Column(db.DateTime, default=_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=_now, onupdate=_now,
                           nullable=False)


# ------------------------------------------------------------ admin core
class LasakSetting(db.Model):
    """Key/value platform settings (JSON values). Known keys:
    level_xp, tutor_daily_limit, badge_xp_multiplier (see routes)."""
    __tablename__ = 'lasak_settings'
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(80), unique=True, nullable=False,
                    index=True)
    value = db.Column(db.JSON)
    updated_by = db.Column(db.Integer, db.ForeignKey('admin.id'))
    created_at = db.Column(db.DateTime, default=_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=_now, onupdate=_now,
                           nullable=False)


class LasakAuditLog(db.Model):
    """Append-only audit trail for staff/admin actions."""
    __tablename__ = 'lasak_audit_log'
    id = db.Column(db.Integer, primary_key=True)
    actor_id = db.Column(db.Integer, db.ForeignKey('admin.id'),
                         index=True)
    actor_role = db.Column(db.String(30))
    action = db.Column(db.String(80), nullable=False, index=True)
    entity_type = db.Column(db.String(60), index=True)
    entity_id = db.Column(db.Integer, index=True)
    details = db.Column(db.JSON, default=dict)
    created_at = db.Column(db.DateTime, default=_now, nullable=False,
                           index=True)


def audit(actor_id, actor_role, action, entity_type=None, entity_id=None,
          details=None):
    """Append an audit row (caller commits). Never raises on its own
    behalf — auditing must not break the audited action, but a failed
    flush will still surface at commit time like any other write."""
    row = LasakAuditLog(actor_id=actor_id, actor_role=actor_role,
                        action=action, entity_type=entity_type,
                        entity_id=entity_id, details=details or {})
    db.session.add(row)
    return row
