"""Increment 7 original draft content registry.

Each group module exports:
  TOPICS = {(module_number, exact_topic_title): {
      'objectives': [str, ...],            # >=3
      'concept': str,                      # 2-3 short paragraphs
      'definitions': [(term, meaning)],    # >=3
      'key_points': [str, ...],            # >=4
      'example': str,                      # worked, numbers where apt
      'mistakes': [str, ...],              # >=3
      'takeaways': [str, ...],             # >=3
      'case_study': str,                   # Explore: fictional business
      'practice': [question, ...],         # >=4, mixed types
      'challenge': [question, ...],        # >=5, mixed, harder
  }}
  ASSIGNMENTS = {module_number: {
      'title': str, 'instructions': str,
      'rubric': [{'criterion': str, 'points': int,
                  'description': str}, ...],  # points sum to 100
  }}

All content is original writing, draft status, trainer verification
pending. Topic titles must match lasak_seed_data.PHASES exactly.
"""
import importlib

_GROUP_MODULES = (
    'modules_01_03', 'modules_04_06', 'modules_07_09',
    'modules_10_13', 'modules_14_18',
)


def load_content():
    topics, assignments = {}, {}
    for name in _GROUP_MODULES:
        try:
            mod = importlib.import_module(f'lasak_content.{name}')
        except ModuleNotFoundError:
            continue
        for key, value in getattr(mod, 'TOPICS', {}).items():
            if key in topics:
                raise ValueError(f'duplicate content topic {key}')
            topics[key] = value
        for key, value in getattr(mod, 'ASSIGNMENTS', {}).items():
            if key in assignments:
                raise ValueError(f'duplicate assignment module {key}')
            assignments[key] = value
    return topics, assignments
