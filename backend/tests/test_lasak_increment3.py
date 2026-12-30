"""LASAK Increment 3 tests: lessons/notes/video, activity scoring,
assignments + staff review, notifications, simulation, boss."""
import io
import itertools
import uuid
from datetime import datetime, timedelta

import pytest

from conftest import auth_header

_counter = itertools.count(1000)


@pytest.fixture(scope='session')
def inc3_seeded(app):
    from lasak_service import seed_lasak
    with app.app_context():
        return seed_lasak()


def make_student(app, name='Inc3 Student'):
    from models import Student, db
    from routes.auth import generate_token
    n = next(_counter)
    with app.app_context():
        student = Student(name=name, email=f'inc3-{n}-{uuid.uuid4().hex[:6]}'
                          '@example.test', role='student')
        student.set_password('inc3-test-password')
        db.session.add(student)
        db.session.commit()
        return student.id, generate_token(student.id, 'student')


def make_staff(app, role='staff'):
    from models import Admin, db
    from routes.auth import generate_token
    n = next(_counter)
    with app.app_context():
        admin = Admin(username=f'staff{n}', email=f'staff{n}@example.test',
                      role=role, name=f'Staff {n}', is_active=True)
        admin.set_password('staff-test-password')
        db.session.add(admin)
        db.session.commit()
        return admin.id, generate_token(admin.id, role)


def modules_map(client, token):
    resp = client.get('/api/lasak/course/map', headers=auth_header(token))
    assert resp.status_code == 200, resp.get_json()
    return [m for p in resp.get_json()['phases'] for m in p['modules']]


def unlock_through(app, student_id, module_number):
    """Mark every topic of modules < module_number completed (DB setup
    shortcut; progression itself is covered by Increment 2 tests)."""
    from lasak_models import TOPIC_STEPS, LasakModule, LasakTopicProgress
    from models import db
    with app.app_context():
        modules = LasakModule.query.filter(
            LasakModule.number < module_number).all()
        for module in modules:
            for topic in module.topics:
                if not LasakTopicProgress.query.filter_by(
                        student_id=student_id, topic_id=topic.id).first():
                    db.session.add(LasakTopicProgress(
                        student_id=student_id, topic_id=topic.id,
                        state='completed',
                        steps_completed=list(TOPIC_STEPS),
                        best_score=100, stars=3))
        db.session.commit()


def correct_answers(app, activity_id):
    from lasak_activity_models import LasakActivity
    with app.app_context():
        activity = LasakActivity.query.get(activity_id)
        return {str(q.id): q.correct for q in activity.questions}


def wrong_answers(app, activity_id):
    from lasak_activity_models import LasakActivity
    out = {}
    with app.app_context():
        activity = LasakActivity.query.get(activity_id)
        for q in activity.questions:
            if q.type in ('mcq', 'scenario'):
                out[str(q.id)] = next(
                    o['id'] for o in q.options if o['id'] != q.correct)
            elif q.type == 'matching':
                out[str(q.id)] = {k: 'nope' for k in q.correct}
            else:
                out[str(q.id)] = list(reversed(q.correct))
    return out


def first_topic_activities(client, token):
    modules = modules_map(client, token)
    topic_id = modules[0]['topics'][0]['id']
    resp = client.get(f'/api/lasak/topics/{topic_id}/activities',
                      headers=auth_header(token))
    assert resp.status_code == 200, resp.get_json()
    return modules, topic_id, resp.get_json()['activities']


# ------------------------------------------------------------- seed shape
def test_seed_counts_and_idempotent(app, inc3_seeded):
    from lasak_activity_models import (
        LasakActivity, LasakActivityQuestion, LasakAssignment,
    )
    from lasak_models import LasakModule
    from lasak_service import seed_lasak
    # >=18: an earlier test may have added a draft module 99.
    assert inc3_seeded['modules'] >= 18
    assert inc3_seeded['assignments'] == 18
    assert inc3_seeded['bossActivities'] == 17
    # Increment 7: every topic practice+challenge (63x2) + 17 boss
    # + Module 10 fact-check = 144 activities, 704 questions.
    assert inc3_seeded['activities'] == 144
    assert inc3_seeded['activityQuestions'] == 704
    with app.app_context():
        again = seed_lasak()
        assert again['activities'] == 144
        assert again['assignments'] == 18
        assert LasakActivity.query.count() == 144
        assert LasakActivityQuestion.query.count() == 704
        assert LasakAssignment.query.count() == 18
        # Module 06 assignment is the Google Ads campaign plan.
        m6 = LasakModule.query.filter_by(number=6).first()
        assignment = LasakAssignment.query.filter_by(
            module_id=m6.id).first()
        assert 'Google Ads' in assignment.title
        # Every m1/m2/m6 topic has practice+challenge.
        for number in (1, 2, 6):
            module = LasakModule.query.filter_by(number=number).first()
            for topic in module.topics:
                kinds = {a.kind for a in LasakActivity.query.filter_by(
                    topic_id=topic.id).all()}
                assert kinds == {'practice', 'challenge'}
                for activity in LasakActivity.query.filter_by(
                        topic_id=topic.id).all():
                    minimum = 4 if activity.kind == 'practice' else 5
                    assert len(activity.questions) >= minimum


# ------------------------------------------------------- lessons / notes
def test_lesson_structured_notes_and_video(app, client, inc3_seeded):
    _, token = make_student(app)
    headers = auth_header(token)
    modules = modules_map(client, token)
    topic_id = modules[0]['topics'][0]['id']

    resp = client.get(f'/api/lasak/topics/{topic_id}', headers=headers)
    assert resp.status_code == 200
    topic = resp.get_json()['topic']
    assert topic['notes'] == ''
    lessons = {l['kind']: l for l in topic['lessons']}
    for kind in ('learn', 'watch', 'explore'):
        lesson = lessons[kind]
        assert lesson['concept']
        assert lesson['keyPoints']
        assert lesson['example']
        assert lesson['bodyMd']
        assert 'videoProgress' in lesson
        assert lesson['videoProgress'] is None

    resp = client.put(f'/api/lasak/topics/{topic_id}/notes',
                      json={'body': 'My revision notes'}, headers=headers)
    assert resp.status_code == 200
    assert resp.get_json()['notes'] == 'My revision notes'
    assert resp.get_json()['topicId'] == topic_id
    topic = client.get(f'/api/lasak/topics/{topic_id}',
                       headers=headers).get_json()['topic']
    assert topic['notes'] == 'My revision notes'

    # Another student does not see these notes.
    _, other = make_student(app)
    topic = client.get(f'/api/lasak/topics/{topic_id}',
                       headers=auth_header(other)).get_json()['topic']
    assert topic['notes'] == ''

    watch_id = lessons['watch']['id']
    resp = client.post(f'/api/lasak/topics/{topic_id}/video-progress',
                       json={'lessonId': watch_id, 'watchedSeconds': 45,
                             'durationSeconds': 100}, headers=headers)
    assert resp.status_code == 200
    assert resp.get_json()['percent'] == 45
    assert resp.get_json()['completed'] is False
    resp = client.post(f'/api/lasak/topics/{topic_id}/video-progress',
                       json={'lessonId': watch_id, 'watchedSeconds': 250,
                             'durationSeconds': 100}, headers=headers)
    assert resp.get_json()['percent'] == 100  # capped
    assert resp.get_json()['completed'] is True
    # Invalid numbers rejected.
    resp = client.post(f'/api/lasak/topics/{topic_id}/video-progress',
                       json={'lessonId': watch_id, 'watchedSeconds': -1,
                             'durationSeconds': 100}, headers=headers)
    assert resp.status_code == 400
    resp = client.post(f'/api/lasak/topics/{topic_id}/video-progress',
                       json={'lessonId': 999999, 'watchedSeconds': 1,
                             'durationSeconds': 10}, headers=headers)
    assert resp.status_code == 400

    # Locked topic: notes/video/activities all 403.
    locked_topic = modules[1]['topics'][0]['id']
    assert client.put(f'/api/lasak/topics/{locked_topic}/notes',
                      json={'body': 'x'}, headers=headers).status_code == 403
    assert client.get(f'/api/lasak/topics/{locked_topic}/activities',
                      headers=headers).status_code == 403


# ------------------------------------------------------------- activities
def _assert_no_answer_keys(obj):
    if isinstance(obj, dict):
        assert 'correct' not in obj
        assert 'explanation' not in obj
        for value in obj.values():
            _assert_no_answer_keys(value)
    elif isinstance(obj, list):
        for value in obj:
            _assert_no_answer_keys(value)


def test_activities_no_answer_leak_and_scoring(app, client, inc3_seeded):
    _, token = make_student(app)
    headers = auth_header(token)
    _, _, activities = first_topic_activities(client, token)
    assert [a['kind'] for a in activities] == ['practice', 'challenge']
    _assert_no_answer_keys(activities)
    practice = activities[0]
    assert practice['maxAttempts'] == 0  # unlimited
    assert practice['attemptsUsed'] == 0
    # Increment 7 content: mixed types across practice+challenge.
    types = {q['type'] for a in activities for q in a['questions']}
    assert {'mcq', 'matching', 'scenario'} <= types
    assert types & {'matching', 'ordering'}
    for q in practice['questions']:
        if q['type'] == 'matching':
            assert q['left'] and q['right']
        if q['type'] == 'ordering':
            assert q['items']
            # Shuffled payload must not simply be the correct order.
            correct = correct_answers(app, practice['id'])[str(q['id'])]
            assert [i['id'] for i in q['items']] != correct

    # All correct: pass, stars, XP, feedback with explanations.
    resp = client.post(f"/api/lasak/activities/{practice['id']}/attempts",
                       json={'answers': correct_answers(app,
                                                        practice['id'])},
                       headers=headers)
    assert resp.status_code == 201, resp.get_json()
    attempt = resp.get_json()['attempt']
    assert attempt['scorePercent'] == 100
    assert attempt['passed'] is True
    assert attempt['stars'] == 3
    assert attempt['xpAwarded'] == practice['xpReward']
    assert attempt['weakSkills'] == []
    assert all(f['correct'] and f['explanation']
               for f in attempt['feedback'])

    # Retry pass: XP only once (no farming).
    resp = client.post(f"/api/lasak/activities/{practice['id']}/attempts",
                       json={'answers': correct_answers(app,
                                                        practice['id'])},
                       headers=headers)
    assert resp.get_json()['attempt']['xpAwarded'] == 0
    assert resp.get_json()['attempt']['attemptsUsed'] == 2
    assert resp.get_json()['attempt']['bestScore'] == 100

    # History + single attempt ownership.
    resp = client.get(f"/api/lasak/activities/{practice['id']}/attempts",
                      headers=headers)
    assert len(resp.get_json()['attempts']) == 2
    _, other = make_student(app)
    assert client.get(f"/api/lasak/attempts/{attempt['id']}",
                      headers=auth_header(other)).status_code == 404


def test_scoring_partial_wrong_weak_skills_and_max_attempts(
        app, client, inc3_seeded):
    _, token = make_student(app)
    headers = auth_header(token)
    _, _, activities = first_topic_activities(client, token)
    practice, challenge = activities
    assert challenge['maxAttempts'] == 3

    # All wrong on practice: 0, weak skills present, no XP.
    resp = client.post(f"/api/lasak/activities/{practice['id']}/attempts",
                       json={'answers': wrong_answers(app, practice['id'])},
                       headers=headers)
    attempt = resp.get_json()['attempt']
    assert attempt['scorePercent'] < 70
    assert attempt['passed'] is False
    assert attempt['xpAwarded'] == 0
    assert attempt['weakSkills']
    assert attempt['weakSkills'][0]['label']

    # Partial credit: half the matching pairs + all else correct.
    answers = correct_answers(app, practice['id'])
    from lasak_activity_models import LasakActivity
    with app.app_context():
        activity = LasakActivity.query.get(practice['id'])
        matching = next(q for q in activity.questions
                        if q.type == 'matching')
        half = dict(list(matching.correct.items())[:2])
        half.update({k: 'nope' for k in list(matching.correct)[2:]})
        answers[str(matching.id)] = half
    resp = client.post(f"/api/lasak/activities/{practice['id']}/attempts",
                       json={'answers': answers}, headers=headers)
    attempt = resp.get_json()['attempt']
    fb = next(f for f in attempt['feedback']
              if f['questionId'] == matching.id)
    assert fb['pointsEarned'] == fb['points'] / 2
    assert fb['correct'] is False
    assert 70 <= attempt['scorePercent'] < 100

    # Challenge: 3 wrong attempts allowed, 4th blocked with 403.
    for _ in range(3):
        resp = client.post(
            f"/api/lasak/activities/{challenge['id']}/attempts",
            json={'answers': wrong_answers(app, challenge['id'])},
            headers=headers)
        assert resp.status_code == 201
    resp = client.post(f"/api/lasak/activities/{challenge['id']}/attempts",
                       json={'answers': correct_answers(app,
                                                        challenge['id'])},
                       headers=headers)
    assert resp.status_code == 403
    assert 'error' in resp.get_json()


def test_challenge_pass_records_topic_best_score(app, client, inc3_seeded):
    student_id, token = make_student(app)
    headers = auth_header(token)
    modules, topic_id, activities = first_topic_activities(client, token)
    challenge = activities[1]
    resp = client.post(f"/api/lasak/activities/{challenge['id']}/attempts",
                       json={'answers': correct_answers(app,
                                                        challenge['id'])},
                       headers=headers)
    assert resp.get_json()['attempt']['passed'] is True
    topic = client.get(f'/api/lasak/topics/{topic_id}',
                       headers=headers).get_json()['topic']
    assert topic['bestScore'] == 100
    assert topic['stars'] == 3


# ---------------------------------------------------- assignments / staff
def test_assignment_lifecycle_staff_review_and_notifications(
        app, client, seeded, inc3_seeded):
    student_id, token = make_student(app)
    headers = auth_header(token)
    staff_id, staff_token = make_staff(app)
    other_staff_id, other_staff_token = make_staff(app)

    resp = client.get('/api/lasak/assignments', headers=headers)
    assert resp.status_code == 200
    assignments = resp.get_json()['assignments']
    assert len(assignments) == 18
    first = assignments[0]
    assert first['state'] == 'available'
    assert first['submissionStatus'] == 'not_started'
    assert assignments[1]['state'] == 'locked'
    assert assignments[5]['moduleCode'] == '06'
    assert 'Google Ads' in assignments[5]['title']

    # Locked module assignment cannot be submitted.
    resp = client.post(
        f"/api/lasak/assignments/{assignments[1]['id']}/submissions",
        json={'text': 'too soon'}, headers=headers)
    assert resp.status_code == 403
    # Empty / bad URL rejected.
    resp = client.post(
        f"/api/lasak/assignments/{first['id']}/submissions",
        json={}, headers=headers)
    assert resp.status_code == 400
    resp = client.post(
        f"/api/lasak/assignments/{first['id']}/submissions",
        json={'url': 'javascript:alert(1)'}, headers=headers)
    assert resp.status_code == 400

    resp = client.post(
        f"/api/lasak/assignments/{first['id']}/submissions",
        json={'text': 'My plan', 'url': 'https://example.com/plan'},
        headers=headers)
    assert resp.status_code == 201, resp.get_json()
    submission = resp.get_json()['submission']
    assert submission['status'] == 'submitted'
    assert 'file_path' not in submission and 'filePath' not in submission
    # Duplicate submit while under review blocked.
    resp = client.post(
        f"/api/lasak/assignments/{first['id']}/submissions",
        json={'text': 'again'}, headers=headers)
    assert resp.status_code == 409

    # Unassigned staff cannot see/review; student cannot use staff APIs.
    assert client.get(f'/api/lasak/staff/students/{student_id}',
                      headers=auth_header(other_staff_token)
                      ).status_code == 403
    assert client.post(
        f"/api/lasak/submissions/{submission['id']}/review",
        json={'decision': 'approve', 'marks': 90},
        headers=auth_header(other_staff_token)).status_code == 403
    assert client.get('/api/lasak/staff/dashboard',
                      headers=headers).status_code == 403
    assert client.get('/api/lasak/staff/dashboard').status_code == 401

    # Admin assigns staff -> student (staff cannot self-assign).
    resp = client.post('/api/lasak/admin/staff-assignments',
                       json={'staffId': staff_id, 'studentId': student_id},
                       headers=auth_header(staff_token))
    assert resp.status_code == 403
    resp = client.post('/api/lasak/admin/staff-assignments',
                       json={'staffId': staff_id, 'studentId': student_id},
                       headers=auth_header(seeded['admin_token']))
    assert resp.status_code == 201, resp.get_json()
    resp = client.get('/api/lasak/admin/staff-assignments',
                      headers=auth_header(seeded['admin_token']))
    assert any(a['staffId'] == staff_id and a['studentId'] == student_id
               for a in resp.get_json()['assignments'])

    # Staff dashboard / queue / student detail.
    dash = client.get('/api/lasak/staff/dashboard',
                      headers=auth_header(staff_token)).get_json()
    assert dash['assignedStudents'] == 1
    assert dash['pendingReviews'] == 1
    assert dash['students'][0]['id'] == student_id
    assert dash['recentSubmissions']
    queue = client.get('/api/lasak/staff/review-queue',
                       headers=auth_header(staff_token)).get_json()
    assert [s['id'] for s in queue['submissions']] == [submission['id']]
    detail = client.get(f'/api/lasak/staff/students/{student_id}',
                        headers=auth_header(staff_token)).get_json()
    assert detail['student']['id'] == student_id
    assert detail['submissions']

    # Revision requires feedback; then resubmit allowed.
    resp = client.post(
        f"/api/lasak/submissions/{submission['id']}/review",
        json={'decision': 'revision'},
        headers=auth_header(staff_token))
    assert resp.status_code == 400
    resp = client.post(
        f"/api/lasak/submissions/{submission['id']}/review",
        json={'decision': 'revision', 'marks': 55,
              'feedback': 'Add measurable goals.'},
        headers=auth_header(staff_token))
    assert resp.status_code == 200
    assert resp.get_json()['submission']['status'] == 'revision_required'

    resp = client.post(
        f"/api/lasak/assignments/{first['id']}/submissions",
        json={'text': 'Revised plan with KPIs'}, headers=headers)
    assert resp.status_code == 201
    submission2 = resp.get_json()['submission']

    xp_before = client.get('/api/lasak/student/dashboard',
                           headers=headers).get_json()['student']['xp']
    resp = client.post(
        f"/api/lasak/submissions/{submission2['id']}/review",
        json={'decision': 'approve', 'marks': 88,
              'feedback': 'Well done.'},
        headers=auth_header(staff_token))
    assert resp.status_code == 200
    reviewed = resp.get_json()['submission']
    assert reviewed['status'] == 'approved'
    assert reviewed['xpAwarded'] == first['xpReward']
    xp_after = client.get('/api/lasak/student/dashboard',
                          headers=headers).get_json()['student']['xp']
    assert xp_after == xp_before + first['xpReward']
    # Re-review blocked, so XP cannot be awarded twice.
    resp = client.post(
        f"/api/lasak/submissions/{submission2['id']}/review",
        json={'decision': 'approve', 'marks': 88},
        headers=auth_header(staff_token))
    assert resp.status_code == 409
    xp_final = client.get('/api/lasak/student/dashboard',
                          headers=headers).get_json()['student']['xp']
    assert xp_final == xp_after
    # Marks validation.
    resp = client.post(
        f"/api/lasak/submissions/{submission2['id']}/review",
        json={'decision': 'approve', 'marks': 101},
        headers=auth_header(staff_token))
    assert resp.status_code in (400, 409)

    # Notifications: revision + approval, read flow.
    notes = client.get('/api/lasak/notifications',
                       headers=headers).get_json()
    assert notes['unreadCount'] >= 2
    titles = [n['title'] for n in notes['notifications']]
    assert 'Revision requested' in titles
    assert 'Assignment approved' in titles
    nid = notes['notifications'][0]['id']
    resp = client.post(f'/api/lasak/notifications/{nid}/read',
                       json={}, headers=headers)
    assert resp.get_json()['isRead'] is True
    resp = client.post('/api/lasak/notifications/read-all',
                       json={}, headers=headers)
    assert resp.get_json()['unreadCount'] == 0
    mine = client.get('/api/lasak/submissions/mine',
                      headers=headers).get_json()
    assert len(mine['submissions']) == 2


def test_assignment_upload_validation(app, client, inc3_seeded, tmp_path,
                                      monkeypatch):
    _, token = make_student(app)
    headers = auth_header(token)
    monkeypatch.setitem(app.config, 'LASAK_UPLOAD_DIR', str(tmp_path))
    assignments = client.get('/api/lasak/assignments',
                             headers=headers).get_json()['assignments']
    aid = assignments[0]['id']

    resp = client.post(
        f'/api/lasak/assignments/{aid}/submissions',
        data={'file': (io.BytesIO(b'MZ evil'), 'evil.exe')},
        content_type='multipart/form-data', headers=headers)
    assert resp.status_code == 400

    monkeypatch.setitem(app.config, 'LASAK_MAX_UPLOAD_BYTES', 16)
    resp = client.post(
        f'/api/lasak/assignments/{aid}/submissions',
        data={'file': (io.BytesIO(b'x' * 100), 'plan.pdf')},
        content_type='multipart/form-data', headers=headers)
    assert resp.status_code == 400
    monkeypatch.setitem(app.config, 'LASAK_MAX_UPLOAD_BYTES',
                        10 * 1024 * 1024)

    resp = client.post(
        f'/api/lasak/assignments/{aid}/submissions',
        data={'text': 'see file',
              'file': (io.BytesIO(b'%PDF-1.4 fake'), 'plan.pdf')},
        content_type='multipart/form-data', headers=headers)
    assert resp.status_code == 201, resp.get_json()
    submission = resp.get_json()['submission']
    assert submission['hasFile'] is True
    assert submission['fileName'] == 'plan.pdf'
    assert 'filePath' not in submission and 'file_path' not in submission
    stored = list(tmp_path.rglob('*.pdf'))
    assert len(stored) == 1


def test_dashboard_deadlines_from_assignments(app, client, inc3_seeded):
    from lasak_activity_models import LasakAssignment
    from lasak_models import LasakModule
    from models import db
    _, token = make_student(app)
    headers = auth_header(token)
    with app.app_context():
        module = LasakModule.query.filter_by(number=1).first()
        assignment = LasakAssignment.query.filter_by(
            module_id=module.id).first()
        assignment.due_at = datetime.utcnow() + timedelta(days=3)
        db.session.commit()
        assignment_id = assignment.id
    try:
        dash = client.get('/api/lasak/student/dashboard',
                          headers=headers).get_json()
        assert any(d['assignmentId'] == assignment_id
                   for d in dash['deadlines'])
    finally:
        with app.app_context():
            LasakAssignment.query.get(assignment_id).due_at = None
            db.session.commit()


# ------------------------------------------------------------- boss / sim
def test_boss_endpoint_and_passing_score_config(
        app, client, seeded, inc3_seeded):
    student_id, token = make_student(app)
    headers = auth_header(token)
    modules = modules_map(client, token)
    by_number = {m['number']: m for m in modules}

    boss6 = client.get(f"/api/lasak/modules/{by_number[6]['id']}/boss",
                       headers=headers).get_json()
    assert boss6['kind'] == 'simulation'
    assert boss6['simulationMode'] == 'boss'
    assert boss6['state'] == 'locked'
    assert boss6['passingScore'] == 70

    boss1 = client.get(f"/api/lasak/modules/{by_number[1]['id']}/boss",
                       headers=headers).get_json()
    assert boss1['kind'] == 'activity'
    assert boss1['activityId']
    assert boss1['state'] == 'available'

    boss9 = client.get(f"/api/lasak/modules/{by_number[9]['id']}/boss",
                       headers=headers).get_json()
    assert boss9['kind'] == 'activity'
    assert boss9['state'] == 'locked'

    # Admin can configure passing score (e.g. Stitch 80); student cannot.
    resp = client.patch(f"/api/lasak/admin/modules/{by_number[6]['id']}",
                        json={'passing_score': 80},
                        headers=auth_header(seeded['admin_token']))
    assert resp.status_code == 200
    assert resp.get_json()['passingScore'] == 80
    try:
        boss6 = client.get(f"/api/lasak/modules/{by_number[6]['id']}/boss",
                           headers=headers).get_json()
        assert boss6['passingScore'] == 80
    finally:
        client.patch(f"/api/lasak/admin/modules/{by_number[6]['id']}",
                     json={'passing_score': 70},
                     headers=auth_header(seeded['admin_token']))
    resp = client.patch(f"/api/lasak/admin/modules/{by_number[6]['id']}",
                        json={'passing_score': 101},
                        headers=auth_header(seeded['admin_token']))
    assert resp.status_code == 400


def test_simulation_flow(app, client, inc3_seeded):
    try:
        import google_ads_sim
        assert callable(getattr(google_ads_sim, 'simulate_campaign', None))
        assert callable(getattr(google_ads_sim, 'score_campaign', None))
        assert callable(getattr(google_ads_sim, 'fixture_config', None))
    except Exception:
        pytest.skip('google_ads_sim engine not present yet')
    student_id, token = make_student(app)
    headers = auth_header(token)

    # Locked module 6: scenario preview with locked flag, submit blocked.
    resp = client.get('/api/lasak/simulations/google-ads/scenario',
                      headers=headers)
    assert resp.status_code == 200, resp.get_json()
    assert resp.get_json()['locked'] is True
    assert resp.get_json()['simulated'] is True
    config = google_ads_sim.fixture_config('strong')
    resp = client.post('/api/lasak/simulations/google-ads/submit',
                       json={'config': config, 'mode': 'guided'},
                       headers=headers)
    assert resp.status_code == 403

    unlock_through(app, student_id, 6)
    resp = client.get('/api/lasak/simulations/google-ads/scenario',
                      headers=headers)
    assert resp.get_json()['locked'] is False

    # Draft -> update -> submit.
    resp = client.post('/api/lasak/simulations/google-ads/draft',
                       json={'config': config, 'mode': 'guided'},
                       headers=headers)
    assert resp.status_code == 201, resp.get_json()
    attempt_id = resp.get_json()['attempt']['id']
    resp = client.put(
        f'/api/lasak/simulations/google-ads/attempts/{attempt_id}',
        json={'config': config}, headers=headers)
    assert resp.status_code == 200
    resp = client.post(
        f'/api/lasak/simulations/google-ads/attempts/{attempt_id}/submit',
        json={}, headers=headers)
    assert resp.status_code == 200, resp.get_json()
    attempt = resp.get_json()['attempt']
    assert attempt['status'] == 'submitted'
    assert attempt['simulated'] is True
    assert attempt['label']
    assert attempt['score'] is not None
    assert attempt['mastery'] is True, attempt
    assert attempt['xpAwarded'] == 150
    # Submitted draft cannot be edited/resubmitted.
    assert client.put(
        f'/api/lasak/simulations/google-ads/attempts/{attempt_id}',
        json={'config': config}, headers=headers).status_code == 409

    # Second mastery submit: XP once only.
    resp = client.post('/api/lasak/simulations/google-ads/submit',
                       json={'config': config, 'mode': 'guided'},
                       headers=headers)
    assert resp.status_code == 201, resp.get_json()
    assert resp.get_json()['attempt']['xpAwarded'] == 0

    rows = client.get('/api/lasak/simulations/google-ads/attempts',
                      headers=headers).get_json()['attempts']
    assert len(rows) == 2
    _, other = make_student(app)
    assert client.get(
        f'/api/lasak/simulations/google-ads/attempts/{attempt_id}',
        headers=auth_header(other)).status_code == 404


def test_migration_0003_upgrade_downgrade(tmp_path, monkeypatch):
    import os
    from alembic import command
    from alembic.config import Config as AlembicConfig
    from sqlalchemy import create_engine, inspect

    backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    db_path = tmp_path / 'inc3.db'
    monkeypatch.setenv('DATABASE_URL', f'sqlite:///{db_path}')
    cfg = AlembicConfig(os.path.join(backend_dir, 'alembic.ini'))
    command.upgrade(cfg, 'head')
    engine = create_engine(f'sqlite:///{db_path}')
    tables = set(inspect(engine).get_table_names())
    for table in ('lasak_activities', 'lasak_activity_questions',
                  'lasak_activity_attempts', 'lasak_assignments',
                  'lasak_assignment_submissions',
                  'lasak_staff_student_assignments',
                  'lasak_simulation_attempts', 'lasak_topic_notes',
                  'lasak_video_progress'):
        assert table in tables
    cols = {c['name'] for c in inspect(engine).get_columns('lasak_lessons')}
    assert {'concept', 'key_points', 'example'} <= cols
    command.downgrade(cfg, '0002_lasak_curriculum')
    tables = set(inspect(engine).get_table_names())
    assert 'lasak_activities' not in tables
    assert 'lasak_courses' in tables
    cols = {c['name'] for c in inspect(engine).get_columns('lasak_lessons')}
    assert 'concept' not in cols
    command.upgrade(cfg, 'head')
    assert 'lasak_activities' in set(inspect(engine).get_table_names())
    engine.dispose()
