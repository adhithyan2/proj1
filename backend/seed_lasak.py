"""Idempotent LASAK curriculum seed.

Usage:
    cd backend && python seed_lasak.py
    LASAK_DEMO_STUDENT_EMAIL=demo@example.com python seed_lasak.py --demo

--demo additionally seeds simulated progress for an EXISTING student
(dev only, clearly simulated). Run migrations first on a fresh DB:
    alembic upgrade head
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    parser = argparse.ArgumentParser(description='Seed LASAK curriculum')
    parser.add_argument('--demo', action='store_true',
                        help='also seed simulated demo progress for '
                             'LASAK_DEMO_STUDENT_EMAIL (dev only)')
    args = parser.parse_args()

    from app import create_app
    from lasak_service import seed_lasak

    app = create_app()
    demo_email = None
    if args.demo:
        demo_email = os.environ.get('LASAK_DEMO_STUDENT_EMAIL', '').strip()
        if not demo_email:
            print('LASAK_DEMO_STUDENT_EMAIL is required with --demo',
                  file=sys.stderr)
            return 2
    with app.app_context():
        result = seed_lasak(demo_student_email=demo_email)
    print(f"LASAK seed complete: {result}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
