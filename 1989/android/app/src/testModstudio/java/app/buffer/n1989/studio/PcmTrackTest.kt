package app.buffer.n1989.studio

import java.io.ByteArrayOutputStream
import java.io.File
import java.nio.ByteBuffer
import java.nio.ByteOrder
import org.junit.Assert.*
import org.junit.Test

class PcmTrackTest {
    private fun wav():ByteArray {val b=ByteBuffer.allocate(244).order(ByteOrder.LITTLE_ENDIAN);b.put("RIFF".toByteArray()).putInt(236).put("WAVEfmt ".toByteArray()).putInt(16).putShort(1).putShort(2).putInt(44100).putInt(176400).putShort(4).putShort(16).put("data".toByteArray()).putInt(200);repeat(100){b.putShort((it*31).toShort())};return b.array()}
    @Test fun emitsOneAlignedStereoSample(){val f=File.createTempFile("music-",null);try{val w=wav();f.writeBytes(w);val track=PcmTrack.inspect(f);val stream=ByteArrayOutputStream();track.bank(stream);val b=stream.toByteArray();val h=ByteBuffer.wrap(b).order(ByteOrder.LITTLE_ENDIAN);assertEquals("FSB5",String(b,0,4));assertEquals(1,h.getInt(8));assertEquals(2,h.getInt(24));assertEquals(50L,h.getLong(60) ushr 34);assertEquals(0,b.size%32);assertArrayEquals(w.copyOfRange(44,w.size),b.copyOfRange(96,296))}finally{f.delete()}}
    @Test fun refusesCompressedOrTruncatedFile(){val f=File.createTempFile("bad-music-",null);try{for(w in listOf(wav().apply{this[20]=3},wav().copyOf(99),wav().apply{this[40]=0})){f.writeBytes(w);assertThrows(IllegalArgumentException::class.java){PcmTrack.inspect(f)}}}finally{f.delete()}}
}
