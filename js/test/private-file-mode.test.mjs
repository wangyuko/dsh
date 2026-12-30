// Real DSH FileSystem operation used by write, apply_patch and local/serialized execution hosts.
import assert from 'node:assert/strict'
import { test } from 'node:test'
import * as fs from 'node:fs/promises'
import * as path from 'node:path'
import { tmpdir } from 'node:os'
import { fileURLToPath, pathToFileURL } from 'node:url'

const nm = process.env.DSH_STAGE_NM ?? fileURLToPath(new URL('../../toolchains/out/engine-build/stage/node_modules/', import.meta.url))
const { fileOperation } = await import(pathToFileURL(path.join(nm, '@deepseek-ai/dsh-util-file-operations/lib/index.js')))
const env = { fs, path, platform: 'android' }

async function fixture(t, mask) {
  const dir = await fs.mkdtemp(path.join(tmpdir(), 'dsh-file-mode-'))
  const previous = process.umask(mask)
  t.after(async () => { process.umask(previous); await fs.rm(dir, { recursive: true, force: true }) })
  const file = path.join(dir, 'workspace.txt')
  return {
    file,
    mode: async () => (await fs.stat(file)).mode & 0o777,
    write: (content, expected, createMode = 0o644) => fileOperation({ op: 'write', path: file, display: file, content, options: { createMode, expected }, basisMaxBytes: 1024 }, env)
  }
}

for (const mask of [0o000, 0o022, 0o077, 0o277]) {
  test('new POSIX text respects private defaults and umask ' + mask.toString(8), async t => {
    const f = await fixture(t, mask)
    await f.write('private', { kind: 'createIfAbsent' })
    assert.equal(await f.mode(), 0o600 & ~mask)
    assert.equal(await fs.readFile(f.file, 'utf8'), 'private')
    await assert.rejects(f.write('duplicate', { kind: 'createIfAbsent' }))
    assert.equal(await fs.readFile(f.file, 'utf8'), 'private')
  })
}

test('binary data starts private and an existing text mode survives replacement', async t => {
  const f = await fixture(t, 0o000)
  await f.write(new Uint8Array([65]))
  assert.equal(await f.mode(), 0o600)
  await fs.chmod(f.file, 0o750)
  await f.write('intentional replacement')
  assert.equal(await f.mode(), 0o750)
  assert.equal(await fs.readFile(f.file, 'utf8'), 'intentional replacement')
})

test('the embedded execution host uses the same private write path', async () => {
  const daemon = await fs.readFile(path.join(nm, '@deepseek-ai/dsh-exec-host/lib/daemon.js'), 'utf8')
  const common = fileOperation.toString()
  const excerpt = src => {
    const start = src.indexOf('// DSH-Android patch 27')
    const end = src.indexOf('await handle.close();', start)
    assert.ok(start >= 0 && end > start)
    return src.slice(start, end)
  }
  assert.equal(excerpt(daemon), excerpt(common))
})

test('alpha: owner execute survives, no new group or world bits', async t => {
  const f = await fixture(t, 0)
  await f.write('executable', { kind: 'createIfAbsent' }, 0o777)
  assert.equal(await f.mode(), 0o700)
  await assert.rejects(f.write('bad replacement', { kind: 'replaceIfVersion', version: 'stale' }))
  assert.equal(await fs.readFile(f.file, 'utf8'), 'executable')
})

test('alpha: missing mode, legacy guards and unsafe mode bits fail before writing', async t => {
  const { file } = await fixture(t, 0)
  const request = { op: 'write', path: file, display: file, content: 'test', basisMaxBytes: 1024 }
  for (const extra of [{}, { expected: { kind: 'createIfAbsent' } }, { options: { createMode: 0o4777 } }]) {
    await assert.rejects(fileOperation({ ...request, ...extra }, env), /createMode/)
  }
  await assert.rejects(fs.stat(file), { code: 'ENOENT' })
})
