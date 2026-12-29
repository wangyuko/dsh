package io.github.jackwener.dsh.core.session

import io.github.jackwener.dsh.core.data.Settings
import io.github.jackwener.dsh.core.provider.ProviderConfig
import org.junit.Assert.assertEquals
import org.junit.Test

class CollaboratorTest {
    private val provider = ProviderConfig(id = "review", preset = "custom", name = "Test", baseUrl = "https://example.org/v1", models = listOf("model-b"), enabled = true)
    private val selected = Settings(providers = listOf(provider), collaboratorProvider = provider.id, collaboratorModel = "model-b")
    private fun row(settings: Settings) = Collaborator.patchRow(settings, "deepseek-account").substringAfter("config: ").trim()

    @Test fun `no extra route by default or after removal or disabling`() {
        val off = """{"enabled":false,"allowedModels":[]}"""
        assertEquals(off, row(Settings()))
        assertEquals(off, row(selected.copy(providers = emptyList())))
        assertEquals(off, row(selected.copy(providers = listOf(provider.copy(enabled = false)))))
        assertEquals(off, row(selected.copy(collaboratorModel = "removed")))
    }

    @Test fun `only the selected pair is allowed and no default overrides inheritance`() {
        assertEquals("""{"enabled":true,"allowedModels":[{"provider":"review","model":"model-b"}]}""", row(selected))
        assertEquals("""{"enabled":true,"allowedModels":[{"provider":"deepseek-account","model":"deepseek-flash"}]}""",
            row(selected.copy(collaboratorProvider = "", collaboratorModel = "deepseek-flash")))
    }
}
