"""Increment 7 content-quality + XP economy tests.

Seeds a fresh DB via seed_lasak (which runs the Increment 7 content
loader) and asserts coverage/quality gates for every module/topic,
seed idempotency, and level/badge XP tuning.
"""
import pytest


@pytest.fixture(scope='module')
def inc7_app(tmp_path_factory):
    from flask import Flask

    import lasak_activity_models  # noqa: F401
    import lasak_increment4_models  # noqa: F401
    import lasak_increment5_models  # noqa: F401
    import lasak_models  # noqa: F401
    try:
        import lasak_increment7_models  # noqa: F401
    except ImportError:
        pass
    from lasak_service import seed_lasak
    from models import bcrypt, db

    tmp = tmp_path_factory.mktemp('inc7content')
    app = Flask(__name__)
    app.config.update(
        TESTING=True,
        SQLALCHEMY_DATABASE_URI=f'sqlite:///{tmp}/inc7.db',
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SECRET_KEY='test-only', JWT_SECRET_KEY='test-only-jwt')
    db.init_app(app)
    bcrypt.init_app(app)
    with app.app_context():
        db.create_all()
        seed_lasak()
    return app


def test_every_topic_has_deep_content_and_activities(inc7_app):
    from lasak_activity_models import LasakActivity
    from lasak_models import LasakModule

    with inc7_app.app_context():
        modules = LasakModule.query.order_by(LasakModule.number).all()
        assert [m.number for m in modules] == list(range(1, 19))
        for module in modules:
            stems = []
            for topic in module.topics:
                lessons = {l.kind: l for l in topic.lessons}
                learn = lessons['learn']
                assert learn.concept and len(learn.concept) > 300, (
                    module.number, topic.title)
                assert len(learn.key_points or []) >= 4
                assert learn.example and len(learn.example) > 80
                body = learn.body_md or ''
                for section in ('Key definitions', 'Worked example',
                                'Common mistakes', 'Key takeaways'):
                    assert section in body, (topic.title, section)
                explore = lessons['explore']
                assert explore.body_md and len(explore.body_md) > 300
                assert 'fictional' in explore.body_md.lower()
                for kind, minimum in (('practice', 4), ('challenge', 5)):
                    acts = [a for a in LasakActivity.query.filter_by(
                        topic_id=topic.id, kind=kind).all()
                        if (a.seed_key or '').startswith('inc7:')]
                    assert len(acts) == 1, (module.number, topic.title,
                                            kind, len(acts))
                    qs = acts[0].questions
                    assert len(qs) >= minimum
                    for q in qs:
                        assert q.explanation and len(q.explanation) > 20
                        assert q.skill_code
                        assert q.difficulty in ('easy', 'medium', 'hard')
                        stems.append(q.prompt.strip().lower())
                types = {q.type for a in LasakActivity.query.filter_by(
                    topic_id=topic.id).all() for q in a.questions}
                assert types & {'matching', 'ordering'}, topic.title
            assert len(stems) == len(set(stems)), (
                f'duplicate stems module {module.number}')
            # >=9 questions/topic across practice+challenge
            assert len(stems) >= 9 * len(module.topics)


def test_no_placeholder_text_and_draft_status(inc7_app):
    from lasak_activity_models import (
        LasakActivity, LasakActivityQuestion, LasakAssignment)
    from lasak_models import LasakLesson

    # 'placeholder' alone is legitimate prompt-template terminology.
    bad = ('todo:', 'lorem ipsum', 'placeholder text',
           'placeholder content', 'coming soon')
    with inc7_app.app_context():
        for lesson in LasakLesson.query.all():
            text = (lesson.body_md or '').lower()
            assert not any(b in text for b in bad), lesson.title
            assert lesson.content_status == 'draft'
        for q in LasakActivityQuestion.query.all():
            assert not any(b in q.prompt.lower() for b in bad)
        for a in LasakActivity.query.all():
            assert a.content_status == 'draft'
        for a in LasakAssignment.query.all():
            assert a.content_status == 'draft'
            assert a.rubric and len(a.rubric) >= 4
            assert sum(r['points'] for r in a.rubric) == 100, a.title
            assert all(r['criterion'] and r['description']
                       for r in a.rubric)


def test_seed_idempotent_counts(inc7_app):
    from lasak_activity_models import (
        LasakActivity, LasakActivityQuestion, LasakAssignment)
    from lasak_models import LasakLesson, LasakTopic
    from lasak_service import seed_lasak

    def counts():
        return (LasakTopic.query.count(), LasakLesson.query.count(),
                LasakActivity.query.count(),
                LasakActivityQuestion.query.count(),
                LasakAssignment.query.count())

    with inc7_app.app_context():
        before = counts()
        result = seed_lasak()
        assert counts() == before
        assert result['contentTopics'] == 63
        assert result['contentAssignmentsUpdated'] == 18


def test_xp_economy_levels_and_badges(inc7_app):
    from lasak_models import LasakBadge
    from lasak_service import level_for_xp, level_xp_value

    with inc7_app.app_context():
        assert level_xp_value() == 1000
        assert level_for_xp(0) == (1, 1000)
        assert level_for_xp(999) == (1, 1)
        assert level_for_xp(1000) == (2, 1000)
        assert level_for_xp(20130)[0] == 21
        badges = {b.code: b.xp_reward for b in LasakBadge.query.all()}
        assert badges['first_steps'] == 50
        assert badges['capstone_champion'] == 300
        assert all(v > 0 for v in badges.values())
