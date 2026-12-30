"""LASAK workflow builder: graph validation + simulated execution.

Simulation only. Running a workflow NEVER calls an external service,
sends anything, or executes student-supplied code: each node produces
a labelled simulated output string. Approval nodes pause the run
(``awaiting_approval``) until the owner resumes with an explicit
approve/reject decision, which is the human-in-the-loop lesson of
Modules 12-14.

Graph shape:
    {nodes: [{id, type, label, config, x, y}],
     edges: [{id, source, target, label?}]}
Node types: trigger | input | ai | conditional | action | approval |
output. An ``action`` node is treated as external (needs an approval
ancestor) unless ``config.external`` is explicitly False.
"""
from datetime import datetime

NODE_TYPES = ('trigger', 'input', 'ai', 'conditional', 'action',
              'approval', 'output')
MAX_NODES = 100
MAX_EDGES = 300

SIMULATED_LABEL = ('Simulated run — no external tools were called and '
                   'nothing was sent or published.')


def normalise_graph(graph):
    """Coerce client input into the stored graph shape, or return
    (None, error). Unknown extra keys on nodes/edges are dropped so
    stored graphs stay predictable for the frontend renderer."""
    if graph is None:
        graph = {}
    if not isinstance(graph, dict):
        return None, 'graph must be an object with nodes and edges'
    raw_nodes = graph.get('nodes') or []
    raw_edges = graph.get('edges') or []
    if not isinstance(raw_nodes, list) or not isinstance(raw_edges, list):
        return None, 'graph.nodes and graph.edges must be arrays'
    if len(raw_nodes) > MAX_NODES:
        return None, f'graph has too many nodes (max {MAX_NODES})'
    if len(raw_edges) > MAX_EDGES:
        return None, f'graph has too many edges (max {MAX_EDGES})'
    nodes = []
    for raw in raw_nodes:
        if not isinstance(raw, dict):
            return None, 'each node must be an object'
        node_id = raw.get('id')
        if not isinstance(node_id, (str, int)) or str(node_id) == '':
            return None, 'each node needs a non-empty id'
        config = raw.get('config') or {}
        if not isinstance(config, dict):
            return None, 'node config must be an object'
        nodes.append({
            'id': str(node_id),
            'type': str(raw.get('type') or ''),
            'label': str(raw.get('label') or '')[:200],
            'config': config,
            'x': raw.get('x') if isinstance(raw.get('x'), (int, float))
                 else 0,
            'y': raw.get('y') if isinstance(raw.get('y'), (int, float))
                 else 0,
        })
    edges = []
    for i, raw in enumerate(raw_edges):
        if not isinstance(raw, dict):
            return None, 'each edge must be an object'
        edge = {
            'id': str(raw.get('id') or f'e{i + 1}'),
            'source': str(raw.get('source') or ''),
            'target': str(raw.get('target') or ''),
        }
        if raw.get('label'):
            edge['label'] = str(raw['label'])[:120]
        edges.append(edge)
    return {'nodes': nodes, 'edges': edges}, None


def _adjacency(graph):
    """(nodes_by_id, children, parents) using only edges whose both
    endpoints exist; invalid edges are reported by validate_graph."""
    nodes = {n['id']: n for n in graph.get('nodes') or []}
    children = {nid: [] for nid in nodes}
    parents = {nid: [] for nid in nodes}
    for edge in graph.get('edges') or []:
        src, dst = edge.get('source'), edge.get('target')
        if src in nodes and dst in nodes:
            children[src].append(dst)
            parents[dst].append(src)
    return nodes, children, parents


def _ancestors(node_id, parents):
    seen, stack = set(), list(parents.get(node_id) or [])
    while stack:
        current = stack.pop()
        if current in seen:
            continue
        seen.add(current)
        stack.extend(parents.get(current) or [])
    return seen


def topological_order(graph):
    """Kahn's algorithm, stable by node declaration order.
    Returns (order, cyclic_node_ids)."""
    nodes, children, parents = _adjacency(graph)
    declared = [n['id'] for n in graph.get('nodes') or []]
    indegree = {nid: len(parents[nid]) for nid in nodes}
    order, queue = [], [nid for nid in declared if indegree[nid] == 0]
    while queue:
        current = queue.pop(0)
        order.append(current)
        for child in children[current]:
            indegree[child] -= 1
            if indegree[child] == 0:
                queue.append(child)
    cyclic = [nid for nid in declared if nid not in set(order)]
    return order, cyclic


def _is_external_action(node):
    if node.get('type') != 'action':
        return False
    config = node.get('config') or {}
    # External by default: an action that does something in the world
    # needs human approval first unless the designer explicitly marks
    # it internal (config.external = false).
    return config.get('external') is not False


def validate_graph(graph):
    """Return {'valid': bool, 'errors': [...], 'warnings': [...]}.
    Errors block simulation; warnings (no output node, disconnected
    nodes) are teaching feedback but still runnable."""
    errors, warnings = [], []
    nodes_list = graph.get('nodes') or []
    edges = graph.get('edges') or []
    if not nodes_list:
        return {'valid': False,
                'errors': ['Workflow has no nodes yet.'],
                'warnings': []}
    ids = [n['id'] for n in nodes_list]
    seen, duplicates = set(), set()
    for nid in ids:
        if nid in seen:
            duplicates.add(nid)
        seen.add(nid)
    if duplicates:
        errors.append('Duplicate node id(s): '
                      + ', '.join(sorted(duplicates)))
    for node in nodes_list:
        if node.get('type') not in NODE_TYPES:
            errors.append(
                f"Node '{node.get('label') or node['id']}' has unknown "
                f"type '{node.get('type')}'. Allowed: "
                + ', '.join(NODE_TYPES))
    nodes, children, parents = _adjacency(graph)
    for edge in edges:
        if edge.get('source') not in nodes or \
                edge.get('target') not in nodes:
            errors.append(
                f"Edge '{edge.get('id')}' points to a node that does "
                'not exist.')
        elif edge['source'] == edge['target']:
            errors.append(
                f"Node '{nodes[edge['source']].get('label') or edge['source']}' "
                'connects to itself (cycle).')
    triggers = [n for n in nodes_list if n.get('type') == 'trigger']
    if not triggers:
        errors.append('Workflow needs at least one trigger node to '
                      'start from.')
    if not any(n.get('type') == 'output' for n in nodes_list):
        warnings.append('No output node: add one so the workflow '
                        'produces a visible result.')
    _, cyclic = topological_order(graph)
    if cyclic:
        labels = [nodes[nid].get('label') or nid for nid in cyclic
                  if nid in nodes]
        errors.append('Cycle detected involving: ' + ', '.join(labels)
                      + '. Workflows must flow in one direction.')
    # Reachability from any trigger (disconnected = flagged).
    reachable, stack = set(), [t['id'] for t in triggers]
    while stack:
        current = stack.pop()
        if current in reachable:
            continue
        reachable.add(current)
        stack.extend(children.get(current) or [])
    disconnected = [n for n in nodes_list if n['id'] not in reachable]
    if triggers and disconnected:
        warnings.append(
            'Disconnected node(s) not reachable from a trigger: '
            + ', '.join(n.get('label') or n['id']
                        for n in disconnected))
    # Human approval must precede external actions.
    for node in nodes_list:
        if _is_external_action(node):
            ancestors = _ancestors(node['id'], parents)
            if not any(nodes[a].get('type') == 'approval'
                       for a in ancestors if a in nodes):
                errors.append(
                    f"External action '{node.get('label') or node['id']}' "
                    'needs a human approval node before it. Add an '
                    'approval step upstream, or mark the action '
                    'internal (config.external = false).')
    return {'valid': not errors, 'errors': errors,
            'warnings': warnings}


def _simulated_output(node):
    label = node.get('label') or node['id']
    config = node.get('config') or {}
    detail = str(config.get('description') or config.get('prompt')
                 or config.get('action') or '').strip()
    suffix = f' ({detail[:160]})' if detail else ''
    templates = {
        'trigger': f"[simulated] Trigger '{label}' fired{suffix}.",
        'input': f"[simulated] Input '{label}' collected sample "
                 f'data{suffix}.',
        'ai': f"[simulated] AI step '{label}' drafted a result from "
              f'the previous step{suffix}. No AI model was called.',
        'conditional': f"[simulated] Condition '{label}' checked; "
                       f'took the matching branch{suffix}.',
        'action': f"[simulated] Action '{label}' would run here"
                  f'{suffix}. Nothing was sent or changed outside '
                  'this simulation.',
        'approval': f"[simulated] Human approval '{label}' approved"
                    f'{suffix}.',
        'output': f"[simulated] Output '{label}' produced the final "
                  f'result{suffix}.',
    }
    return templates.get(node.get('type'),
                         f"[simulated] Step '{label}' completed.")


def execute_run(run, approved=None):
    """Advance a LasakWorkflowRun (mutates it; caller commits).

    Fresh run (approved=None): execute from the start until an
    approval node (pause: status awaiting_approval, the approval step
    itself is logged as 'awaiting') or the end (completed).
    Resume (approved=True): mark the awaiting approval step approved
    and continue with pending nodes (pausing again at any later
    approval). Resume (approved=False): mark it rejected, stop —
    downstream/external steps never run.
    Assumes the graph already validated.
    """
    graph = run.graph_snapshot or {}
    nodes = {n['id']: n for n in graph.get('nodes') or []}
    steps = list(run.steps or [])

    if approved is False:
        for step in steps:
            if step.get('status') == 'awaiting_approval':
                step['status'] = 'rejected'
                step['output'] = ('[simulated] Human reviewer '
                                  'rejected this step; the workflow '
                                  'stopped before any external '
                                  'action ran.')
        run.steps = steps
        run.pending_node_ids = []
        run.awaiting_node_id = None
        run.status = 'rejected'
        run.completed_at = datetime.utcnow()
        return run

    if approved is True:
        for step in steps:
            if step.get('status') == 'awaiting_approval':
                step['status'] = 'completed'
                node = nodes.get(step.get('nodeId')) or {}
                step['output'] = _simulated_output(node)
        remaining = list(run.pending_node_ids or [])
    else:
        order, _ = topological_order(graph)
        remaining = order

    run.awaiting_node_id = None
    while remaining:
        node_id = remaining.pop(0)
        node = nodes.get(node_id)
        if node is None:
            continue
        if node.get('type') == 'approval':
            steps.append({
                'nodeId': node_id, 'type': 'approval',
                'label': node.get('label') or node_id,
                'status': 'awaiting_approval',
                'output': '[simulated] Waiting for a human to '
                          'approve before continuing.',
            })
            run.steps = steps
            run.pending_node_ids = remaining
            run.awaiting_node_id = node_id
            run.status = 'awaiting_approval'
            return run
        steps.append({
            'nodeId': node_id, 'type': node.get('type'),
            'label': node.get('label') or node_id,
            'status': 'completed',
            'output': _simulated_output(node),
        })
    run.steps = steps
    run.pending_node_ids = []
    run.status = 'completed'
    run.completed_at = datetime.utcnow()
    return run


# ------------------------------------------------------------ seed data
def _node(nid, ntype, label, x, y, config=None):
    return {'id': nid, 'type': ntype, 'label': label,
            'config': config or {}, 'x': x, 'y': y}


def _edge(eid, source, target, label=None):
    edge = {'id': eid, 'source': source, 'target': target}
    if label:
        edge['label'] = label
    return edge


EXAMPLE_WORKFLOWS = [
    {
        'seed_key': 'workflow:weekly-report-agent',
        'title': 'Weekly Marketing Report Agent (example)',
        'description': 'Collect channel numbers, draft a summary '
                       'with AI, get human approval, then share. '
                       'Simulated example — copy it to make it yours.',
        'graph': {
            'nodes': [
                _node('n1', 'trigger', 'Every Monday 9am', 40, 120,
                      {'description': 'weekly schedule'}),
                _node('n2', 'input', 'Collect channel metrics', 240,
                      120),
                _node('n3', 'ai', 'Draft report summary', 440, 120,
                      {'prompt': 'Summarise wins, losses and next '
                                 'actions in plain language.'}),
                _node('n4', 'approval', 'Trainer approves report',
                      640, 120),
                _node('n5', 'action', 'Share report with team', 840,
                      120, {'external': True,
                            'action': 'post to team channel'}),
                _node('n6', 'output', 'Report shared', 1040, 120),
            ],
            'edges': [_edge('e1', 'n1', 'n2'), _edge('e2', 'n2', 'n3'),
                      _edge('e3', 'n3', 'n4'), _edge('e4', 'n4', 'n5'),
                      _edge('e5', 'n5', 'n6')],
        },
    },
    {
        'seed_key': 'workflow:lead-follow-up',
        'title': 'Lead Follow-Up With Approval (example)',
        'description': 'A new lead arrives, AI drafts a reply, a '
                       'human approves it before anything is sent. '
                       'Simulated example.',
        'graph': {
            'nodes': [
                _node('n1', 'trigger', 'New lead form submitted', 40,
                      120),
                _node('n2', 'conditional', 'Lead score >= 60?', 240,
                      120),
                _node('n3', 'ai', 'Draft personalised reply', 440, 60),
                _node('n4', 'approval', 'Human approves reply', 640,
                      60),
                _node('n5', 'action', 'Send reply email', 840, 60,
                      {'external': True}),
                _node('n6', 'output', 'Lead contacted', 1040, 120),
                _node('n7', 'action', 'Add to nurture list', 440, 220,
                      {'external': False,
                       'description': 'internal list update'}),
            ],
            'edges': [_edge('e1', 'n1', 'n2'),
                      _edge('e2', 'n2', 'n3', 'yes'),
                      _edge('e3', 'n2', 'n7', 'no'),
                      _edge('e4', 'n3', 'n4'), _edge('e5', 'n4', 'n5'),
                      _edge('e6', 'n5', 'n6'), _edge('e7', 'n7', 'n6')],
        },
    },
    {
        'seed_key': 'workflow:content-idea-check',
        'title': 'Content Idea Fact-Check (example)',
        'description': 'Draft a post, fact-check its claims, '
                       'approve, then publish. Simulated example.',
        'graph': {
            'nodes': [
                _node('n1', 'trigger', 'New content idea', 40, 120),
                _node('n2', 'ai', 'Draft post + list claims', 240,
                      120),
                _node('n3', 'ai', 'Fact-check each claim', 440, 120,
                      {'prompt': 'Flag any claim without a source.'}),
                _node('n4', 'approval', 'Editor approves post', 640,
                      120),
                _node('n5', 'action', 'Publish post', 840, 120,
                      {'external': True}),
                _node('n6', 'output', 'Post live (simulated)', 1040,
                      120),
            ],
            'edges': [_edge('e1', 'n1', 'n2'), _edge('e2', 'n2', 'n3'),
                      _edge('e3', 'n3', 'n4'), _edge('e4', 'n4', 'n5'),
                      _edge('e5', 'n5', 'n6')],
        },
    },
]


def seed_example_workflows():
    """Idempotent system examples (owner null, is_seed). Caller
    commits. Returns count of example workflows present."""
    from lasak_increment4_models import LasakWorkflow
    from models import db
    for example in EXAMPLE_WORKFLOWS:
        if not LasakWorkflow.query.filter_by(
                seed_key=example['seed_key']).first():
            db.session.add(LasakWorkflow(
                owner_student_id=None, title=example['title'],
                description=example['description'],
                graph=example['graph'], status='published',
                is_seed=True, seed_key=example['seed_key']))
    db.session.flush()
    return LasakWorkflow.query.filter_by(is_seed=True).count()
