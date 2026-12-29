// Modified by the independent DSH project. See MODIFICATIONS.md.
package io.github.jackwener.dsh.core.model

import kotlinx.serialization.Serializable

@Serializable
enum class Risk { read, write, sensitive, dangerous }

enum class ToolGroup(val id: String) {
    Files("files"), Apps("apps"), Screen("screen"), System("system"), Notifications("notifications"),
    Comms("comms"), Media("media"), Clipboard("clipboard"), Browser("browser"), Rules("rules");

    companion object { fun of(id: String) = entries.firstOrNull { it.id == id } }
}

/** Missing preferences and unrecognized stored values must never grant full access. */
enum class PermissionPreset(val id: String) {
    ReadOnly("read-only"), Ask("workspace-write"), Full("danger-full-access");

    companion object {
        val Default = Ask
        fun of(id: String?) = entries.firstOrNull { it.id == id } ?: Default
    }

    /** Applied to interactive requests reaching the app. Automation has its own allowlist. */
    internal fun approval(tool: String, risk: Risk, granted: Boolean): ApprovalPolicy = when {
        this == ReadOnly -> ApprovalPolicy.Reject
        // Keep the explicit names even when a device group was disabled after the call started.
        risk == Risk.dangerous || tool in ALWAYS_CONFIRM -> ApprovalPolicy.AskOnce
        this == Full || risk == Risk.read || granted -> ApprovalPolicy.Allow
        else -> ApprovalPolicy.Ask
    }
}

internal val RULE_CHANGES = setOf("rule_create", "rule_update", "rule_delete")

private val ALWAYS_CONFIRM = setOf("subagent", "sms_send", "notification_reply", "file_delete", "setting_put",
    "adb_shell", "termux_run") + RULE_CHANGES
internal enum class ApprovalPolicy { Reject, Allow, AskOnce, Ask }

const val AUTO_SESSION_PREFIX = "auto_"

fun ruleIdOfSession(sessionId: String): Long? =
    if (sessionId.startsWith(AUTO_SESSION_PREFIX)) sessionId.removePrefix(AUTO_SESSION_PREFIX).substringBefore('_').toLongOrNull() else null
