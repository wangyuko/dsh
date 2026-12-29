package io.github.jackwener.dsh.core.session

import io.github.jackwener.dsh.core.data.Settings
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.put
import kotlinx.serialization.json.putJsonArray

/** Only a fresh subagent can request this extra model. Omission always inherits the parent. */
object Collaborator {
    fun selected(st: Settings): SessionModel? {
        val provider = st.collaboratorProvider ?: return null
        val model = st.collaboratorModel?.takeIf { it.isNotBlank() } ?: return null
        return SessionModel(provider, model).takeIf { SessionModels.available(it, st) }
    }

    fun patchRow(st: Settings, deepSeekRoute: String): String {
        val selected = selected(st)
        val config = buildJsonObject {
            put("enabled", selected != null)
            putJsonArray("allowedModels") {
                if (selected != null) add(buildJsonObject {
                    put("provider", if (selected.isDeepSeek) deepSeekRoute else selected.provider)
                    put("model", selected.model)
                })
            }
        }
        return "- id: subagent-model-selection-settings\n  config: $config\n"
    }
}
