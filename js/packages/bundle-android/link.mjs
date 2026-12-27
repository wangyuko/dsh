// Android app storage may reject hard links even within a single directory.
// Keep create-if-absent semantics when publishing files, attachments and JSONL generations.
// A separate existence check followed by rename would overwrite a concurrent writer.
import { constants, copyFile, link as hardLink } from 'node:fs/promises'

const unsupported = new Set(['EACCES', 'EPERM', 'ENOSYS', 'ENOTSUP', 'EOPNOTSUPP', 'EXDEV', 'EMLINK'])

export async function link(source, target) {
  try {
    await hardLink(source, target)
  } catch (error) {
    if (!unsupported.has(error.code)) throw error
    await copyFile(source, target, constants.COPYFILE_EXCL)
  }
}
