"""LASAK Increment 7 models: student topic bookmarks.

Importing this module registers ``lasak_bookmarks`` on
``models.db.metadata`` (app.create_app and migrations/env.py import
it) so Alembic and dev/test ``create_all`` see it. Migration
``0008_increment7`` creates the table in managed deployments and also
adds ``lasak_assignments.rubric`` / ``lasak_activity_questions.
difficulty`` (those columns live on the existing models).

A bookmark is per student + topic, unique: bookmarking the same topic
twice is idempotent at the API layer and impossible to duplicate at
the database layer.
"""
from datetime import datetime

from models import db


def _now():
    return datetime.utcnow()


class LasakBookmark(db.Model):
    __tablename__ = 'lasak_bookmarks'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'),
                           nullable=False, index=True)
    topic_id = db.Column(db.Integer, db.ForeignKey('lasak_topics.id'),
                         nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=_now, nullable=False)
    topic = db.relationship('LasakTopic', lazy=True)
    __table_args__ = (db.UniqueConstraint(
        'student_id', 'topic_id', name='uq_lasak_bookmark'),)
