"""LASAK EDU curriculum / progression models (Increment 2).

All tables are namespaced ``lasak_*`` to avoid colliding with legacy
PadiMate tables (``topics``, ``badges``, ...). Importing this module
registers the models on ``models.db.metadata`` so Alembic autogenerate
and ``db.create_all()`` (tests/dev) see them; ``app.create_app`` and
``migrations/env.py`` both import it.

Integrity rules (see ~/workspace/lasak-edu/DATABASE_DESIGN.md):
- FKs everywhere; unique progress pairs; XP ledger idempotency key UNIQUE.
- Cached counters on ``students`` (xp_points/level) are reconciled from
  the ledger by the progression service, never trusted from clients.
"""
from datetime import datetime

from models import db

TOPIC_STEPS = ('learn', 'watch', 'explore', 'practice', 'challenge', 'results')


def _now():
    return datetime.utcnow()


class LasakCourse(db.Model):
    __tablename__ = 'lasak_courses'
    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(80), unique=True, nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    status = db.Column(db.String(20), default='published', nullable=False)
    version = db.Column(db.Integer, default=1, nullable=False)
    created_at = db.Column(db.DateTime, default=_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=_now, onupdate=_now, nullable=False)
    phases = db.relationship('LasakPhase', backref='course', lazy=True,
                             cascade='all, delete-orphan',
                             order_by='LasakPhase.order_index')


class LasakPhase(db.Model):
    __tablename__ = 'lasak_phases'
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey('lasak_courses.id'),
                          nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    subtitle = db.Column(db.String(200))
    order_index = db.Column(db.Integer, default=0, nullable=False)
    xp_reward = db.Column(db.Integer, default=0, nullable=False)
    status = db.Column(db.String(20), default='published', nullable=False)
    created_at = db.Column(db.DateTime, default=_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=_now, onupdate=_now, nullable=False)
    modules = db.relationship('LasakModule', backref='phase', lazy=True,
                              cascade='all, delete-orphan',
                              order_by='LasakModule.order_index')
    __table_args__ = (db.UniqueConstraint('course_id', 'order_index',
                                          name='uq_lasak_phase_order'),)


class LasakModule(db.Model):
    __tablename__ = 'lasak_modules'
    id = db.Column(db.Integer, primary_key=True)
    phase_id = db.Column(db.Integer, db.ForeignKey('lasak_phases.id'),
                         nullable=False, index=True)
    number = db.Column(db.Integer, nullable=False, index=True)  # 1..18
    code = db.Column(db.String(10), nullable=False)  # '01'..'18'
    title = db.Column(db.String(200), nullable=False)  # exact prompt title
    subtitle = db.Column(db.String(200))  # gamified Stitch subtitle
    description = db.Column(db.Text)
    order_index = db.Column(db.Integer, default=0, nullable=False)
    xp_reward = db.Column(db.Integer, default=0, nullable=False)
    passing_score = db.Column(db.Integer, default=70, nullable=False)
    is_boss = db.Column(db.Boolean, default=False, nullable=False)
    status = db.Column(db.String(20), default='published', nullable=False)
    # Seed provenance: draft content needs trainer verification.
    content_status = db.Column(db.String(30), default='draft', nullable=False)
    created_at = db.Column(db.DateTime, default=_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=_now, onupdate=_now, nullable=False)
    topics = db.relationship('LasakTopic', backref='module', lazy=True,
                             cascade='all, delete-orphan',
                             order_by='LasakTopic.order_index')
    __table_args__ = (db.UniqueConstraint('phase_id', 'number',
                                          name='uq_lasak_module_number'),)


class LasakTopic(db.Model):
    __tablename__ = 'lasak_topics'
    id = db.Column(db.Integer, primary_key=True)
    module_id = db.Column(db.Integer, db.ForeignKey('lasak_modules.id'),
                          nullable=False, index=True)
    slug = db.Column(db.String(120), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    objectives = db.Column(db.JSON, default=list)
    order_index = db.Column(db.Integer, default=0, nullable=False)
    estimated_minutes = db.Column(db.Integer, default=30, nullable=False)
    xp_reward = db.Column(db.Integer, default=50, nullable=False)
    status = db.Column(db.String(20), default='published', nullable=False)
    content_status = db.Column(db.String(30), default='draft', nullable=False)
    created_at = db.Column(db.DateTime, default=_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=_now, onupdate=_now, nullable=False)
    lessons = db.relationship('LasakLesson', backref='topic', lazy=True,
                              cascade='all, delete-orphan',
                              order_by='LasakLesson.order_index')
    __table_args__ = (db.UniqueConstraint('module_id', 'slug',
                                          name='uq_lasak_topic_slug'),
                      db.UniqueConstraint('module_id', 'order_index',
                                          name='uq_lasak_topic_order'))


class LasakLesson(db.Model):
    __tablename__ = 'lasak_lessons'
    id = db.Column(db.Integer, primary_key=True)
    topic_id = db.Column(db.Integer, db.ForeignKey('lasak_topics.id'),
                         nullable=False, index=True)
    kind = db.Column(db.String(20), nullable=False)  # one of TOPIC_STEPS
    title = db.Column(db.String(200), nullable=False)
    body_md = db.Column(db.Text)
    # Structured lesson fields (Increment 3): short concept summary,
    # key points list, worked example. Seeded as original draft content.
    concept = db.Column(db.Text)
    key_points = db.Column(db.JSON, default=list)
    example = db.Column(db.Text)
    video_url = db.Column(db.String(500))
    resources = db.Column(db.JSON, default=list)
    order_index = db.Column(db.Integer, default=0, nullable=False)
    # ``status`` is student visibility (draft/published/archived);
    # ``content_status`` is the Increment 6 verification workflow state
    # (draft -> verified -> published). Seeded lessons are visible but
    # unverified (status='published', content_status='draft') until a
    # platform admin verifies them via the content review queue.
    status = db.Column(db.String(20), default='published', nullable=False)
    content_status = db.Column(db.String(30), default='draft',
                               nullable=False)
    verified_by = db.Column(db.Integer, db.ForeignKey('admin.id'))
    verified_at = db.Column(db.DateTime)
    verification_note = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=_now, onupdate=_now, nullable=False)
    __table_args__ = (db.UniqueConstraint('topic_id', 'kind',
                                          name='uq_lasak_lesson_kind'),)


class LasakSkill(db.Model):
    __tablename__ = 'lasak_skills'
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    order_index = db.Column(db.Integer, default=0, nullable=False)
    created_at = db.Column(db.DateTime, default=_now, nullable=False)


class LasakTopicSkill(db.Model):
    __tablename__ = 'lasak_topic_skills'
    topic_id = db.Column(db.Integer, db.ForeignKey('lasak_topics.id'),
                         primary_key=True)
    skill_id = db.Column(db.Integer, db.ForeignKey('lasak_skills.id'),
                         primary_key=True)
    weight = db.Column(db.Integer, default=1, nullable=False)


class LasakEnrolment(db.Model):
    __tablename__ = 'lasak_enrolments'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'),
                           nullable=False, index=True)
    course_id = db.Column(db.Integer, db.ForeignKey('lasak_courses.id'),
                          nullable=False, index=True)
    status = db.Column(db.String(20), default='active', nullable=False)
    started_at = db.Column(db.DateTime, default=_now, nullable=False)
    completed_at = db.Column(db.DateTime)
    __table_args__ = (db.UniqueConstraint('student_id', 'course_id',
                                          name='uq_lasak_enrolment'),)


class LasakModuleProgress(db.Model):
    __tablename__ = 'lasak_module_progress'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'),
                           nullable=False, index=True)
    module_id = db.Column(db.Integer, db.ForeignKey('lasak_modules.id'),
                          nullable=False, index=True)
    state = db.Column(db.String(20), default='locked', nullable=False)
    stars = db.Column(db.Integer, default=0, nullable=False)
    best_score = db.Column(db.Integer)
    started_at = db.Column(db.DateTime)
    completed_at = db.Column(db.DateTime)
    updated_at = db.Column(db.DateTime, default=_now, onupdate=_now, nullable=False)
    __table_args__ = (db.UniqueConstraint('student_id', 'module_id',
                                          name='uq_lasak_module_progress'),)


class LasakTopicProgress(db.Model):
    __tablename__ = 'lasak_topic_progress'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'),
                           nullable=False, index=True)
    topic_id = db.Column(db.Integer, db.ForeignKey('lasak_topics.id'),
                         nullable=False, index=True)
    state = db.Column(db.String(20), default='locked', nullable=False)
    # Ordered subset of TOPIC_STEPS the student has completed.
    steps_completed = db.Column(db.JSON, default=list)
    best_score = db.Column(db.Integer)
    # Stars from scored challenge attempts (Increment 3); 0..3.
    stars = db.Column(db.Integer, default=0, nullable=False)
    attempts = db.Column(db.Integer, default=0, nullable=False)
    started_at = db.Column(db.DateTime)
    completed_at = db.Column(db.DateTime)
    updated_at = db.Column(db.DateTime, default=_now, onupdate=_now, nullable=False)
    __table_args__ = (db.UniqueConstraint('student_id', 'topic_id',
                                          name='uq_lasak_topic_progress'),)


class LasakXpTransaction(db.Model):
    """Append-only XP ledger. Awarding XP inserts one row with a unique
    idempotency key; a duplicate key means the award already happened."""
    __tablename__ = 'lasak_xp_transactions'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'),
                           nullable=False, index=True)
    amount = db.Column(db.Integer, nullable=False)
    reason_code = db.Column(db.String(60), nullable=False)
    source_type = db.Column(db.String(40))
    source_id = db.Column(db.Integer)
    idempotency_key = db.Column(db.String(160), unique=True, nullable=False,
                                index=True)
    created_at = db.Column(db.DateTime, default=_now, nullable=False, index=True)


class LasakBadge(db.Model):
    __tablename__ = 'lasak_badges'
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(60), unique=True, nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    icon = db.Column(db.String(60))
    criteria_code = db.Column(db.String(60))
    xp_reward = db.Column(db.Integer, default=0, nullable=False)
    order_index = db.Column(db.Integer, default=0, nullable=False)
    created_at = db.Column(db.DateTime, default=_now, nullable=False)


class LasakStudentBadge(db.Model):
    __tablename__ = 'lasak_student_badges'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'),
                           nullable=False, index=True)
    badge_id = db.Column(db.Integer, db.ForeignKey('lasak_badges.id'),
                         nullable=False, index=True)
    awarded_at = db.Column(db.DateTime, default=_now, nullable=False)
    __table_args__ = (db.UniqueConstraint('student_id', 'badge_id',
                                          name='uq_lasak_student_badge'),)
