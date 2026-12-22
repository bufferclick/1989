package app.buffer.n1989

import org.junit.Assert.assertEquals
import org.junit.Test
import java.io.ByteArrayOutputStream

/** Transport smoke: read a known public asset through the real TLS/redirect path, never install it. */
class OfficialDownloadTest {
    @Test fun officialAssetTransferMatchesPublishedBytes() {
        val o = ManagerOffer("26.7", 5232601L, "a2f6765018dec353641996322712d4c9b7b497d424de66ab2573f9fdcde7c828", false)
        GitHubManager.download(o) { body -> ByteArrayOutputStream().use { out ->
            assertEquals(o.bytes, PackageFormat.transfer(body, out, o.bytes)); assertEquals(o.digest, PackageFormat.digest(out.toByteArray()))
        } }
    }
}
