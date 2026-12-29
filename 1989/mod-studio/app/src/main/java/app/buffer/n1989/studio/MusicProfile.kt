package app.buffer.n1989.studio

import android.content.Context
import app.buffer.n1989.title.hex
import java.io.File
import java.io.InputStream
import java.io.OutputStream
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.security.MessageDigest
import org.json.JSONObject

internal class MusicProfile(c:Context,scope:String){
    init{require(BetterLayout.validScope(scope))};private val dir=File(File(c.filesDir,"music-profiles"),scope);private val pref=c.getSharedPreferences("1989.music.$scope",0)
    val tracks=listOf("title","background","chase")
    fun id(k:String)=pref.getString("$k.file",null)?.also{require(it.matches(Regex("[a-f0-9]{64}")))}
    fun enabled(k:String)=pref.getBoolean(k,false)
    fun enable(k:String,on:Boolean){require(k in tracks||k=="spider");check(pref.edit().putBoolean(k,on).commit())}
    fun label(k:String)=pref.getString("$k.name",null) ?: if(id(k)==null) "Original" else "Previously selected song (filename unavailable)"
    fun file(k:String)=File(dir,requireNotNull(id(k)))
    fun millis(k:String)=if(pref.contains("$k.ms"))pref.getLong("$k.ms",0) else PcmTrack.inspect(file(k)).let { it.frames*1000L/it.rate }
    fun stamp()=tracks.joinToString { "$it:${id(it).takeIf { _->enabled(it) }}" }+":spider="+(enabled("spider") && enabled("chase") && id("chase")!=null)
    fun select(k:String,input:InputStream,name:String?=null)=input.use { src->synchronized(lock){
        require(k in tracks);check(dir.isDirectory || dir.mkdirs());val temp=File.createTempFile(".chosen",null,dir);val decoded=File.createTempFile(".decoded",null,dir)
        try{
            temp.outputStream().buffered().use{out->val b=ByteArray(65536);var total=0L;while(true){val n=src.read(b);if(n<0)break;require(n>0);total+=n;require(total<=512L*1024*1024){"Song file exceeds the 512 MiB input limit. Previous track kept."};out.write(b,0,n)}}
            val track=try{PcmTrack.inspect(temp)}catch(notBankReady:Exception){DecodedSong.convert(temp,decoded);PcmTrack.inspect(decoded)}
            val md=MessageDigest.getInstance("SHA-256");track.file.inputStream().use{f->val b=ByteArray(65536);while(true){val n=f.read(b);if(n<0)break;md.update(b,0,n)}}
            val digest=hex(md.digest());val dest=File(dir,digest);check(dest.isFile || track.file.renameTo(dest));check(pref.edit().putString("$k.file",digest).putString("$k.name",songLabel(name)).putLong("$k.ms",track.frames*1000L/track.rate).putBoolean(k,true).commit())
            val keep=tracks.mapNotNull(::id);dir.listFiles()?.filter{it.name !in keep}?.forEach{it.delete()};track.frames/track.rate
        }finally{decoded.delete();temp.delete()}
    }}
    // Hold open read descriptors for a sign? Instead serialize profile changes and
    // hash-check each immutable source when producing its staged resource. A concurrent
    // replacement can fail the sign; it can never silently substitute another track.
    fun snapshot():AudioPlan=synchronized(lock){AudioPlan(tracks.filter{enabled(it)}.mapNotNull { k->id(k)?.let { k to PcmTrack.inspect(File(dir,it)) } }.toMap(),enabled("spider"),tracks.associateWith(::label))}
    companion object{private val lock=Any()}
}
internal class AudioPlan(private val chosen:Map<String,PcmTrack>,private val spider:Boolean,labels:Map<String,String> = emptyMap()){
    val installed=JSONObject().apply {
        for((k,t) in chosen)put(k,JSONObject().put("id",t.file.name).put("name",labels[k]).put("ms",t.frames*1000L/t.rate))
        put("spider",spider && "chase" in chosen)
    }
    private data class Stream(val member:String,val stockBytes:Long,val tracks:List<String>)
    private val streams=listOf(
        Stream("assets/bin/Data/sharedassets0.resource",3666048L,listOf("title")),
        Stream("assets/bin/Data/sharedassets1.resource",43460113L,listOf("background","chase"))
    )
    private data class Bank(val track:PcmTrack,val offset:Long)
    // Assign exactly one location per active track, even if several AudioClips use
    // it. The metadata writer and the resource appender share this same schedule.
    private val banks=buildMap<String,Bank> {
        for(stream in streams){
            var end=stream.stockBytes
            for(key in stream.tracks){
                val track=chosen[key]?:continue
                val offset=(end+31) and -32L
                put(key,Bank(track,offset));end=offset+track.bankSize
            }
        }
    }
    val members=streams.filter{stream->stream.tracks.any{it in banks}}.map{it.member}.toSet()
    fun append(name:String,oldSize:Long,out:OutputStream){
        val stream=streams.single{it.member==name};require(name in members && oldSize==stream.stockBytes)
        var end=oldSize
        for(key in stream.tracks){
            val bank=banks[key]?:continue;val track=bank.track;val md=MessageDigest.getInstance("SHA-256")
            track.file.inputStream().use{input->val buf=ByteArray(65536);while(true){val n=input.read(buf);if(n<0)break;md.update(buf,0,n)}}
            check(hex(md.digest())==track.file.name){"Chosen music changed. Pick the track again."}
            val pad=bank.offset-end;check(pad in 0L..31L);out.write(ByteArray(pad.toInt()));track.bank(out);end=bank.offset+track.bankSize
        }
    }
    fun apply(row:JSONObject,data:ByteArray){val ops=row.optJSONArray("music")?:return;val b=ByteBuffer.wrap(data).order(ByteOrder.LITTLE_ENDIAN)
        for(i in 0 until ops.length()){val op=ops.getJSONArray(i);val tag=op.getString(1);val k=if(tag=="spider"&&spider)"chase" else tag;val bank=banks[k]?:continue;val t=bank.track;val at=op.getInt(0);check(b.getInt(at)==op.getInt(3));b.putInt(at,when(op.getString(2)){"m_Offset"->bank.offset.toInt();"m_Size"->t.bankSize;"m_Length"->(t.frames.toFloat()/t.rate).toRawBits();"m_Frequency"->t.rate;"m_Channels"->t.channels;"m_BitsPerSample"->16;"m_LoadType"->2;"m_CompressionFormat"->0;else->error("Unknown clip parameter")})}
    }
}
