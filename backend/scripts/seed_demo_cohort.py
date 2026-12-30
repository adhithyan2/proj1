"""Seed a LASAK demo cohort for pilot rehearsal (DEV ONLY).

Usage:
    cd backend
    LASAK_DEMO_SEED=1 python scripts/seed_demo_cohort.py --students 12
    # or: python scripts/seed_demo_cohort.py --i-understand-dev

Safety rails:
- Refuses outright when FLASK_ENV/APP_ENV is production.
- Requires LASAK_DEMO_SEED=1 or --i-understand-dev.
- Passwords are NEVER hardcoded: set LASAK_DEMO_PASSWORD to choose one
  shared demo password, otherwise a random password per account is
  generated and printed ONCE to stdout (capture it then; it is not
  stored anywhere in plaintext). Re-runs are idempotent by the
  ``demo-`` email prefix and do not reset existing passwords unless
  --reset-passwords is passed.
- Creates College 'LASAK Demo College' (code DEMO-LASAK) if absent,
  N demo students + 1 staff (role=staff) + 1 trainer (role=trainer;
  note authz.STAFF_ROLES must include 'trainer' for trainer surfaces —
  worker A/coordinator), enrols students in the LASAK course when the
  curriculum is seeded, and gives varied progress (module/topic
  progress rows) so dashboards/funnel rehearsal look realistic.
  Run `python seed_lasak.py` first for enrolment/progress; without a
  course the accounts are still created and the script says so.

Cleanup: delete rows where email LIKE 'demo-%@demo.lasak.local'
(students + admin) and the DEMO-LASAK college in a dev DB, or just
drop the dev database.
"""
import argparse
import os
import secrets
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

DEMO_DOMAIN = 'demo.lasak.local'
COLLEGE_CODE = 'DEMO-LASAK'


class DemoSeedRefused(Exception):
    pass


def assert_demo_allowed(flag=False, environ=None):
    env = os.environ if environ is None else environ
    for name in ('FLASK_ENV', 'APP_ENV'):
        if (env.get(name) or '').strip().lower() in ('production', 'prod'):
            raise DemoSeedRefused(
                f'refusing to seed demo accounts: {name} is production')
    if not flag and (env.get('LASAK_DEMO_SEED') or '').strip() != '1':
        raise DemoSeedRefused(
            'refusing without LASAK_DEMO_SEED=1 or --i-understand-dev '
            '(demo accounts must never land in a real database)')


def _password(env_password, generated):
    if env_password:
        return env_password, False
    password = secrets.token_urlsafe(12)
    generated.append(password)
    return password, True


def seed_demo_cohort(students=12, reset_passwords=False, environ=None,
                     out=print):
    """Create/refresh the demo cohort in the current app context.

    Returns summary dict. Passwords for newly created (or reset)
    accounts are printed via ``out`` exactly once.
    """
    from lasak_models import (LasakEnrolment, LasakModuleProgress,
                              LasakTopicProgress)
    from lasak_service import get_course, ordered_modules
    from models import Admin, College, Student, db

    env = os.environ if environ is None else environ
    env_password = (env.get('LASAK_DEMO_PASSWORD') or '').strip() or None
    if env_password and len(env_password) < 8:
        raise DemoSeedRefused('LASAK_DEMO_PASSWORD must be >= 8 chars')

    college = College.query.filter_by(code=COLLEGE_CODE).first()
    if college is None:
        college = College(name='LASAK Demo College', code=COLLEGE_CODE,
                          departments=['Digital Marketing'])
        db.session.add(college)
        db.session.flush()

    created, credentials = [], []

    def ensure_student(index):
        email = f'demo-student-{index:02d}@{DEMO_DOMAIN}'
        student = Student.query.filter_by(email=email).first()
        if student is None:
            student = Student(name=f'Demo Student {index:02d}',
                              email=email, college_id=college.id,
                              college_name=college.name,
                              department='Digital Marketing',
                              role='student', status='active',
                              leaderboard_opt_in=False)
            password, generated = _password(env_password, [])
            student.set_password(password)
            db.session.add(student)
            db.session.flush()
            created.append(email)
            credentials.append((email, password, generated))
        elif reset_passwords:
            password, generated = _password(env_password, [])
            student.set_password(password)
            credentials.append((email, password, generated))
        return student

    def ensure_admin(username, email, name, role):
        admin = Admin.query.filter_by(email=email).first()
        if admin is None:
            admin = Admin(username=username, email=email, name=name,
                          role=role, college_id=college.id,
                          department='Digital Marketing', is_active=True)
            password, generated = _password(env_password, [])
            admin.set_password(password)
            db.session.add(admin)
            db.session.flush()
            created.append(email)
            credentials.append((email, password, generated))
        elif reset_passwords:
            password, generated = _password(env_password, [])
            admin.set_password(password)
            credentials.append((email, password, generated))
        return admin

    demo_students = [ensure_student(i) for i in range(1, students + 1)]
    ensure_admin('demo-staff', f'demo-staff@{DEMO_DOMAIN}',
                 'Demo Staff', 'staff')
    ensure_admin('demo-trainer', f'demo-trainer@{DEMO_DOMAIN}',
                 'Demo Trainer', 'trainer')

    course = get_course()
    progress_note = 'no LASAK course seeded; accounts only'
    if course is not None:
        modules = ordered_modules(course)
        now = datetime.utcnow()
        for idx, student in enumerate(demo_students):
            if not LasakEnrolment.query.filter_by(
                    student_id=student.id, course_id=course.id).first():
                db.session.add(LasakEnrolment(
                    student_id=student.id, course_id=course.id,
                    status='active',
                    started_at=now - timedelta(days=idx)))
            # Varied progress: student i has completed i % 4 modules
            # (capped), next module in progress. Idempotent upserts.
            completed = min(idx % 4, len(modules))
            for pos, module in enumerate(modules[:completed + 1]):
                state = 'completed' if pos < completed else 'current'
                row = LasakModuleProgress.query.filter_by(
                    student_id=student.id, module_id=module.id).first()
                if row is None:
                    row = LasakModuleProgress(
                        student_id=student.id, module_id=module.id)
                    db.session.add(row)
                row.state = state
                row.stars = 2 if state == 'completed' else 0
                row.best_score = 82 if state == 'completed' else None
                row.started_at = now - timedelta(days=idx + 1)
                row.completed_at = (now - timedelta(days=idx)
                                    if state == 'completed' else None)
                for topic in list(module.topics)[:2]:
                    trow = LasakTopicProgress.query.filter_by(
                        student_id=student.id, topic_id=topic.id).first()
                    if trow is None:
                        trow = LasakTopicProgress(
                            student_id=student.id, topic_id=topic.id)
                        db.session.add(trow)
                    trow.state = state
                    trow.steps_completed = (['learn', 'practice']
                                            if state == 'completed'
                                            else ['learn'])
                    trow.best_score = 82 if state == 'completed' else None
                    trow.completed_at = row.completed_at
        progress_note = (f'enrolled in course {course.slug!r} with '
                         'varied module/topic progress')
    db.session.commit()

    if credentials:
        out('Demo credentials (shown once — store them now):')
        for email, password, generated in credentials:
            source = 'generated' if generated else 'LASAK_DEMO_PASSWORD'
            out(f'  {email}  {password}  ({source})')
    summary = {'collegeCode': COLLEGE_CODE, 'students': students,
               'created': created, 'progress': progress_note}
    out(f'Demo cohort ready: {summary}')
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--students', type=int, default=12)
    parser.add_argument('--i-understand-dev', action='store_true',
                        help='confirm this is a dev/demo database')
    parser.add_argument('--reset-passwords', action='store_true',
                        help='reset demo passwords (printed once)')
    args = parser.parse_args(argv)
    if args.students < 1 or args.students > 200:
        print('--students must be 1..200', file=sys.stderr)
        return 2
    try:
        assert_demo_allowed(flag=args.i_understand_dev)
    except DemoSeedRefused as exc:
        print(f'REFUSED: {exc}', file=sys.stderr)
        return 2
    from app import create_app
    app = create_app()
    with app.app_context():
        try:
            seed_demo_cohort(students=args.students,
                             reset_passwords=args.reset_passwords)
        except DemoSeedRefused as exc:
            print(f'REFUSED: {exc}', file=sys.stderr)
            return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
