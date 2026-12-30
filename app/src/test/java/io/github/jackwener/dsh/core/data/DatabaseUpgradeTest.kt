package io.github.jackwener.dsh.core.data

import android.app.Application
import androidx.test.core.app.ApplicationProvider
import kotlinx.coroutines.runBlocking
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode
import org.robolectric.annotation.SQLiteMode
import java.util.Properties

/** Use the shipping builder and an isolated on-disk SQLite database. */
@RunWith(RobolectricTestRunner::class)
@Config(application = Application::class, sdk = [36])
@GraphicsMode(GraphicsMode.Mode.LEGACY)
@Suppress("DEPRECATION") @SQLiteMode(SQLiteMode.Mode.LEGACY)
class DatabaseUpgradeTest {
    @Test fun unsupportedVersionsPreserveSessions() = runBlocking {
        val app: Application = ApplicationProvider.getApplicationContext()
        for (version in listOf(1, DB_VERSION + 1)) {
            val file = app.filesDir.resolve("synthetic-upgrade-$version.db")
            fun open() = DatabaseModule.builder(app, file.absolutePath).setDriver(JdbcSQLiteDriver()).build()
            fun connect() = org.sqlite.JDBC().connect("jdbc:sqlite:${file.absolutePath}", Properties())!!
            val db = open()
            try {
                db.sessions().upsert(SessionEntity("s1", "preserve-me", 1, 2))
            } finally { db.close() }
            connect().use { it.createStatement().use { st -> st.execute("PRAGMA user_version=$version") } }
            val incompatible = open()
            val failure = try {
                runCatching { incompatible.sessions().get("s1") }.exceptionOrNull()
            } finally { incompatible.close() }
            assertNotNull("unsupported schema $version must be rejected", failure)
            connect().use { c ->
                c.createStatement().use { st ->
                    st.executeQuery("PRAGMA user_version").use { rs ->
                        assertTrue(rs.next())
                        assertEquals(version, rs.getInt(1))
                    }
                    st.executeQuery("SELECT title FROM sessions WHERE id='s1'").use { rs ->
                        assertTrue(rs.next())
                        assertEquals("preserve-me", rs.getString(1))
                    }
                }
            }
        }
    }
}
