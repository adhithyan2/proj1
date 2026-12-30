"""LASAK Increment 5 models: capstone project/deliverables and
certificates.

Tables are namespaced ``lasak_*``. Importing this module registers
them on ``models.db.metadata`` (the coordinator wires the import into
``app.create_app`` and ``migrations/env.py``, like Increments 3-4) so
Alembic and dev/test ``create_all`` see them.

Design notes:
- One capstone project per student (unique ``student_id``); the 15
  deliverable kinds below are the fixed checklist from the LASAK
  master prompt. A deliverable row is created per kind when the
  project is first opened, so the checklist is stable and progress
  is a simple count of rows with text/url/file content.
- ``file_path`` is a server-side relative path, never exposed raw in
  API payloads (same rule as assignment submissions).
- Certificates keep an eligibility snapshot (JSON) taken at issue
  time so a later settings/curriculum change cannot rewrite why a
  certificate was granted. ``code`` is the public verification code:
  readable ``LASAK-`` prefix + 80 bits of ``secrets`` entropy.
  Revocation is a status flip, never a delete, so public verification
  can report ``revoked`` instead of pretending the code never
  existed. Re-issue after revocation creates a new row/code.
"""
from datetime import datetime

from models import db


def _now():
    return datetime.utcnow()


# The 15 capstone deliverables, in checklist order: (kind, title).
CAPSTONE_DELIVERABLES = [
    ('business_audience', 'Business & audience definition'),
    ('marketing_strategy', 'Marketing strategy'),
    ('seo_audit_keyword_plan', 'SEO audit & keyword plan'),
    ('social_content_plan_30d', '30-day social content plan'),
    ('reel_scripts', 'Reel scripts'),
    ('google_ads_plan', 'Google Ads plan'),
    ('meta_ads_plan', 'Meta Ads plan'),
    ('ga4_report', 'GA4 report'),
    ('utm_plan', 'UTM plan'),
    ('ai_agent_workflow', 'AI agent workflow'),
    ('documentation', 'Documentation'),
    ('security_risk_plan', 'Security & risk plan'),
    ('human_approval_process', 'Human approval process'),
    ('final_presentation', 'Final presentation'),
    ('portfolio_case_study', 'Portfolio case study'),
]
CAPSTONE_KINDS = tuple(kind for kind, _title in CAPSTONE_DELIVERABLES)
CAPSTONE_TITLES = dict(CAPSTONE_DELIVERABLES)

# draft -> submitted -> under_review -> approved | revision_required
# (revision_required loops back to submitted on resubmission).
CAPSTONE_STATUSES = ('draft', 'submitted', 'under_review', 'approved',
                     'revision_required')


class LasakCapstoneProject(db.Model):
    __tablename__ = 'lasak_capstone_projects'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'),
                           nullable=False, unique=True, index=True)
    status = db.Column(db.String(30), default='draft', nullable=False,
                       index=True)
    # Denormalised copy of the portfolio_case_study deliverable text,
    # kept on the project for staff/portfolio display.
    portfolio_case_study = db.Column(db.Text)
    feedback = db.Column(db.Text)
    marks = db.Column(db.Integer)
    submitted_at = db.Column(db.DateTime)
    reviewed_at = db.Column(db.DateTime)
    # Staff identity is an ``admin`` table row id.
    reviewed_by = db.Column(db.Integer, db.ForeignKey('admin.id'))
    created_at = db.Column(db.DateTime, default=_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=_now, onupdate=_now,
                           nullable=False)
    deliverables = db.relationship(
        'LasakCapstoneDeliverable', backref='project', lazy=True,
        cascade='all, delete-orphan',
        order_by='LasakCapstoneDeliverable.id')


class LasakCapstoneDeliverable(db.Model):
    __tablename__ = 'lasak_capstone_deliverables'
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(
        db.Integer, db.ForeignKey('lasak_capstone_projects.id'),
        nullable=False, index=True)
    kind = db.Column(db.String(60), nullable=False, index=True)
    title = db.Column(db.String(200))
    text = db.Column(db.Text)
    url = db.Column(db.String(1000))
    # Server-side relative path only; never exposed raw.
    file_path = db.Column(db.String(500))
    original_name = db.Column(db.String(255))
    file_size = db.Column(db.Integer)
    # empty | draft | submitted | approved | revision_required
    status = db.Column(db.String(30), default='empty', nullable=False)
    created_at = db.Column(db.DateTime, default=_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=_now, onupdate=_now,
                           nullable=False)
    __table_args__ = (db.UniqueConstraint(
        'project_id', 'kind', name='uq_lasak_capstone_deliverable'),)

    @property
    def is_complete(self):
        return bool((self.text or '').strip() or (self.url or '').strip()
                    or self.file_path)


class LasakCertificate(db.Model):
    __tablename__ = 'lasak_certificates'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'),
                           nullable=False, index=True)
    course_id = db.Column(db.Integer, db.ForeignKey('lasak_courses.id'),
                          index=True)
    # Snapshot so verification survives a course rename.
    course_title = db.Column(db.String(200))
    code = db.Column(db.String(60), unique=True, nullable=False,
                     index=True)
    # issued | revoked
    status = db.Column(db.String(20), default='issued', nullable=False,
                       index=True)
    issued_at = db.Column(db.DateTime, default=_now, nullable=False)
    revoked_at = db.Column(db.DateTime)
    revoke_reason = db.Column(db.Text)
    revoked_by = db.Column(db.Integer, db.ForeignKey('admin.id'))
    # Eligibility evidence at issue time (modules/capstone/settings).
    eligibility_snapshot = db.Column(db.JSON, default=dict)
    created_at = db.Column(db.DateTime, default=_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=_now, onupdate=_now,
                           nullable=False)
