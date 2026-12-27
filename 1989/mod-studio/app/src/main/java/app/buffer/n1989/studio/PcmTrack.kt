package app.buffer.n1989.studio

import java.io.*
import java.nio.ByteBuffer
import java.nio.ByteOrder

/** Encode one RIFF PCM16 track as a single-sample bank understood by the game's
 * AudioClip reader. Never copy a user-supplied bank/header into a game. */
internal data class PcmTrack(val file:File,val rate:Int,val channels:Int,val start:Long,val bytes:Int){
    val frames=bytes/(channels*2);val padded=(bytes+31) and -32;val bankSize=96+padded
    fun bank(out:OutputStream){
        val header=ByteBuffer.allocate(96).order(ByteOrder.LITTLE_ENDIAN);header.put("FSB5".toByteArray(Charsets.US_ASCII));for(n in intArrayOf(1,1,8,28,padded,2))header.putInt(n)
        header.position(60);header.putLong((frames.toLong() shl 34) or ((channels-1).toLong() shl 5) or (rates.indexOf(rate).toLong() shl 1));header.putInt(4);header.put("track".toByteArray(Charsets.US_ASCII));out.write(header.array())
        RandomAccessFile(file,"r").use{f->f.seek(start);val buf=ByteArray(65536);var left=bytes;while(left>0){val n=minOf(left,buf.size);f.readFully(buf,0,n);out.write(buf,0,n);left-=n}};out.write(ByteArray(padded-bytes))
    }
    companion object{
        const val LIMIT=256*1024*1024
        val rates=listOf(0,8000,11000,11025,16000,22050,24000,32000,44100,48000)
        fun inspect(file:File):PcmTrack=RandomAccessFile(file,"r").use{ f->
            require(f.length() in 44L..LIMIT.toLong()){"Decoded song exceeds the 256 MiB game track budget"}
            fun four()=ByteArray(4).also{f.readFully(it)}.toString(Charsets.US_ASCII)
            fun u32()=Integer.reverseBytes(f.readInt()).toLong() and 0xffffffffL
            fun u16()=java.lang.Short.reverseBytes(f.readShort()).toInt() and 65535
            require(four()=="RIFF" && u32()==f.length()-8 && four()=="WAVE"){"Choose an uncompressed 16-bit PCM WAV"}
            var rate=0;var channels=0;var start=0L;var count=0;var chunks=0
            while(f.filePointer<f.length()){
                require(++chunks<=1024 && f.length()-f.filePointer>=8);val tag=four();val n=u32();val p=f.filePointer;val end=p+n+(n and 1);require(end<=f.length()){"Incomplete WAV chunk"}
                when(tag){"fmt "->{require(rate==0 && n>=16 && u16()==1){"Use uncompressed 16-bit PCM"};channels=u16();rate=u32().toInt();require(channels in 1..2 && rate in rates.drop(1) && u32()==(rate*channels*2).toLong() && u16()==channels*2 && u16()==16){"Use a mono or stereo 16-bit WAV (8–48 kHz)"}}
                    "data"->{require(start==0L && n in 2L..LIMIT.toLong());start=p;count=n.toInt()}}
                f.seek(end)
            }
            require(rate>0 && start>0 && count%(channels*2)==0);PcmTrack(file,rate,channels,start,count)
        }
    }
}
