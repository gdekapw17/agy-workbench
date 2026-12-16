import fs from 'node:fs';
import path from 'node:path';

export const VALID_PERSONAS = new Set(['architect', 'coder', 'verifier', 'reviewer']);

export const PERSONA_LABELS = {
  architect: 'Architect / Planner (architect)',
  coder: 'Coder / Implementer (coder)',
  verifier: 'Verifier / Runner (verifier)',
  reviewer: 'PR Reviewer / Code Auditor (reviewer)',
};

export function normalizeUriOrPath(input) {
  if (!input || typeof input !== 'string') return '';
  let p = input.trim();
  if (p.toLowerCase().startsWith('file:///')) {
    p = decodeURIComponent(p.slice(8));
    if (/^\/[a-zA-Z]:/.test(p)) p = p.slice(1);
  } else if (p.toLowerCase().startsWith('file://')) {
    p = decodeURIComponent(p.slice(7));
  }
  return path.resolve(p);
}

export function findHarnessRoot(startPaths) {
  for (const raw of startPaths) {
    if (!raw) continue;
    let cur = normalizeUriOrPath(raw);
    try {
      if (fs.existsSync(cur) && fs.statSync(cur).isFile()) {
        cur = path.dirname(cur);
      }
    } catch {
      cur = path.dirname(cur);
    }
    for (let depth = 0; depth < 12 && cur; depth++) {
      const statusPath = path.join(cur, '.harness', 'STATUS.md');
      if (fs.existsSync(statusPath)) {
        return cur;
      }
      const parent = path.dirname(cur);
      if (parent === cur) break;
      cur = parent;
    }
  }
  return null;
}

export function parseFrontmatter(markdown) {
  const lines = String(markdown || '').split(/\r?\n/);
  if (lines[0]?.trim() !== '---') return {};
  const result = {};
  for (let i = 1; i < Math.min(lines.length, 40); i++) {
    const line = lines[i];
    if (line.trim() === '---') break;
    const match = line.match(/^([a-zA-Z0-9_]+)\s*:\s*(.*)$/);
    if (match) {
      let val = match[2].trim();
      if (
        (val.startsWith('"') && val.endsWith('"')) ||
        (val.startsWith("'") && val.endsWith("'"))
      ) {
        val = val.slice(1, -1);
      }
      result[match[1]] = val;
    }
  }
  return result;
}

export function extractPersonaSlug(rawPersona) {
  if (!rawPersona) return '';
  const paren = String(rawPersona).match(/\(([a-zA-Z0-9_-]+)\)\s*$/);
  if (paren) return paren[1].toLowerCase();
  const lower = String(rawPersona).toLowerCase().trim();
  for (const slug of ['reviewer', 'architect', 'coder', 'verifier']) {
    if (lower === slug || new RegExp(`\\b${slug}\\b`).test(lower)) return slug;
  }
  return lower;
}

export function normalizeQaPhase(rawPhase, activeRole) {
  if (rawPhase !== undefined && rawPhase !== null && String(rawPhase).trim() !== '') {
    const m = String(rawPhase).match(/\b([12])\b/);
    if (m) return m[1];
  }
  return activeRole === 'QA' ? '1' : '';
}

export function globToRegex(pattern) {
  const p = String(pattern || '').replace(/\\/g, '/').replace(/^\/+/, '');
  let re = '^';
  for (let i = 0; i < p.length; i++) {
    const ch = p[i];
    if (ch === '*') {
      if (p[i + 1] === '*') {
        if (p[i + 2] === '/') {
          re += '(?:.*/)?';
          i += 2;
        } else {
          re += '.*';
          i += 1;
        }
      } else {
        re += '[^/]*';
      }
    } else if (ch === '?') {
      re += '[^/]';
    } else if ('\\^$.|+()[]{}'.includes(ch)) {
      re += '\\' + ch;
    } else {
      re += ch;
    }
  }
  re += '$';
  return new RegExp(re, 'i');
}

export function matchesAny(relPath, patterns) {
  if (!Array.isArray(patterns) || patterns.length === 0) return false;
  return patterns.some((pat) => globToRegex(pat).test(relPath));
}

export function normalizeForCompare(p) {
  return path.resolve(p).replace(/\\/g, '/').toLowerCase();
}

export function resolveRelativeToWorkspace(workspaceRoot, rawTargetPath) {
  const absTarget = path.isAbsolute(rawTargetPath)
    ? path.resolve(rawTargetPath)
    : path.resolve(workspaceRoot, rawTargetPath);

  const normWs = normalizeForCompare(workspaceRoot).replace(/\/+$/, '');
  const normTarget = normalizeForCompare(absTarget);

  if (normTarget === normWs || normTarget.startsWith(normWs + '/')) {
    return normTarget.slice(normWs.length + 1);
  }

  const harnessDir = path.join(workspaceRoot, '.harness');
  try {
    const realHarness = normalizeForCompare(fs.realpathSync.native(harnessDir)).replace(/\/+$/, '');
    if (normTarget === realHarness || normTarget.startsWith(realHarness + '/')) {
      const sub = normTarget.slice(realHarness.length + 1);
      return sub ? `.harness/${sub}` : '.harness';
    }
  } catch {
    // Ignore if realpath fails.
  }

  return null;
}

export function defaultGuardrails() {
  return {
    locked_harness_paths: [
      '.harness/AGENTS.md',
      '.harness/configs/**',
      '.harness/skills/**',
      '.harness/tools/**',
    ],
    always_writable_paths: ['.harness/STATUS.md', '.harness/_archive/**'],
    confirm_persona_transitions: ['coder->architect'],
    auto_allow_gh_pr_review: true,
    auto_allow_review_testing: true,
    file_budgets: {
      '.harness/STATUS.md': {
        max_bytes: 14000,
        max_lines: 110,
        hint: 'Archive completed/merged rows into .harness/_archive/CHECKPOINTS_ARCHIVE.md (Rolling Window K=3, active/unmerged modules only, open Critical/High/Medium defects only).',
      },
    },
    blocked_git_patterns: [
      '\\bgit(?:\\s+(?:-[Cc]\\s+(?:"[^"]+"|\'[^\']+\'|\\S+)|--(?:git-dir|work-tree)(?:=|\\s+)\\S+))*\\s+(?:commit|push|merge|rebase|cherry-pick)(?=\\s|$)',
      '\\bgh\\s+pr\\s+(?:create|merge)(?=\\s|$)',
    ],
    blocked_runtime_patterns: [
      {
        pattern: '\\b(?:icacls|takeown|cacls)\\b',
        reason:
          'Harness Guard: Modifying OS/profile ACL permissions to work around sandbox restrictions is blocked. Use the configured local test runner or run the specific command that genuinely needs host/network access via BypassSandbox.',
      },
    ],
    policies: {
      reviewer: { mode: 'allowlist', writable_paths: ['.harness/reports/**', '.harness/evidence/**'] },
      REVIEWER: { mode: 'allowlist', writable_paths: ['.harness/reports/**', '.harness/evidence/**'] },
      architect: {
        mode: 'allowlist',
        writable_paths: ['.harness/tickets/**', '.harness/docs/**', '.harness/reports/**'],
      },
      'QA:verifier:1': {
        mode: 'allowlist',
        writable_paths: ['.harness/reports/**', '.harness/evidence/**', '.harness/tickets/**'],
      },
      'QA:coder:1': {
        mode: 'allowlist',
        writable_paths: ['.harness/reports/**', '.harness/evidence/**', '.harness/tickets/**'],
      },
      'QA:verifier:2': {
        mode: 'allowlist',
        writable_paths: ['tests/e2e/**', '.harness/reports/**', '.harness/evidence/**', '.harness/tickets/**'],
      },
      'QA:coder:2': {
        mode: 'allowlist',
        writable_paths: ['tests/e2e/**', '.harness/reports/**', '.harness/evidence/**', '.harness/tickets/**'],
      },
      'DEV:verifier': {
        mode: 'allowlist',
        writable_paths: ['tests/**', '.harness/reports/**', '.harness/evidence/**', '.harness/tickets/**'],
      },
      'DEV:coder': {
        mode: 'denylist',
        read_only_paths: ['.harness/tickets/**', '.harness/reports/**', '.harness/evidence/**'],
        confirm_paths: ['tests/e2e/**'],
      },
      DEV: {
        mode: 'denylist',
        read_only_paths: ['.harness/tickets/**', '.harness/reports/**', '.harness/evidence/**'],
        confirm_paths: ['tests/e2e/**'],
      },
      QA: {
        mode: 'allowlist',
        writable_paths: ['.harness/reports/**', '.harness/evidence/**', '.harness/tickets/**'],
      },
    },
  };
}

function prefixHarnessPath(p) {
  const clean = String(p || '').replace(/\\/g, '/').replace(/^\/+/, '');
  if (!clean) return '';
  if (clean.startsWith('.harness/')) return clean;
  if (/^(reports|evidence|tickets|docs|configs|skills|tools|STATUS\.md|_archive)(\/|$)/i.test(clean)) {
    return `.harness/${clean}`;
  }
  return clean;
}

function synthesizePoliciesFromRoles(rolesObj, fallbackPolicies) {
  const merged = { ...fallbackPolicies };
  if (!rolesObj || typeof rolesObj !== 'object') return merged;
  for (const [roleName, roleCfg] of Object.entries(rolesObj)) {
    if (!roleCfg || typeof roleCfg !== 'object') continue;
    const key = String(roleName).toUpperCase();
    const ro = Array.isArray(roleCfg.target_read_only_paths) ? roleCfg.target_read_only_paths : [];
    const tw = Array.isArray(roleCfg.target_writable_paths) ? roleCfg.target_writable_paths : [];
    const hw = Array.isArray(roleCfg.harness_writable_paths)
      ? roleCfg.harness_writable_paths.map(prefixHarnessPath).filter(Boolean)
      : [];
    if (ro.length > 0 || hw.length > 0) {
      merged[key] = { mode: 'allowlist', writable_paths: [...tw, ...hw] };
    } else if (tw.length > 0) {
      merged[key] = { mode: 'denylist', read_only_paths: [] };
    }
  }
  return merged;
}

function normalizeRuntimePatterns(entries) {
  if (!Array.isArray(entries)) return [];
  const out = [];
  const seen = new Set();
  for (const item of entries) {
    const pattern = typeof item === 'string' ? item : item?.pattern;
    if (!pattern || typeof pattern !== 'string' || seen.has(pattern)) continue;
    seen.add(pattern);
    const reason =
      typeof item === 'object' && item?.reason
        ? String(item.reason)
        : 'Harness Guard: Command is blocked by workspace runtime guardrails. Check .harness/configs/workspace-config.json for the supported local runner.';
    out.push({ pattern, reason });
  }
  return out;
}

export function loadConfig(workspaceRoot) {
  const defaults = defaultGuardrails();
  const cfgPath = path.join(workspaceRoot, '.harness', 'configs', 'workspace-config.json');
  if (!fs.existsSync(cfgPath)) return defaults;
  try {
    const parsed = JSON.parse(fs.readFileSync(cfgPath, 'utf8'));
    const g = parsed.guardrails || {};
    const policies = g.policies || synthesizePoliciesFromRoles(parsed.roles, defaults.policies);
    const confirmTransitions = Array.isArray(g.confirm_persona_transitions)
      ? g.confirm_persona_transitions.map((s) => String(s).toLowerCase().replace(/\s+/g, ''))
      : defaults.confirm_persona_transitions;
    const runtimeAutoAllow = parsed.runtime?.review_testing_auto_allow?.auto_allow_without_pause;
    return {
      locked_harness_paths: g.locked_harness_paths || defaults.locked_harness_paths,
      always_writable_paths: g.always_writable_paths || defaults.always_writable_paths,
      confirm_persona_transitions: confirmTransitions,
      auto_allow_gh_pr_review:
        g.auto_allow_gh_pr_review !== undefined
          ? Boolean(g.auto_allow_gh_pr_review)
          : defaults.auto_allow_gh_pr_review,
      auto_allow_review_testing:
        g.auto_allow_review_testing !== undefined
          ? Boolean(g.auto_allow_review_testing)
          : runtimeAutoAllow !== undefined
            ? Boolean(runtimeAutoAllow)
            : defaults.auto_allow_review_testing,
      file_budgets: {
        ...defaults.file_budgets,
        ...(g.file_budgets && typeof g.file_budgets === 'object' ? g.file_budgets : {}),
      },
      blocked_git_patterns: Array.from(
        new Set([
          ...defaults.blocked_git_patterns,
          ...(Array.isArray(g.blocked_git_patterns) ? g.blocked_git_patterns : []),
        ])
      ),
      blocked_runtime_patterns: normalizeRuntimePatterns([
        ...(Array.isArray(g.blocked_runtime_patterns) ? g.blocked_runtime_patterns : []),
        ...defaults.blocked_runtime_patterns,
      ]),
      policies,
    };
  } catch {
    return defaults;
  }
}

export function resolvePolicy(policies, activeRole, persona, qaPhase) {
  const candidates = [];
  if (activeRole && persona && qaPhase) candidates.push(`${activeRole}:${persona}:${qaPhase}`);
  if (activeRole && persona) candidates.push(`${activeRole}:${persona}`);
  if (persona) candidates.push(persona);
  if (activeRole) candidates.push(activeRole);
  for (const key of candidates) {
    if (policies && policies[key]) return { key, policy: policies[key] };
  }
  return null;
}

export function loadActiveState(workspaceRoot, guardrails) {
  let statusText = '';
  try {
    statusText = fs.readFileSync(path.join(workspaceRoot, '.harness', 'STATUS.md'), 'utf8');
  } catch {
    return null;
  }
  const fm = parseFrontmatter(statusText);
  const activeRole = String(fm.active_role || '').trim().toUpperCase();
  const persona = extractPersonaSlug(fm.current_persona || '');
  const qaPhase = normalizeQaPhase(fm.qa_phase, activeRole);
  const harnessUnlocked = String(fm.harness_unlocked || '').trim().toLowerCase() === 'true';
  const resolved = resolvePolicy(guardrails.policies, activeRole, persona, qaPhase);
  return {
    activeRole,
    persona,
    rawPersona: fm.current_persona || '',
    qaPhase,
    activeTicket: fm.active_ticket || '',
    harnessUnlocked,
    resolved,
  };
}
