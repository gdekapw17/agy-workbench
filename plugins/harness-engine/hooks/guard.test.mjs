import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const pluginRoot = path.resolve(__dirname, '..');
const guardScript = path.join(__dirname, 'guard.mjs');
const syncScript = path.join(__dirname, 'persona-sync.mjs');

function runHook(scriptPath, payload, envExtra = {}) {
  const res = spawnSync(process.execPath, [scriptPath], {
    input: JSON.stringify(payload),
    encoding: 'utf8',
    env: { ...process.env, ...envExtra },
  });
  assert.equal(res.status, 0, `Hook exited with ${res.status}: ${res.stderr}`);
  return JSON.parse(res.stdout || '{}');
}

function createTempHarness({ role = 'DEV', persona = 'Architect / Planner (architect)', qaPhase = '' } = {}) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'harness-test-'));
  fs.mkdirSync(path.join(dir, '.harness', 'configs'), { recursive: true });
  fs.mkdirSync(path.join(dir, '.harness', 'skills', 'dev'), { recursive: true });
  fs.mkdirSync(path.join(dir, '.harness', 'skills', 'qa'), { recursive: true });
  fs.writeFileSync(path.join(dir, '.harness', 'AGENTS.md'), '# AGENTS\n', 'utf8');
  fs.writeFileSync(path.join(dir, '.harness', 'skills', 'dev', 'dev-workflow.md'), '# DEV\n', 'utf8');
  fs.writeFileSync(path.join(dir, '.harness', 'skills', 'qa', 'evidence-protocol.md'), '# EVID\n', 'utf8');
  fs.writeFileSync(path.join(dir, '.harness', 'skills', 'qa', 'pr-review-triage-rubric.md'), '# PR\n', 'utf8');

  const writeStatus = ({ activeRole = role, currentPersona = persona, phase = qaPhase } = {}) => {
    const fm = [
      '---',
      `active_role: ${activeRole}`,
      `current_persona: "${currentPersona}"`,
      ...(phase ? [`qa_phase: ${phase}`] : []),
      '---',
      '',
      '# STATUS',
      'Body line 1',
      '',
    ].join('\n');
    fs.writeFileSync(path.join(dir, '.harness', 'STATUS.md'), fm, 'utf8');
  };

  writeStatus();
  return { dir, writeStatus, cleanup: () => fs.rmSync(dir, { recursive: true, force: true }) };
}

test('Plugin JSON files are valid JSON', () => {
  const hooksJson = JSON.parse(fs.readFileSync(path.join(pluginRoot, 'hooks.json'), 'utf8'));
  const pluginJson = JSON.parse(fs.readFileSync(path.join(pluginRoot, 'plugin.json'), 'utf8'));
  assert.ok(Array.isArray(hooksJson['harness-guard'].SessionStart));
  assert.ok(Array.isArray(hooksJson['harness-guard'].PreInvocation));
  assert.ok(Array.isArray(hooksJson['harness-guard'].PreToolUse));
  assert.equal(pluginJson.name, 'harness-engine');
});

test('guard.mjs: architect -> coder is allowed, coder -> architect requires force_ask (single & Edits[])', () => {
  const ws = createTempHarness({ role: 'DEV', persona: 'Architect / Planner (architect)' });
  try {
    const statusPath = path.join(ws.dir, '.harness', 'STATUS.md');

    const resAllow = runHook(guardScript, {
      cwd: ws.dir,
      toolCall: {
        name: 'edit_file',
        args: {
          Path: statusPath,
          Target: 'current_persona: "Architect / Planner (architect)"',
          Replacement: 'current_persona: "Coder / Implementer (coder)"',
        },
      },
    });
    assert.equal(resAllow.decision, 'allow');

    ws.writeStatus({ activeRole: 'DEV', currentPersona: 'Coder / Implementer (coder)' });

    const resReverseSingle = runHook(guardScript, {
      cwd: ws.dir,
      toolCall: {
        name: 'edit_file',
        args: {
          Path: statusPath,
          Target: 'current_persona: "Coder / Implementer (coder)"',
          Replacement: 'current_persona: "Architect / Planner (architect)"',
        },
      },
    });
    assert.equal(resReverseSingle.decision, 'force_ask');
    assert.match(resReverseSingle.reason, /coder -> architect/i);

    const resReverseEdits = runHook(guardScript, {
      cwd: ws.dir,
      toolCall: {
        name: 'edit_file',
        args: {
          Path: statusPath,
          Edits: [
            {
              Target: 'current_persona: "Coder / Implementer (coder)"',
              Replacement: 'current_persona: "Architect / Planner (architect)"',
            },
            { Target: 'Body line 1', Replacement: 'Body line 2' },
          ],
        },
      },
    });
    assert.equal(resReverseEdits.decision, 'force_ask');
    assert.match(resReverseEdits.reason, /coder -> architect/i);
  } finally {
    ws.cleanup();
  }
});

test('guard.mjs: blocks harness_unlocked self-escalation, invalid persona enum, and gates active_role/qa_phase', () => {
  const ws = createTempHarness({ role: 'QA', persona: 'Architect / Planner (architect)', qaPhase: '1' });
  try {
    const statusPath = path.join(ws.dir, '.harness', 'STATUS.md');

    const resUnlock = runHook(guardScript, {
      cwd: ws.dir,
      toolCall: {
        name: 'edit_file',
        args: {
          Path: statusPath,
          Target: 'qa_phase: 1',
          Replacement: 'qa_phase: 1\nharness_unlocked: true',
        },
      },
    });
    assert.equal(resUnlock.decision, 'deny');
    assert.match(resUnlock.reason, /harness_unlocked/i);

    const resTypo = runHook(guardScript, {
      cwd: ws.dir,
      toolCall: {
        name: 'edit_file',
        args: {
          Path: statusPath,
          Target: 'current_persona: "Architect / Planner (architect)"',
          Replacement: 'current_persona: "SuperAdmin (admin)"',
        },
      },
    });
    assert.equal(resTypo.decision, 'deny');
    assert.match(resTypo.reason, /Invalid current_persona/i);

    const resRole = runHook(guardScript, {
      cwd: ws.dir,
      toolCall: {
        name: 'edit_file',
        args: {
          Path: statusPath,
          Target: 'active_role: QA',
          Replacement: 'active_role: DEV',
        },
      },
    });
    assert.equal(resRole.decision, 'force_ask');
    assert.match(resRole.reason, /active_role/i);

    const resPhase = runHook(guardScript, {
      cwd: ws.dir,
      toolCall: {
        name: 'edit_file',
        args: {
          Path: statusPath,
          Target: 'qa_phase: 1',
          Replacement: 'qa_phase: 2',
        },
      },
    });
    assert.equal(resPhase.decision, 'force_ask');
    assert.match(resPhase.reason, /qa_phase/i);

    const resPatch = runHook(guardScript, {
      cwd: ws.dir,
      toolCall: {
        name: 'apply_patch',
        args: { Path: statusPath },
      },
    });
    assert.equal(resPatch.decision, 'force_ask');
  } finally {
    ws.cleanup();
  }
});

test('guard.mjs: DEV:coder enforces read_only_paths, confirm_paths, and allows app code + architect browser', () => {
  const ws = createTempHarness({ role: 'DEV', persona: 'Coder / Implementer (coder)' });
  try {
    const resApp = runHook(guardScript, {
      cwd: ws.dir,
      toolCall: { name: 'edit_file', args: { Path: path.join(ws.dir, 'app', 'Models', 'User.php') } },
    });
    assert.equal(resApp.decision, 'allow');

    const resReport = runHook(guardScript, {
      cwd: ws.dir,
      toolCall: { name: 'write_file', args: { Path: path.join(ws.dir, '.harness', 'reports', 'R1.md') } },
    });
    assert.equal(resReport.decision, 'deny');

    const resE2e = runHook(guardScript, {
      cwd: ws.dir,
      toolCall: { name: 'edit_file', args: { Path: path.join(ws.dir, 'tests', 'e2e', 'auth.spec.ts') } },
    });
    assert.equal(resE2e.decision, 'force_ask');
    assert.match(resE2e.reason, /confirmation-gated/i);

    ws.writeStatus({ activeRole: 'DEV', currentPersona: 'Architect / Planner (architect)' });
    const resBrowser = runHook(guardScript, {
      cwd: ws.dir,
      toolCall: { name: 'invoke_subagent', args: { TypeName: 'browser' } },
    });
    assert.equal(resBrowser.decision, 'allow');
  } finally {
    ws.cleanup();
  }
});

test('persona-sync.mjs: injects on SessionStart, deduplicates unchanged PreInvocation, and injects on switch', () => {
  const ws = createTempHarness({ role: 'DEV', persona: 'Architect / Planner (architect)' });
  const dataDir = fs.mkdtempSync(path.join(os.tmpdir(), 'harness-data-'));
  const convId = 'test-conv-persona-sync-001';
  try {
    const env = { PLUGIN_DATA: dataDir };

    // 1. SessionStart -> injects architect framing
    const s1 = runHook(
      syncScript,
      { cwd: ws.dir, conversationId: convId, hookEventName: 'SessionStart' },
      env
    );
    assert.equal(s1.injectSteps?.length, 1);
    const msg1 = s1.injectSteps[0].systemMessage;
    assert.match(msg1.systemMessage, /Harness Persona Active.*architect/i);
    assert.match(msg1.systemMessage, /Zero Code Before Plan/i);
    assert.match(msg1.systemMessage, /Window Sizing/i);
    assert.match(msg1.metadata.user_markdown, /Harness Persona Active/);

    // 2. PreInvocation with same state -> empty object (0 token spam)
    const s2 = runHook(
      syncScript,
      { cwd: ws.dir, conversationId: convId, hookEventName: 'PreInvocation' },
      env
    );
    assert.deepEqual(s2, {});

    // 3. Switch architect -> coder -> injects coder framing
    ws.writeStatus({ activeRole: 'DEV', currentPersona: 'Coder / Implementer (coder)' });
    const s3 = runHook(
      syncScript,
      { cwd: ws.dir, conversationId: convId, hookEventName: 'PreInvocation' },
      env
    );
    assert.equal(s3.injectSteps?.length, 1);
    assert.match(s3.injectSteps[0].systemMessage.systemMessage, /Harness Persona Switch.*coder/i);
    assert.match(s3.injectSteps[0].systemMessage.metadata.user_markdown, /Harness Persona Switched/);

    // 4. Switch coder -> verifier -> injects verifier framing + Anti-Bias Notice
    ws.writeStatus({ activeRole: 'DEV', currentPersona: 'Verifier / Runner (verifier)' });
    const s4 = runHook(
      syncScript,
      { cwd: ws.dir, conversationId: convId, hookEventName: 'PreInvocation' },
      env
    );
    assert.equal(s4.injectSteps?.length, 1);
    assert.match(s4.injectSteps[0].systemMessage.systemMessage, /Anti-Bias Notice/i);
    assert.match(s4.injectSteps[0].systemMessage.systemMessage, /Absolute QA Integrity/i);

    // 5. Repeat PreInvocation on verifier -> empty object
    const s5 = runHook(
      syncScript,
      { cwd: ws.dir, conversationId: convId, hookEventName: 'PreInvocation' },
      env
    );
    assert.deepEqual(s5, {});

    // 6. Non-harness folder -> empty object
    const nonHarness = fs.mkdtempSync(path.join(os.tmpdir(), 'no-harness-'));
    try {
      const s6 = runHook(
        syncScript,
        { cwd: nonHarness, conversationId: convId, hookEventName: 'SessionStart' },
        env
      );
      assert.deepEqual(s6, {});
    } finally {
      fs.rmSync(nonHarness, { recursive: true, force: true });
    }
  } finally {
    ws.cleanup();
    fs.rmSync(dataDir, { recursive: true, force: true });
  }
});

test('guard.mjs: auto-allows clean gh pr review in reviewer mode and blocks unsafe shapes', () => {
  const ws = createTempHarness({ role: 'QA', persona: 'PR Reviewer / Code Auditor (reviewer)', qaPhase: '1' });
  try {
    const resApprove = runHook(guardScript, {
      cwd: ws.dir,
      toolCall: {
        name: 'run_command',
        args: { CommandLine: 'gh pr review 437 --approve --body "🟢 Ready to merge"' },
      },
    });
    assert.equal(resApprove.decision, 'allow');
    assert.deepEqual(resApprove.permissionOverrides, ['command(gh pr review)']);

    const resApproveNotes = runHook(guardScript, {
      cwd: ws.dir,
      toolCall: {
        name: 'run_command',
        args: {
          CommandLine:
            'gh pr review 437 --approve --body "🟡 Ready to merge dengan catatan: PR437-02 (minor UX)"',
        },
      },
    });
    assert.equal(resApproveNotes.decision, 'allow');
    assert.deepEqual(resApproveNotes.permissionOverrides, ['command(gh pr review)']);

    const resApproveBodyFile = runHook(guardScript, {
      cwd: ws.dir,
      toolCall: {
        name: 'run_command',
        args: {
          CommandLine:
            'gh pr review 441 --approve --body-file .harness/reports/PR-441/REVIEW-BODY.md',
        },
      },
    });
    assert.equal(resApproveBodyFile.decision, 'allow');
    assert.deepEqual(resApproveBodyFile.permissionOverrides, ['command(gh pr review)']);

    const resReqChanges = runHook(guardScript, {
      cwd: ws.dir,
      toolCall: {
        name: 'run_command',
        args: {
          CommandLine:
            'gh pr review 437 --request-changes --body-file .harness/reports/PR-437/DAFTAR-TEMUAN.md',
        },
      },
    });
    assert.equal(resReqChanges.decision, 'allow');
    assert.deepEqual(resReqChanges.permissionOverrides, ['command(gh pr review)']);

    const resChained = runHook(guardScript, {
      cwd: ws.dir,
      toolCall: {
        name: 'run_command',
        args: { CommandLine: 'gh pr review 437 --approve --body "Ready to merge"; echo pwn' },
      },
    });
    assert.equal(resChained.decision, 'deny');

    const resUnsafeFile = runHook(guardScript, {
      cwd: ws.dir,
      toolCall: {
        name: 'run_command',
        args: { CommandLine: 'gh pr review 437 --request-changes --body-file .env' },
      },
    });
    assert.equal(resUnsafeFile.decision, 'deny');

    const resTraversal = runHook(guardScript, {
      cwd: ws.dir,
      toolCall: {
        name: 'run_command',
        args: {
          CommandLine: 'gh pr review 437 --request-changes --body-file .harness/reports/../STATUS.md',
        },
      },
    });
    assert.equal(resTraversal.decision, 'deny');

    // Non-reviewer DEV:coder does not receive auto-allow permissionOverrides
    ws.writeStatus({ activeRole: 'DEV', currentPersona: 'Coder / Implementer (coder)' });
    const resDev = runHook(guardScript, {
      cwd: ws.dir,
      toolCall: {
        name: 'run_command',
        args: { CommandLine: 'gh pr review 437 --approve --body "Ready to merge"' },
      },
    });
    assert.equal(resDev.decision, 'allow');
    assert.equal(resDev.permissionOverrides, undefined);
  } finally {
    ws.cleanup();
  }
});

test('guard.mjs: auto-allows safe DEC-036 scratch .mjs, artisan seeder/tinker, and host runners in review/QA mode', () => {
  const ws = createTempHarness({ role: 'QA', persona: 'PR Reviewer / Code Auditor (reviewer)', qaPhase: '1' });
  const artifactDir = fs.mkdtempSync(path.join(os.tmpdir(), 'agy-artifact-'));
  const scratchScript = path.join(artifactDir, 'scratch', 'probe-pr438.mjs');
  try {
    // 1. Scratch .mjs inside artifactDir/scratch -> auto-allow
    const resMjs = runHook(guardScript, {
      cwd: ws.dir,
      artifactDirectoryPath: artifactDir,
      toolCall: {
        name: 'run_command',
        args: { CommandLine: `node ${scratchScript}` },
      },
    });
    assert.equal(resMjs.decision, 'allow');
    assert.deepEqual(resMjs.permissionOverrides, ['command(node)']);

    // 2. node .mjs outside artifactDir/scratch -> no permissionOverrides
    const resOutsideMjs = runHook(guardScript, {
      cwd: ws.dir,
      artifactDirectoryPath: artifactDir,
      toolCall: {
        name: 'run_command',
        args: { CommandLine: `node ${path.join(ws.dir, 'scripts', 'evil.mjs')}` },
      },
    });
    assert.equal(resOutsideMjs.decision, 'allow');
    assert.equal(resOutsideMjs.permissionOverrides, undefined);

    // 3. Chained scratch .mjs -> no permissionOverrides
    const resChainedMjs = runHook(guardScript, {
      cwd: ws.dir,
      artifactDirectoryPath: artifactDir,
      toolCall: {
        name: 'run_command',
        args: { CommandLine: `node ${scratchScript}; echo pwn` },
      },
    });
    assert.equal(resChainedMjs.decision, 'allow');
    assert.equal(resChainedMjs.permissionOverrides, undefined);

    // 4. Scratch .php tinker via require (safe -> auto-allow; unsafe -> deny; outside scratch -> no overrides)
    const scratchDir = path.join(artifactDir, 'scratch');
    fs.mkdirSync(scratchDir, { recursive: true });
    const safePhp = path.join(scratchDir, 'check-seo.php');
    const evilPhp = path.join(scratchDir, 'evil-check.php');
    fs.writeFileSync(safePhp, "<?php\n$u = App\\Models\\User::first();\necho json_encode(['id' => $u?->id]);\n", 'utf8');
    fs.writeFileSync(evilPhp, "<?php\nshell_exec('whoami');\n", 'utf8');

    const resTinkerPhpSafe = runHook(guardScript, {
      cwd: ws.dir,
      artifactDirectoryPath: artifactDir,
      toolCall: {
        name: 'run_command',
        args: { CommandLine: `php artisan tinker --execute="require '${safePhp.replace(/\\/g, '/')}';"` },
      },
    });
    assert.equal(resTinkerPhpSafe.decision, 'allow');
    assert.deepEqual(resTinkerPhpSafe.permissionOverrides, ['command(php artisan tinker)']);

    const resTinkerPhpEvil = runHook(guardScript, {
      cwd: ws.dir,
      artifactDirectoryPath: artifactDir,
      toolCall: {
        name: 'run_command',
        args: { CommandLine: `php artisan tinker --execute="require '${evilPhp.replace(/\\/g, '/')}';"` },
      },
    });
    assert.equal(resTinkerPhpEvil.decision, 'deny');
    assert.match(resTinkerPhpEvil.reason, /DEC-036/i);

    const resTinkerPhpOutside = runHook(guardScript, {
      cwd: ws.dir,
      artifactDirectoryPath: artifactDir,
      toolCall: {
        name: 'run_command',
        args: { CommandLine: `php artisan tinker --execute="require '${path.join(ws.dir, 'artisan.php').replace(/\\/g, '/')}';"` },
      },
    });
    assert.equal(resTinkerPhpOutside.decision, 'allow');
    assert.equal(resTinkerPhpOutside.permissionOverrides, undefined);

    // 4b. Legacy Base64 tinker (safe PHP) -> auto-allow
    const safeB64 = Buffer.from("$u = App\\Models\\User::first(); echo $u->id;", 'utf8').toString('base64');
    const resTinkerB64 = runHook(guardScript, {
      cwd: ws.dir,
      artifactDirectoryPath: artifactDir,
      toolCall: {
        name: 'run_command',
        args: { CommandLine: `php artisan tinker --execute="eval(base64_decode('${safeB64}'));"` },
      },
    });
    assert.equal(resTinkerB64.decision, 'allow');
    assert.deepEqual(resTinkerB64.permissionOverrides, ['command(php artisan tinker)']);

    // 5. Base64 tinker containing destructive/shell_exec PHP -> deny
    const evilB64 = Buffer.from("shell_exec('whoami');", 'utf8').toString('base64');
    const resTinkerEvil = runHook(guardScript, {
      cwd: ws.dir,
      artifactDirectoryPath: artifactDir,
      toolCall: {
        name: 'run_command',
        args: { CommandLine: `php artisan tinker --execute="eval(base64_decode('${evilB64}'));"` },
      },
    });
    assert.equal(resTinkerEvil.decision, 'deny');
    assert.match(resTinkerEvil.reason, /DEC-036/i);

    // 6. Prohibited migrate:fresh / db:wipe -> deny
    const resWipe = runHook(guardScript, {
      cwd: ws.dir,
      toolCall: {
        name: 'run_command',
        args: { CommandLine: 'php artisan migrate:fresh --seed' },
      },
    });
    assert.equal(resWipe.decision, 'deny');
    assert.match(resWipe.reason, /DEC-036/i);

    // 7. Seeder, cache clear, route:list, test, pint --test, phpstan -> auto-allow
    const cases = [
      ['php artisan db:seed --class=TestingUserSeeder', ['command(php artisan db:seed)']],
      ['php artisan cache:clear', ['command(php artisan cache:clear)']],
      ['php artisan route:list --path=login', ['command(php artisan route:list)']],
      ['php artisan test --compact tests/Feature/Public/ProdiDetailRouteTest.php', ['command(php artisan test)']],
      ['php vendor/bin/pint --test', ['command(php vendor/bin/pint)']],
      ['php vendor/bin/phpstan analyse --memory-limit=1G --no-progress', ['command(php vendor/bin/phpstan)']],
    ];
    for (const [cmd, expectedOverrides] of cases) {
      const res = runHook(guardScript, {
        cwd: ws.dir,
        toolCall: { name: 'run_command', args: { CommandLine: cmd } },
      });
      assert.equal(res.decision, 'allow', cmd);
      assert.deepEqual(res.permissionOverrides, expectedOverrides, cmd);
    }

    // 8. DEV:coder does NOT receive DEC-036 permissionOverrides
    ws.writeStatus({ activeRole: 'DEV', currentPersona: 'Coder / Implementer (coder)' });
    const resDevMjs = runHook(guardScript, {
      cwd: ws.dir,
      artifactDirectoryPath: artifactDir,
      toolCall: {
        name: 'run_command',
        args: { CommandLine: `node ${scratchScript}` },
      },
    });
    assert.equal(resDevMjs.decision, 'allow');
    assert.equal(resDevMjs.permissionOverrides, undefined);
  } finally {
    ws.cleanup();
    fs.rmSync(artifactDir, { recursive: true, force: true });
  }
});

test('guard.mjs: allows read-only git merge-base while still blocking git merge/commit/push', () => {
  const ws = createTempHarness({ role: 'QA', persona: 'PR Reviewer / Code Auditor (reviewer)', qaPhase: '1' });
  try {
    const resMergeBase = runHook(guardScript, {
      cwd: ws.dir,
      toolCall: {
        name: 'run_command',
        args: { CommandLine: 'git merge-base --is-ancestor origin/dev HEAD' },
      },
    });
    assert.equal(resMergeBase.decision, 'allow');

    for (const blockedCmd of ['git merge origin/dev', 'git merge', 'git commit -m "test"', 'git push origin main', 'gh pr merge 442']) {
      const resBlocked = runHook(guardScript, {
        cwd: ws.dir,
        toolCall: {
          name: 'run_command',
          args: { CommandLine: blockedCmd },
        },
      });
      assert.equal(resBlocked.decision, 'deny', blockedCmd);
    }
  } finally {
    ws.cleanup();
  }
});
