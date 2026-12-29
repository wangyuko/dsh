package io.github.jackwener.dsh.core.platform

import android.content.Context
import android.net.Uri

/** External shares must come from a different provider. Do not open our own files on a sender's behalf. */
internal fun Context.acceptsSharedContent(uri: Uri): Boolean {
    val authority = uri.authority ?: return false
    if (uri.scheme != "content" || '@' in authority || authority.isBlank()) return false
    return runCatching {
        val provider = packageManager.resolveContentProvider(authority, 0) ?: return false
        provider.applicationInfo.uid != applicationInfo.uid
    }.getOrDefault(false)
}
