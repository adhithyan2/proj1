"""LASAK Increment 3 models: notes/video, activities, assignments,
staff assignment/review, simulation attempts.

Tables are namespaced ``lasak_*``. Importing this module registers them
on ``models.db.metadata`` (app.create_app and migrations/env.py import
it) so Alembic and dev/test ``create_all`` see them.

Design notes:
- Question ``correct``/``explanation`` are server-only; serializers in
  lasak_activity_service never expose them before submission.
- Assignments allow multiple submission rows (one per submission
  attempt); the latest row is the current state. Resubmission is only
  allowed after revision_required/rejected (enforced in routes).
- Review history is kept in ``lasak_submission_reviews`` in addition to
  the denormalised marks/feedback on the submission row.
"""
from datetime import datetime

from models import db


def _now():
    return datetime.utcnow()


class LasakTopicNote(db.Model):
    __tablename__ = 'lasak_topic_notes'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'),
                           nullable=False, index=True)
    topic_id = db.Column(db.Integer, db.ForeignKey('lasak_topics.id'),
                         nullable=False, index=True)
    body = db.Column(db.Text, default='', nullable=False)
    created_at = db.Column(db.DateTime, default=_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=_now, onupdate=_now,
                           nullable=False)
    __table_args__ = (db.UniqueConstraint('student_id', 'topic_id',
                                          name='uq_lasak_topic_note'),)


class LasakVideoProgress(db.Model):
    __tablename__ = 'lasak_video_progress'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'),
                           nullable=False, index=True)
    lesson_id = db.Column(db.Integer, db.ForeignKey('lasak_lessons.id'),
                          nullable=False, index=True)
    watched_seconds = db.Column(db.Float, default=0, nullable=False)
    duration_seconds = db.Column(db.Float, default=0, nullable=False)
    percent = db.Column(db.Float, default=0, nullable=False)
    completed = db.Column(db.Boolean, default=False, nullable=False)
    updated_at = db.Column(db.DateTime, default=_now, onupdate=_now,
                           nullable=False)
    __table_args__ = (db.UniqueConstraint('student_id', 'lesson_id',
                                          name='uq_lasak_video_progress'),)


class LasakActivity(db.Model):
    """Practice/challenge/boss activity. ``max_attempts`` 0 = unlimited
    (practice); challenge/boss default to 3 attempts."""
    __tablename__ = 'lasak_activities'
    id = db.Column(db.Integer, primary_key=True)
    topic_id = db.Column(db.Integer, db.ForeignKey('lasak_topics.id'),
                         nullable=True, index=True)
    module_id = db.Column(db.Integer, db.ForeignKey('lasak_modules.id'),
                          nullable=False, index=True)
    kind = db.Column(db.String(20), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    instructions = db.Column(db.Text)
    passing_score = db.Column(db.Integer, default=70, nullable=False)
    xp_reward = db.Column(db.Integer, default=20, nullable=False)
    max_attempts = db.Column(db.Integer, default=0, nullable=False)
    status = db.Column(db.String(20), default='published', nullable=False)
    content_status = db.Column(db.String(30), default='draft',
                               nullable=False)
    # Increment 6 verification workflow (draft -> verified -> published
    # in content_status; status remains student visibility).
    verified_by = db.Column(db.Integer, db.ForeignKey('admin.id'))
    verified_at = db.Column(db.DateTime)
    verification_note = db.Column(db.Text)
    # Stable seed key for idempotent seeding, e.g. 'topic:12:practice'.
    seed_key = db.Column(db.String(120), unique=True, index=True)
    created_at = db.Column(db.DateTime, default=_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=_now, onupdate=_now,
                           nullable=False)
    questions = db.relationship('LasakActivityQuestion', backref='activity',
                                lazy=True, cascade='all, delete-orphan',
                                order_by='LasakActivityQuestion.order_index')


class LasakActivityQuestion(db.Model):
    """options JSON shape by type:
    - mcq/scenario: [{"id","label"}]; correct = option id (string)
    - matching: {"left":[...],"right":[...]}; correct = {leftId: rightId}
    - ordering: [{"id","label"}] in correct order; correct = [ids]
    ``correct`` and ``explanation`` must never be serialised pre-submit.
    """
    __tablename__ = 'lasak_activity_questions'
    id = db.Column(db.Integer, primary_key=True)
    activity_id = db.Column(db.Integer,
                            db.ForeignKey('lasak_activities.id'),
                            nullable=False, index=True)
    type = db.Column(db.String(20), nullable=False)
    prompt = db.Column(db.Text, nullable=False)
    options = db.Column(db.JSON, default=list)
    correct = db.Column(db.JSON)
    explanation = db.Column(db.Text)
    skill_code = db.Column(db.String(40), index=True)
    difficulty = db.Column(db.String(20), default='medium',
                           nullable=False)  # easy|medium|hard (inc7)
    points = db.Column(db.Integer, default=10, nullable=False)
    order_index = db.Column(db.Integer, default=0, nullable=False)
    # Increment 6 verification workflow state for this question
    # (draft -> verified -> published); questions have no visibility
    # status of their own, the parent activity's status gates access.
    content_status = db.Column(db.String(30), default='draft',
                               nullable=False)
    verified_by = db.Column(db.Integer, db.ForeignKey('admin.id'))
    verified_at = db.Column(db.DateTime)
    verification_note = db.Column(db.Text)


class LasakActivityAttempt(db.Model):
    __tablename__ = 'lasak_activity_attempts'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'),
                           nullable=False, index=True)
    activity_id = db.Column(db.Integer,
                            db.ForeignKey('lasak_activities.id'),
                            nullable=False, index=True)
    answers = db.Column(db.JSON, default=dict)
    score_percent = db.Column(db.Integer, default=0, nullable=False)
    passed = db.Column(db.Boolean, default=False, nullable=False)
    stars = db.Column(db.Integer, default=0, nullable=False)
    xp_awarded = db.Column(db.Integer, default=0, nullable=False)
    weak_skills = db.Column(db.JSON, default=list)  # [{code,label}]
    feedback = db.Column(db.JSON, default=list)
    started_at = db.Column(db.DateTime, default=_now, nullable=False)
    submitted_at = db.Column(db.DateTime, default=_now, nullable=False,
                             index=True)


class LasakAssignment(db.Model):
    __tablename__ = 'lasak_assignments'
    id = db.Column(db.Integer, primary_key=True)
    module_id = db.Column(db.Integer, db.ForeignKey('lasak_modules.id'),
                          nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    instructions = db.Column(db.Text)
    # Increment 7: [{criterion, points, description}], sums to 100.
    rubric = db.Column(db.JSON, default=list)
    xp_reward = db.Column(db.Integer, default=50, nullable=False)
    due_at = db.Column(db.DateTime)
    requires_staff_approval = db.Column(db.Boolean, default=True,
                                        nullable=False)
    status = db.Column(db.String(20), default='published', nullable=False)
    content_status = db.Column(db.String(30), default='draft',
                               nullable=False)
    verified_by = db.Column(db.Integer, db.ForeignKey('admin.id'))
    verified_at = db.Column(db.DateTime)
    verification_note = db.Column(db.Text)
    seed_key = db.Column(db.String(120), unique=True, index=True)
    created_at = db.Column(db.DateTime, default=_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=_now, onupdate=_now,
                           nullable=False)


class LasakAssignmentSubmission(db.Model):
    """One row per submission attempt; latest row is current state.
    Status: submitted|under_review|revision_required|approved|rejected
    (not_started/in_progress are derived, never stored).
    ``file_path`` is a server-side relative path, never exposed raw."""
    __tablename__ = 'lasak_assignment_submissions'
    id = db.Column(db.Integer, primary_key=True)
    assignment_id = db.Column(db.Integer,
                              db.ForeignKey('lasak_assignments.id'),
                              nullable=False, index=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'),
                           nullable=False, index=True)
    text = db.Column(db.Text)
    url = db.Column(db.String(1000))
    file_path = db.Column(db.String(500))
    file_name = db.Column(db.String(255))
    file_size = db.Column(db.Integer)
    status = db.Column(db.String(30), default='submitted', nullable=False,
                       index=True)
    marks = db.Column(db.Integer)
    feedback = db.Column(db.Text)
    reviewed_by = db.Column(db.Integer, db.ForeignKey('admin.id'))
    submitted_at = db.Column(db.DateTime, default=_now, nullable=False,
                             index=True)
    reviewed_at = db.Column(db.DateTime)
    updated_at = db.Column(db.DateTime, default=_now, onupdate=_now,
                           nullable=False)


class LasakSubmissionReview(db.Model):
    __tablename__ = 'lasak_submission_reviews'
    id = db.Column(db.Integer, primary_key=True)
    submission_id = db.Column(
        db.Integer, db.ForeignKey('lasak_assignment_submissions.id'),
        nullable=False, index=True)
    reviewer_id = db.Column(db.Integer, db.ForeignKey('admin.id'),
                            nullable=False, index=True)
    decision = db.Column(db.String(30), nullable=False)
    marks = db.Column(db.Integer)
    feedback = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=_now, nullable=False)


class LasakStaffStudentAssignment(db.Model):
    """Staff identity is an ``admin`` table row id (role staff/faculty/
    college_admin, or platform admin)."""
    __tablename__ = 'lasak_staff_student_assignments'
    id = db.Column(db.Integer, primary_key=True)
    staff_id = db.Column(db.Integer, db.ForeignKey('admin.id'),
                         nullable=False, index=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'),
                           nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=_now, nullable=False)
    __table_args__ = (db.UniqueConstraint(
        'staff_id', 'student_id', name='uq_lasak_staff_student'),)


class LasakSimulationAttempt(db.Model):
    __tablename__ = 'lasak_simulation_attempts'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'),
                           nullable=False, index=True)
    simulation = db.Column(db.String(40), default='google_ads',
                           nullable=False, index=True)
    mode = db.Column(db.String(20), default='guided', nullable=False)
    config = db.Column(db.JSON, default=dict)
    status = db.Column(db.String(20), default='draft', nullable=False,
                       index=True)
    result = db.Column(db.JSON)
    rubric = db.Column(db.JSON)
    score = db.Column(db.Float)
    mastery = db.Column(db.Boolean, default=False, nullable=False)
    engine_version = db.Column(db.String(40))
    xp_awarded = db.Column(db.Integer, default=0, nullable=False)
    created_at = db.Column(db.DateTime, default=_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=_now, onupdate=_now,
                           nullable=False)
    submitted_at = db.Column(db.DateTime)
