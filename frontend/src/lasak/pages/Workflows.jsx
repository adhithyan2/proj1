import React, { useEffect, useMemo, useRef, useState } from 'react';
import AppShell from '../components/AppShell';
import {
  Button, Chip, DataSourceBadge, EmptyState, Field, GlassCard, LoadingSkeleton,
  Notice, Select, StatusChip, TextInput,
} from '../components/primitives';
import {
  WORKFLOW_NODE_TYPES, createWorkflow, deleteWorkflow, getWorkflow,
  getWorkflowExamples, getWorkflowRuns, listWorkflows, normalizeWorkflowGraph,
  resumeWorkflowRun, simulateWorkflow, simulateWorkflowLocal, updateWorkflow,
  validateWorkflow, validateWorkflowLocal,
} from '../services/lasakApi';

// AI workflow builder. Simulated-only: simulations never perform external
// actions. Saves/deletes are real-API only and never faked in demo mode.
const NODE_W = 184;
const NODE_H = 64;
let uidCounter = 0;
const uid = (prefix) => `${prefix}-${Date.now()}-${uidCounter += 1}`;

const blankWorkflow = () => ({
  id: null,
  name: 'Untitled workflow',
  description: '',
  isExample: false,
  graph: {
    nodes: [
      { id: uid('node'), type: 'trigger', label: 'When this happens', config: {}, x: 24, y: 24 },
      { id: uid('node'), type: 'output', label: 'Save the result', config: {}, x: 320, y: 24 },
    ],
    edges: [],
  },
});
const typeMeta = (type) => WORKFLOW_NODE_TYPES.find((t) => t.key === type) || WORKFLOW_NODE_TYPES[4];

export default function Workflows() {
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState(null);
  const [workflows, setWorkflows] = useState([]);
  const [examples, setExamples] = useState([]);
  const [simulated, setSimulated] = useState(false);
  const [fallbackReason, setFallbackReason] = useState(null);
  const [editor, setEditor] = useState(null);
  const [selectedId, setSelectedId] = useState(null);
  const [connectFrom, setConnectFrom] = useState(null);
  const [validation, setValidation] = useState(null);
  const [run, setRun] = useState(null);
  const [runs, setRuns] = useState([]);
  const [notice, setNotice] = useState(null);
  const [busy, setBusy] = useState('');
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [edgeSource, setEdgeSource] = useState('');
  const [edgeTarget, setEdgeTarget] = useState('');
  const dragRef = useRef(null);

  const load = async () => {
    setLoading(true);
    setLoadError(null);
    try {
      const [list, exampleList] = await Promise.all([listWorkflows(), getWorkflowExamples()]);
      setWorkflows(list.workflows);
      setExamples(exampleList.examples);
      setSimulated(Boolean(list.simulated));
      setFallbackReason(list.fallbackReason);
      if (!editor && list.workflows[0]) {
        setEditor({ ...list.workflows[0], graph: normalizeWorkflowGraph(list.workflows[0].graph) });
        setSelectedId(list.workflows[0].graph.nodes[0]?.id || null);
        if (!list.simulated) {
          try { setRuns((await getWorkflowRuns(list.workflows[0].id)).runs); } catch { setRuns([]); }
        }
      }
    } catch (error) {
      setLoadError(error?.message || 'Could not load workflows.');
    } finally {
      setLoading(false);
    }
  };
  useEffect(() => { load(); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const graph = editor?.graph || { nodes: [], edges: [] };
  const selected = graph.nodes.find((n) => n.id === selectedId) || null;
  const nodeLabel = (id) => graph.nodes.find((n) => n.id === id)?.label || id;
  const waitingApproval = run && (run.status === 'waiting_approval'
    || run.log.some((entry) => entry.status === 'waiting_approval'));

  const setGraph = (next) => {
    setEditor((current) => (current ? { ...current, graph: normalizeWorkflowGraph(next) } : current));
    setValidation(null);
  };
  const patchNode = (nodeId, patch) => setGraph({
    ...graph,
    nodes: graph.nodes.map((n) => (n.id === nodeId
      ? { ...n, ...patch, config: patch.config ? { ...n.config, ...patch.config } : n.config }
      : n)),
  });

  const openWorkflow = async (workflow, { asCopy = false } = {}) => {
    setNotice(null);
    setRun(null);
    setRuns([]);
    setValidation(null);
    setConfirmDelete(false);
    let opened = workflow;
    if (!asCopy && !simulated && !String(workflow.id).startsWith('demo-')) {
      try {
        opened = (await getWorkflow(workflow.id)).workflow;
      } catch (error) {
        setNotice({ tone: 'error', message: `Could not refresh that workflow (${error?.message || 'error'}); showing the list copy.` });
      }
    }
    const next = asCopy
      ? { ...opened, id: null, isExample: false, name: `${opened.name.replace(/ \(example\)$/, '')} (my copy)` }
      : opened;
    setEditor({ ...next, graph: normalizeWorkflowGraph(next.graph) });
    setSelectedId(next.graph.nodes[0]?.id || null);
    if (asCopy) {
      setNotice({ tone: 'info', message: 'Example copied into the editor as an unsaved workflow. Edit it, then save.' });
    }
    if (!asCopy && next.id && !simulated) {
      try {
        setRuns((await getWorkflowRuns(next.id)).runs);
      } catch {
        setRuns([]);
      }
    }
  };

  const addNode = (type) => {
    const meta = typeMeta(type);
    const node = {
      id: uid('node'), type, label: meta.label, config: {},
      x: 24 + (graph.nodes.length % 4) * 220,
      y: 24 + Math.floor(graph.nodes.length / 4) * 120,
    };
    setGraph({ ...graph, nodes: [...graph.nodes, node] });
    setSelectedId(node.id);
  };
  const deleteNode = (nodeId) => {
    setGraph({
      nodes: graph.nodes.filter((n) => n.id !== nodeId),
      edges: graph.edges.filter((e) => e.source !== nodeId && e.target !== nodeId),
    });
    if (selectedId === nodeId) setSelectedId(null);
    if (connectFrom === nodeId) setConnectFrom(null);
  };
  const addEdge = (source, target) => {
    if (!source || !target) {
      setNotice({ tone: 'error', message: 'Choose both a source and a target node to connect.' });
      return false;
    }
    if (source === target) {
      setNotice({ tone: 'error', message: 'A node cannot connect to itself.' });
      return false;
    }
    if (graph.edges.some((e) => e.source === source && e.target === target)) {
      setNotice({ tone: 'info', message: 'Those nodes are already connected.' });
      return false;
    }
    setGraph({ ...graph, edges: [...graph.edges, { id: uid('edge'), source, target }] });
    setNotice({ tone: 'success', message: `Connected "${nodeLabel(source)}" to "${nodeLabel(target)}".` });
    return true;
  };
  const deleteEdge = (edgeId) => setGraph({ ...graph, edges: graph.edges.filter((e) => e.id !== edgeId) });

  const onNodeActivate = (node) => {
    if (connectFrom && connectFrom !== node.id) {
      if (addEdge(connectFrom, node.id)) setConnectFrom(null);
      setSelectedId(node.id);
      return;
    }
    setSelectedId(node.id);
  };

  const save = async () => {
    if (!editor || busy) return;
    if (!editor.name.trim()) {
      setNotice({ tone: 'error', message: 'Give the workflow a name before saving.' });
      return;
    }
    if (simulated) {
      setNotice({ tone: 'error', message: 'Demo preview: this workflow was NOT saved. Sign in with live data to save workflows.' });
      return;
    }
    setBusy('save');
    setNotice(null);
    try {
      const payload = { name: editor.name.trim(), description: editor.description, graph };
      const result = editor.id
        ? await updateWorkflow(editor.id, payload)
        : await createWorkflow(payload);
      const saved = { ...result.workflow, graph: normalizeWorkflowGraph(result.workflow.graph.nodes.length ? result.workflow.graph : graph) };
      setEditor(saved);
      setWorkflows((list) => {
        const rest = list.filter((w) => String(w.id) !== String(saved.id));
        return [saved, ...rest];
      });
      setNotice({ tone: 'success', message: `Workflow "${saved.name}" saved.` });
    } catch (error) {
      setNotice({ tone: 'error', message: `Could not save: ${error?.message || 'something went wrong.'} Your edits are still in the editor.` });
    } finally {
      setBusy('');
    }
  };

  const remove = async () => {
    if (!editor?.id || busy) return;
    if (simulated) {
      setNotice({ tone: 'error', message: 'Demo preview: nothing was deleted. Sign in with live data to manage workflows.' });
      setConfirmDelete(false);
      return;
    }
    setBusy('delete');
    try {
      await deleteWorkflow(editor.id);
      setWorkflows((list) => list.filter((w) => String(w.id) !== String(editor.id)));
      setEditor(blankWorkflow());
      setSelectedId(null);
      setRun(null);
      setRuns([]);
      setNotice({ tone: 'success', message: 'Workflow deleted.' });
    } catch (error) {
      setNotice({ tone: 'error', message: `Could not delete: ${error?.message || 'something went wrong.'}` });
    } finally {
      setBusy('');
      setConfirmDelete(false);
    }
  };

  const validate = async () => {
    if (!editor || busy) return;
    setBusy('validate');
    setNotice(null);
    try {
      const result = editor.id && !simulated
        ? await validateWorkflow(editor.id, graph)
        : validateWorkflowLocal(graph);
      setValidation(result);
    } catch (error) {
      setValidation(validateWorkflowLocal(graph));
      setNotice({ tone: 'error', message: `Live validation failed (${error?.message || 'error'}); showing local checks instead.` });
    } finally {
      setBusy('');
    }
  };

  const simulate = async () => {
    if (!editor || busy) return;
    setBusy('simulate');
    setNotice(null);
    try {
      let nextRun;
      if (editor.id && !simulated) {
        nextRun = (await simulateWorkflow(editor.id, graph)).run;
        try { setRuns((await getWorkflowRuns(editor.id)).runs); } catch { setRuns((list) => [nextRun, ...list]); }
      } else {
        nextRun = simulateWorkflowLocal(graph);
        setRuns((list) => [nextRun, ...list]);
      }
      setRun(nextRun);
    } catch (error) {
      setNotice({ tone: 'error', message: `Simulation could not start: ${error?.message || 'something went wrong.'}` });
    } finally {
      setBusy('');
    }
  };

  const resume = async (approved) => {
    if (!run || busy) return;
    setBusy('resume');
    setNotice(null);
    try {
      let nextRun;
      if (!simulated && editor?.id && !String(run.id).startsWith('demo-run')) {
        nextRun = (await resumeWorkflowRun(run.id, approved)).run;
        try { setRuns((await getWorkflowRuns(editor.id)).runs); } catch { /* keep list */ }
      } else {
        nextRun = simulateWorkflowLocal(graph, { approved, resumeFrom: run.id });
        setRuns((list) => [nextRun, ...list.filter((r) => r.id !== run.id)]);
      }
      setRun(nextRun);
      setNotice({
        tone: approved ? 'success' : 'info',
        message: approved
          ? 'Approved — simulated run continued. No external action was performed.'
          : 'Rejected — simulated run stopped at the approval step.',
      });
    } catch (error) {
      setNotice({ tone: 'error', message: `Could not resume the run: ${error?.message || 'something went wrong.'}` });
    } finally {
      setBusy('');
    }
  };

  const canvasSize = useMemo(() => ({
    width: Math.max(760, ...graph.nodes.map((n) => n.x + NODE_W + 40)),
    height: Math.max(360, ...graph.nodes.map((n) => n.y + NODE_H + 40)),
  }), [graph.nodes]);

  if (loading) return <AppShell><LoadingSkeleton rows={4} label="Loading workflows" /></AppShell>;
  if (loadError) {
    return (
      <AppShell>
        <GlassCard className="tw-text-center tw-py-10" role="alert">
          <i className="bi bi-exclamation-triangle tw-text-3xl tw-text-error" aria-hidden="true" />
          <h1 className="tw-font-display tw-text-2xl tw-font-bold tw-mt-2">Workflows could not load</h1>
          <p className="tw-text-sm tw-text-muted tw-mt-2 tw-mb-5">{loadError}</p>
          <Button onClick={load}><i className="bi bi-arrow-clockwise" aria-hidden="true" /> Try again</Button>
        </GlassCard>
      </AppShell>
    );
  }

  return (
    <AppShell>
      <div className="tw-flex tw-flex-wrap tw-items-start tw-gap-3 tw-mb-4">
        <div className="tw-flex-1 tw-min-w-[220px]">
          <h1 className="tw-font-display tw-text-3xl sm:tw-text-4xl tw-font-bold">AI Workflow Builder</h1>
          <p className="tw-text-muted tw-mt-1">Design trigger → AI → approval → action workflows, validate them, and simulate safely.</p>
        </div>
        <DataSourceBadge simulated={simulated} fallbackReason={fallbackReason} />
      </div>
      <div className="tw-mb-4">
        <Notice tone="info">
          Simulated-only: running a workflow here never sends messages, emails, or any external action.
          {simulated ? ' Demo preview — edits are not saved.' : ''}
        </Notice>
      </div>
      {notice && <div className="tw-mb-4"><Notice tone={notice.tone}>{notice.message}</Notice></div>}

      <div className="tw-grid tw-gap-4 lg:tw-grid-cols-[300px_minmax(0,1fr)] tw-items-start">
        <div className="tw-grid tw-gap-4">
          <GlassCard aria-label="Your workflows">
            <div className="tw-flex tw-items-center tw-gap-2 tw-mb-3">
              <h2 className="tw-font-display tw-text-lg tw-font-bold tw-flex-1">Your workflows</h2>
              <Button variant="ghost" onClick={() => { setEditor(blankWorkflow()); setRun(null); setRuns([]); setValidation(null); setNotice(null); }}>
                <i className="bi bi-plus-lg" aria-hidden="true" /> New
              </Button>
            </div>
            {workflows.length === 0 ? (
              <EmptyState icon="bi-diagram-3" title="No workflows yet" message="Create one, or copy an example below." />
            ) : (
              <ul className="tw-grid tw-gap-2">
                {workflows.map((workflow) => (
                  <li key={workflow.id}>
                    <button type="button" onClick={() => openWorkflow(workflow)}
                      aria-pressed={String(editor?.id) === String(workflow.id)}
                      className={`tw-w-full tw-text-left tw-min-h-[52px] tw-px-4 tw-py-2.5 tw-rounded-lasak tw-border tw-border-solid ${String(editor?.id) === String(workflow.id) ? 'tw-border-primary tw-bg-primaryContainer/30' : 'tw-border-outlineVariant tw-bg-containerLow hover:tw-border-primary'}`}>
                      <span className="tw-font-semibold tw-text-sm tw-block">{workflow.name}</span>
                      <span className="tw-text-xs tw-text-muted">{workflow.graph.nodes.length} steps · {workflow.status}</span>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </GlassCard>

          <GlassCard aria-label="Workflow examples">
            <h2 className="tw-font-display tw-text-lg tw-font-bold tw-mb-3">Examples</h2>
            {examples.length === 0 ? (
              <EmptyState icon="bi-lightbulb" title="No examples" message="Example workflows will appear here." />
            ) : (
              <ul className="tw-grid tw-gap-3">
                {examples.map((example) => (
                  <li key={example.id} className="tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-p-3">
                    <p className="tw-font-semibold tw-text-sm">{example.name}</p>
                    {example.description && <p className="tw-text-xs tw-text-muted tw-mt-1">{example.description}</p>}
                    <div className="tw-mt-2">
                      <Button variant="ghost" onClick={() => openWorkflow(example, { asCopy: true })}>
                        <i className="bi bi-files" aria-hidden="true" /> Use this example
                      </Button>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </GlassCard>
        </div>

        {editor && (
          <div className="tw-grid tw-gap-4">
            <GlassCard aria-label="Workflow editor">
              <div className="tw-grid tw-gap-3 sm:tw-grid-cols-2">
                <Field label="Workflow name" htmlFor="workflow-name">
                  <TextInput id="workflow-name" value={editor.name}
                    onChange={(e) => setEditor({ ...editor, name: e.target.value })} />
                </Field>
                <Field label="Description" htmlFor="workflow-description">
                  <TextInput id="workflow-description" value={editor.description}
                    onChange={(e) => setEditor({ ...editor, description: e.target.value })}
                    placeholder="What should this workflow do?" />
                </Field>
              </div>
              <p className="tw-flex tw-flex-wrap tw-gap-1.5 tw-mt-3">
                <Chip icon="bi-diagram-3">{graph.nodes.length} nodes · {graph.edges.length} connections</Chip>
                <Chip icon={editor.id ? 'bi-cloud-check' : 'bi-pencil'}>{editor.id ? 'Saved workflow' : 'Unsaved'}</Chip>
                {simulated && <Chip icon="bi-flask" tone="tw-text-tertiary tw-border-tertiaryContainer">Simulated demo data</Chip>}
              </p>

              <h3 className="tw-font-display tw-font-bold tw-mt-5 tw-mb-2">Add a step</h3>
              <div className="tw-flex tw-flex-wrap tw-gap-2" role="group" aria-label="Node palette">
                {WORKFLOW_NODE_TYPES.map((type) => (
                  <button key={type.key} type="button" onClick={() => addNode(type.key)}
                    aria-label={`Add ${type.label} node`}
                    className="tw-min-h-[44px] tw-px-3 tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-text-sm tw-font-semibold hover:tw-border-primary hover:tw-text-primary">
                    <i className={`bi ${type.icon} tw-mr-1.5`} aria-hidden="true" />{type.label}
                  </button>
                ))}
              </div>
              {connectFrom && (
                <p role="status" className="tw-text-sm tw-text-primary tw-font-semibold tw-mt-3">
                  Connecting from “{nodeLabel(connectFrom)}” — now select the target node on the canvas or in the list below.
                  <button type="button" className="tw-underline tw-ml-2" onClick={() => setConnectFrom(null)}>Cancel</button>
                </p>
              )}

              <p className="tw-text-xs tw-text-muted tw-mt-4">
                <i className="bi bi-arrows-move tw-mr-1.5" aria-hidden="true" />
                Canvas scrolls sideways on small screens — drag nodes to move them,
                or use the accessible list editor below (fully usable at 390px).
              </p>
              <div className="lasak-scroll-x tw-overflow-y-auto tw-max-h-[70vh] tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-mt-2"
                role="region" tabIndex={0}
                aria-label="Workflow canvas (scrollable). Drag nodes to move them, or use the accessible list editor below.">
                <div className="tw-relative" style={{ width: canvasSize.width, height: canvasSize.height }}
                  onPointerMove={(e) => {
                    const drag = dragRef.current;
                    if (!drag) return;
                    patchNode(drag.id, {
                      x: Math.max(0, drag.startX + (e.clientX - drag.clientX)),
                      y: Math.max(0, drag.startY + (e.clientY - drag.clientY)),
                    });
                  }}
                  onPointerUp={() => { dragRef.current = null; }}
                  onPointerLeave={() => { dragRef.current = null; }}>
                  <svg className="tw-absolute tw-inset-0" width={canvasSize.width} height={canvasSize.height} aria-hidden="true">
                    <defs>
                      <marker id="lasak-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
                        <path d="M 0 0 L 10 5 L 0 10 z" fill="currentColor" />
                      </marker>
                    </defs>
                    {graph.edges.map((edge) => {
                      const source = graph.nodes.find((n) => n.id === edge.source);
                      const target = graph.nodes.find((n) => n.id === edge.target);
                      if (!source || !target) return null;
                      return (
                        <line key={edge.id}
                          x1={source.x + NODE_W} y1={source.y + NODE_H / 2}
                          x2={target.x} y2={target.y + NODE_H / 2}
                          stroke="currentColor" strokeWidth="2" markerEnd="url(#lasak-arrow)"
                          className="tw-text-primary" />
                      );
                    })}
                  </svg>
                  {graph.nodes.map((node) => {
                    const meta = typeMeta(node.type);
                    const isSelected = node.id === selectedId;
                    return (
                      <div key={node.id} role="button" tabIndex={0}
                        aria-label={`${meta.label} node: ${node.label}${node.config?.external ? ', external action' : ''}. Press Enter to select, arrow keys to move.`}
                        aria-pressed={isSelected}
                        className={`tw-absolute tw-rounded-lasak tw-border tw-border-solid tw-p-3 tw-cursor-grab tw-select-none ${isSelected ? 'tw-border-primary tw-bg-primaryContainer/40' : 'tw-border-outlineVariant tw-bg-container'} ${connectFrom === node.id ? 'tw-outline tw-outline-2 tw-outline-primary' : ''}`}
                        style={{ left: node.x, top: node.y, width: NODE_W, minHeight: NODE_H, touchAction: 'none' }}
                        onClick={() => onNodeActivate(node)}
                        onKeyDown={(e) => {
                          const step = e.shiftKey ? 24 : 8;
                          if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); onNodeActivate(node); }
                          if (e.key.startsWith('Arrow')) {
                            e.preventDefault();
                            patchNode(node.id, {
                              x: Math.max(0, node.x + (e.key === 'ArrowRight' ? step : e.key === 'ArrowLeft' ? -step : 0)),
                              y: Math.max(0, node.y + (e.key === 'ArrowDown' ? step : e.key === 'ArrowUp' ? -step : 0)),
                            });
                          }
                        }}
                        onPointerDown={(e) => {
                          dragRef.current = { id: node.id, clientX: e.clientX, clientY: e.clientY, startX: node.x, startY: node.y };
                        }}>
                        <p className="tw-text-xs tw-font-semibold tw-text-primary">
                          <i className={`bi ${meta.icon} tw-mr-1.5`} aria-hidden="true" />{meta.label}
                          {node.config?.external && <span className="tw-text-gold"> · external</span>}
                        </p>
                        <p className="tw-font-semibold tw-text-sm tw-mt-0.5">{node.label}</p>
                      </div>
                    );
                  })}
                  {graph.nodes.length === 0 && (
                    <p className="tw-absolute tw-inset-0 tw-flex tw-items-center tw-justify-center tw-text-sm tw-text-muted">
                      Empty canvas — add a step from the palette above.
                    </p>
                  )}
                </div>
              </div>

              {selected && (
                <div className="tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-p-4 tw-mt-4">
                  <h3 className="tw-font-display tw-font-bold tw-mb-3">Selected step</h3>
                  <div className="tw-grid tw-gap-3 sm:tw-grid-cols-2">
                    <Field label="Label" htmlFor="node-label">
                      <TextInput id="node-label" value={selected.label}
                        onChange={(e) => patchNode(selected.id, { label: e.target.value })} />
                    </Field>
                    <Field label="Type" htmlFor="node-type">
                      <Select id="node-type" value={selected.type}
                        onChange={(e) => patchNode(selected.id, { type: e.target.value })}>
                        {WORKFLOW_NODE_TYPES.map((t) => <option key={t.key} value={t.key}>{t.label}</option>)}
                      </Select>
                    </Field>
                  </div>
                  <label className="tw-flex tw-items-center tw-gap-2 tw-text-sm tw-font-semibold tw-mt-3 tw-min-h-[44px]">
                    <input type="checkbox" className="tw-w-5 tw-h-5"
                      checked={Boolean(selected.config?.external)}
                      onChange={(e) => patchNode(selected.id, { config: { external: e.target.checked } })} />
                    External action (would leave this system — approval recommended; simulation never performs it)
                  </label>
                  <div className="tw-flex tw-flex-wrap tw-gap-2 tw-mt-2">
                    <Button variant="ghost" onClick={() => setConnectFrom(selected.id)}>
                      <i className="bi bi-arrow-right-circle" aria-hidden="true" /> Connect from this step
                    </Button>
                    <Button variant="ghost" onClick={() => deleteNode(selected.id)}>
                      <i className="bi bi-trash" aria-hidden="true" /> Delete step
                    </Button>
                  </div>
                </div>
              )}

              <div className="tw-flex tw-flex-wrap tw-gap-2 tw-mt-5">
                <Button onClick={save} disabled={Boolean(busy)}>
                  <i className="bi bi-save" aria-hidden="true" /> {busy === 'save' ? 'Saving…' : 'Save workflow'}
                </Button>
                <Button variant="ghost" onClick={validate} disabled={Boolean(busy)}>
                  <i className="bi bi-check2-square" aria-hidden="true" /> {busy === 'validate' ? 'Validating…' : 'Validate'}
                </Button>
                <Button variant="ghost" onClick={simulate} disabled={Boolean(busy) || graph.nodes.length === 0}>
                  <i className="bi bi-play-fill" aria-hidden="true" /> {busy === 'simulate' ? 'Simulating…' : 'Simulate run'}
                </Button>
                {editor.id && !confirmDelete && (
                  <Button variant="ghost" onClick={() => setConfirmDelete(true)} disabled={Boolean(busy)}>
                    <i className="bi bi-trash" aria-hidden="true" /> Delete workflow
                  </Button>
                )}
                {editor.id && confirmDelete && (
                  <>
                    <Button variant="gold" onClick={remove} disabled={Boolean(busy)}>
                      {busy === 'delete' ? 'Deleting…' : 'Confirm delete'}
                    </Button>
                    <Button variant="ghost" onClick={() => setConfirmDelete(false)}>Keep workflow</Button>
                  </>
                )}
              </div>

              {validation && (
                <div className="tw-mt-4" role="status" aria-label="Validation result">
                  <Notice tone={validation.valid ? 'success' : 'error'}>
                    {validation.valid ? 'Workflow is valid.' : 'Workflow has errors to fix before it can run for real.'}
                  </Notice>
                  {validation.errors.length > 0 && (
                    <ul className="tw-grid tw-gap-1 tw-mt-2">
                      {validation.errors.map((error) => (
                        <li key={error} className="tw-text-sm tw-text-error"><i className="bi bi-x-circle tw-mr-1.5" aria-hidden="true" />{error}</li>
                      ))}
                    </ul>
                  )}
                  {validation.warnings.length > 0 && (
                    <ul className="tw-grid tw-gap-1 tw-mt-2">
                      {validation.warnings.map((warning) => (
                        <li key={warning} className="tw-text-sm tw-text-gold"><i className="bi bi-exclamation-triangle tw-mr-1.5" aria-hidden="true" />{warning}</li>
                      ))}
                    </ul>
                  )}
                </div>
              )}
            </GlassCard>

            <GlassCard aria-label="Accessible list editor">
              <h2 className="tw-font-display tw-text-xl tw-font-bold">List editor</h2>
              <p className="tw-text-sm tw-text-muted tw-mt-1 tw-mb-4">
                The same workflow as a list — edit labels, types, positions, and connections without dragging.
              </p>
              {graph.nodes.length === 0 ? (
                <EmptyState icon="bi-list-ul" title="No steps yet" message="Add a step from the palette above." />
              ) : (
                <ul className="tw-grid tw-gap-3">
                  {graph.nodes.map((node, index) => (
                    <li key={node.id} className="tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-p-3">
                      <div className="tw-grid tw-gap-3 sm:tw-grid-cols-2 lg:tw-grid-cols-4">
                        <Field label={`Step ${index + 1} label`} htmlFor={`list-label-${node.id}`}>
                          <TextInput id={`list-label-${node.id}`} value={node.label}
                            onChange={(e) => patchNode(node.id, { label: e.target.value })} />
                        </Field>
                        <Field label="Type" htmlFor={`list-type-${node.id}`}>
                          <Select id={`list-type-${node.id}`} value={node.type}
                            onChange={(e) => patchNode(node.id, { type: e.target.value })}>
                            {WORKFLOW_NODE_TYPES.map((t) => <option key={t.key} value={t.key}>{t.label}</option>)}
                          </Select>
                        </Field>
                        <Field label="Position X" htmlFor={`list-x-${node.id}`}>
                          <TextInput id={`list-x-${node.id}`} type="number" min="0" value={node.x}
                            onChange={(e) => patchNode(node.id, { x: Math.max(0, Number(e.target.value) || 0) })} />
                        </Field>
                        <Field label="Position Y" htmlFor={`list-y-${node.id}`}>
                          <TextInput id={`list-y-${node.id}`} type="number" min="0" value={node.y}
                            onChange={(e) => patchNode(node.id, { y: Math.max(0, Number(e.target.value) || 0) })} />
                        </Field>
                      </div>
                      <div className="tw-flex tw-flex-wrap tw-items-center tw-gap-3 tw-mt-2">
                        <label className="tw-flex tw-items-center tw-gap-2 tw-text-sm tw-font-semibold tw-min-h-[44px]">
                          <input type="checkbox" className="tw-w-5 tw-h-5" checked={Boolean(node.config?.external)}
                            onChange={(e) => patchNode(node.id, { config: { external: e.target.checked } })} />
                          External
                        </label>
                        <button type="button" onClick={() => setSelectedId(node.id)}
                          className="tw-min-h-[44px] tw-px-3 tw-rounded-lasak tw-text-sm tw-font-semibold tw-text-primary hover:tw-bg-container">
                          Select on canvas
                        </button>
                        <button type="button" onClick={() => deleteNode(node.id)}
                          aria-label={`Delete step ${node.label}`}
                          className="tw-min-h-[44px] tw-px-3 tw-rounded-lasak tw-text-sm tw-font-semibold tw-text-error hover:tw-bg-container">
                          Delete step
                        </button>
                      </div>
                    </li>
                  ))}
                </ul>
              )}

              <h3 className="tw-font-display tw-font-bold tw-mt-5 tw-mb-2">Connections</h3>
              <div className="tw-grid tw-gap-3 sm:tw-grid-cols-[1fr_1fr_auto] tw-items-end">
                <Field label="From" htmlFor="edge-source">
                  <Select id="edge-source" value={edgeSource} onChange={(e) => setEdgeSource(e.target.value)}>
                    <option value="">Choose source step</option>
                    {graph.nodes.map((n) => <option key={n.id} value={n.id}>{n.label}</option>)}
                  </Select>
                </Field>
                <Field label="To" htmlFor="edge-target">
                  <Select id="edge-target" value={edgeTarget} onChange={(e) => setEdgeTarget(e.target.value)}>
                    <option value="">Choose target step</option>
                    {graph.nodes.map((n) => <option key={n.id} value={n.id}>{n.label}</option>)}
                  </Select>
                </Field>
                <Button variant="ghost" onClick={() => { if (addEdge(edgeSource, edgeTarget)) { setEdgeSource(''); setEdgeTarget(''); } }}>
                  <i className="bi bi-link-45deg" aria-hidden="true" /> Add connection
                </Button>
              </div>
              {graph.edges.length === 0 ? (
                <p className="tw-text-sm tw-text-muted tw-mt-3">No connections yet — connect steps so the workflow flows in order.</p>
              ) : (
                <ul className="tw-grid tw-gap-2 tw-mt-3">
                  {graph.edges.map((edge) => (
                    <li key={edge.id} className="tw-flex tw-flex-wrap tw-items-center tw-gap-2 tw-text-sm">
                      <span className="tw-font-semibold">{nodeLabel(edge.source)}</span>
                      <i className="bi bi-arrow-right tw-text-primary" aria-hidden="true" />
                      <span className="tw-font-semibold">{nodeLabel(edge.target)}</span>
                      <button type="button" onClick={() => deleteEdge(edge.id)}
                        aria-label={`Delete connection from ${nodeLabel(edge.source)} to ${nodeLabel(edge.target)}`}
                        className="tw-min-h-[44px] tw-px-3 tw-rounded-lasak tw-font-semibold tw-text-error hover:tw-bg-container">
                        Delete
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </GlassCard>

            <GlassCard aria-label="Simulation runs">
              <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-1">Simulation log</h2>
              <p className="tw-text-sm tw-text-muted tw-mb-4">Simulated-only — external steps are reported, never performed.</p>
              {!run ? (
                <EmptyState icon="bi-play-circle" title="No simulation yet" message="Use “Simulate run” above to see each step execute in order." />
              ) : (
                <div>
                  <p className="tw-flex tw-flex-wrap tw-items-center tw-gap-2 tw-mb-3">
                    <span className="tw-font-semibold tw-text-sm">Run {String(run.id)}</span>
                    <StatusChip status={run.status} />
                    <Chip icon="bi-flask" tone="tw-text-tertiary tw-border-tertiaryContainer">Simulated</Chip>
                  </p>
                  <ol className="tw-grid tw-gap-2">
                    {run.log.map((entry, index) => (
                      <li key={`${entry.node_id}-${index}`}
                        className="tw-flex tw-flex-wrap tw-items-start tw-gap-2 tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-p-3">
                        <i className={`bi ${entry.status === 'completed' ? 'bi-check-circle-fill tw-text-success' : entry.status === 'waiting_approval' ? 'bi-hourglass-split tw-text-gold' : entry.status === 'rejected' ? 'bi-x-circle tw-text-error' : 'bi-info-circle tw-text-primary'} tw-mt-0.5`} aria-hidden="true" />
                        <span className="tw-flex-1 tw-min-w-[180px]">
                          <span className="tw-font-semibold tw-text-sm tw-block">{entry.label} <span className="tw-text-muted tw-font-normal">({typeMeta(entry.type).label})</span></span>
                          {entry.output && <span className="tw-text-xs tw-text-muted">{entry.output}</span>}
                        </span>
                        <StatusChip status={entry.status} />
                      </li>
                    ))}
                  </ol>
                  {waitingApproval && (
                    <div className="tw-flex tw-flex-wrap tw-gap-2 tw-mt-4" role="group" aria-label="Approval decision">
                      <Button onClick={() => resume(true)} disabled={Boolean(busy)}>
                        <i className="bi bi-check2-circle" aria-hidden="true" /> {busy === 'resume' ? 'Resuming…' : 'Approve and continue'}
                      </Button>
                      <Button variant="ghost" onClick={() => resume(false)} disabled={Boolean(busy)}>
                        <i className="bi bi-x-circle" aria-hidden="true" /> Reject
                      </Button>
                    </div>
                  )}
                </div>
              )}

              <h3 className="tw-font-display tw-font-bold tw-mt-6 tw-mb-2">Run history</h3>
              {runs.length === 0 ? (
                <p className="tw-text-sm tw-text-muted">No previous runs for this workflow yet.</p>
              ) : (
                <ul className="tw-grid tw-gap-2">
                  {runs.map((historyRun) => (
                    <li key={historyRun.id}>
                      <button type="button" onClick={() => setRun(historyRun)}
                        aria-pressed={run?.id === historyRun.id}
                        className="tw-w-full tw-text-left tw-min-h-[52px] tw-px-4 tw-py-2.5 tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow hover:tw-border-primary">
                        <span className="tw-font-semibold tw-text-sm tw-block">Run {String(historyRun.id)} · {historyRun.status.replace(/_/g, ' ')}</span>
                        <span className="tw-text-xs tw-text-muted">
                          {historyRun.log.length} steps{historyRun.createdAt ? ` · ${String(historyRun.createdAt)}` : ''}
                        </span>
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </GlassCard>
          </div>
        )}
      </div>
    </AppShell>
  );
}
