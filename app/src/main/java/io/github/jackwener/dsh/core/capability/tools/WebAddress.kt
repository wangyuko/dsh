package io.github.jackwener.dsh.core.capability.tools

import java.net.URI

internal object WebAddress {
    fun normalize(input: String): String? {
        val raw = input.trim()
        val url = if ("://" in raw) raw else "https://$raw"
        return url.takeIf(::allowed)
    }

    fun allowed(url: String) = runCatching {
        val uri = URI(url)
        uri.scheme?.lowercase() in setOf("http", "https") && !uri.host.isNullOrBlank() &&
            uri.rawUserInfo == null && uri.port in -1..65535
    }.getOrDefault(false)
}
