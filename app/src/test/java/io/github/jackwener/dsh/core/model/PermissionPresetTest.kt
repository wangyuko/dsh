// Modified by the independent DSH project. See MODIFICATIONS.md.
package io.github.jackwener.dsh.core.model

import org.junit.Assert.assertEquals
import org.junit.Test

class PermissionPresetTest {
    @Test fun `missing and unknown values ask but explicit choices survive`() {
        assertEquals(PermissionPreset.Ask, PermissionPreset.of(null))
        assertEquals(PermissionPreset.Ask, PermissionPreset.of("unknown"))
        PermissionPreset.entries.forEach { assertEquals(it, PermissionPreset.of(it.id)) }
    }

    @Test fun `interactive risk policy respects read only and session grants`() {
        for (risk in Risk.entries) {
            assertEquals(ApprovalPolicy.Reject, PermissionPreset.ReadOnly.approval("tool", risk, true))
        }
        for (risk in listOf(Risk.write, Risk.sensitive)) {
            assertEquals(ApprovalPolicy.Ask, PermissionPreset.Ask.approval("tool", risk, false))
            assertEquals(ApprovalPolicy.Allow, PermissionPreset.Ask.approval("tool", risk, true))
            assertEquals(ApprovalPolicy.Allow, PermissionPreset.Full.approval("tool", risk, false))
        }
        assertEquals(ApprovalPolicy.Allow, PermissionPreset.Ask.approval("tool", Risk.read, false))
    }

    @Test fun `neither full access nor a previous grant authorizes dangerous calls or explicit routes`() {
        for (preset in listOf(PermissionPreset.Ask, PermissionPreset.Full)) {
            assertEquals(ApprovalPolicy.AskOnce, preset.approval("new_tool", Risk.dangerous, true))
            for (name in listOf("file_delete", "setting_put", "sms_send", "notification_reply", "subagent", "adb_shell", "termux_run", "rule_create", "rule_update", "rule_delete")) {
                assertEquals(ApprovalPolicy.AskOnce, preset.approval(name, Risk.write, true))
            }
        }
    }
}
