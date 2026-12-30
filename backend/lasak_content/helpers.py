"""Compact constructors for Increment 7 original draft content.

Question dicts match lasak_activity_models shapes. ``difficulty`` is
easy|medium|hard; ``skill`` is a lasak skill code.
"""
IDS = 'abcdefgh'


def mcq(prompt, options, correct_index, explanation, skill,
        difficulty='medium', points=10, scenario=False):
    return {
        'type': 'scenario' if scenario else 'mcq',
        'prompt': prompt,
        'options': [{'id': IDS[i], 'label': o}
                    for i, o in enumerate(options)],
        'correct': IDS[correct_index],
        'explanation': explanation,
        'skill_code': skill,
        'difficulty': difficulty,
        'points': points,
    }


def scenario(prompt, options, correct_index, explanation, skill,
             difficulty='medium', points=10):
    return mcq(prompt, options, correct_index, explanation, skill,
               difficulty, points, scenario=True)


def matching(prompt, pairs, explanation, skill, difficulty='easy',
             points=10):
    """pairs: [(left_label, right_label), ...]"""
    left, right, correct = [], [], {}
    for i, (l, r) in enumerate(pairs):
        left.append({'id': f'l{i}', 'label': l})
        right.append({'id': f'r{i}', 'label': r})
        correct[f'l{i}'] = f'r{i}'
    # Rotate right column so order is not the answer order.
    if len(right) > 1:
        right = right[1:] + right[:1]
    return {'type': 'matching', 'prompt': prompt,
            'options': {'left': left, 'right': right},
            'correct': correct, 'explanation': explanation,
            'skill_code': skill, 'difficulty': difficulty,
            'points': points}


def ordering(prompt, steps, explanation, skill, difficulty='medium',
             points=10):
    """steps: labels in correct order."""
    opts = [{'id': f's{i}', 'label': s} for i, s in enumerate(steps)]
    return {'type': 'ordering', 'prompt': prompt, 'options': opts,
            'correct': [o['id'] for o in opts],
            'explanation': explanation, 'skill_code': skill,
            'difficulty': difficulty, 'points': points}
