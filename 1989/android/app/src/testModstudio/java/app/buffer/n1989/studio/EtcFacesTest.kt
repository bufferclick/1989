package app.buffer.n1989.studio

import org.junit.Assert.*
import org.junit.Test
import java.nio.ByteBuffer
import java.security.MessageDigest

class EtcFacesTest {
    @Test fun matchesIndependentDecoderIncludingAlphaAndRowOrder(){
        // Random ETC2 blocks, not game art. Reference: texture2ddecoder 1.0.6.
        val data="99a99849c8db58dd36a2e1b5791ef5c9f545db0e67aa451b712aa9fe0f24a932f996441d3a84404cde1f18311db49a90fc590532641efe77f373257a82664600737a60126a3094992796acb28273372db2c52b5a832db8e8b3c3c5eef2f6a5ecfa3ac282b2845d41ce1d68a61f945d405f44854a40e919487630e7c6e7c89f85b65551662e3b17708dc303ea1c00faee533b9b556af2e975f3cb38a2184c7c8b181c713822b64177ae9dd4f47f95091f2a60c3b4cb9450e469a8fe6f55e2859fb1c916f344ddb1b277ce52dea679bd64b55df00a9782e19660556747b30cc0f54848ab26c2a5c5ae234717319183e1e6bb6a6361be4768e06026cd041260ab68".chunked(2).map{it.toInt(16).toByte()}.toByteArray()
        val buf=ByteBuffer.allocate(1024);EtcFaces.decode(data,16,16).forEach{buf.putInt(it)}
        assertEquals("611966a92491b0bdf0ff286934d812bfa9586fe5da988961663458f4a9af029c",MessageDigest.getInstance("SHA-256").digest(buf.array()).joinToString(""){"%02x".format(it)})
    }
}
