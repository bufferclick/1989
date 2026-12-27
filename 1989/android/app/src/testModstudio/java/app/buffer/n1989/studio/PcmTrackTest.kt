package app.buffer.n1989.studio

import java.io.ByteArrayOutputStream
import java.io.File
import java.nio.ByteBuffer
import java.nio.ByteOrder
import org.junit.Assert.*
import org.junit.Test
import org.json.JSONArray
import org.json.JSONObject
import java.security.MessageDigest
import java.nio.file.Files

class PcmTrackTest {
    private fun wav():ByteArray {val b=ByteBuffer.allocate(244).order(ByteOrder.LITTLE_ENDIAN);b.put("RIFF".toByteArray()).putInt(236).put("WAVEfmt ".toByteArray()).putInt(16).putShort(1).putShort(2).putInt(44100).putInt(176400).putShort(4).putShort(16).put("data".toByteArray()).putInt(200);repeat(100){b.putShort((it*31).toShort())};return b.array()}
    @Test fun emitsOneAlignedStereoSample(){val f=File.createTempFile("music-",null);try{val w=wav();f.writeBytes(w);val track=PcmTrack.inspect(f);val stream=ByteArrayOutputStream();track.bank(stream);val b=stream.toByteArray();val h=ByteBuffer.wrap(b).order(ByteOrder.LITTLE_ENDIAN);assertEquals("FSB5",String(b,0,4));assertEquals(1,h.getInt(8));assertEquals(2,h.getInt(24));assertEquals(50L,h.getLong(60) ushr 34);assertEquals(0,b.size%32);assertArrayEquals(w.copyOfRange(44,w.size),b.copyOfRange(96,296))}finally{f.delete()}}
    @Test fun refusesCompressedOrTruncatedFile(){val f=File.createTempFile("bad-music-",null);try{for(w in listOf(wav().apply{this[20]=3},wav().copyOf(99),wav().apply{this[40]=0})){f.writeBytes(w);assertThrows(IllegalArgumentException::class.java){PcmTrack.inspect(f)}}}finally{f.delete()}}
    @Test fun selectedOffsetsAddressTheBanksActuallyAppendedToBothResources(){
        val root=Files.createTempDirectory("music-plan-").toFile()
        try {
            val input=wav();val name=MessageDigest.getInstance("SHA-256").digest(input).joinToString(""){"%02x".format(it)}
            val file=File(root,name).apply{writeBytes(input)};val track=PcmTrack.inspect(file)
            val bank=ByteArrayOutputStream().also{track.bank(it)}.toByteArray()
            val names=listOf("assets/bin/Data/sharedassets0.resource","assets/bin/Data/sharedassets1.resource")
            val lengths=listOf(3666048L,43460113L);val tags=listOf("title","background","chase","spider")
            val edits=JSONArray().apply {for((i,k) in tags.withIndex())put(JSONArray(listOf(4*i,k,"m_Offset",-1)))}
            fun pointers(plan:AudioPlan):List<Int>{
                val offsets=ByteArray(16){(-1).toByte()};plan.apply(JSONObject().put("music",edits),offsets)
                val b=ByteBuffer.wrap(offsets).order(ByteOrder.LITTLE_ENDIAN);return tags.indices.map{b.getInt(4*it)}
            }
            for((chosen,spider) in listOf(tags.take(3) to true,listOf("chase") to false,emptyList<String>() to true)){
                val plan=AudioPlan(chosen.associateWith{track},spider);val ptr=pointers(plan);val expectedMembers=mutableSetOf<String>()
                for(i in names.indices){
                    val active=chosen.filter{(it=="title")== (i==0)}
                    if(active.isEmpty())continue
                    expectedMembers+=names[i]
                    val tail=ByteArrayOutputStream().also{plan.append(names[i],lengths[i],it)}.toByteArray()
                    var end=0
                    for(k in active){
                        val off=ptr[tags.indexOf(k)];val local=off-lengths[i].toInt()
                        assertEquals(0,off%32);assertTrue(local in end..end+31)
                        assertArrayEquals(ByteArray(local-end),tail.copyOfRange(end,local))
                        assertTrue(local+bank.size<=tail.size);assertArrayEquals(bank,tail.copyOfRange(local,local+bank.size));end=local+bank.size
                    }
                    assertEquals(end,tail.size)
                }
                assertEquals(expectedMembers,plan.members)
                for(i in 0..2)if(tags[i] !in chosen)assertEquals(-1,ptr[i])
                assertEquals(if(spider)ptr[2] else -1,ptr[3])
            }
        } finally {root.deleteRecursively()}
    }
}
