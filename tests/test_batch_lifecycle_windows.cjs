// Run with native Windows Node: node tests/test_batch_lifecycle_windows.cjs
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {spawn, spawnSync} = require('node:child_process');
const assert = require('node:assert/strict');

if (process.platform !== 'win32') {
  console.log('SKIP native Windows batch interrupt test: requires Windows Node');
  process.exit(0);
}

const root = path.resolve(__dirname, '..');
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'fable-native-batch-'));
const batch = path.join(tmp, 'run-batch.mjs');
const preload = path.join(tmp, 'interrupt.cjs');
const cwd = path.join(tmp, 'workspace');
const pending = path.join(cwd, '.fable-advisor', 'pending');
const events = path.join(tmp, 'events');
const runnerPid = path.join(tmp, 'runner-pid');
const manifest = path.join(tmp, 'jobs.json');
fs.mkdirSync(pending, {recursive: true});
fs.copyFileSync(path.join(root, 'plugin', 'scripts', 'run-batch.mjs'), batch);
// Trigger the scheduler's Node signal handler once the real child is ready.
fs.writeFileSync(preload, `
const fs = require('node:fs');
const timer = setInterval(() => {
  if (!fs.existsSync(process.env.BATCH_EVENTS)) return;
  clearInterval(timer);
  process.emit('SIGINT');
}, 20);
timer.unref();
`);
fs.writeFileSync(path.join(tmp, 'run-codex.mjs'), `
import fs from 'node:fs';
import path from 'node:path';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const [, , , spec, , cwd] = process.argv;
const events = process.env.BATCH_EVENTS;
const id = path.basename(spec, '.json');
if (id !== 'active') {
  fs.appendFileSync(events, 'unexpected start\\n');
  process.exit(1);
}
const hash = createHash('sha256').update(fs.readFileSync(spec)).digest('hex');
const marker = path.join(cwd, '.fable-advisor', 'running', hash + '.json');
const batchOwner = JSON.parse(fs.readFileSync(marker, 'utf8'));
assert.equal(batchOwner.runner, 'batch');
assert.equal(process.env.FABLE_BATCH_PID, String(batchOwner.pid));
const owner = JSON.stringify({runner: 'codex', pid: process.pid});
fs.writeFileSync(marker, owner, {flag: 'r+'});
fs.truncateSync(marker, owner.length);
process.on('SIGINT', () => {
  fs.appendFileSync(events, 'received SIGINT\\n');
  setTimeout(() => {
    const receipts = path.join(cwd, '.fable-advisor', 'receipts');
    fs.mkdirSync(receipts, {recursive: true});
    fs.writeFileSync(path.join(receipts, hash + '.json'), JSON.stringify({error_class: 'interrupted'}));
    fs.unlinkSync(marker);
    fs.appendFileSync(events, 'finished cleanup\\n');
    process.exit(1);
  }, 200);
});
fs.writeFileSync(process.env.BATCH_RUNNER_PID, String(process.pid));
fs.writeFileSync(events, 'started\\n');
setInterval(() => {}, 1000);
`);
const contracts = ['active', 'queued'].map((id) => {
  fs.writeFileSync(path.join(pending, id + '.json'), JSON.stringify({objective: id, files: []}));
  return {spec: `.fable-advisor/pending/${id}.json`, runner: 'codex', needs: [], isolate: false};
});
fs.writeFileSync(manifest, JSON.stringify({contracts, max_parallel: 1, wide_checks: []}));

async function run() {
  const child = spawn(process.execPath, ['--require', preload, batch, '--batch', manifest, '--cwd', cwd], {
    stdio: ['ignore', 'ignore', 'pipe'],
    env: {...process.env, HOME: tmp, USERPROFILE: tmp, BATCH_EVENTS: events, BATCH_RUNNER_PID: runnerPid},
  });
  let stderr = '';
  child.stderr.on('data', (data) => stderr += data);
  const timer = setTimeout(() => {
    if (fs.existsSync(runnerPid)) {
      spawnSync('taskkill', ['/pid', fs.readFileSync(runnerPid, 'utf8'), '/T', '/F'], {stdio: 'ignore'});
    }
    child.kill();
  }, 8000);
  try {
    const code = await new Promise((resolve, reject) => {
      child.once('error', reject);
      child.once('close', resolve);
    });
    assert.equal(code, 1, stderr);
    assert.equal(fs.readFileSync(events, 'utf8'), 'started\nreceived SIGINT\nfinished cleanup\n');
    const receipt = JSON.parse(fs.readFileSync(path.join(cwd, '.fable-advisor', 'batches', 'jobs.receipt.json')));
    assert.equal(receipt.status, 'interrupted');
    assert.deepEqual(receipt.contracts.map((contract) => contract.error_class), ['interrupted', 'interrupted']);
    assert(fs.existsSync(path.join(cwd, receipt.contracts[0].receipt_path)));
    assert(fs.existsSync(path.join(pending, 'queued.json')));
    assert.deepEqual(fs.readdirSync(path.join(cwd, '.fable-advisor', 'running')), []);
    console.log('PASS native Windows batch SIGINT forwarding and graceful runner exit');
  } finally {
    clearTimeout(timer);
  }
}

run().finally(() => fs.rmSync(tmp, {recursive: true, force: true})).catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
