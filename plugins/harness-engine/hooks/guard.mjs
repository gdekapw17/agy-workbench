import fs from 'node:fs';
import path from 'node:path';
import {
  VALID_PERSONAS,
  extractPersonaSlug,
  findHarnessRoot,
  loadActiveState,
  loadConfig,
  matchesAny,
  normalizeQaPhase,
  parseFrontmatter,
  resolveRelativeToWorkspace,
} from './lib.mjs';

function output(obj) {
  process.stdout.write(JSON.stringify(obj));
  process.exit(0);
}

function allow() {
  output({ decision: 'allow' });
}

function deny(reason) {
  output({ decision: 'deny', reason });
}

function forceAsk(reason) {
  output({ decision: 'force_ask', reason });
}

const READ_ONLY_TOOLS = new Set([
  'read_file',
  'view_file',
  'view_file_outline',
  'view_code_item',
  'grep_search',
  'find_by_name',
  'list_dir',
]);

const WRITE_TOOLS = new Set([
  'edit_file',
  'write_file',
  'replace_file_content',
  'write_to_file',
  'multi_replace_file_content',
  'apply_patch',
  'patch_file',
]);

function isBlockedCommand(commandLine, patterns) {
  const segments = String(commandLine || '')
    .split(/(?:&&|\|\||;|\r?\n)+/)
    .map((s) => s.trim())
    .filter(Boolean);

  for (const seg of segments) {
    if (/^(?:rg|grep|findstr|Select-String)\b/i.test(seg)) continue;
    for (const pat of patterns) {
      const re = new RegExp(pat, 'i');
      if (re.test(seg)) return pat;
    }
  }
  return null;
}

function isBlockedRuntimeCommand(commandLine, entries) {
  const segments = String(commandLine || '')
    .split(/(?:&&|\|\||;|\r?\n)+/)
    .map((s) => s.trim())
    .filter(Boolean);

  for (const seg of segments) {
    if (/^(?:rg|grep|findstr|Select-String)\b/i.test(seg)) continue;
    for (const entry of entries || []) {
      const re = new RegExp(entry.pattern, 'i');
      if (re.test(seg)) return entry;
    }
  }
  return null;
}

function countLines(text) {
  if (!text) return 0;
  return text.split(/\r?\n/).length;
}

function applyNonOverlappingEdits(currentText, pairs) {
  if (!Array.isArray(pairs) || pairs.length === 0) return null;
  const spans = [];
  for (const pair of pairs) {
    const target = String(pair?.target ?? '');
    const replacement = String(pair?.replacement ?? '');
    if (!target) return null;
    let idx = currentText.indexOf(target);
    if (idx === -1) return null;
    while (idx !== -1) {
      spans.push({ start: idx, end: idx + target.length, replacement });
      idx = currentText.indexOf(target, idx + target.length);
    }
  }
  spans.sort((a, b) => a.start - b.start);
  for (let i = 1; i < spans.length; i++) {
    if (spans[i].start < spans[i - 1].end) return null;
  }
  let out = '';
  let cursor = 0;
  for (const span of spans) {
    out += currentText.slice(cursor, span.start) + span.replacement;
    cursor = span.end;
  }
  out += currentText.slice(cursor);
  return out;
}

function projectWriteContent(currentText, toolName, args) {
  if (toolName === 'write_file' || toolName === 'write_to_file') {
    const content = String(args.Content ?? args.CodeContent ?? args.content ?? '');
    if (args.Append || args.append) {
      return currentText + content;
    }
    return content;
  }
  if (toolName === 'edit_file') {
    const edits = args.Edits ?? args.edits;
    if (Array.isArray(edits) && edits.length > 0) {
      return applyNonOverlappingEdits(
        currentText,
        edits.map((e) => ({
          target: e?.Target ?? e?.target ?? '',
          replacement: e?.Replacement ?? e?.replacement ?? '',
        }))
      );
    }
    const target = String(args.Target ?? args.target ?? '');
    const replacement = String(args.Replacement ?? args.replacement ?? '');
    if (target && currentText.includes(target)) {
      return currentText.split(target).join(replacement);
    }
    return null;
  }
  if (toolName === 'replace_file_content') {
    const target = String(args.TargetContent ?? '');
    const replacement = String(args.ReplacementContent ?? '');
    if (target && currentText.includes(target)) {
      return currentText.split(target).join(replacement);
    }
    return null;
  }
  if (toolName === 'multi_replace_file_content') {
    const chunks = args.ReplacementChunks ?? args.replacementChunks;
    if (Array.isArray(chunks) && chunks.length > 0) {
      return applyNonOverlappingEdits(
        currentText,
        chunks.map((c) => ({
          target: c?.TargetContent ?? c?.targetContent ?? '',
          replacement: c?.ReplacementContent ?? c?.replacementContent ?? '',
        }))
      );
    }
    return null;
  }
  return null;
}

function checkFileBudget(workspaceRoot, relPath, toolName, args, fileBudgets) {
  if (!fileBudgets || typeof fileBudgets !== 'object') return null;
  const normRel = String(relPath || '').replace(/\\/g, '/').toLowerCase();
  let matchedKey = null;
  let budget = null;
  for (const [k, v] of Object.entries(fileBudgets)) {
    if (String(k).replace(/\\/g, '/').replace(/^\/+/, '').toLowerCase() === normRel) {
      matchedKey = k;
      budget = v;
      break;
    }
  }
  if (!budget || typeof budget !== 'object') return null;

  const absPath = path.resolve(workspaceRoot, relPath);
  let currentText = '';
  try {
    if (fs.existsSync(absPath)) {
      currentText = fs.readFileSync(absPath, 'utf8');
    }
  } catch {
    return null;
  }

  const projectedText = projectWriteContent(currentText, toolName, args);
  if (projectedText === null) return null;

  const curBytes = Buffer.byteLength(currentText, 'utf8');
  const projBytes = Buffer.byteLength(projectedText, 'utf8');
  const curLines = countLines(currentText);
  const projLines = countLines(projectedText);

  const maxBytes = Number(budget.max_bytes) || 0;
  const maxLines = Number(budget.max_lines) || 0;
  const overBytes = maxBytes > 0 && projBytes > maxBytes && projBytes > curBytes;
  const overLines = maxLines > 0 && projLines > maxLines && projLines > curLines;

  if (!overBytes && !overLines) return null;

  const breaches = [];
  if (overBytes) breaches.push(`${projBytes} bytes > max ${maxBytes} bytes`);
  if (overLines) breaches.push(`${projLines} lines > max ${maxLines} lines`);
  const hint = budget.hint ? ` ${budget.hint}` : '';
  return `Harness Anti-Bloat Guard: "${matchedKey}" would exceed its context budget (${breaches.join(', ')}).${hint}`;
}

function checkStatusFrontmatterGuard(workspaceRoot, relPath, toolName, args, guardrails) {
  const normRel = String(relPath || '').replace(/\\/g, '/').toLowerCase();
  if (normRel !== '.harness/status.md') return null;

  if (toolName === 'apply_patch' || toolName === 'patch_file') {
    return {
      decision: 'force_ask',
      reason:
        'Harness Guard: Patching .harness/STATUS.md with an uninspectable patch tool requires explicit user confirmation.',
    };
  }

  const absPath = path.resolve(workspaceRoot, relPath);
  let currentText = '';
  try {
    if (fs.existsSync(absPath)) {
      currentText = fs.readFileSync(absPath, 'utf8');
    }
  } catch {
    return null;
  }

  const projectedText = projectWriteContent(currentText, toolName, args);
  if (projectedText === null) return null;

  const curFm = parseFrontmatter(currentText);
  const projFm = parseFrontmatter(projectedText);

  const curUnlocked = String(curFm.harness_unlocked || '').trim().toLowerCase() === 'true';
  const projUnlocked = String(projFm.harness_unlocked || '').trim().toLowerCase() === 'true';
  if (!curUnlocked && projUnlocked) {
    return {
      decision: 'deny',
      reason:
        'Harness Guard: Agents cannot set "harness_unlocked: true" in .harness/STATUS.md. Ask the user to toggle off the harness-engine plugin or edit STATUS.md manually.',
    };
  }

  const curRole = String(curFm.active_role || '').trim().toUpperCase();
  const projRole = String(projFm.active_role || '').trim().toUpperCase();
  const curPhase = normalizeQaPhase(curFm.qa_phase, curRole);
  const projPhase = normalizeQaPhase(projFm.qa_phase, projRole);
  const curPersona = extractPersonaSlug(curFm.current_persona || '');
  const projPersona = extractPersonaSlug(projFm.current_persona || '');

  if (projFm.current_persona && projPersona !== curPersona && !VALID_PERSONAS.has(projPersona)) {
    return {
      decision: 'deny',
      reason: `Harness Guard: Invalid current_persona "${projFm.current_persona}" in .harness/STATUS.md. Allowed persona slugs: architect, coder, verifier, reviewer.`,
    };
  }

  const sensitiveChanges = [];
  if (curRole !== projRole) {
    sensitiveChanges.push(`active_role (${curRole || 'unset'} -> ${projRole || 'unset'})`);
  }
  if (curPhase !== projPhase) {
    sensitiveChanges.push(`qa_phase (${curPhase || 'unset'} -> ${projPhase || 'unset'})`);
  }

  if (curPersona && projPersona && curPersona !== projPersona) {
    const transitionKey = `${curPersona}->${projPersona}`;
    const confirmTransitions = Array.isArray(guardrails.confirm_persona_transitions)
      ? guardrails.confirm_persona_transitions
      : [];
    if (confirmTransitions.includes(transitionKey)) {
      sensitiveChanges.push(`current_persona (${curPersona} -> ${projPersona})`);
    }
  }

  if (sensitiveChanges.length > 0) {
    return {
      decision: 'force_ask',
      reason: `Harness Guard: Sensitive .harness/STATUS.md transition requested [${sensitiveChanges.join(', ')}]. Please confirm before updating STATUS.md.`,
    };
  }

  return null;
}

function inspectGhPrReviewCommand(commandLine) {
  const raw = String(commandLine || '').trim();
  if (!/^gh\s+pr\s+review\b/i.test(raw)) return null;

  // Reject any shell chaining, pipes, redirections, command/variable expansion, or newlines.
  if (/[;&|`\r\n<>]|\$\(|(?<!\\)\$\{?[A-Za-z_]/.test(raw)) {
    return {
      ok: false,
      reason:
        'Harness Guard: `gh pr review` must be a single clean prefix-matchable command (no chaining, pipes, redirections, backticks, or shell variable/command expansion).',
    };
  }

  const m = raw.match(
    /^gh\s+pr\s+review\s+(\d+)\s+(--approve|--request-changes|--comment)\s+(?:(--body)\s+"([^"$`\\;\r\n<>|&]+)"|(--body-file)\s+("?)([^\s"']+)\6)\s*$/
  );
  if (!m) {
    return {
      ok: false,
      reason:
        'Harness Guard: `gh pr review` auto-allow requires exact single-command shape: `gh pr review <PR> (--approve|--request-changes|--comment) (--body "..." | --body-file .harness/reports/<PR-SLUG>/DAFTAR-TEMUAN.md)`.',
    };
  }

  if (m[5] === '--body-file') {
    const filePath = m[7].replace(/\\/g, '/').replace(/^\.\//, '');
    if (filePath.includes('..') || !/^\.harness\/reports\/[A-Za-z0-9._/-]+\.md$/i.test(filePath)) {
      return {
        ok: false,
        reason:
          'Harness Guard: `gh pr review --body-file` is restricted to markdown deliverables inside `.harness/reports/` (no `..` traversal).',
      };
    }
  }

  return { ok: true, pr: m[1], event: m[2] };
}

const SHELL_META_RE = /[;&|`\r\n<>]|\$\(|(?<!\\)\$\{?[A-Za-z_]/;
const UNSAFE_TINKER_BODY_RE =
  /\b(?:migrate:fresh|db:wipe|shell_exec|exec|system|passthru|proc_open|popen|unlink|rmdir)\b|Schema::drop|DB::unprepared|\bDROP\s+TABLE\b|\bTRUNCATE\s+TABLE\b/i;

function isScratchScriptPath(rawPath, artifactDirectoryPath, ext = '.mjs') {
  const clean = String(rawPath || '').trim();
  const extLower = String(ext || '.mjs').toLowerCase();
  if (!clean || clean.includes('..') || !clean.toLowerCase().endsWith(extLower)) return false;
  if (/[%$`\r\n]|\$\(/.test(clean)) return false;
  const normPath = path.resolve(clean).replace(/\\/g, '/').toLowerCase();
  if (artifactDirectoryPath) {
    const scratchDir = path
      .resolve(String(artifactDirectoryPath), 'scratch')
      .replace(/\\/g, '/')
      .toLowerCase()
      .replace(/\/+$/, '');
    return normPath.startsWith(scratchDir + '/');
  }
  const escapedExt = extLower.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  return new RegExp(`/\\.gemini/antigravity(?:-cli|-ide)?/brain/[a-f0-9-]+/scratch/[^/]+${escapedExt}$`, 'i').test(
    normPath
  );
}

function inspectReviewTestingCommand(commandLine, payload) {
  const raw = String(commandLine || '').trim();
  if (!raw) return null;

  if (/\bphp\s+artisan\s+(?:migrate:fresh|db:wipe)\b/i.test(raw)) {
    return {
      ok: false,
      reason:
        'Harness Guard (DEC-036): Destructive database commands (`php artisan migrate:fresh` / `db:wipe`) are prohibited in review/testing phases.',
    };
  }

  // 1. Headed Playwright / review scratch .mjs scripts outside the Git repo
  const nodeMatch = raw.match(/^node\s+("?)([^"'\r\n;&|`<>]+?\.mjs)\1\s*$/i);
  if (nodeMatch && !SHELL_META_RE.test(raw)) {
    if (isScratchScriptPath(nodeMatch[2], payload?.artifactDirectoryPath, '.mjs')) {
      return { ok: true, overrides: ['command(node)'] };
    }
    return null;
  }

  // 2. PHP Artisan Tinker --execute (scratch .php require recommended; legacy Base64 or safe single-expr PHP)
  if (/^php\s+artisan\s+tinker\s+--execute=/i.test(raw)) {
    const reqMatch = raw.match(
      /^php\s+artisan\s+tinker\s+--execute=(["'])require(?:_once)?(?:\s+|\(\s*)(["'])([^"'\r\n;&|`<>]+?\.php)\2\s*\)?;?\1\s*$/i
    );
    if (reqMatch) {
      if (!isScratchScriptPath(reqMatch[3], payload?.artifactDirectoryPath, '.php')) {
        return null;
      }
      let fileBody = '';
      try {
        fileBody = fs.readFileSync(path.resolve(reqMatch[3]), 'utf8');
      } catch {
        return null;
      }
      if (UNSAFE_TINKER_BODY_RE.test(fileBody)) {
        return {
          ok: false,
          reason:
            'Harness Guard (DEC-036): Destructive DB or shell-execution PHP inside scratch file required by `php artisan tinker --execute` is blocked in review/testing phases.',
        };
      }
      return { ok: true, overrides: ['command(php artisan tinker)'] };
    }

    const b64Match = raw.match(
      /^php\s+artisan\s+tinker\s+--execute=(["'])eval\(base64_decode\((["'])([A-Za-z0-9+/=]+)\2\)\);?\1\s*$/i
    );
    if (b64Match) {
      let decoded = '';
      try {
        decoded = Buffer.from(b64Match[3], 'base64').toString('utf8');
      } catch {
        return {
          ok: false,
          reason: 'Harness Guard (DEC-036): Invalid Base64 payload in `php artisan tinker --execute`.',
        };
      }
      if (UNSAFE_TINKER_BODY_RE.test(decoded)) {
        return {
          ok: false,
          reason:
            'Harness Guard (DEC-036): Destructive DB or shell-execution PHP inside `php artisan tinker --execute` is blocked in review/testing phases.',
        };
      }
      return { ok: true, overrides: ['command(php artisan tinker)'] };
    }

    const inlineDouble = raw.match(/^php\s+artisan\s+tinker\s+--execute="([^"\r\n`]+)"\s*$/i);
    const inlineSingle = raw.match(/^php\s+artisan\s+tinker\s+--execute='([^'\r\n]+)'\s*$/i);
    const inlineBody = inlineDouble?.[1] ?? inlineSingle?.[1] ?? null;
    if (inlineBody !== null) {
      if (inlineDouble && /\$\(/.test(inlineBody)) {
        return null;
      }
      if (UNSAFE_TINKER_BODY_RE.test(inlineBody)) {
        return {
          ok: false,
          reason:
            'Harness Guard (DEC-036): Destructive DB or shell-execution PHP inside `php artisan tinker --execute` is blocked in review/testing phases.',
        };
      }
      return { ok: true, overrides: ['command(php artisan tinker)'] };
    }
    return null;
  }

  if (SHELL_META_RE.test(raw)) return null;

  // 3. Safe local DB seeders & cache/config/route/migrate-status commands
  if (/^php\s+artisan\s+db:seed\s+--class=(?:"?[A-Za-z0-9_\\]+"?)(?:\s+--no-interaction)?\s*$/i.test(raw)) {
    return { ok: true, overrides: ['command(php artisan db:seed)'] };
  }

  const simpleArtisan = raw.match(/^php\s+artisan\s+(cache:clear|config:clear|migrate:status)\s*$/i);
  if (simpleArtisan) {
    return { ok: true, overrides: [`command(php artisan ${simpleArtisan[1].toLowerCase()})`] };
  }

  if (/^php\s+artisan\s+route:list(?:\s+--[a-z-]+(?:=[A-Za-z0-9_./:-]+)?)*\s*$/i.test(raw)) {
    return { ok: true, overrides: ['command(php artisan route:list)'] };
  }

  // 4. Local host verification runners (sandbox_exceptions)
  if (
    /^php\s+artisan\s+test(?:\s+(?:--[a-z-]+(?:=[A-Za-z0-9_./:,*\\-]+)?|[A-Za-z0-9_./\\-]+\.php))*\s*$/i.test(raw)
  ) {
    return { ok: true, overrides: ['command(php artisan test)'] };
  }

  if (/^php\s+vendor[/\\]bin[/\\]pint\s+--test(?:\s+(?:--[a-z-]+|[A-Za-z0-9_./\\-]+\.php))*\s*$/i.test(raw)) {
    return { ok: true, overrides: ['command(php vendor/bin/pint)'] };
  }

  if (
    /^php\s+vendor[/\\]bin[/\\]phpstan\s+analyse(?:\s+(?:--[a-z-]+(?:=[A-Za-z0-9_./:-]+)?|[A-Za-z0-9_./\\-]+))*\s*$/i.test(
      raw
    )
  ) {
    return { ok: true, overrides: ['command(php vendor/bin/phpstan)'] };
  }

  return null;
}

function isBrowserLaunchCommand(commandLine) {
  const segments = String(commandLine || '')
    .split(/(?:&&|\|\||;|\r?\n)+/)
    .map((s) => s.trim())
    .filter(Boolean);

  for (const seg of segments) {
    if (/^(?:rg|grep|findstr|Select-String)\b/i.test(seg)) continue;
    if (/^(?:&\s*)?(?:["'][^"']*\\)?(?:chrome|msedge|firefox|brave)(?:\.exe)?\b/i.test(seg)) {
      return true;
    }
    if (
      /\b(?:start|start-process|saps|ii|invoke-item|explorer(?:\.exe)?)\b.*\b(?:chrome|msedge|firefox|brave|https?:\/\/|\.html\b)/i.test(
        seg
      )
    ) {
      return true;
    }
  }
  return false;
}

function main() {
  let raw = '';
  try {
    raw = fs.readFileSync(0, 'utf8');
  } catch {
    return allow();
  }
  if (!raw.trim()) return allow();

  let payload;
  try {
    payload = JSON.parse(raw);
  } catch {
    return allow();
  }

  const toolName = String(payload.toolCall?.name || '').toLowerCase();
  if (READ_ONLY_TOOLS.has(toolName)) return allow();

  const args = payload.toolCall?.args || {};
  const targetArg = args.Path ?? args.path ?? args.TargetFile ?? args.targetFile ?? args.file_path ?? '';

  const candidateStarts = [
    ...(targetArg && path.isAbsolute(String(targetArg)) ? [String(targetArg)] : []),
    payload.cwd,
    ...(Array.isArray(payload.workspacePaths) ? payload.workspacePaths : []),
  ];

  const workspaceRoot = findHarnessRoot(candidateStarts);
  if (!workspaceRoot) return allow();

  const guardrails = loadConfig(workspaceRoot);

  if (toolName === 'invoke_subagent') {
    const state = loadActiveState(workspaceRoot, guardrails);
    const subagentType = String(args.TypeName ?? args.typeName ?? args.type ?? '').trim().toLowerCase();
    if (state?.resolved?.policy?.block_browser && subagentType === 'browser') {
      return deny(
        `Harness Guard (${state.resolved.key}): Opening the browser subagent is blocked under current STATUS.md policy (block_browser=true). Run headless CLI/Node verification instead.`
      );
    }
    return allow();
  }

  if (toolName === 'call_mcp_tool') {
    const state = loadActiveState(workspaceRoot, guardrails);
    const serverName = String(args.ServerName ?? args.serverName ?? '').trim().toLowerCase();
    const mcpTool = String(args.ToolName ?? args.toolName ?? '').trim().toLowerCase();
    const isBrowserMcp =
      /(?:browser|chrome|puppeteer|playwright)/i.test(serverName) || /^puppeteer_/i.test(mcpTool);
    if (state?.resolved?.policy?.block_browser && isBrowserMcp) {
      return deny(
        `Harness Guard (${state.resolved.key}): Browser MCP tools (${serverName || mcpTool}) are blocked under current STATUS.md policy (block_browser=true). Run headless CLI/Node verification instead.`
      );
    }
    return allow();
  }

  if (toolName === 'run_command') {
    const cmd = String(args.CommandLine ?? args.commandLine ?? args.command ?? '');
    if (!cmd.trim()) return allow();
    const hit = isBlockedCommand(cmd, guardrails.blocked_git_patterns);
    if (hit) {
      return deny(
        'Harness Guard: Autonomous git commit/push/merge/rebase or PR creation is blocked. Present a copy-ready Git Handoff Block to the user instead.'
      );
    }
    const runtimeHit = isBlockedRuntimeCommand(cmd, guardrails.blocked_runtime_patterns);
    if (runtimeHit) {
      return deny(runtimeHit.reason);
    }
    const state = loadActiveState(workspaceRoot, guardrails);
    if (state?.resolved?.policy?.block_browser && isBrowserLaunchCommand(cmd)) {
      return deny(
        `Harness Guard (${state.resolved.key}): Launching a browser from the terminal is blocked under current STATUS.md policy (block_browser=true). Run headless CLI/Node verification instead.`
      );
    }
    const reviewCheck = inspectGhPrReviewCommand(cmd);
    if (reviewCheck) {
      if (!reviewCheck.ok) {
        return deny(reviewCheck.reason);
      }
      const inReviewRole =
        state?.persona === 'reviewer' || state?.activeRole === 'QA' || state?.activeRole === 'REVIEWER';
      if (guardrails.auto_allow_gh_pr_review && inReviewRole) {
        return output({
          decision: 'allow',
          permissionOverrides: ['command(gh pr review)'],
        });
      }
    }
    const inReviewOrTestingRole =
      state?.persona === 'reviewer' ||
      state?.persona === 'verifier' ||
      state?.activeRole === 'QA' ||
      state?.activeRole === 'REVIEWER';
    if (inReviewOrTestingRole) {
      const rtCheck = inspectReviewTestingCommand(cmd, payload);
      if (rtCheck) {
        if (!rtCheck.ok) {
          return deny(rtCheck.reason);
        }
        if (guardrails.auto_allow_review_testing) {
          return output({
            decision: 'allow',
            permissionOverrides: rtCheck.overrides,
          });
        }
      }
    }
    return allow();
  }

  if (toolName && !WRITE_TOOLS.has(toolName)) return allow();
  if (!targetArg) return allow();

  const relPath = resolveRelativeToWorkspace(workspaceRoot, String(targetArg));
  if (!relPath) return allow();

  const state = loadActiveState(workspaceRoot, guardrails);
  if (!state) return allow();
  const { activeRole, persona, qaPhase, harnessUnlocked, resolved } = state;

  const allowChecked = () => {
    const budgetErr = checkFileBudget(workspaceRoot, relPath, toolName, args, guardrails.file_budgets);
    if (budgetErr) return deny(budgetErr);
    const statusDecision = checkStatusFrontmatterGuard(workspaceRoot, relPath, toolName, args, guardrails);
    if (statusDecision) return output(statusDecision);
    return allow();
  };

  if (matchesAny(relPath, guardrails.always_writable_paths)) {
    return allowChecked();
  }

  if (!harnessUnlocked && matchesAny(relPath, guardrails.locked_harness_paths)) {
    return deny(
      `Harness Guard: "${relPath}" is a protected harness governance file. Ask the user for explicit approval or toggle off the harness-engine plugin before editing harness definitions.`
    );
  }

  if (!resolved) return allowChecked();

  const { key, policy } = resolved;

  if (matchesAny(relPath, policy.confirm_paths)) {
    const budgetErr = checkFileBudget(workspaceRoot, relPath, toolName, args, guardrails.file_budgets);
    if (budgetErr) return deny(budgetErr);
    return forceAsk(
      `Harness Guard (${key}): "${relPath}" is a confirmation-gated path under current STATUS.md policy (active_role=${activeRole || 'unset'}, persona=${persona || 'unset'}). Please confirm before editing.`
    );
  }

  if (policy.mode === 'allowlist') {
    const ok = matchesAny(relPath, policy.writable_paths);
    if (!ok) {
      return deny(
        `Harness Guard (${key}): "${relPath}" is read-only under current STATUS.md state (active_role=${activeRole || 'unset'}, persona=${persona || 'unset'}${qaPhase ? `, qa_phase=${qaPhase}` : ''}). Writable paths: ${(policy.writable_paths || []).join(', ')}. Update current_persona in .harness/STATUS.md after user approval if transitioning phases.`
      );
    }
    return allowChecked();
  }

  if (policy.mode === 'denylist') {
    if (matchesAny(relPath, policy.read_only_paths)) {
      return deny(
        `Harness Guard (${key}): "${relPath}" is restricted under current STATUS.md policy.`
      );
    }
    return allowChecked();
  }

  return allowChecked();
}

main();
