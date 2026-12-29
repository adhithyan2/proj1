/**
 * LASAK EDU – Phase 6: Safe AI Agent Workflow Validator & Simulator
 * Executes declarative node graphs ONLY (no eval / no arbitrary server code).
 */

const ALLOWED_NODE_TYPES = new Set([
  "TRIGGER",
  "INPUT",
  "AI_PROCESS",
  "CONDITION",
  "ACTION",
  "APPROVAL",
  "OUTPUT"
]);

function validateWorkflow(nodes = []) {
  const errors = [];
  if (!Array.isArray(nodes) || nodes.length === 0) {
    return { valid: false, errors: ["Workflow must contain at least one node."] };
  }
  if (nodes[0].type !== "TRIGGER") {
    errors.push("First node must be a TRIGGER node.");
  }
  for (const node of nodes) {
    if (!ALLOWED_NODE_TYPES.has(node.type)) {
      errors.push(`Unsupported node type: ${node.type}`);
    }
  }
  return { valid: errors.length === 0, errors };
}

function simulateWorkflow(nodes = []) {
  const validation = validateWorkflow(nodes);
  if (!validation.valid) {
    return { mode: "SIMULATED", status: "FAILED", errors: validation.errors, logs: [] };
  }

  const logs = nodes.map((node, index) => ({
    step: index + 1,
    nodeType: node.type,
    label: node.label || node.type,
    status: "OK",
    note: node.type === "APPROVAL"
      ? "Paused conceptually for human staff approval (simulated)."
      : "Executed safely in educational simulation mode."
  }));

  return { mode: "SIMULATED", status: "COMPLETED", errors: [], logs };
}

module.exports = { ALLOWED_NODE_TYPES, validateWorkflow, simulateWorkflow };
