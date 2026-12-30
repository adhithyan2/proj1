"""LASAK Increment 4 APIs: AI tutor, workflow builder, prompt
library, admin console, staff submission file download.

Identity comes from the JWT only. Students act only on their own
conversations/workflows/prompts; staff act only on assigned
students; platform admins (active admin/superadmin rows) act on all.
Errors use the existing shape: {'error': message} + status.

Route-order note: /workflows/examples is registered before
/workflows/<int:workflow_id> patterns are matched by Flask's
converter routing, so 'examples' can never be read as an id.
"""
import mimetypes
import os
import re
from datetime import datetime, timedelta

from flask import (Blueprint, current_app, jsonify, request, send_file)
from sqlalchemy import func, or_

import lasak_tutor
from authz import (
    ADMIN_ROLES, STAFF_ROLES, current_identity, current_role,
    current_user_id, is_admin_role,
)
from lasak_activity_models import (
    LasakActivity, LasakActivityAttempt, LasakAssignment,
    LasakAssignmentSubmission, LasakSimulationAttempt,
    LasakStaffStudentAssignment,
)
from lasak_increment4_models import (
    LasakAuditLog, LasakPrompt, LasakSetting, LasakTutorConversation,
    LasakTutorMessage, LasakTutorUsage, LasakWorkflow, LasakWorkflowRun,
    audit,
)
from lasak_models import (
    LasakBadge, LasakEnrolment, LasakLesson, LasakModule,
    LasakModuleProgress, LasakPhase, LasakStudentBadge, LasakTopic,
    LasakTopicProgress, LasakXpTransaction,
)
from lasak_seed_increment4 import extract_variables
from lasak_service import get_course, level_for_xp, xp_total
from lasak_workflow import (
    SIMULATED_LABEL, execute_run, normalise_graph, validate_graph,
)
from models import Admin, Student, db
from ratelimit import rate_limit_auth

lasak_increment4_bp = Blueprint('lasak_increment4', __name__)


def _error(message, status=400, **extra):
    payload = {'error': message}
    payload.update(extra)
    return jsonify(payload), status


def _student_or_error():
    if current_identity() is None:
        return None, _error('Authentication required', 401)
    if current_role() != 'student':
        return None, _error('Student account required', 403)
    student = Student.query.get(current_user_id())
    if not student or (student.role or 'student') != 'student':
        return None, _error('Student not found', 404)
    if (student.status or 'active') != 'active':
        return None, _error('Account is inactive', 403)
    return student, None


def _staff_or_error():
    """Return (admin_row, is_platform_admin, error_response)."""
    if current_identity() is None:
        return None, False, _error('Authentication required', 401)
    role = current_role()
    if role not in STAFF_ROLES and role not in ADMIN_ROLES:
        return None, False, _error('Staff access required', 403)
    admin = Admin.query.get(current_user_id())
    if not admin:
        return None, False, _error('Staff account not found', 403)
    if admin.is_active is False:
        return None, False, _error('Account is inactive', 403)
    return admin, is_admin_role(role), None


def _admin_or_error():
    """Return (admin_row, error_response). Platform admin only;
    inactive admin accounts are blocked even with a valid token."""
    if current_identity() is None:
        return None, _error('Authentication required', 401)
    if not is_admin_role(current_role()):
        return None, _error('Admin access required', 403)
    admin = Admin.query.get(current_user_id())
    if admin is not None and admin.is_active is False:
        return None, _error('Account is inactive', 403)
    return admin, None


def _can_access_student(admin, is_platform_admin, student_id):
    if is_platform_admin:
        return True
    return LasakStaffStudentAssignment.query.filter_by(
        staff_id=admin.id, student_id=student_id).first() is not None


def _iso(value):
    return value.isoformat() if value else None


def _setting_value(key, default=None):
    row = LasakSetting.query.filter_by(key=key).first()
    if row is None or row.value is None:
        return default
    return row.value


# ------------------------------------------------------------ AI tutor
def _tutor_daily_limit():
    """Admin setting overrides the env default when set."""
    override = _setting_value('tutor_daily_limit')
    if isinstance(override, int) and override >= 0:
        return override
    return lasak_tutor.daily_limit()


def _tutor_used_today(student_id):
    start = datetime.utcnow().replace(hour=0, minute=0, second=0,
                                      microsecond=0)
    return LasakTutorUsage.query.filter(
        LasakTutorUsage.student_id == student_id,
        LasakTutorUsage.counts_toward_quota.is_(True),
        LasakTutorUsage.created_at >= start,
        LasakTutorUsage.created_at < start + timedelta(days=1),
    ).count()


def _tutor_status_payload(student):
    limit = _tutor_daily_limit()
    used = _tutor_used_today(student.id)
    configured = lasak_tutor.provider_configured()
    return {
        'simulated': False,
        'provider': lasak_tutor.PROVIDER_NAME if configured else None,
        'model': lasak_tutor.provider_model() if configured else None,
        'providerConfigured': configured,
        'mode': 'ai' if configured else 'demo_lesson',
        'label': ('AI tutor' if configured else
                  'Demo tutor (not AI) — lesson summaries only until '
                  'an AI provider is configured'),
        'modes': list(lasak_tutor.MODES),
        'dailyLimit': limit,
        'usedToday': used,
        'remaining': max(0, limit - used),
    }


@lasak_increment4_bp.route('/tutor/status', methods=['GET'])
def tutor_status():
    student, err = _student_or_error()
    if err:
        return err
    return jsonify(_tutor_status_payload(student))


def _conversation_dict(conversation, include_messages=False):
    data = {
        'id': conversation.id,
        'title': conversation.title,
        'moduleId': conversation.module_id,
        'topicId': conversation.topic_id,
        'mode': conversation.mode,
        'createdAt': _iso(conversation.created_at),
        'updatedAt': _iso(conversation.updated_at),
        'messageCount': len(conversation.messages),
    }
    if include_messages:
        data['messages'] = [{
            'id': m.id, 'role': m.role, 'body': m.body,
            'source': m.source, 'mode': m.mode,
            'moduleId': m.module_id, 'topicId': m.topic_id,
            'attemptId': m.attempt_id,
            'createdAt': _iso(m.created_at),
        } for m in conversation.messages]
    return data


def _own_conversation(student, conversation_id):
    return LasakTutorConversation.query.filter_by(
        id=conversation_id, student_id=student.id).first()


@lasak_increment4_bp.route('/tutor/conversations', methods=['GET'])
def list_tutor_conversations():
    student, err = _student_or_error()
    if err:
        return err
    rows = (LasakTutorConversation.query
            .filter_by(student_id=student.id)
            .order_by(LasakTutorConversation.updated_at.desc(),
                      LasakTutorConversation.id.desc()).all())
    return jsonify({'simulated': False,
                    'conversations': [_conversation_dict(r)
                                      for r in rows]})


@lasak_increment4_bp.route('/tutor/conversations', methods=['POST'])
def create_tutor_conversation():
    student, err = _student_or_error()
    if err:
        return err
    data = request.get_json(silent=True) or {}
    mode = data.get('mode') or 'standard'
    if mode not in lasak_tutor.MODES:
        return _error('mode must be standard, simple, or tamil', 400)
    module_id = data.get('module_id', data.get('moduleId'))
    topic_id = data.get('topic_id', data.get('topicId'))
    module = LasakModule.query.get(module_id) if module_id else None
    topic = LasakTopic.query.get(topic_id) if topic_id else None
    if module_id and not module:
        return _error('Module not found', 404)
    if topic_id and not topic:
        return _error('Topic not found', 404)
    title = (data.get('title') or '').strip() \
        if isinstance(data.get('title'), str) else ''
    if not title:
        title = (f'{topic.title} — tutor' if topic else
                 f'{module.title} — tutor' if module else 'Tutor chat')
    conversation = LasakTutorConversation(
        student_id=student.id, title=title[:200],
        module_id=module.id if module else
        (topic.module_id if topic else None),
        topic_id=topic.id if topic else None, mode=mode)
    db.session.add(conversation)
    db.session.commit()
    return jsonify({'simulated': False,
                    'conversation': _conversation_dict(conversation,
                                                       True)}), 201


@lasak_increment4_bp.route('/tutor/conversations/<int:conversation_id>',
                           methods=['GET'])
def get_tutor_conversation(conversation_id):
    student, err = _student_or_error()
    if err:
        return err
    conversation = _own_conversation(student, conversation_id)
    if not conversation:
        return _error('Conversation not found', 404)
    return jsonify({'simulated': False,
                    'conversation': _conversation_dict(conversation,
                                                       True)})


def _attempt_evidence(student, attempt_id):
    """Evidence summary for the student's OWN submitted attempt, or
    (None, error). Wrong-question explanations only; the correct
    option ids themselves are never sent to the provider or echoed
    as an answer key."""
    attempt = LasakActivityAttempt.query.filter_by(
        id=attempt_id, student_id=student.id).first()
    if not attempt:
        return None, _error('Attempt not found', 404)
    activity = LasakActivity.query.get(attempt.activity_id)
    lines = []
    feedback = {f.get('questionId'): f
                for f in (attempt.feedback or [])
                if isinstance(f, dict)}
    if activity:
        for question in activity.questions:
            entry = feedback.get(question.id) or {}
            if entry.get('correct'):
                continue
            lines.append(
                f'- Question: {question.prompt}\n'
                f'  Concept explanation: '
                f'{question.explanation or "See the lesson key points."}')
    if not lines:
        lines.append('- Every question was answered correctly; '
                     'reinforce the key ideas and suggest the next '
                     'challenge.')
    return {
        'attempt': attempt,
        'activity': activity,
        'scorePercent': attempt.score_percent,
        'summary': '\n'.join(lines),
    }, None


@lasak_increment4_bp.route(
    '/tutor/conversations/<int:conversation_id>/messages',
    methods=['POST'])
@rate_limit_auth
def post_tutor_message(conversation_id):
    student, err = _student_or_error()
    if err:
        return err
    conversation = _own_conversation(student, conversation_id)
    if not conversation:
        return _error('Conversation not found', 404)
    data = request.get_json(silent=True) or {}
    message = (data.get('message') or '').strip() \
        if isinstance(data.get('message'), str) else ''
    if not message:
        return _error('message is required', 400)
    if len(message) > 4000:
        return _error('message is too long (max 4000 characters)', 400)
    mode = data.get('mode') or conversation.mode or 'standard'
    if mode not in lasak_tutor.MODES:
        return _error('mode must be standard, simple, or tamil', 400)
    module_id = data.get('module_id', data.get('moduleId')) \
        or conversation.module_id
    topic_id = data.get('topic_id', data.get('topicId')) \
        or conversation.topic_id
    module = LasakModule.query.get(module_id) if module_id else None
    topic = LasakTopic.query.get(topic_id) if topic_id else None
    if module_id and not module:
        return _error('Module not found', 404)
    if topic_id and not topic:
        return _error('Topic not found', 404)
    if topic is not None and module is None:
        module = LasakModule.query.get(topic.module_id)
    attempt_id = data.get('attempt_id', data.get('attemptId'))
    evidence = None
    if attempt_id:
        evidence, err = _attempt_evidence(student, attempt_id)
        if err:
            return err
        if topic is None and evidence['activity'] is not None \
                and evidence['activity'].topic_id:
            topic = LasakTopic.query.get(
                evidence['activity'].topic_id)
            if topic is not None and module is None:
                module = LasakModule.query.get(topic.module_id)
    lessons = []
    if topic is not None:
        lessons = [lesson for lesson in topic.lessons
                   if lesson.status == 'published']

    limit = _tutor_daily_limit()
    used = _tutor_used_today(student.id)
    remaining = max(0, limit - used)

    def persist(reply_text, source, provider=None, model=None,
                tokens=0, counts_toward_quota=False):
        student_msg = LasakTutorMessage(
            conversation_id=conversation.id, role='student',
            body=message, mode=mode,
            module_id=module.id if module else None,
            topic_id=topic.id if topic else None,
            attempt_id=attempt_id or None)
        assistant_msg = LasakTutorMessage(
            conversation_id=conversation.id, role='assistant',
            body=reply_text, source=source, mode=mode,
            module_id=module.id if module else None,
            topic_id=topic.id if topic else None,
            attempt_id=attempt_id or None)
        db.session.add_all([student_msg, assistant_msg])
        db.session.add(LasakTutorUsage(
            student_id=student.id, conversation_id=conversation.id,
            provider=provider, model=model,
            tokens_estimated=int(tokens or 0), mode=mode,
            source=source, counts_toward_quota=counts_toward_quota))
        conversation.mode = mode
        if module is not None:
            conversation.module_id = module.id
        if topic is not None:
            conversation.topic_id = topic.id
        conversation.updated_at = datetime.utcnow()
        db.session.commit()
        return assistant_msg

    # 1. Guardrail first: no provider call, no quota consumed.
    if lasak_tutor.is_answer_request(message):
        assistant_msg = persist(lasak_tutor.GUARDRAIL_REPLY,
                                source='guardrail')
        return jsonify({
            'simulated': False, 'source': 'guardrail',
            'reply': lasak_tutor.GUARDRAIL_REPLY,
            'messageId': assistant_msg.id, 'mode': mode,
            'quota': {'dailyLimit': limit, 'usedToday': used,
                      'remaining': remaining},
        })

    # 2. Quota (only real AI answers consume it; check before call).
    if lasak_tutor.provider_configured() and remaining <= 0:
        return _error(
            'Daily AI tutor limit reached. Your quota resets '
            'tomorrow; lesson content and practice activities are '
            'still available.', 429,
            quota={'dailyLimit': limit, 'usedToday': used,
                   'remaining': 0})

    # 3. Provider call (mockable seam in lasak_tutor).
    if lasak_tutor.provider_configured():
        history = [{'role': m.role, 'body': m.body}
                   for m in conversation.messages]
        messages = lasak_tutor.build_messages(
            message, mode=mode, module=module, topic=topic,
            lessons=lessons, attempt_evidence=evidence,
            history=history)
        try:
            result = lasak_tutor.call_provider(messages)
        except Exception:
            result = None  # fall through to honest fallback below
        if result is not None:
            tokens = result.get('tokens') or lasak_tutor.estimate_tokens(
                message, result['text'])
            assistant_msg = persist(
                result['text'], source='ai',
                provider=lasak_tutor.PROVIDER_NAME,
                model=result.get('model') or lasak_tutor.provider_model(),
                tokens=tokens, counts_toward_quota=True)
            return jsonify({
                'simulated': False, 'source': 'ai',
                'reply': result['text'],
                'messageId': assistant_msg.id, 'mode': mode,
                'provider': lasak_tutor.PROVIDER_NAME,
                'model': result.get('model'),
                'quota': {'dailyLimit': limit,
                          'usedToday': used + 1,
                          'remaining': max(0, remaining - 1)},
            })

    # 4. No key / provider failure: lesson-grounded demo or 503.
    demo = lasak_tutor.demo_lesson_reply(
        module=module, topic=topic, lessons=lessons,
        attempt_evidence=evidence)
    if demo is not None:
        assistant_msg = persist(demo, source='demo_lesson')
        return jsonify({
            'simulated': True, 'source': 'demo_lesson',
            'label': 'Demo tutor (not AI)',
            'reply': demo, 'messageId': assistant_msg.id,
            'mode': mode,
            'quota': {'dailyLimit': limit, 'usedToday': used,
                      'remaining': remaining},
        })
    assistant_msg = persist(lasak_tutor.UNAVAILABLE_REPLY,
                            source='unavailable')
    return jsonify({
        'simulated': False, 'source': 'unavailable',
        'error': lasak_tutor.UNAVAILABLE_REPLY,
        'reply': lasak_tutor.UNAVAILABLE_REPLY,
        'messageId': assistant_msg.id, 'mode': mode,
        'quota': {'dailyLimit': limit, 'usedToday': used,
                  'remaining': remaining},
    }), 503


# ------------------------------------------------------- workflow builder
def _workflow_dict(workflow, student=None):
    return {
        'id': workflow.id,
        'title': workflow.title,
        'description': workflow.description,
        'graph': workflow.graph or {'nodes': [], 'edges': []},
        'status': workflow.status,
        'isSeed': bool(workflow.is_seed),
        'isExample': bool(workflow.is_seed),
        'ownerStudentId': workflow.owner_student_id,
        'mine': bool(student is not None
                     and workflow.owner_student_id == student.id),
        'simulated': True,
        'createdAt': _iso(workflow.created_at),
        'updatedAt': _iso(workflow.updated_at),
    }


def _readable_workflow(student, workflow_id):
    workflow = LasakWorkflow.query.get(workflow_id)
    if not workflow:
        return None
    if workflow.is_seed or workflow.owner_student_id == student.id:
        return workflow
    return None  # other students' workflows are invisible (404)


def _own_workflow(student, workflow_id):
    return LasakWorkflow.query.filter_by(
        id=workflow_id, owner_student_id=student.id).first()


def _workflow_payload_or_error(data):
    title = (data.get('title') or '').strip() \
        if isinstance(data.get('title'), str) else ''
    if not title:
        return None, _error('title is required', 400)
    graph, graph_error = normalise_graph(data.get('graph'))
    if graph_error:
        return None, _error(graph_error, 400)
    status = data.get('status') or 'draft'
    if status not in ('draft', 'published'):
        return None, _error('status must be draft or published', 400)
    description = data.get('description')
    if description is not None and not isinstance(description, str):
        return None, _error('description must be text', 400)
    return {'title': title[:200], 'description': description,
            'graph': graph, 'status': status}, None


@lasak_increment4_bp.route('/workflows/examples', methods=['GET'])
def workflow_examples():
    student, err = _student_or_error()
    if err:
        return err
    rows = (LasakWorkflow.query.filter_by(is_seed=True)
            .order_by(LasakWorkflow.id).all())
    return jsonify({'simulated': True, 'label': SIMULATED_LABEL,
                    'examples': [_workflow_dict(r, student)
                                 for r in rows],
                    'workflows': [_workflow_dict(r, student)
                                  for r in rows]})


@lasak_increment4_bp.route('/workflows', methods=['GET'])
def list_workflows():
    student, err = _student_or_error()
    if err:
        return err
    rows = (LasakWorkflow.query
            .filter_by(owner_student_id=student.id)
            .order_by(LasakWorkflow.updated_at.desc(),
                      LasakWorkflow.id.desc()).all())
    return jsonify({'simulated': True,
                    'workflows': [_workflow_dict(r, student)
                                  for r in rows]})


@lasak_increment4_bp.route('/workflows', methods=['POST'])
def create_workflow():
    student, err = _student_or_error()
    if err:
        return err
    data = request.get_json(silent=True) or {}
    # Copy-from-example convenience: {copyFromId} clones a seed (or
    # own) workflow into an editable student-owned draft.
    copy_from = data.get('copyFromId', data.get('copy_from_id'))
    if copy_from and not data.get('title') and not data.get('graph'):
        source = _readable_workflow(student, copy_from)
        if not source:
            return _error('Workflow not found', 404)
        data = {'title': f'{source.title} (my copy)',
                'description': source.description,
                'graph': source.graph, 'status': 'draft'}
    payload, err = _workflow_payload_or_error(data)
    if err:
        return err
    workflow = LasakWorkflow(owner_student_id=student.id,
                             is_seed=False, **payload)
    db.session.add(workflow)
    db.session.commit()
    return jsonify({'simulated': True,
                    'workflow': _workflow_dict(workflow, student),
                    'validation': validate_graph(workflow.graph)}), 201


@lasak_increment4_bp.route('/workflows/<int:workflow_id>',
                           methods=['GET'])
def get_workflow(workflow_id):
    student, err = _student_or_error()
    if err:
        return err
    workflow = _readable_workflow(student, workflow_id)
    if not workflow:
        return _error('Workflow not found', 404)
    return jsonify({'simulated': True,
                    'workflow': _workflow_dict(workflow, student),
                    'validation': validate_graph(workflow.graph or {})})


@lasak_increment4_bp.route('/workflows/<int:workflow_id>',
                           methods=['PUT', 'PATCH'])
def update_workflow(workflow_id):
    student, err = _student_or_error()
    if err:
        return err
    workflow = _own_workflow(student, workflow_id)
    if not workflow:
        return _error('Workflow not found', 404)
    data = request.get_json(silent=True) or {}
    merged = {'title': data.get('title', workflow.title),
              'description': data.get('description',
                                      workflow.description),
              'graph': data.get('graph', workflow.graph),
              'status': data.get('status', workflow.status)}
    payload, err = _workflow_payload_or_error(merged)
    if err:
        return err
    for key, value in payload.items():
        setattr(workflow, key, value)
    workflow.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify({'simulated': True,
                    'workflow': _workflow_dict(workflow, student),
                    'validation': validate_graph(workflow.graph)})


@lasak_increment4_bp.route('/workflows/<int:workflow_id>',
                           methods=['DELETE'])
def delete_workflow(workflow_id):
    student, err = _student_or_error()
    if err:
        return err
    workflow = _own_workflow(student, workflow_id)
    if not workflow:
        return _error('Workflow not found', 404)
    db.session.delete(workflow)
    db.session.commit()
    return jsonify({'simulated': True, 'deleted': True,
                    'id': workflow_id})


@lasak_increment4_bp.route('/workflows/<int:workflow_id>/validate',
                           methods=['POST'])
def validate_workflow(workflow_id):
    student, err = _student_or_error()
    if err:
        return err
    workflow = _readable_workflow(student, workflow_id)
    if not workflow:
        return _error('Workflow not found', 404)
    data = request.get_json(silent=True) or {}
    graph = workflow.graph or {}
    if data.get('graph') is not None:
        graph, graph_error = normalise_graph(data['graph'])
        if graph_error:
            return _error(graph_error, 400)
    result = validate_graph(graph)
    return jsonify({'simulated': True, 'workflowId': workflow.id,
                    **result})


def _run_dict(run):
    return {
        'id': run.id, 'workflowId': run.workflow_id,
        'studentId': run.student_id, 'status': run.status,
        'steps': run.steps or [],
        'awaitingNodeId': run.awaiting_node_id,
        'simulated': True, 'label': SIMULATED_LABEL,
        'createdAt': _iso(run.created_at),
        'updatedAt': _iso(run.updated_at),
        'completedAt': _iso(run.completed_at),
    }


@lasak_increment4_bp.route('/workflows/<int:workflow_id>/simulate',
                           methods=['POST'])
def simulate_workflow(workflow_id):
    student, err = _student_or_error()
    if err:
        return err
    workflow = _readable_workflow(student, workflow_id)
    if not workflow:
        return _error('Workflow not found', 404)
    data = request.get_json(silent=True) or {}
    graph = workflow.graph or {}
    if data.get('graph') is not None:
        graph, graph_error = normalise_graph(data['graph'])
        if graph_error:
            return _error(graph_error, 400)
    validation = validate_graph(graph)
    if not validation['valid']:
        return _error('Workflow is not valid yet. Fix the errors '
                      'before simulating.', 400,
                      validation=validation)
    run = LasakWorkflowRun(
        workflow_id=workflow.id, student_id=student.id,
        status='running', steps=[], pending_node_ids=[],
        graph_snapshot=graph)
    db.session.add(run)
    db.session.flush()
    execute_run(run)
    run.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify({'simulated': True, 'label': SIMULATED_LABEL,
                    'run': _run_dict(run),
                    'validation': validation}), 201


@lasak_increment4_bp.route('/workflows/<int:workflow_id>/runs',
                           methods=['GET'])
def list_workflow_runs(workflow_id):
    student, err = _student_or_error()
    if err:
        return err
    workflow = _readable_workflow(student, workflow_id)
    if not workflow:
        return _error('Workflow not found', 404)
    rows = (LasakWorkflowRun.query
            .filter_by(workflow_id=workflow.id, student_id=student.id)
            .order_by(LasakWorkflowRun.id.desc()).all())
    return jsonify({'simulated': True,
                    'runs': [_run_dict(r) for r in rows]})


@lasak_increment4_bp.route('/workflow-runs/<int:run_id>/resume',
                           methods=['POST'])
def resume_workflow_run(run_id):
    student, err = _student_or_error()
    if err:
        return err
    run = LasakWorkflowRun.query.filter_by(
        id=run_id, student_id=student.id).first()
    if not run:
        return _error('Workflow run not found', 404)
    if run.status != 'awaiting_approval':
        return _error(f'Run with status "{run.status}" is not '
                      'waiting for approval.', 409)
    data = request.get_json(silent=True) or {}
    approved = data.get('approved')
    if not isinstance(approved, bool):
        return _error('approved must be true or false', 400)
    execute_run(run, approved=approved)
    run.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify({'simulated': True, 'label': SIMULATED_LABEL,
                    'run': _run_dict(run)})


# --------------------------------------------------------- prompt library
def _prompt_dict(prompt, student=None):
    return {
        'id': prompt.id, 'title': prompt.title, 'body': prompt.body,
        'category': prompt.category, 'tags': prompt.tags or [],
        'variables': prompt.variables or [],
        'shared': bool(prompt.shared), 'isSeed': bool(prompt.is_seed),
        'ownerStudentId': prompt.owner_student_id,
        'mine': bool(student is not None
                     and prompt.owner_student_id == student.id),
        'createdAt': _iso(prompt.created_at),
        'updatedAt': _iso(prompt.updated_at),
    }


def _readable_prompt(student, prompt_id):
    prompt = LasakPrompt.query.get(prompt_id)
    if not prompt:
        return None
    if prompt.is_seed or prompt.shared \
            or prompt.owner_student_id == student.id:
        return prompt
    return None


def _prompt_payload_or_error(data, existing=None):
    title = data.get('title', existing.title if existing else None)
    body = data.get('body', existing.body if existing else None)
    if not isinstance(title, str) or not title.strip():
        return None, _error('title is required', 400)
    if not isinstance(body, str) or not body.strip():
        return None, _error('body is required', 400)
    if len(body) > 10000:
        return None, _error('body is too long (max 10000 characters)',
                            400)
    category = data.get('category',
                        existing.category if existing else 'general')
    if not isinstance(category, str) or not category.strip():
        return None, _error('category must be text', 400)
    tags = data.get('tags', existing.tags if existing else [])
    if isinstance(tags, str):
        tags = [t.strip() for t in tags.split(',') if t.strip()]
    if not isinstance(tags, list) or \
            not all(isinstance(t, str) for t in tags):
        return None, _error('tags must be an array of strings', 400)
    shared = data.get('shared', existing.shared if existing else False)
    return {
        'title': title.strip()[:200], 'body': body,
        'category': category.strip()[:60],
        'tags': [t.strip()[:40] for t in tags if t.strip()][:20],
        'variables': extract_variables(body),
        'shared': bool(shared),
    }, None


@lasak_increment4_bp.route('/prompts', methods=['GET'])
def list_prompts():
    student, err = _student_or_error()
    if err:
        return err
    query = LasakPrompt.query.filter(or_(
        LasakPrompt.owner_student_id == student.id,
        LasakPrompt.shared.is_(True),
        LasakPrompt.is_seed.is_(True)))
    category = (request.args.get('category') or '').strip()
    if category:
        query = query.filter(LasakPrompt.category == category)
    shared_arg = (request.args.get('shared') or '').strip().lower()
    if shared_arg in ('1', 'true', 'yes'):
        query = query.filter(or_(LasakPrompt.shared.is_(True),
                                 LasakPrompt.is_seed.is_(True)))
    elif shared_arg in ('0', 'false', 'no'):
        query = query.filter(
            LasakPrompt.owner_student_id == student.id,
            LasakPrompt.shared.is_(False))
    search = (request.args.get('q') or '').strip()
    rows = query.order_by(LasakPrompt.is_seed.desc(),
                          LasakPrompt.updated_at.desc(),
                          LasakPrompt.id.desc()).all()
    if search:
        needle = search.lower()
        rows = [r for r in rows
                if needle in r.title.lower()
                or needle in r.body.lower()
                or needle in (r.category or '').lower()
                or any(needle in str(t).lower()
                       for t in (r.tags or []))]
    categories = sorted({r.category for r in rows if r.category})
    return jsonify({'simulated': False,
                    'prompts': [_prompt_dict(r, student) for r in rows],
                    'categories': categories})


@lasak_increment4_bp.route('/prompts', methods=['POST'])
def create_prompt():
    student, err = _student_or_error()
    if err:
        return err
    data = request.get_json(silent=True) or {}
    payload, err = _prompt_payload_or_error(data)
    if err:
        return err
    prompt = LasakPrompt(owner_student_id=student.id, is_seed=False,
                         **payload)
    db.session.add(prompt)
    db.session.commit()
    return jsonify({'simulated': False,
                    'prompt': _prompt_dict(prompt, student)}), 201


@lasak_increment4_bp.route('/prompts/<int:prompt_id>', methods=['GET'])
def get_prompt(prompt_id):
    student, err = _student_or_error()
    if err:
        return err
    prompt = _readable_prompt(student, prompt_id)
    if not prompt:
        return _error('Prompt not found', 404)
    return jsonify({'simulated': False,
                    'prompt': _prompt_dict(prompt, student)})


@lasak_increment4_bp.route('/prompts/<int:prompt_id>',
                           methods=['PUT', 'PATCH'])
def update_prompt(prompt_id):
    student, err = _student_or_error()
    if err:
        return err
    prompt = LasakPrompt.query.filter_by(
        id=prompt_id, owner_student_id=student.id).first()
    if not prompt:
        # Seed/shared prompts are read-only for non-owners.
        if _readable_prompt(student, prompt_id):
            return _error('You can only edit your own prompts. '
                          'Copy this prompt to make it yours.', 403)
        return _error('Prompt not found', 404)
    data = request.get_json(silent=True) or {}
    payload, err = _prompt_payload_or_error(data, existing=prompt)
    if err:
        return err
    for key, value in payload.items():
        setattr(prompt, key, value)
    prompt.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify({'simulated': False,
                    'prompt': _prompt_dict(prompt, student)})


@lasak_increment4_bp.route('/prompts/<int:prompt_id>',
                           methods=['DELETE'])
def delete_prompt(prompt_id):
    student, err = _student_or_error()
    if err:
        return err
    prompt = LasakPrompt.query.filter_by(
        id=prompt_id, owner_student_id=student.id).first()
    if not prompt:
        if _readable_prompt(student, prompt_id):
            return _error('You can only delete your own prompts.', 403)
        return _error('Prompt not found', 404)
    db.session.delete(prompt)
    db.session.commit()
    return jsonify({'simulated': False, 'deleted': True,
                    'id': prompt_id})


# ------------------------------------------------------------ admin core
def _student_admin_dict(student):
    total = xp_total(student.id)
    level, _ = level_for_xp(total)
    enrolment = LasakEnrolment.query.filter_by(
        student_id=student.id).first()
    completed_topics = LasakTopicProgress.query.filter_by(
        student_id=student.id, state='completed').count()
    completed_modules = LasakModuleProgress.query.filter_by(
        student_id=student.id, state='completed').count()
    staff_ids = [row.staff_id for row in
                 LasakStaffStudentAssignment.query.filter_by(
                     student_id=student.id).all()]
    return {
        'id': student.id, 'name': student.name,
        'email': student.email, 'role': student.role or 'student',
        'status': student.status or 'active',
        'collegeId': student.college_id,
        'xp': total, 'level': level,
        'enrolled': enrolment is not None,
        'enrolmentStatus': enrolment.status if enrolment else None,
        'completedTopics': completed_topics,
        'completedModules': completed_modules,
        'staffIds': staff_ids,
        'createdAt': _iso(student.created_at),
    }


def _staff_dict(admin):
    assigned = LasakStaffStudentAssignment.query.filter_by(
        staff_id=admin.id).count()
    return {
        'id': admin.id, 'name': admin.name or admin.username,
        'username': admin.username, 'email': admin.email,
        'role': admin.role, 'isActive': admin.is_active is not False,
        'collegeId': admin.college_id,
        'department': admin.department,
        'assignedStudents': assigned,
        'createdAt': _iso(admin.created_at),
    }


@lasak_increment4_bp.route('/admin/overview', methods=['GET'])
def admin_overview():
    _admin, err = _admin_or_error()
    if err:
        return err
    course = get_course()
    pending_reviews = LasakAssignmentSubmission.query.filter(
        LasakAssignmentSubmission.status.in_(
            ('submitted', 'under_review'))).count()
    today = datetime.utcnow().replace(hour=0, minute=0, second=0,
                                      microsecond=0)
    return jsonify({
        'simulated': False,
        'course': ({'id': course.id, 'slug': course.slug,
                    'title': course.title} if course else None),
        'counts': {
            'students': Student.query.count(),
            'staff': Admin.query.filter(Admin.role.in_(
                tuple(STAFF_ROLES))).count(),
            'admins': Admin.query.filter(Admin.role.in_(
                tuple(ADMIN_ROLES) + ('admin',))).count(),
            'enrolments': LasakEnrolment.query.count(),
            'modules': LasakModule.query.count(),
            'topics': LasakTopic.query.count(),
            'pendingReviews': pending_reviews,
            'activityAttempts': LasakActivityAttempt.query.count(),
            'simulationAttempts':
                LasakSimulationAttempt.query.count(),
            'workflows': LasakWorkflow.query.filter_by(
                is_seed=False).count(),
            'prompts': LasakPrompt.query.filter_by(
                is_seed=False).count(),
            'tutorMessagesToday': LasakTutorUsage.query.filter(
                LasakTutorUsage.created_at >= today).count(),
            'badgesAwarded': LasakStudentBadge.query.count(),
        },
    })


@lasak_increment4_bp.route('/admin/students', methods=['GET'])
def admin_students():
    _admin, err = _admin_or_error()
    if err:
        return err
    search = (request.args.get('q') or '').strip().lower()
    rows = Student.query.order_by(Student.id).all()
    if search:
        rows = [s for s in rows
                if search in (s.name or '').lower()
                or search in (s.email or '').lower()]
    return jsonify({'simulated': False,
                    'students': [_student_admin_dict(s)
                                 for s in rows]})


@lasak_increment4_bp.route('/admin/staff', methods=['GET'])
def admin_list_staff():
    _admin, err = _admin_or_error()
    if err:
        return err
    rows = (Admin.query
            .filter(Admin.role.in_(tuple(STAFF_ROLES)
                                   + tuple(ADMIN_ROLES) + ('admin',)))
            .order_by(Admin.id).all())
    return jsonify({'simulated': False,
                    'staff': [_staff_dict(r) for r in rows]})


@lasak_increment4_bp.route('/admin/staff', methods=['POST'])
def admin_create_staff():
    admin, err = _admin_or_error()
    if err:
        return err
    data = request.get_json(silent=True) or {}
    name = (data.get('name') or '').strip() \
        if isinstance(data.get('name'), str) else ''
    email = (data.get('email') or '').strip().lower() \
        if isinstance(data.get('email'), str) else ''
    username = (data.get('username') or '').strip() \
        if isinstance(data.get('username'), str) else ''
    password = data.get('password')
    role = (data.get('role') or 'staff').strip().lower()
    if role not in STAFF_ROLES and role not in ('admin',):
        return _error('role must be staff, faculty, college_admin, '
                      'or admin', 400)
    if not name:
        return _error('name is required', 400)
    if not email or '@' not in email:
        return _error('a valid email is required', 400)
    if not isinstance(password, str) or len(password) < 8:
        return _error('password must be at least 8 characters', 400)
    if not username:
        username = re.sub(r'[^a-z0-9_.-]', '', email.split('@')[0]) \
            or 'staff'
    if Admin.query.filter_by(email=email).first() or \
            Admin.query.filter_by(username=username).first():
        return _error('A staff/admin account with that email or '
                      'username already exists', 409)
    staff = Admin(username=username[:50], email=email[:100],
                  name=name[:100], role=role, is_active=True,
                  department=(data.get('department') or None)
                  if isinstance(data.get('department'), str) else None)
    staff.set_password(password)
    db.session.add(staff)
    db.session.flush()
    audit(admin.id if admin else current_user_id(), current_role(),
          'staff.create', 'admin', staff.id,
          {'role': role, 'email': email})
    db.session.commit()
    return jsonify({'simulated': False,
                    'staff': _staff_dict(staff)}), 201


@lasak_increment4_bp.route('/admin/staff-assignments', methods=['POST'])
def admin_assign_staff():
    """Canonical Increment 4 assignment endpoint (audit-logged).
    app.py registers this blueprint before lasak_activities, so this
    handler supersedes the Increment 3 POST of the same path; the
    contract (validation, idempotency, response shape) is identical,
    plus inactive-staff rejection and an audit row."""
    admin, err = _admin_or_error()
    if err:
        return err
    data = request.get_json(silent=True) or {}
    staff_id = data.get('staff_id', data.get('staffId'))
    student_id = data.get('student_id', data.get('studentId'))
    staff = Admin.query.get(staff_id or 0)
    if not staff or (staff.role or '') not in \
            (STAFF_ROLES | ADMIN_ROLES | {'admin'}):
        return _error('staff_id must be a staff/admin account', 400)
    if staff.is_active is False:
        return _error('staff account is inactive', 400)
    student = Student.query.get(student_id or 0)
    if not student:
        return _error('student_id must be an existing student', 400)
    existing = LasakStaffStudentAssignment.query.filter_by(
        staff_id=staff.id, student_id=student.id).first()
    if existing:
        return jsonify({'id': existing.id, 'staffId': staff.id,
                        'studentId': student.id,
                        'alreadyAssigned': True}), 200
    row = LasakStaffStudentAssignment(staff_id=staff.id,
                                      student_id=student.id)
    db.session.add(row)
    db.session.flush()
    audit(admin.id if admin else current_user_id(), current_role(),
          'staff.assign', 'lasak_staff_student_assignment', row.id,
          {'staffId': staff.id, 'studentId': student.id})
    db.session.commit()
    return jsonify({'id': row.id, 'staffId': staff.id,
                    'studentId': student.id,
                    'alreadyAssigned': False}), 201


@lasak_increment4_bp.route('/admin/curriculum', methods=['GET'])
def admin_curriculum():
    _admin, err = _admin_or_error()
    if err:
        return err
    course = get_course()
    if not course:
        return _error('LASAK course is not seeded yet', 404)
    phases = []
    for phase in course.phases:
        modules = []
        for module in phase.modules:
            modules.append({
                'id': module.id, 'number': module.number,
                'code': module.code, 'title': module.title,
                'subtitle': module.subtitle,
                'description': module.description,
                'status': module.status,
                'contentStatus': module.content_status,
                'isBoss': bool(module.is_boss),
                'xpReward': module.xp_reward,
                'passingScore': module.passing_score,
                'phaseId': phase.id,
                'topics': [{
                    'id': topic.id, 'slug': topic.slug,
                    'title': topic.title,
                    'description': topic.description,
                    'objectives': topic.objectives or [],
                    'status': topic.status,
                    'contentStatus': topic.content_status,
                    'xpReward': topic.xp_reward,
                    'estMinutes': topic.estimated_minutes,
                    'orderIndex': topic.order_index,
                    'moduleId': module.id,
                } for topic in module.topics],
            })
        phases.append({'id': phase.id, 'title': phase.title,
                       'subtitle': phase.subtitle,
                       'orderIndex': phase.order_index,
                       'status': phase.status, 'modules': modules})
    return jsonify({'simulated': False,
                    'course': {'id': course.id, 'slug': course.slug,
                               'title': course.title,
                               'status': course.status},
                    'phases': phases})


def _badge_dict(badge):
    return {
        'id': badge.id, 'code': badge.code, 'name': badge.name,
        'label': badge.name, 'description': badge.description,
        'icon': badge.icon, 'criteriaCode': badge.criteria_code,
        'xpReward': badge.xp_reward, 'orderIndex': badge.order_index,
        'awardedCount': LasakStudentBadge.query.filter_by(
            badge_id=badge.id).count(),
    }


@lasak_increment4_bp.route('/admin/badges', methods=['GET'])
def admin_list_badges():
    _admin, err = _admin_or_error()
    if err:
        return err
    rows = LasakBadge.query.order_by(LasakBadge.order_index,
                                     LasakBadge.id).all()
    return jsonify({'simulated': False,
                    'badges': [_badge_dict(b) for b in rows]})


@lasak_increment4_bp.route('/admin/badges/<int:badge_id>',
                           methods=['GET', 'PATCH'])
def admin_badge_detail(badge_id):
    admin, err = _admin_or_error()
    if err:
        return err
    badge = LasakBadge.query.get(badge_id)
    if not badge:
        return _error('Badge not found', 404)
    if request.method == 'GET':
        return jsonify({'simulated': False,
                        'badge': _badge_dict(badge)})
    data = request.get_json(silent=True) or {}
    changed = {}
    for field, attr in (('name', 'name'),
                        ('description', 'description'),
                        ('icon', 'icon'),
                        ('criteria_code', 'criteria_code'),
                        ('criteriaCode', 'criteria_code')):
        if field in data:
            if data[field] is not None and \
                    not isinstance(data[field], str):
                return _error(f'{field} must be text', 400)
            setattr(badge, attr, data[field])
            changed[attr] = data[field]
    xp_value = data.get('xp_reward', data.get('xpReward'))
    if xp_value is not None:
        try:
            xp_value = int(xp_value)
        except (TypeError, ValueError):
            return _error('xp_reward must be an integer >= 0', 400)
        if xp_value < 0:
            return _error('xp_reward must be an integer >= 0', 400)
        badge.xp_reward = xp_value
        changed['xp_reward'] = xp_value
    if changed:
        audit(admin.id if admin else current_user_id(),
              current_role(), 'badge.update', 'lasak_badge',
              badge.id, {'changed': changed})
        db.session.commit()
    return jsonify({'simulated': False, 'badge': _badge_dict(badge)})


# Settings the admin console may edit, with validators. Unknown keys
# are rejected so typos cannot silently create dead settings.
_SETTING_VALIDATORS = {
    'level_xp': lambda v: isinstance(v, int) and 50 <= v <= 100000,
    'tutor_daily_limit': lambda v: v is None
    or (isinstance(v, int) and 0 <= v <= 10000),
    'badge_xp_multiplier': lambda v: isinstance(v, (int, float))
    and not isinstance(v, bool) and 0 <= v <= 10,
}


def _settings_payload():
    values = {}
    for key in _SETTING_VALIDATORS:
        values[key] = _setting_value(key)
    return {
        'settings': values,
        'effective': {
            'level_xp': values['level_xp']
            if isinstance(values['level_xp'], int) else 1000,
            'tutor_daily_limit': _tutor_daily_limit(),
            'badge_xp_multiplier':
                values['badge_xp_multiplier']
                if values['badge_xp_multiplier'] is not None else 1,
        },
    }


@lasak_increment4_bp.route('/admin/settings', methods=['GET', 'PATCH'])
def admin_settings():
    admin, err = _admin_or_error()
    if err:
        return err
    if request.method == 'GET':
        return jsonify({'simulated': False, **_settings_payload()})
    data = request.get_json(silent=True) or {}
    updates = data.get('settings') if isinstance(
        data.get('settings'), dict) else data
    if not isinstance(updates, dict) or not updates:
        return _error('Provide settings to update', 400)
    for key, value in updates.items():
        if key not in _SETTING_VALIDATORS:
            return _error(f'Unknown setting: {key}', 400)
        # bool is an int subclass; never accept it for numeric keys.
        if isinstance(value, bool) and key != 'tutor_daily_limit':
            return _error(f'Invalid value for setting: {key}', 400)
        if not _SETTING_VALIDATORS[key](value):
            return _error(f'Invalid value for setting: {key}', 400)
    for key, value in updates.items():
        row = LasakSetting.query.filter_by(key=key).first()
        if row is None:
            row = LasakSetting(key=key)
            db.session.add(row)
        row.value = value
        row.updated_by = admin.id if admin else current_user_id()
        row.updated_at = datetime.utcnow()
    audit(admin.id if admin else current_user_id(), current_role(),
          'settings.update', 'lasak_settings', None,
          {'changed': updates})
    db.session.commit()
    return jsonify({'simulated': False, **_settings_payload()})


@lasak_increment4_bp.route('/admin/reports/summary', methods=['GET'])
def admin_reports_summary():
    _admin, err = _admin_or_error()
    if err:
        return err
    attempts = LasakActivityAttempt.query.all()
    sims = [s for s in LasakSimulationAttempt.query.all()
            if s.score is not None]
    submissions = LasakAssignmentSubmission.query.all()
    by_status = {}
    for submission in submissions:
        by_status[submission.status] = \
            by_status.get(submission.status, 0) + 1
    usage_rows = LasakTutorUsage.query.all()
    by_source = {}
    for row in usage_rows:
        by_source[row.source] = by_source.get(row.source, 0) + 1
    modules = []
    for module in LasakModule.query.order_by(
            LasakModule.number).all():
        completed = LasakModuleProgress.query.filter_by(
            module_id=module.id, state='completed').count()
        in_progress = LasakModuleProgress.query.filter_by(
            module_id=module.id, state='in_progress').count()
        modules.append({
            'moduleId': module.id, 'code': module.code,
            'number': module.number, 'title': module.title,
            'completedStudents': completed,
            'inProgressStudents': in_progress,
        })
    return jsonify({
        'simulated': False,
        'students': Student.query.count(),
        'enrolments': LasakEnrolment.query.count(),
        'activityAttempts': {
            'total': len(attempts),
            'passed': sum(1 for a in attempts if a.passed),
            'averageScore': round(
                sum(a.score_percent for a in attempts) / len(attempts),
                1) if attempts else None,
        },
        'simulations': {
            'total': LasakSimulationAttempt.query.count(),
            'scored': len(sims),
            'averageScore': round(
                sum(s.score for s in sims) / len(sims), 1)
            if sims else None,
            'mastery': sum(1 for s in sims if s.mastery),
        },
        'submissionsByStatus': by_status,
        'xpAwardedTotal': int(db.session.query(
            func.coalesce(func.sum(LasakXpTransaction.amount), 0)
        ).scalar() or 0),
        'tutorUsageBySource': by_source,
        'tutorTokensEstimated': sum(
            r.tokens_estimated or 0 for r in usage_rows),
        'modules': modules,
    })


@lasak_increment4_bp.route('/admin/audit-log', methods=['GET'])
def admin_audit_log():
    _admin, err = _admin_or_error()
    if err:
        return err
    try:
        limit = min(200, max(1, int(request.args.get('limit', 50))))
    except ValueError:
        return _error('Invalid limit', 400)
    query = LasakAuditLog.query
    action = (request.args.get('action') or '').strip()
    if action:
        query = query.filter(LasakAuditLog.action == action)
    rows = (query.order_by(LasakAuditLog.id.desc())
            .limit(limit).all())
    out = []
    for row in rows:
        actor = Admin.query.get(row.actor_id) if row.actor_id else None
        out.append({
            'id': row.id, 'actorId': row.actor_id,
            'actorName': (actor.name or actor.username)
            if actor else None,
            'actorRole': row.actor_role, 'action': row.action,
            'entityType': row.entity_type, 'entityId': row.entity_id,
            'details': row.details or {},
            'createdAt': _iso(row.created_at),
        })
    return jsonify({'simulated': False, 'auditLog': out,
                    'entries': out})


# ------------------------------------------- staff submission file access
_SAFE_FILE_SEGMENT = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]*$')


def _submission_file_path(submission):
    """Resolve a submission's stored file safely, or None.

    Stored paths look like ``lasak/<student_id>/<uuid>.<ext>`` (see
    lasak_activities submit handler, which writes under
    LASAK_UPLOAD_DIR/<student_id>/). Anything else — absolute paths,
    ``..`` segments, unexpected shapes — is rejected outright, and
    the resolved candidate must stay inside the upload root.
    """
    stored = (submission.file_path or '').replace('\\', '/')
    parts = [p for p in stored.split('/') if p not in ('', '.')]
    if len(parts) != 3 or parts[0] != 'lasak' \
            or not parts[1].isdigit() \
            or int(parts[1]) != submission.student_id \
            or not _SAFE_FILE_SEGMENT.match(parts[2]) \
            or '..' in parts:
        return None
    upload_root = current_app.config.get('LASAK_UPLOAD_DIR') or \
        os.path.join(os.path.dirname(os.path.dirname(
            os.path.abspath(__file__))), 'uploads', 'lasak')
    upload_root = os.path.abspath(upload_root)
    # Writer semantics first (root/<student>/<file>), then the
    # literal stored relative path under the root or its parent, for
    # deployments that configured the root differently.
    candidates = [
        os.path.join(upload_root, parts[1], parts[2]),
        os.path.join(upload_root, *parts),
        os.path.join(os.path.dirname(upload_root), *parts),
    ]
    allowed_roots = [upload_root, os.path.dirname(upload_root)]
    for candidate in candidates:
        resolved = os.path.abspath(candidate)
        if not any(os.path.commonpath([resolved, root]) == root
                   for root in allowed_roots):
            continue
        if os.path.isfile(resolved):
            return resolved
    return None


def _download_submission_file(submission_id):
    admin, is_platform, err = _staff_or_error()
    if err:
        return err
    submission = LasakAssignmentSubmission.query.get(submission_id)
    if not submission:
        return _error('Submission not found', 404)
    if not _can_access_student(admin, is_platform,
                               submission.student_id):
        return _error('Student is not assigned to you', 403)
    if not submission.file_path:
        return _error('This submission has no file', 404)
    resolved = _submission_file_path(submission)
    if resolved is None:
        return _error('Submission file not found', 404)
    download_name = os.path.basename(submission.file_name or '') \
        or os.path.basename(resolved)
    mimetype = mimetypes.guess_type(download_name)[0] \
        or 'application/octet-stream'
    return send_file(resolved, mimetype=mimetype,
                     as_attachment=True,
                     download_name=download_name)


@lasak_increment4_bp.route('/staff/submissions/<int:submission_id>/file',
                           methods=['GET'])
def staff_submission_file(submission_id):
    return _download_submission_file(submission_id)


@lasak_increment4_bp.route('/admin/submissions/<int:submission_id>/file',
                           methods=['GET'])
def admin_submission_file(submission_id):
    # Platform-admin alias; _staff_or_error + assignment check mean
    # staff tokens still only reach their assigned students here.
    return _download_submission_file(submission_id)


# --------------------------------- audited curriculum edits (Increment 4)
# These PATCH handlers supersede the Increment 2 ones in
# routes/lasak.py (app.py registers this blueprint first) so module/
# topic edits are audit-logged and xp_reward is editable. Response
# shapes are backwards compatible supersets of the originals.
@lasak_increment4_bp.route('/admin/modules/<int:module_id>',
                           methods=['PATCH'])
def admin_update_module_audited(module_id):
    admin, err = _admin_or_error()
    if err:
        return err
    module = LasakModule.query.get(module_id)
    if not module:
        return _error('Module not found', 404)
    data = request.get_json(silent=True) or {}
    changed = {}
    for field in ('title', 'subtitle', 'description'):
        if field in data:
            if data[field] is not None and \
                    not isinstance(data[field], str):
                return _error(f'{field} must be text', 400)
            setattr(module, field, data[field])
            changed[field] = data[field]
    if 'status' in data:
        if data['status'] not in ('draft', 'published'):
            return _error('status must be draft or published', 400)
        module.status = data['status']
        changed['status'] = data['status']
    if 'content_status' in data:
        if data['content_status'] not in ('draft', 'verified'):
            return _error('content_status must be draft or verified',
                          400)
        module.content_status = data['content_status']
        changed['content_status'] = data['content_status']
    xp_value = data.get('xp_reward', data.get('xpReward'))
    if xp_value is not None:
        try:
            xp_value = int(xp_value)
        except (TypeError, ValueError):
            return _error('xp_reward must be an integer >= 0', 400)
        if xp_value < 0:
            return _error('xp_reward must be an integer >= 0', 400)
        module.xp_reward = xp_value
        changed['xp_reward'] = xp_value
    if 'is_boss' in data:
        module.is_boss = bool(data['is_boss'])
        changed['is_boss'] = module.is_boss
    passing = data.get('passing_score', data.get('passingScore'))
    if passing is not None:
        try:
            passing = int(passing)
        except (TypeError, ValueError):
            return _error('passing_score must be an integer 0-100',
                          400)
        if not 0 <= passing <= 100:
            return _error('passing_score must be an integer 0-100',
                          400)
        module.passing_score = passing
        changed['passing_score'] = passing
    module.updated_at = datetime.utcnow()
    if changed:
        audit(admin.id if admin else current_user_id(),
              current_role(), 'module.update', 'lasak_module',
              module.id, {'changed': changed})
    db.session.commit()
    return jsonify({'id': module.id, 'title': module.title,
                    'status': module.status,
                    'passingScore': module.passing_score,
                    'xpReward': module.xp_reward,
                    'contentStatus': module.content_status})


@lasak_increment4_bp.route('/admin/topics/<int:topic_id>',
                           methods=['PATCH'])
def admin_update_topic_audited(topic_id):
    admin, err = _admin_or_error()
    if err:
        return err
    topic = LasakTopic.query.get(topic_id)
    if not topic:
        return _error('Topic not found', 404)
    data = request.get_json(silent=True) or {}
    changed = {}
    for field in ('title', 'description'):
        if field in data:
            if data[field] is not None and \
                    not isinstance(data[field], str):
                return _error(f'{field} must be text', 400)
            setattr(topic, field, data[field])
            changed[field] = data[field]
    if 'status' in data:
        if data['status'] not in ('draft', 'published'):
            return _error('status must be draft or published', 400)
        topic.status = data['status']
        changed['status'] = data['status']
    if 'content_status' in data:
        if data['content_status'] not in ('draft', 'verified'):
            return _error('content_status must be draft or verified',
                          400)
        topic.content_status = data['content_status']
        changed['content_status'] = data['content_status']
    if 'objectives' in data:
        if not isinstance(data['objectives'], list):
            return _error('objectives must be an array', 400)
        topic.objectives = data['objectives']
        changed['objectives'] = data['objectives']
    xp_value = data.get('xp_reward', data.get('xpReward'))
    if xp_value is not None:
        try:
            xp_value = int(xp_value)
        except (TypeError, ValueError):
            return _error('xp_reward must be an integer >= 0', 400)
        if xp_value < 0:
            return _error('xp_reward must be an integer >= 0', 400)
        topic.xp_reward = xp_value
        changed['xp_reward'] = xp_value
    minutes = data.get('estimated_minutes',
                       data.get('estimatedMinutes'))
    if minutes is not None:
        try:
            minutes = int(minutes)
        except (TypeError, ValueError):
            return _error('estimated_minutes must be an integer > 0',
                          400)
        if minutes <= 0:
            return _error('estimated_minutes must be an integer > 0',
                          400)
        topic.estimated_minutes = minutes
        changed['estimated_minutes'] = minutes
    topic.updated_at = datetime.utcnow()
    if changed:
        audit(admin.id if admin else current_user_id(),
              current_role(), 'topic.update', 'lasak_topic',
              topic.id, {'changed': changed})
    db.session.commit()
    return jsonify({'id': topic.id, 'title': topic.title,
                    'status': topic.status,
                    'xpReward': topic.xp_reward,
                    'contentStatus': topic.content_status})
