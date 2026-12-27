package app.buffer.n1989.studio

import android.media.AudioFormat
import android.media.MediaCodec
import android.media.MediaExtractor
import android.media.MediaFormat
import android.os.SystemClock
import java.io.File
import java.io.IOException
import java.io.RandomAccessFile
import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlin.math.roundToInt

/** Decode private local bytes, never a URL or an imported bank. Keep packets on disk
 * and the codec output bounded; don't need a duration estimate or a seekable SAF URI. */
internal object DecodedSong {
    fun convert(input:File, output:File){
        val extractor=MediaExtractor();var decoder:MediaCodec?=null
        try{
            input.inputStream().use { extractor.setDataSource(it.fd) }
            val t=(0 until extractor.trackCount).firstOrNull{extractor.getTrackFormat(it).getString(MediaFormat.KEY_MIME)?.startsWith("audio/")==true}
                ?: throw IOException("Android found no playable audio track in this file.")
            val src=extractor.getTrackFormat(t);extractor.selectTrack(t)
            val codec=MediaCodec.createDecoderByType(requireNotNull(src.getString(MediaFormat.KEY_MIME)));decoder=codec
            codec.configure(src,null,null,0);codec.start()
            RandomAccessFile(output,"rw").use { dst->
                dst.setLength(44);dst.seek(44);var sink:PcmSink?=null;val info=MediaCodec.BufferInfo();var end=false;var last=SystemClock.elapsedRealtime()
                while(true){
                    if(!end){val i=codec.dequeueInputBuffer(10000);if(i>=0){val buf=requireNotNull(codec.getInputBuffer(i));buf.clear();val n=extractor.readSampleData(buf,0)
                        if(n<0){codec.queueInputBuffer(i,0,0,0,MediaCodec.BUFFER_FLAG_END_OF_STREAM);end=true}
                        else{require(n<=buf.capacity());codec.queueInputBuffer(i,0,n,extractor.sampleTime,0);extractor.advance()};last=SystemClock.elapsedRealtime()}}
                    val i=codec.dequeueOutputBuffer(info,10000)
                    if(i>=0){try{if(info.size>0 && info.flags and MediaCodec.BUFFER_FLAG_CODEC_CONFIG==0){
                        val fmt=codec.outputFormat;val hz=fmt.getInteger(MediaFormat.KEY_SAMPLE_RATE);val ch=fmt.getInteger(MediaFormat.KEY_CHANNEL_COUNT)
                        val enc=if(fmt.containsKey(MediaFormat.KEY_PCM_ENCODING))fmt.getInteger(MediaFormat.KEY_PCM_ENCODING) else AudioFormat.ENCODING_PCM_16BIT
                        val out=sink?:PcmSink(dst,hz,ch,enc).also{sink=it};require(out.hz==hz && out.ch==ch && out.enc==enc){"Audio format changes within the song"}
                        val buf=requireNotNull(codec.getOutputBuffer(i));buf.limit(info.offset+info.size);buf.position(info.offset);out.consume(buf.slice().order(ByteOrder.LITTLE_ENDIAN))
                    }}finally{codec.releaseOutputBuffer(i,false)};last=SystemClock.elapsedRealtime();if(info.flags and MediaCodec.BUFFER_FLAG_END_OF_STREAM!=0)break}
                    check(SystemClock.elapsedRealtime()-last<15000){"Android's audio decoder stopped responding"}
                };requireNotNull(sink){"The selected song is empty"}.finish()
            }
        }finally{try{decoder?.release()}finally{extractor.release()}}
    }
    private class PcmSink(val dst:RandomAccessFile,val hz:Int,val ch:Int,val enc:Int){
        init { require(hz in 8000..384000 && ch in 1..8){"Unsupported audio layout"} }
        val rate=if(hz in PcmTrack.rates)hz else if(hz%11025==0)44100 else 48000
        val channels=minOf(ch,2);val stride=when(enc){AudioFormat.ENCODING_PCM_8BIT->1;AudioFormat.ENCODING_PCM_16BIT->2;AudioFormat.ENCODING_PCM_FLOAT,AudioFormat.ENCODING_PCM_32BIT->4;AudioFormat.ENCODING_PCM_24BIT_PACKED->3;else->error("Unsupported decoded audio encoding")}
        private var phase=0;private val sums=DoubleArray(channels);private var samples=0;private val block=ByteBuffer.allocate(65536).order(ByteOrder.LITTLE_ENDIAN)
        private fun flush(){val n=block.position();require(dst.filePointer+n<=PcmTrack.LIMIT){"Decoded song exceeds the 256 MiB game track budget"};dst.write(block.array(),0,n);block.clear()}
        fun consume(buf:ByteBuffer){require(buf.remaining()%(ch*stride)==0){"Incomplete decoded audio frame"};while(buf.hasRemaining()){
            for(c in 0 until ch){val v=when(enc){AudioFormat.ENCODING_PCM_8BIT->((buf.get().toInt() and 255)-128)*256.0;AudioFormat.ENCODING_PCM_16BIT->buf.short.toDouble();AudioFormat.ENCODING_PCM_FLOAT->buf.float.coerceIn(-1f,1f)*32767.0;AudioFormat.ENCODING_PCM_32BIT->buf.int/65536.0;else->{val lo=buf.get().toInt() and 255;val mid=buf.get().toInt() and 255;val hi=buf.get().toInt();((hi shl 16) or (mid shl 8) or lo)/256.0}};sums[c%channels]+=v}
            samples++;phase+=rate;val emit=phase>=hz;while(phase>=hz){for(c in 0 until channels){val num=(ch+channels-1-c)/channels;block.putShort((sums[c]/(num*samples)).roundToInt().coerceIn(-32768,32767).toShort())};if(!block.hasRemaining())flush();phase-=hz};if(emit){sums.fill(0.0);samples=0}
        }}
        fun finish(){flush();val bytes=(dst.length()-44).toInt();require(bytes>0);val h=ByteBuffer.allocate(44).order(ByteOrder.LITTLE_ENDIAN)
            h.put("RIFF".toByteArray()).putInt(36+bytes).put("WAVEfmt ".toByteArray()).putInt(16).putShort(1).putShort(channels.toShort()).putInt(rate).putInt(rate*channels*2).putShort((channels*2).toShort()).putShort(16).put("data".toByteArray()).putInt(bytes);dst.seek(0);dst.write(h.array())}
    }
}
