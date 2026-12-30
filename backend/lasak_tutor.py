"""LASAK AI tutor engine (Increment 4).

Honesty rules:
- A reply is labelled ``source='ai'`` only when the configured
  provider (Groq, server-side ``GROQ_API_KEY``) actually answered.
- With no key / provider failure, a lesson-grounded canned reply is
  returned as ``source='demo_lesson'`` and clearly labelled as not
  AI; with no lesson context either, ``source='unavailable'``.
- Direct assessment-answer requests are refused by a deterministic
  guardrail (``source='guardrail'``) BEFORE any provider call, and
  never consume quota. The tutor hints and teaches the concept; it
  does not hand over challenge/boss answers.

``call_provider`` is the single mockable provider seam for tests.
"""
import os
import re

MODES = ('standard', 'simple', 'tamil')
DEFAULT_DAILY_LIMIT = 20
PROVIDER_NAME = 'groq'
DEFAULT_MODEL = 'openai/gpt-oss-120b'

GUARDRAIL_REPLY = (
    "I can't give you the direct answer to an assessment question — "
    'that would skip the learning the challenge is checking. '
    "Here's how I can help instead: tell me which concept the "
    'question is testing, or share your reasoning so far, and I '
    'will give you a hint and walk through the idea step by step '
    'so you can choose the answer yourself.')

UNAVAILABLE_REPLY = (
    'The AI tutor is not available right now (no AI provider is '
    'configured on this server, or it could not be reached). '
    'Please re-read the lesson for this topic and try the practice '
    'activity — your trainer can also help with this concept.')

# Direct-answer request patterns. Deliberately narrow: "explain why
# option B is wrong" (after submitting, via attempt evidence) is
# legitimate tutoring; "give me the answer / which option is correct"
# is not.
_GUARDRAIL_PATTERNS = [
    r'\bgive (me )?(the )?(correct |right )?answer\b',
    r'\btell me (the )?(correct |right )?answer\b',
    r'\bwhat(’|\')?s the (correct |right )?answer\b',
    r'\bwhat is the (correct |right )?answer\b',
    r'\bwhich (option|choice|one) is (the )?(correct|right)\b',
    r'\bcorrect option\b',
    r'\banswer (for|to) (this|the|that) (question|challenge|quiz|boss)\b',
    r'\banswers? (for|to) (the )?(challenge|quiz|boss|test|exam)\b',
    r'\bsolve (this|the) (challenge|quiz|boss|question) for me\b',
    r'\bjust (give|tell) me the answer\b',
    r'\banswer key\b',
]
_GUARDRAIL_RE = re.compile('|'.join(_GUARDRAIL_PATTERNS), re.IGNORECASE)


def is_answer_request(message):
    """True when the student is asking for a direct assessment
    answer rather than an explanation/hint."""
    if not message:
        return False
    return bool(_GUARDRAIL_RE.search(message))


def provider_configured():
    return bool((os.environ.get('GROQ_API_KEY') or '').strip())


def provider_model():
    return (os.environ.get('LASAK_TUTOR_MODEL')
            or os.environ.get('CHAT_TUTOR_MODEL')
            or DEFAULT_MODEL)


def daily_limit():
    """Env default; an admin ``tutor_daily_limit`` setting overrides
    it (checked by the route, which has DB access)."""
    try:
        value = int(os.environ.get('LASAK_TUTOR_DAILY_LIMIT')
                    or DEFAULT_DAILY_LIMIT)
    except (TypeError, ValueError):
        return DEFAULT_DAILY_LIMIT
    return max(0, value)


def estimate_tokens(*texts):
    """Rough chars/4 estimate, used when the provider does not
    report usage. Labelled 'estimated' everywhere it surfaces."""
    total_chars = sum(len(t or '') for t in texts)
    return max(1, total_chars // 4)


def call_provider(messages, model=None, timeout=30):
    """Single mockable provider seam.

    Returns {'text': str, 'model': str, 'tokens': int|None}.
    Raises RuntimeError when no key is configured or the provider
    fails/returns empty — callers fall back honestly, never fake AI.
    Uses the existing Groq SDK plumbing (same as chat_tutor.py).
    """
    api_key = (os.environ.get('GROQ_API_KEY') or '').strip()
    if not api_key:
        raise RuntimeError('GROQ_API_KEY is not configured')
    model = model or provider_model()
    from groq import Groq
    client = Groq(api_key=api_key, timeout=timeout)
    response = client.chat.completions.create(
        model=model, messages=messages, temperature=0.4,
        max_tokens=1200)
    text = ''
    if response.choices:
        text = (response.choices[0].message.content or '').strip()
    if not text:
        raise RuntimeError('Provider returned an empty reply')
    tokens = None
    usage = getattr(response, 'usage', None)
    if usage is not None:
        tokens = getattr(usage, 'total_tokens', None)
    return {'text': text, 'model': model, 'tokens': tokens}


_MODE_INSTRUCTIONS = {
    'standard': 'Explain clearly for a beginner marketing student, '
                'with one short practical example.',
    'simple': 'Use very simple English: short sentences, everyday '
              'words, one small real-life example. Avoid jargon; '
              'when a technical term is unavoidable, explain it in '
              'plain words first.',
    'tamil': 'Reply in Tamil (Tamil script). Keep marketing terms '
             'like SEO, Google Ads and CTR in English where that is '
             'how students will see them in the tools, and explain '
             'each term simply in Tamil the first time you use it.',
}


def build_messages(message, mode='standard', module=None, topic=None,
                   lessons=None, attempt_evidence=None, history=None):
    """Ground the provider prompt in real curriculum content and,
    when supplied, the student's own submitted attempt evidence."""
    system = [
        'You are the LASAK EDU tutor for a gamified Digital '
        'Marketing with AI Agents course. Teach concepts; never '
        'give direct answers to challenge, boss or assessment '
        'questions — give a hint and explain the underlying idea '
        'instead so the student can answer themselves.',
        _MODE_INSTRUCTIONS.get(mode, _MODE_INSTRUCTIONS['standard']),
        'Ground your explanation in the lesson content below when '
        'it is provided. If the lesson does not cover something, '
        'say so instead of inventing course facts. Simulated '
        'examples must be labelled simulated.',
    ]
    context = []
    if module is not None:
        context.append(f'Module {module.code}: {module.title}')
        if module.description:
            context.append(module.description)
    if topic is not None:
        context.append(f'Topic: {topic.title}')
        if topic.description:
            context.append(topic.description)
        if topic.objectives:
            context.append('Learning objectives: '
                           + '; '.join(str(o)
                                       for o in topic.objectives))
    if attempt_evidence:
        # Before lesson text so truncation can never drop the
        # student's own evidence from the prompt.
        context.append(
            'The student already submitted this attempt and scored '
            f"{attempt_evidence['scorePercent']}%. Explain the "
            'concepts behind the questions they got wrong, using '
            'the explanations below. Do not simply restate answer '
            'keys; teach why the correct idea works.\n'
            + attempt_evidence['summary'][:2500])
    for lesson in lessons or []:
        parts = [f'Lesson ({lesson.kind}): {lesson.title}']
        if lesson.concept:
            parts.append(lesson.concept)
        if lesson.key_points:
            parts.append('Key points: ' + '; '.join(
                str(p) for p in lesson.key_points))
        if lesson.example:
            parts.append(f'Example: {lesson.example}')
        if lesson.body_md:
            parts.append(lesson.body_md[:1500])
        context.append('\n'.join(parts))
    if context:
        system.append('LESSON CONTEXT:\n' + '\n\n'.join(context)[:6000])
    messages = [{'role': 'system', 'content': '\n\n'.join(system)}]
    for item in (history or [])[-10:]:
        role = 'assistant' if item.get('role') == 'assistant' \
            else 'user'
        messages.append({'role': role,
                         'content': str(item.get('body') or '')[:2000]})
    messages.append({'role': 'user', 'content': message})
    return messages


def demo_lesson_reply(module=None, topic=None, lessons=None,
                      attempt_evidence=None):
    """Canned, lesson-grounded fallback. Returns None when there is
    no lesson/attempt context to ground it in. Always labelled as
    not AI by the caller (source='demo_lesson')."""
    if attempt_evidence and attempt_evidence.get('summary'):
        return (
            'Demo tutor (not AI): the AI tutor is not configured on '
            'this server, so here is the feedback recorded for your '
            f"submitted attempt (score "
            f"{attempt_evidence['scorePercent']}%).\n\n"
            + attempt_evidence['summary']
            + '\n\nRe-read the lesson key points, then retry the '
              'practice activity to check your understanding.')
    usable = [lesson for lesson in (lessons or [])
              if lesson.concept or lesson.key_points or lesson.body_md]
    if topic is None and not usable:
        return None
    lines = ['Demo tutor (not AI): the AI tutor is not configured '
             'on this server, so this is a summary taken directly '
             'from your lesson content.']
    if module is not None:
        lines.append(f'\nModule {module.code}: {module.title}')
    if topic is not None:
        lines.append(f'Topic: {topic.title}')
        if topic.description:
            lines.append(topic.description)
    for lesson in usable[:2]:
        if lesson.concept:
            lines.append(f'\n{lesson.concept}')
        if lesson.key_points:
            lines.append('Key points:')
            lines.extend(f'- {point}' for point in lesson.key_points)
        if lesson.example:
            lines.append(f'Example: {lesson.example}')
    lines.append('\nTry the practice activity for this topic, and '
                 'ask your trainer if any key point is unclear.')
    return '\n'.join(lines)
