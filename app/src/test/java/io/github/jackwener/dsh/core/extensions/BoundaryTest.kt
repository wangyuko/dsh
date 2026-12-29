package io.github.jackwener.dsh.core.extensions

import com.sun.net.httpserver.HttpServer
import io.github.jackwener.dsh.core.capability.tools.WebAddress
import io.github.jackwener.dsh.core.provider.fetchModels
import org.junit.Assert.*
import org.junit.Test
import java.net.InetSocketAddress
import java.util.concurrent.atomic.AtomicBoolean

class BoundaryTest {
    @Test fun scopedCredentials() {
        val remote = io.github.jackwener.dsh.core.remote.RemoteHost("a", "demo", "example.org", user = "alice")
        assertFalse(remote.shareApiKey)
        assertTrue(remote.sameLogin("example.org", 22, "alice"))
        assertFalse(remote.sameLogin("example.org", 2222, "alice"))
        assertFalse(remote.sameLogin("example.org", 22, "bob"))
        val origin = "https://example.org/models"
        assertTrue(io.github.jackwener.dsh.core.provider.sameProviderOrigin(origin, "https://EXAMPLE.org:443/v1"))
        for (address in listOf("http://example.org", "https://other.example", "https://example.org:4433", "bad"))
            assertFalse(io.github.jackwener.dsh.core.provider.sameProviderOrigin(origin, address))
    }

    @Test fun websitesOnly() {
        assertEquals("https://example.org/help", WebAddress.normalize("example.org/help"))
        assertEquals("http://127.0.0.1:8000", WebAddress.normalize("http://127.0.0.1:8000"))
        for (raw in listOf("file:///sample", "content://sample/item", "https://user@example.org", "https://", "data:text/plain,test"))
            assertNull(WebAddress.normalize(raw))
    }

    @Test fun sharesUseGrantsForLocalFiles() {
        for (raw in listOf("/storage/sample.md", "file:///sample.zip", "content://sample/item", "", null))
            assertFalse(InstallSource.sharedTextAllowed(raw))
        assertTrue(InstallSource.sharedTextAllowed("https://example.org/skill.md"))
        assertTrue(InstallSource.sharedTextAllowed("@scope/example"))
        assertEquals("upload", ExtensionsRepository.safeFileName(".."))
        val sink = java.io.ByteArrayOutputStream()
        ExtensionsRepository.copyLimited("one".byteInputStream(), sink, 3)
        assertEquals("one", sink.toString())
        assertThrows(IllegalArgumentException::class.java) {
            ExtensionsRepository.copyLimited("four".byteInputStream(), sink, 3)
        }
    }

    @Test fun modelListDoesNotReplayCredentialsOnRedirect() {
        val server = HttpServer.create(InetSocketAddress("127.0.0.1", 0), 0)
        val followed = AtomicBoolean(false)
        server.createContext("/models") { it.responseHeaders.add("Location", "/next"); it.sendResponseHeaders(302, -1); it.close() }
        server.createContext("/next") { followed.set(true); it.sendResponseHeaders(200, -1); it.close() }
        server.start()
        try {
            assertTrue(fetchModels("http://127.0.0.1:" + server.address.port, "unit-test").isFailure)
            assertFalse(followed.get())
        } finally { server.stop(0) }
    }
}
