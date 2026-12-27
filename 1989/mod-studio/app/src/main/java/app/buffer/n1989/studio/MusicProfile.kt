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
    fun stamp()=tracks.joinToString { "${it}:${id(it)}:${enabled(it)}" }+":spider="+enabled("spider")
    fun select(k:String,input:InputStream)=input.use { src->synchronized(lock){
        require(k in tracks);check(dir.isDirectory || dir.mkdirs());val temp=File.createTempFile(".chosen",null,dir);val md=MessageDigest.getInstance("SHA-256")
        try{temp.outputStream().use { out->val b=ByteArray(65536);var total=0L;while(true){val n=src.read(b);if(n<0)break;total+=n;require(n>0 && total<=PcmTrack.LIMIT){"Use a WAV up to 96 MiB"};md.update(b,0,n);out.write(b,0,n)} };val track=PcmTrack.inspect(temp);val digest=hex(md.digest());check(temp.renameTo(File(dir,digest)));check(pref.edit().putString("$k.file",digest).putBoolean(k,true).commit());val keep=tracks.mapNotNull(::id);dir.listFiles()?.filter{it.name !in keep}?.forEach{it.delete()};track.frames/track.rate
        }finally{temp.delete()}
    }}
    // Hold open read descriptors for a sign? Instead serialize profile changes and
    // hash-check each immutable source when producing its staged resource. A concurrent
    // replacement can fail the sign; it can never silently substitute another track.
    fun snapshot():AudioPlan=synchronized(lock){AudioPlan(tracks.filter{enabled(it)}.mapNotNull { k->id(k)?.let { k to PcmTrack.inspect(File(dir,it)) } }.toMap(),enabled("spider"))}
    companion object{private val lock=Any()}
}
internal class AudioPlan(private val chosen:Map<String,PcmTrack>,private val spider:Boolean){
    private val entries=listOf("assets/bin/Data/sharedassets0.resource","assets/bin/Data/sharedassets1.resource")
    private val stock=listOf(3666048L,43460113L)
    private fun keys(i:Int)=(if(i==0)listOf("title") else listOf("background","chase")).filter{it in chosen}
    val members=entries.indices.filter{keys(it).isNotEmpty()}.map{entries[it]}.toSet()
    private val offsets=buildMap<String,Long>{for(i in entries.indices){var pos=stock[i];for(k in keys(i)){pos=(pos+31) and -32L;put(k,pos);pos+=chosen.getValue(k).bankSize}}}
    fun append(name:String,oldSize:Long,out:OutputStream){val i=entries.indexOf(name);require(i>=0&&oldSize==stock[i]);var pos=oldSize;for(k in keys(i)){val track=chosen.getValue(k);val md=MessageDigest.getInstance("SHA-256");track.file.inputStream().use{input->val b=ByteArray(65536);while(true){val n=input.read(b);if(n<0)break;md.update(b,0,n)}};check(hex(md.digest())==track.file.name){"Chosen music changed. Pick the track again."};val at=offsets.getValue(k);out.write(ByteArray((at-pos).toInt()));track.bank(out);pos=at+track.bankSize}}
    fun apply(row:JSONObject,data:ByteArray){val ops=row.optJSONArray("music")?:return;val b=ByteBuffer.wrap(data).order(ByteOrder.LITTLE_ENDIAN)
        for(i in 0 until ops.length()){val op=ops.getJSONArray(i);val tag=op.getString(1);val k=if(tag=="spider"&&spider)"chase" else tag;val t=chosen[k]?:continue;val at=op.getInt(0);check(b.getInt(at)==op.getInt(3));b.putInt(at,when(op.getString(2)){"m_Offset"->offsets.getValue(k).toInt();"m_Size"->t.bankSize;"m_Length"->(t.frames.toFloat()/t.rate).toRawBits();"m_Frequency"->t.rate;"m_Channels"->t.channels;"m_BitsPerSample"->16;"m_LoadType"->2;"m_CompressionFormat"->0;else->error("Unknown clip parameter")})}
    }
}
