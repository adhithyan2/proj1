"""Baseline: legacy PadiMate schema as of Increment 1 (pre-LASAK).

Existing databases created by db.create_all() + startup ALTERs should
NOT run this revision; stamp them instead, then upgrade:
    alembic stamp 0001_baseline
    alembic upgrade head
Fresh databases run it normally via `alembic upgrade head`.
"""
from alembic import op
import sqlalchemy as sa

revision = '0001_baseline'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('badges',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('icon', sa.String(length=50), nullable=True),
        sa.Column('xp_required', sa.Integer(), nullable=True),
        sa.Column('criteria', sa.Text(), nullable=True),
    )
    op.create_table('categories',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False, unique=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('icon', sa.String(length=50), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_table('code_problems',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('slug', sa.String(length=100), nullable=False, unique=True),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('topic', sa.String(length=100), nullable=False),
        sa.Column('difficulty', sa.String(length=20), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('input_format', sa.Text(), nullable=False),
        sa.Column('output_format', sa.Text(), nullable=False),
        sa.Column('constraints', sa.Text(), nullable=True),
        sa.Column('samples', sa.JSON(), nullable=False),
        sa.Column('hidden_tests', sa.JSON(), nullable=False),
        sa.Column('category', sa.String(length=60), nullable=True),
        sa.Column('kind', sa.String(length=20), nullable=True),
        sa.Column('hints', sa.Text(), nullable=True),
        sa.Column('checks', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_index(op.f('ix_code_problems_slug'), 'code_problems', ['slug'], unique=True)
    op.create_index(op.f('ix_code_problems_topic'), 'code_problems', ['topic'], unique=False)
    op.create_index(op.f('ix_code_problems_difficulty'), 'code_problems', ['difficulty'], unique=False)
    op.create_index(op.f('ix_code_problems_category'), 'code_problems', ['category'], unique=False)
    op.create_table('colleges',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('name', sa.String(length=200), nullable=False),
        sa.Column('code', sa.String(length=50), nullable=True, unique=True),
        sa.Column('departments', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_table('topics',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('category', sa.String(length=100), nullable=True),
        sa.Column('difficulty', sa.String(length=20), nullable=True),
        sa.Column('order_index', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_table('admin',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('username', sa.String(length=50), nullable=False, unique=True),
        sa.Column('email', sa.String(length=100), nullable=True, unique=True),
        sa.Column('password', sa.String(length=255), nullable=False),
        sa.Column('role', sa.String(length=20), nullable=True),
        sa.Column('college_id', sa.Integer(), sa.ForeignKey('colleges.id'), nullable=True),
        sa.Column('department', sa.String(length=100), nullable=True),
        sa.Column('can_create_assessments', sa.Boolean(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_index(op.f('ix_admin_role'), 'admin', ['role'], unique=False)
    op.create_index(op.f('ix_admin_college_id'), 'admin', ['college_id'], unique=False)
    op.create_table('students',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('email', sa.String(length=100), nullable=False, unique=True),
        sa.Column('phone_number', sa.String(length=20), nullable=True),
        sa.Column('password', sa.String(length=255), nullable=False),
        sa.Column('xp_points', sa.Integer(), nullable=True),
        sa.Column('coins', sa.Integer(), nullable=True),
        sa.Column('level', sa.Integer(), nullable=True),
        sa.Column('streak_days', sa.Integer(), nullable=True),
        sa.Column('last_login', sa.DateTime(), nullable=True),
        sa.Column('last_active_date', sa.Date(), nullable=True),
        sa.Column('college_id', sa.Integer(), sa.ForeignKey('colleges.id'), nullable=True),
        sa.Column('college_name', sa.String(length=200), nullable=True),
        sa.Column('department', sa.String(length=100), nullable=True),
        sa.Column('department_name', sa.String(length=100), nullable=True),
        sa.Column('year', sa.String(length=20), nullable=True),
        sa.Column('section', sa.String(length=20), nullable=True),
        sa.Column('reset_token_hash', sa.String(length=255), nullable=True),
        sa.Column('reset_expires_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_index(op.f('ix_students_college_id'), 'students', ['college_id'], unique=False)
    op.create_table('achievements',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('badge_name', sa.String(length=100), nullable=True),
        sa.Column('badge_type', sa.String(length=50), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('xp_rewarded', sa.Integer(), nullable=True),
        sa.Column('coins_rewarded', sa.Integer(), nullable=True),
        sa.Column('unlocked_at', sa.DateTime(), nullable=True),
    )
    op.create_table('activity_logs',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('activity_type', sa.String(length=50), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('xp_earned', sa.Integer(), nullable=True),
        sa.Column('coins_earned', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_table('code_solved_problems',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('problem_id', sa.Integer(), sa.ForeignKey('code_problems.id'), nullable=False),
        sa.Column('language', sa.String(length=30), nullable=True),
        sa.Column('solved_at', sa.DateTime(), nullable=True),
        sa.UniqueConstraint('student_id', 'problem_id', name='uq_code_solved_problem'),
    )
    op.create_index(op.f('ix_code_solved_problems_student_id'), 'code_solved_problems', ['student_id'], unique=False)
    op.create_index(op.f('ix_code_solved_problems_problem_id'), 'code_solved_problems', ['problem_id'], unique=False)
    op.create_table('code_submissions',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('problem_id', sa.Integer(), sa.ForeignKey('code_problems.id'), nullable=False),
        sa.Column('language', sa.String(length=30), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('passed_count', sa.Integer(), nullable=True),
        sa.Column('total_count', sa.Integer(), nullable=True),
        sa.Column('time_ms', sa.Integer(), nullable=True),
        sa.Column('is_malpractice', sa.Boolean(), nullable=True),
        sa.Column('violation_count', sa.Integer(), nullable=True),
        sa.Column('malpractice_reason', sa.String(length=300), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_index(op.f('ix_code_submissions_student_id'), 'code_submissions', ['student_id'], unique=False)
    op.create_index(op.f('ix_code_submissions_problem_id'), 'code_submissions', ['problem_id'], unique=False)
    op.create_table('college_assessments',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('college_id', sa.Integer(), sa.ForeignKey('colleges.id'), nullable=False),
        sa.Column('created_by', sa.Integer(), sa.ForeignKey('admin.id'), nullable=True),
        sa.Column('name', sa.String(length=300), nullable=False),
        sa.Column('subject', sa.String(length=100), nullable=True),
        sa.Column('question_type', sa.String(length=20), nullable=True),
        sa.Column('department', sa.String(length=100), nullable=True),
        sa.Column('year', sa.String(length=20), nullable=True),
        sa.Column('section', sa.String(length=20), nullable=True),
        sa.Column('duration_minutes', sa.Integer(), nullable=True),
        sa.Column('total_marks', sa.Float(), nullable=True),
        sa.Column('passing_marks', sa.Float(), nullable=True),
        sa.Column('start_at', sa.DateTime(), nullable=True),
        sa.Column('end_at', sa.DateTime(), nullable=True),
        sa.Column('result_visible', sa.Boolean(), nullable=True),
        sa.Column('status', sa.String(length=20), nullable=True),
        sa.Column('assigned_student_ids', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_index(op.f('ix_college_assessments_college_id'), 'college_assessments', ['college_id'], unique=False)
    op.create_index(op.f('ix_college_assessments_status'), 'college_assessments', ['status'], unique=False)
    op.create_table('college_programming_questions',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('college_id', sa.Integer(), sa.ForeignKey('colleges.id'), nullable=False),
        sa.Column('created_by', sa.Integer(), sa.ForeignKey('admin.id'), nullable=True),
        sa.Column('subject', sa.String(length=100), nullable=True),
        sa.Column('topic', sa.String(length=100), nullable=True),
        sa.Column('difficulty', sa.String(length=20), nullable=True),
        sa.Column('title', sa.String(length=300), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('input_format', sa.Text(), nullable=True),
        sa.Column('output_format', sa.Text(), nullable=True),
        sa.Column('constraints', sa.Text(), nullable=True),
        sa.Column('sample_input', sa.Text(), nullable=True),
        sa.Column('sample_output', sa.Text(), nullable=True),
        sa.Column('language', sa.String(length=30), nullable=True),
        sa.Column('time_limit', sa.Integer(), nullable=True),
        sa.Column('test_cases', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_index(op.f('ix_college_programming_questions_college_id'), 'college_programming_questions', ['college_id'], unique=False)
    op.create_table('communication_coach_history',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('type', sa.String(length=50), nullable=False),
        sa.Column('title', sa.String(length=300), nullable=True),
        sa.Column('transcript', sa.Text(), nullable=True),
        sa.Column('result', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_table('favorite_videos',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('video_id', sa.String(length=100), nullable=False),
        sa.Column('title', sa.String(length=300), nullable=False),
        sa.Column('channel_name', sa.String(length=200), nullable=True),
        sa.Column('thumbnail', sa.String(length=500), nullable=True),
        sa.Column('category', sa.String(length=100), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_table('learning_paths',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('week_number', sa.Integer(), nullable=True),
        sa.Column('topic', sa.String(length=100), nullable=True),
        sa.Column('status', sa.String(length=20), nullable=True),
        sa.Column('score', sa.Float(), nullable=True),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_table('notifications',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=True),
        sa.Column('message', sa.Text(), nullable=True),
        sa.Column('notification_type', sa.String(length=50), nullable=True),
        sa.Column('is_read', sa.Boolean(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_table('predictions',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('predicted_score', sa.Float(), nullable=True),
        sa.Column('pass_probability', sa.Float(), nullable=True),
        sa.Column('risk_level', sa.String(length=20), nullable=True),
        sa.Column('expected_improvement', sa.Float(), nullable=True),
        sa.Column('expected_level', sa.String(length=20), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_table('quizzes',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('time_limit', sa.Integer(), nullable=True),
        sa.Column('difficulty', sa.String(length=20), nullable=True),
        sa.Column('category', sa.String(length=100), nullable=True),
        sa.Column('is_adaptive', sa.Boolean(), nullable=True),
        sa.Column('created_by', sa.Integer(), sa.ForeignKey('admin.id'), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_table('search_history',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('query', sa.String(length=300), nullable=False),
        sa.Column('searched_at', sa.DateTime(), nullable=True),
    )
    op.create_table('study_plans',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('plan', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_table('studyverse_resumes',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('template', sa.String(length=50), nullable=True),
        sa.Column('data', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
    )
    op.create_table('translation_history',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('source_text', sa.Text(), nullable=False),
        sa.Column('translated_text', sa.Text(), nullable=False),
        sa.Column('source_lang', sa.String(length=20), nullable=False),
        sa.Column('target_lang', sa.String(length=20), nullable=False),
        sa.Column('translation_type', sa.String(length=50), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_table('tutor_projects',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('name', sa.String(length=200), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_index(op.f('ix_tutor_projects_student_id'), 'tutor_projects', ['student_id'], unique=False)
    op.create_table('tutor_saved_items',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('kind', sa.String(length=20), nullable=False),
        sa.Column('title', sa.String(length=300), nullable=True),
        sa.Column('content', sa.Text(), nullable=True),
        sa.Column('image_filename', sa.String(length=255), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_index(op.f('ix_tutor_saved_items_student_id'), 'tutor_saved_items', ['student_id'], unique=False)
    op.create_table('video_history',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('video_id', sa.String(length=100), nullable=False),
        sa.Column('title', sa.String(length=300), nullable=False),
        sa.Column('channel_name', sa.String(length=200), nullable=True),
        sa.Column('thumbnail', sa.String(length=500), nullable=True),
        sa.Column('category', sa.String(length=100), nullable=True),
        sa.Column('watched_at', sa.DateTime(), nullable=True),
    )
    op.create_table('watch_later',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('video_id', sa.String(length=100), nullable=False),
        sa.Column('title', sa.String(length=300), nullable=False),
        sa.Column('channel_name', sa.String(length=200), nullable=True),
        sa.Column('thumbnail', sa.String(length=500), nullable=True),
        sa.Column('category', sa.String(length=100), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_table('chat_sessions',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('project_id', sa.Integer(), sa.ForeignKey('tutor_projects.id'), nullable=True),
        sa.Column('title', sa.String(length=200), nullable=True),
        sa.Column('is_pinned', sa.Boolean(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
    )
    op.create_table('code_assessments',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('problem_id', sa.Integer(), sa.ForeignKey('code_problems.id'), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=True),
        sa.Column('violation_count', sa.Integer(), nullable=True),
        sa.Column('termination_reason', sa.String(length=300), nullable=True),
        sa.Column('submission_id', sa.Integer(), sa.ForeignKey('code_submissions.id'), nullable=True),
        sa.Column('started_at', sa.DateTime(), nullable=True),
        sa.Column('submitted_at', sa.DateTime(), nullable=True),
    )
    op.create_index(op.f('ix_code_assessments_student_id'), 'code_assessments', ['student_id'], unique=False)
    op.create_index(op.f('ix_code_assessments_problem_id'), 'code_assessments', ['problem_id'], unique=False)
    op.create_index(op.f('ix_code_assessments_status'), 'code_assessments', ['status'], unique=False)
    op.create_table('college_assessment_attempts',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('assessment_id', sa.Integer(), sa.ForeignKey('college_assessments.id'), nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('started_at', sa.DateTime(), nullable=True),
        sa.Column('violation_count', sa.Integer(), nullable=True),
        sa.Column('is_disqualified', sa.Boolean(), nullable=True),
        sa.Column('termination_reason', sa.String(length=300), nullable=True),
        sa.Column('violation_details', sa.JSON(), nullable=True),
        sa.UniqueConstraint('assessment_id', 'student_id', name='uq_college_attempt'),
    )
    op.create_index(op.f('ix_college_assessment_attempts_assessment_id'), 'college_assessment_attempts', ['assessment_id'], unique=False)
    op.create_index(op.f('ix_college_assessment_attempts_student_id'), 'college_assessment_attempts', ['student_id'], unique=False)
    op.create_table('college_assessment_questions',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('assessment_id', sa.Integer(), sa.ForeignKey('college_assessments.id'), nullable=False),
        sa.Column('kind', sa.String(length=20), nullable=False),
        sa.Column('question_id', sa.Integer(), nullable=False),
        sa.Column('marks', sa.Float(), nullable=True),
    )
    op.create_index(op.f('ix_college_assessment_questions_assessment_id'), 'college_assessment_questions', ['assessment_id'], unique=False)
    op.create_table('college_assessment_submissions',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('assessment_id', sa.Integer(), sa.ForeignKey('college_assessments.id'), nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('answers', sa.JSON(), nullable=True),
        sa.Column('code_answers', sa.JSON(), nullable=True),
        sa.Column('score', sa.Float(), nullable=True),
        sa.Column('total_marks', sa.Float(), nullable=True),
        sa.Column('passed', sa.Boolean(), nullable=True),
        sa.Column('submitted_at', sa.DateTime(), nullable=True),
        sa.UniqueConstraint('assessment_id', 'student_id', name='uq_college_submission'),
    )
    op.create_index(op.f('ix_college_assessment_submissions_assessment_id'), 'college_assessment_submissions', ['assessment_id'], unique=False)
    op.create_index(op.f('ix_college_assessment_submissions_student_id'), 'college_assessment_submissions', ['student_id'], unique=False)
    op.create_table('college_questions',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('college_id', sa.Integer(), sa.ForeignKey('colleges.id'), nullable=False),
        sa.Column('created_by', sa.Integer(), sa.ForeignKey('admin.id'), nullable=True),
        sa.Column('qtype', sa.String(length=30), nullable=True),
        sa.Column('subject', sa.String(length=100), nullable=True),
        sa.Column('topic', sa.String(length=100), nullable=True),
        sa.Column('difficulty', sa.String(length=20), nullable=True),
        sa.Column('question_text', sa.Text(), nullable=False),
        sa.Column('option_a', sa.Text(), nullable=False),
        sa.Column('option_b', sa.Text(), nullable=False),
        sa.Column('option_c', sa.Text(), nullable=False),
        sa.Column('option_d', sa.Text(), nullable=False),
        sa.Column('correct_option', sa.String(length=1), nullable=False),
        sa.Column('explanation', sa.Text(), nullable=True),
        sa.Column('assessment_id', sa.Integer(), sa.ForeignKey('college_assessments.id'), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_index(op.f('ix_college_questions_college_id'), 'college_questions', ['college_id'], unique=False)
    op.create_index(op.f('ix_college_questions_assessment_id'), 'college_questions', ['assessment_id'], unique=False)
    op.create_table('questions',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('quiz_id', sa.Integer(), sa.ForeignKey('quizzes.id'), nullable=False),
        sa.Column('question_text', sa.Text(), nullable=False),
        sa.Column('option_a', sa.String(length=255), nullable=False),
        sa.Column('option_b', sa.String(length=255), nullable=False),
        sa.Column('option_c', sa.String(length=255), nullable=False),
        sa.Column('option_d', sa.String(length=255), nullable=False),
        sa.Column('correct_option', sa.String(length=1), nullable=False),
        sa.Column('topic', sa.String(length=100), nullable=True),
        sa.Column('subtopic', sa.String(length=100), nullable=True),
        sa.Column('difficulty', sa.String(length=10), nullable=True),
        sa.Column('explanation', sa.Text(), nullable=True),
    )
    op.create_table('quiz_history',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('quiz_id', sa.Integer(), sa.ForeignKey('quizzes.id'), nullable=True),
        sa.Column('score', sa.Float(), nullable=True),
        sa.Column('difficulty', sa.String(length=20), nullable=True),
        sa.Column('topic', sa.String(length=100), nullable=True),
        sa.Column('time_spent', sa.Float(), nullable=True),
        sa.Column('is_adaptive', sa.Boolean(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_table('recommendations',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('quiz_id', sa.Integer(), sa.ForeignKey('quizzes.id'), nullable=True),
        sa.Column('learning_level', sa.String(length=20), nullable=False),
        sa.Column('weak_topics', sa.Text(), nullable=True),
        sa.Column('strong_topics', sa.Text(), nullable=True),
        sa.Column('recommended_resources', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_table('results',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('quiz_id', sa.Integer(), sa.ForeignKey('quizzes.id'), nullable=False),
        sa.Column('score', sa.Float(), nullable=True),
        sa.Column('total_questions', sa.Integer(), nullable=True),
        sa.Column('correct_answers', sa.Integer(), nullable=True),
        sa.Column('incorrect_answers', sa.Integer(), nullable=True),
        sa.Column('response_time', sa.Float(), nullable=True),
        sa.Column('retry_count', sa.Integer(), nullable=True),
        sa.Column('mistake_frequency', sa.Float(), nullable=True),
        sa.Column('attempted_at', sa.DateTime(), nullable=True),
        sa.Column('answers_detail', sa.JSON(), nullable=True),
        sa.Column('learning_speed', sa.Float(), nullable=True),
        sa.Column('topic_mastery', sa.JSON(), nullable=True),
        sa.Column('confidence_level', sa.Float(), nullable=True),
        sa.Column('guessing_score', sa.Float(), nullable=True),
        sa.Column('consistency_score', sa.Float(), nullable=True),
        sa.Column('is_malpractice', sa.Boolean(), nullable=True),
        sa.Column('malpractice_reason', sa.String(length=300), nullable=True),
        sa.Column('violation_count', sa.Integer(), nullable=True),
    )
    op.create_table('chat_messages',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('session_id', sa.Integer(), sa.ForeignKey('chat_sessions.id'), nullable=False),
        sa.Column('role', sa.String(length=20), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_table('code_malpractice_events',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('assessment_id', sa.Integer(), sa.ForeignKey('code_assessments.id'), nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('problem_id', sa.Integer(), sa.ForeignKey('code_problems.id'), nullable=True),
        sa.Column('event_type', sa.String(length=50), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_index(op.f('ix_code_malpractice_events_assessment_id'), 'code_malpractice_events', ['assessment_id'], unique=False)
    op.create_index(op.f('ix_code_malpractice_events_student_id'), 'code_malpractice_events', ['student_id'], unique=False)
    op.create_index(op.f('ix_code_malpractice_events_problem_id'), 'code_malpractice_events', ['problem_id'], unique=False)
    op.create_table('quiz_attempts',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('quiz_id', sa.Integer(), sa.ForeignKey('quizzes.id'), nullable=False),
        sa.Column('category', sa.String(length=100), nullable=True),
        sa.Column('difficulty', sa.String(length=20), nullable=True),
        sa.Column('option_orders', sa.JSON(), nullable=True),
        sa.Column('question_ids', sa.JSON(), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=True),
        sa.Column('result_id', sa.Integer(), sa.ForeignKey('results.id'), nullable=True),
        sa.Column('violation_count', sa.Integer(), nullable=True),
        sa.Column('termination_reason', sa.String(length=300), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('started_at', sa.DateTime(), nullable=True),
        sa.Column('submitted_at', sa.DateTime(), nullable=True),
    )
    op.create_index(op.f('ix_quiz_attempts_student_id'), 'quiz_attempts', ['student_id'], unique=False)
    op.create_index(op.f('ix_quiz_attempts_quiz_id'), 'quiz_attempts', ['quiz_id'], unique=False)
    op.create_index(op.f('ix_quiz_attempts_status'), 'quiz_attempts', ['status'], unique=False)
    op.create_table('tutor_generated_images',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('session_id', sa.Integer(), sa.ForeignKey('chat_sessions.id'), nullable=True),
        sa.Column('prompt', sa.Text(), nullable=False),
        sa.Column('filename', sa.String(length=255), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_index(op.f('ix_tutor_generated_images_student_id'), 'tutor_generated_images', ['student_id'], unique=False)
    op.create_table('user_attempted_questions',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('question_id', sa.Integer(), sa.ForeignKey('questions.id'), nullable=False),
        sa.Column('quiz_id', sa.Integer(), sa.ForeignKey('quizzes.id'), nullable=True),
        sa.Column('result_id', sa.Integer(), sa.ForeignKey('results.id'), nullable=True),
        sa.Column('attempted_at', sa.DateTime(), nullable=True),
        sa.UniqueConstraint('student_id', 'question_id', name='uq_user_attempted_question'),
    )
    op.create_index(op.f('ix_user_attempted_questions_student_id'), 'user_attempted_questions', ['student_id'], unique=False)
    op.create_index(op.f('ix_user_attempted_questions_question_id'), 'user_attempted_questions', ['question_id'], unique=False)
    op.create_table('malpractice_events',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('attempt_id', sa.Integer(), sa.ForeignKey('quiz_attempts.id'), nullable=False),
        sa.Column('student_id', sa.Integer(), sa.ForeignKey('students.id'), nullable=False),
        sa.Column('quiz_id', sa.Integer(), sa.ForeignKey('quizzes.id'), nullable=True),
        sa.Column('event_type', sa.String(length=50), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_index(op.f('ix_malpractice_events_attempt_id'), 'malpractice_events', ['attempt_id'], unique=False)
    op.create_index(op.f('ix_malpractice_events_student_id'), 'malpractice_events', ['student_id'], unique=False)
    op.create_index(op.f('ix_malpractice_events_quiz_id'), 'malpractice_events', ['quiz_id'], unique=False)


def downgrade():
    op.drop_table('malpractice_events')
    op.drop_table('user_attempted_questions')
    op.drop_table('tutor_generated_images')
    op.drop_table('quiz_attempts')
    op.drop_table('code_malpractice_events')
    op.drop_table('chat_messages')
    op.drop_table('results')
    op.drop_table('recommendations')
    op.drop_table('quiz_history')
    op.drop_table('questions')
    op.drop_table('college_questions')
    op.drop_table('college_assessment_submissions')
    op.drop_table('college_assessment_questions')
    op.drop_table('college_assessment_attempts')
    op.drop_table('code_assessments')
    op.drop_table('chat_sessions')
    op.drop_table('watch_later')
    op.drop_table('video_history')
    op.drop_table('tutor_saved_items')
    op.drop_table('tutor_projects')
    op.drop_table('translation_history')
    op.drop_table('studyverse_resumes')
    op.drop_table('study_plans')
    op.drop_table('search_history')
    op.drop_table('quizzes')
    op.drop_table('predictions')
    op.drop_table('notifications')
    op.drop_table('learning_paths')
    op.drop_table('favorite_videos')
    op.drop_table('communication_coach_history')
    op.drop_table('college_programming_questions')
    op.drop_table('college_assessments')
    op.drop_table('code_submissions')
    op.drop_table('code_solved_problems')
    op.drop_table('activity_logs')
    op.drop_table('achievements')
    op.drop_table('students')
    op.drop_table('admin')
    op.drop_table('topics')
    op.drop_table('colleges')
    op.drop_table('code_problems')
    op.drop_table('categories')
    op.drop_table('badges')
