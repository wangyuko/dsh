// Android app storage rejects hard links. Exercise the shared fallback for attachments,
// session generations and workspace writes with two concurrent publishers.
import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs/promises'
import { syncBuiltinESMExports } from 'node:module'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { link } from '../packages/bundle-android/link.mjs'

test('a link denial falls back to exclusive publication without overwriting another writer', async t => {
  const dir = await fs.mkdtemp(join(tmpdir(), 'dsh-link-'))
  const deny = t.mock.method(fs, 'link', async () => {
    throw Object.assign(new Error('link denied'), { code: 'EPERM' })
  })
  syncBuiltinESMExports()
  t.after(async () => {
    deny.mock.restore()
    syncBuiltinESMExports()
    await fs.rm(dir, { recursive: true, force: true })
  })
  const target = join(dir, 'out')
  const sources = ['one', 'two']
  await Promise.all(sources.map(name => fs.writeFile(join(dir, name), name)))
  const results = await Promise.allSettled(sources.map(name => link(join(dir, name), target)))
  assert.equal(deny.mock.callCount(), 2)
  assert.deepEqual(results.filter(r => r.status === 'rejected').map(r => r.reason.code), ['EEXIST'])
  assert.equal(await fs.readFile(target, 'utf8'), sources[results.findIndex(r => r.status === 'fulfilled')])
})
