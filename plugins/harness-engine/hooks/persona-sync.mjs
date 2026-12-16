import crypto from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {
  PERSONA_LABELS,
  findHarnessRoot,
  loadActiveState,
  loadConfig,
} from './lib.mjs';

function output(obj) {
  process.stdout.write(JSON.stringify(obj));
  process.exit(0);
}

function getStateDir() {
  const base = process.env.PLUGIN_DATA || path.join(os.tmpdir(), 'antigravity-harness-engine');
  const dir = path.join(base, 'persona-sync');
  try {
    fs.mkdirSync(dir, { recursive: true });
  } catch {
    // Ignore directory creation failures; fail open.
  }
  return dir;
}

function stateFilePath(stateDir, key) {
  const hash = crypto.createHash('sha256').update(String(key)).digest('hex').slice(0, 24);
  return path.join(stateDir, `conv-${hash}.json`);
}

function readCachedState(filePath) {
  try {
    if (!fs.existsSync(filePath)) return null;
    return JSON.parse(fs.readFileSync(filePath, 'utf8'));
  } catch {
    return null;
  }
}

function writeCachedState(stateDir, filePath, data) {
  try {
    fs.writeFileSync(filePath, JSON.stringify(data), 'utf8');
    // Best-effort cleanup of stale state files older than 7 days.
    const cutoff = Date.now() - 7 * 24 * 60 * 60 * 1000;
    for (const name of fs.readdirSync(stateDir)) {
      if (!name.startsWith('conv-') || !name.endsWith('.json')) continue;
      const full = path.join(stateDir, name);
      if (full === filePath) continue;
      try {
        const st = fs.statSync(full);
        if (st.mtimeMs < cutoff) fs.unlinkSync(full);
      } catch {
        // Ignore cleanup errors.
      }
    }
  } catch {
    // Fail open on cache write error.
  }
}

function existingPaths(workspaceRoot, relCandidates) {
  const found = [];
  for (const rel of relCandidates) {
    try {
      if (fs.existsSync(path.join(workspaceRoot, rel))) {
        found.push(rel);
      }
    } catch {
      // Ignore stat errors.
    }
  }
  return found;
}

function formatBoundary(resolved) {
  if (!resolved?.policy) return 'No explicit path policy resolved.';
  const { key, policy } = resolved;
  const parts = [];
  if (policy.mode === 'allowlist') {
    parts.push(`writable=[${(policy.writable_paths || []).join(', ') || 'none'}]`);
  } else if (policy.mode === 'denylist') {
    const ro = (policy.read_only_paths || []).join(', ') || 'none';
    parts.push(`codebase writable (read_only=[${ro}])`);
  }
  if (Array.isArray(policy.confirm_paths) && policy.confirm_paths.length > 0) {
    parts.push(`confirm_paths=[${policy.confirm_paths.join(', ')}]`);
  }
  if (policy.block_browser) {
    parts.push('block_browser=true');
  }
  return `${key} -> ${parts.join('; ')}`;
}

function buildPersonaProfile(workspaceRoot, state, prevState) {
  const { activeRole, persona, qaPhase } = state;
  const prevPersona = prevState?.persona || '';

  if (persona === 'architect') {
    const skillCandidates =
      activeRole === 'QA'
        ? ['.harness/AGENTS.md', '.harness/skills/qa/qa-workflow.md', '.harness/skills/qa/test-matrix.md']
        : ['.harness/AGENTS.md', '.harness/skills/dev/dev-workflow.md'];
    return {
      mindset:
        'Divergent, defensive, Plan-First / Risk-First. Map blast radius (git grep / Select-String / rg, routes, DB schema) and clarify ambiguities before proposing solutions.',
      gate:
        'Zero Code Before Plan & Auto-Refine Gate — present Execution Blueprint / Risk Matrix + Window Sizing (1 Window vs. Multi-Window phase split) and wait for explicit user approval (ok/lanjut); when split, emit a copy-ready Handoff Prompt at each phase end.',
      skills: existingPaths(workspaceRoot, skillCandidates),
      extra: '',
    };
  }

  if (persona === 'coder') {
    const skillCandidates =
      activeRole === 'QA' && qaPhase === '2'
        ? ['.harness/skills/qa/playwright-rules.md', '.harness/skills/qa/qa-workflow.md']
        : activeRole === 'QA'
          ? ['.harness/skills/qa/qa-workflow.md']
          : [
              '.harness/skills/dev/dev-workflow.md',
              '.harness/skills/dev/api-contracts.md',
              '.harness/skills/dev/react-inertia-rules.md',
            ];
    const gate =
      activeRole === 'QA' && qaPhase === '2'
        ? 'Execute approved E2E scenarios deterministically (workers: 1, zero waitForTimeout, test.step(), test.fixme() guards for open defects).'
        : activeRole === 'QA'
          ? 'QA Phase 1 remains strictly codebase read-only; log scenarios/defects under .harness/ without writing E2E specs.'
          : 'Execute the approved Blueprint incrementally without expanding scope; verify changes before switching to verifier.';
    return {
      mindset: 'Convergent, incremental, blueprint-bound implementation.',
      gate,
      skills: existingPaths(workspaceRoot, skillCandidates),
      extra: '',
    };
  }

  if (persona === 'verifier') {
    const skillCandidates = [
      '.harness/configs/workspace-config.json',
      '.harness/skills/qa/evidence-protocol.md',
      ...(activeRole === 'QA' ? ['.harness/skills/qa/qa-workflow.md'] : []),
    ];
    const extra =
      prevPersona === 'coder'
        ? 'Anti-Bias Notice: You just transitioned from coder in the same chat—challenge your own implementation skeptically; for deep/high-risk audits, recommend a fresh chat or isolated subagent.'
        : '';
    return {
      mindset:
        'Skeptical, empirical, evidence-first. Prove behavior against live runtime, DB state, and real test runners; never rationalize away failures or empty states.',
      gate:
        'Absolute QA Integrity — zero test manipulation, zero silent downgrade (e.g., to php -l), and populate local DB fixtures when an empty DB hides UI states or defects.',
      skills: existingPaths(workspaceRoot, skillCandidates),
      extra,
    };
  }

  if (persona === 'reviewer') {
    const skillCandidates = [
      '.harness/skills/qa/pr-review-triage-rubric.md',
      '.harness/skills/qa/module-audit.md',
      '.harness/skills/qa/evidence-protocol.md',
    ];
    return {
      mindset:
        'Adversarial, forensic, evidence-gated triage. Skip .harness/AGENTS.md and load the relevant audit rubric directly.',
      gate:
        'Empirical Evidence / Anti-Overthinking Guard (no speculative findings), Delta Scoping (PR) or Context-First Phase 1 (module audit), and Zero Local References in all reports/** deliverables.',
      skills: existingPaths(workspaceRoot, skillCandidates),
      extra: '',
    };
  }

  return {
    mindset: 'Follow active workspace role boundaries in .harness/AGENTS.md.',
    gate: 'Sync .harness/STATUS.md and confirm before sensitive role/phase changes.',
    skills: existingPaths(workspaceRoot, ['.harness/AGENTS.md']),
    extra: '',
  };
}

function main() {
  let raw = '';
  try {
    raw = fs.readFileSync(0, 'utf8');
  } catch {
    return output({});
  }
  if (!raw.trim()) return output({});

  let payload;
  try {
    payload = JSON.parse(raw);
  } catch {
    return output({});
  }

  const candidateStarts = [
    payload.cwd,
    ...(Array.isArray(payload.workspacePaths) ? payload.workspacePaths : []),
  ];
  const workspaceRoot = findHarnessRoot(candidateStarts);
  if (!workspaceRoot) return output({});

  const guardrails = loadConfig(workspaceRoot);
  const state = loadActiveState(workspaceRoot, guardrails);
  if (!state) return output({});

  const hookEventName = String(payload.hookEventName || '');
  const isSessionStart = hookEventName === 'SessionStart';
  const convKey = payload.conversationId ? `${payload.conversationId}|${workspaceRoot}` : `ws|${workspaceRoot}`;

  const stateDir = getStateDir();
  const cachePath = stateFilePath(stateDir, convKey);
  const prevState = readCachedState(cachePath);

  const fingerprint = `${state.activeRole}|${state.persona}|${state.qaPhase}`;
  const isTransition = Boolean(prevState?.fingerprint && prevState.fingerprint !== fingerprint);

  if (!isSessionStart && prevState?.fingerprint === fingerprint) {
    return output({});
  }

  writeCachedState(stateDir, cachePath, {
    fingerprint,
    activeRole: state.activeRole,
    persona: state.persona,
    qaPhase: state.qaPhase,
    updatedAt: Date.now(),
  });

  const profile = buildPersonaProfile(workspaceRoot, state, prevState);
  const activeLabel =
    PERSONA_LABELS[state.persona] || state.rawPersona || state.persona || 'unset';
  const prevLabel =
    (prevState?.persona && PERSONA_LABELS[prevState.persona]) || prevState?.persona || '';
  const policyKey = state.resolved?.key || state.activeRole || 'default';
  const phaseTag = state.qaPhase ? ` · qa_phase=${state.qaPhase}` : '';

  const lines = [
    isTransition
      ? `[Harness Persona Switch] ${prevLabel || prevState.activeRole} -> ${activeLabel} (active_role=${state.activeRole || 'unset'}${phaseTag})`
      : `[Harness Persona Active] ${activeLabel} (active_role=${state.activeRole || 'unset'}${phaseTag})`,
    `Mindset: ${profile.mindset}`,
    `Gate: ${profile.gate}`,
    `Boundary: ${formatBoundary(state.resolved)}`,
  ];
  if (profile.skills.length > 0) {
    lines.push(`Load phase skill(s) as needed: ${profile.skills.join(', ')}`);
  }
  if (profile.extra) {
    lines.push(profile.extra);
  }

  const userMarkdown = isTransition
    ? `> 🔄 **Harness Persona Switched:** \`${prevLabel || prevState.activeRole}\` → \`${activeLabel}\` · Policy: \`${policyKey}\``
    : `> 🎭 **Harness Persona Active:** \`${activeLabel}\` · Policy: \`${policyKey}\``;

  return output({
    injectSteps: [
      {
        systemMessage: {
          systemMessage: lines.join('\n'),
          metadata: {
            user_markdown: userMarkdown,
          },
        },
      },
    ],
  });
}

main();
