package app.buffer.n1989.studio

import org.json.JSONArray
import org.json.JSONObject
import kotlin.math.*

internal data class V3(val x:Double,val y:Double,val z:Double){
    operator fun plus(v:V3)=V3(x+v.x,y+v.y,z+v.z);operator fun minus(v:V3)=V3(x-v.x,y-v.y,z-v.z)
    operator fun times(k:Double)=V3(x*k,y*k,z*k);fun dot(v:V3)=x*v.x+y*v.y+z*v.z
    fun cross(v:V3)=V3(y*v.z-z*v.y,z*v.x-x*v.z,x*v.y-y*v.x);fun length()=sqrt(dot(this))
    fun unit():V3{val n=length();require(n.isFinite() && n>1e-12){"Degenerate model transform"};return this*(1/n)}
}
private val X=V3(1.0,0.0,0.0);private val Y=V3(0.0,1.0,0.0);private val Z=V3(0.0,0.0,1.0);internal val ORIGIN=V3(0.0,0.0,0.0)
internal data class Basis(val x:V3,val y:V3,val z:V3,val p:V3=ORIGIN){
    fun vector(v:V3)=x*v.x+y*v.y+z*v.z;fun point(v:V3)=vector(v)+p
    fun coords(v:V3)=V3(x.dot(v),y.dot(v),z.dot(v));fun times(t:Basis)=Basis(vector(t.x),vector(t.y),vector(t.z),point(t.p))
    fun close(v:Basis)=listOf(x to v.x,y to v.y,z to v.z,p to v.p).all{(a,b)->(a-b).length()<=.001*max(1.0,b.length())}
    fun inverse():Basis{val det=x.dot(y.cross(z));require(det.isFinite() && abs(det)>1e-24){"Singular bind transform"};val a=y.cross(z)*(1/det);val b=z.cross(x)*(1/det);val c=x.cross(y)*(1/det)
        return Basis(V3(a.x,b.x,c.x),V3(a.y,b.y,c.y),V3(a.z,b.z,c.z),V3(-a.dot(p),-b.dot(p),-c.dot(p)))}
    companion object{
        val identity=Basis(X,Y,Z)
        fun matrix(a:(Int)->Double):Basis{require((0..15).all{a(it).isFinite()} && listOf(3,7,11).all{abs(a(it))<1e-5} && abs(a(15)-1)<1e-5);fun col(i:Int)=V3(a(i),a(i+1),a(i+2))
            return Basis(col(0),col(4),col(8),col(12))}
        fun node(n:JSONObject):Basis{
            n.optJSONArray("matrix")?.let{return matrix(it::getDouble)}
            fun arr(k:String,vararg floats:Double):DoubleArray {val a=n.optJSONArray(k)?:return floats;require(a.length()==floats.size);return DoubleArray(a.length()){a.getDouble(it).also{v->require(v.isFinite())}}}
            val t=arr("translation",0.0,0.0,0.0);val s=arr("scale",1.0,1.0,1.0);val r=arr("rotation",0.0,0.0,0.0,1.0);val q=V3(r[0],r[1],r[2]);val w=r[3];require(abs(q.dot(q)+w*w-1)<.01)
            fun rotate(v:V3)=v+q.cross(q.cross(v)+v*w)*2.0
            return Basis(rotate(X)*s[0],rotate(Y)*s[1],rotate(Z)*s[2],V3(t[0],t[1],t[2]))
        }
        fun frame(horizontal:V3,vertical:V3):Basis{val x=horizontal.unit();val z=x.cross(vertical).unit();return Basis(x,z.cross(x),z)}
    }
}

/** Match anatomical segments, not joint-table order. Unknown helpers and fingertips
 * follow their nearest mapped ancestor. The game's animation and bind matrices never change. */
internal class RigFit(val dst:Map<String,Int>,val stock:List<V3>,val source:Map<String,V3>){
    companion object {
        /** VRM human-bone metadata takes precedence over guessing from node names.
         * No avatar scripts, springs, expressions or user-provided URLs are read. */
        fun declaredRoles(doc:JSONObject):Map<Int,String> = buildMap {
            val ext=doc.optJSONObject("extensions") ?: return@buildMap
            ext.optJSONObject("VRMC_vrm")?.optJSONObject("humanoid")?.optJSONObject("humanBones")?.let{bones->for(name in bones.keys())role(name)?.let{put(bones.getJSONObject(name).n("node"),it)}}
            ext.optJSONObject("VRM")?.optJSONObject("humanoid")?.optJSONArray("humanBones")?.let{bones->for(i in 0 until bones.length()){val b=bones.getJSONObject(i);role(b.getString("bone"))?.let{put(b.n("node"),it)}}}
        }
        fun role(input:String):String? {
            val n=input.lowercase(java.util.Locale.ROOT).substringAfterLast(':').substringAfterLast('|').replace(Regex("_0[0-9]+$"),"").removeSuffix(".001").removePrefix("mixamorig").removePrefix("def-")
                .replace(Regex("^(?:j[_. -])?bip[0-9]*[_. -]+"),"")
            val side=when{n.contains("left")||n.endsWith(".l")||n.endsWith("_l")||n.matches(Regex("l[ _.-].*"))->"L ";n.contains("right")||n.endsWith(".r")||n.endsWith("_r")||n.matches(Regex("r[ _.-].*"))->"R ";else->""}
            val base=n.replace(Regex("[._][lr]$|^[lr][ _.-]"),"").replace("left","").replace("right","").replace("_","").replace("-","")
            val part=when(base){"hips","pelvis","bone"->"Spine";"spine","spine1","chest"->"Spine2";"spine2","upperchest"->"Spine3";"head"->"Head";"neck"->"Neck";"shoulder","clavicle"->"Clavicle";"uparm","upperarm","arm"->"UpperArm";"lowarm","lowerarm","forearm"->"Forearm";"hand","wrist"->"Hand";"upleg","upperleg","thigh"->"Thigh";"lowleg","lowerleg","leg","calf","shin"->"Calf";"foot","ankle"->"Foot";else->return null}
            return "Bip01 $side$part"
        }
    }
    private fun axes(at:(String)->V3)=Basis.frame(at("Bip01 R UpperArm")-at("Bip01 L UpperArm"),at("Bip01 Head")-at("Bip01 Spine"))
    private fun dstAt(n:String)=stock[dst.getValue(n)]
    private val from=axes(source::getValue);private val to=axes(::dstAt)
    private val size=(dstAt("Bip01 Head")-dstAt("Bip01 Spine")).length()/(source.getValue("Bip01 Head")-source.getValue("Bip01 Spine")).length()
    private val fits=mutableMapOf<String,Basis>()
    fun bind(key:String):Basis=fits.getOrPut(key){
        val child=when{key.endsWith("Clavicle")->key.replace("Clavicle","UpperArm");key.endsWith("UpperArm")->key.replace("UpperArm","Forearm");key.endsWith("Forearm")->key.replace("Forearm","Hand");key.endsWith("Thigh")->key.replace("Thigh","Calf");key.endsWith("Calf")->key.replace("Calf","Foot");else->mapOf("Bip01 Spine" to "Bip01 Spine2","Bip01 Spine2" to "Bip01 Spine3","Bip01 Spine3" to "Bip01 Neck","Bip01 Neck" to "Bip01 Head")[key]}
        val parent=when{key.endsWith("Hand")->key.replace("Hand","Forearm");else->null}
        val other=child?.takeIf{it in source}?:parent?.takeIf{it in source};val p=source.getValue(key);val target=dstAt(key)
        val a=other?.let{to.vector(from.coords(source.getValue(it)-p))};val b=other?.let{dstAt(it)-target}
        fun transform(v:V3):V3 {
            val w=to.vector(from.coords(v));if(a==null || b==null || a.length()<1e-8 || b.length()<1e-8)return w*size
            val u=a.unit();val d=b.unit();val c=u.dot(d).coerceIn(-1.0,1.0);val cross=u.cross(d);val scaled=w*size+u*(w.dot(u)*(b.length()/a.length()-size))
            if(c<-.99999){val axis=u.cross(if(abs(u.x)<.8)X else Y).unit();return axis*(2*axis.dot(scaled))-scaled}
            return scaled+cross.cross(scaled)+cross.cross(cross.cross(scaled))*(1/(1+c))
        };val linear=Basis(transform(X),transform(Y),transform(Z));linear.copy(p=target-linear.vector(p))
    }
}
