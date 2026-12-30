// Modified by the independent DSH project. See MODIFICATIONS.md.
package io.github.jackwener.dsh.feature.quick

import org.junit.Assert.assertEquals
import org.junit.Test
import java.io.File

/**
 * #82: every static shortcut points at ShortcutActivity with an action it handles, under the id it reports.
 * A typo there fails silently on the device (the shortcut does nothing, or the system drops it).
 */
class ShortcutsXmlTest {
    private val res = File("src/main/res")

    @Test fun shortcutsMatchTheTrampoline() {
        checkShortcuts(File(res, "xml/shortcuts.xml"), "app.dsh.harness.experimental")
    }

    @Test fun debugShortcutsOnlyLaunchDebugBuild() {
        val debugId = io.github.jackwener.dsh.BuildConfig.APPLICATION_ID
        assertEquals("app.dsh.harness.experimental.debug", debugId)
        checkShortcuts(File("src/debug/res/xml/shortcuts.xml"), debugId)
    }

    private fun checkShortcuts(resource: File, targetPackage: String) {
        val xml = resource.readText()
        val shortcuts = Regex("""<shortcut\b(.*?)</shortcut>""", RegexOption.DOT_MATCHES_ALL).findAll(xml).map { it.groupValues[1] }.toList()
        fun attr(block: String, name: String) = Regex("""android:$name="([^"]+)"""").find(block)?.groupValues?.get(1)
        assertEquals(ShortcutActivity.SHORTCUT_IDS.size, shortcuts.size)
        val byAction = shortcuts.associate { s ->
            assertEquals(targetPackage, attr(s, "targetPackage"))
            assertEquals(ShortcutActivity::class.java.name, attr(s, "targetClass"))
            attr(s, "action") to attr(s, "shortcutId")
        }
        assertEquals(ShortcutActivity.SHORTCUT_IDS, byAction)
        // Labels exist in every shipped language.
        val labels = shortcuts.flatMap { s -> listOf("shortcutShortLabel", "shortcutLongLabel").map { attr(s, it)!!.removePrefix("@string/") } }
        res.listFiles().orEmpty().map { File(it, "strings.xml") }.filter { it.exists() }.forEach { f ->
            val text = f.readText()
            labels.forEach { l -> assert(text.contains("name=\"$l\"")) { "$l missing in ${f.parentFile.name}" } }
        }
    }
}
