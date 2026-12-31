package app.buffer.n1989.studio

/** A static surface has no authored weights. Blend nearby anatomical segments,
 * not the nearest individual joint (which tore long triangles at elbows/knees).
 * Finger tips cannot accidentally own the torso. This is an estimate, not rig recovery. */
internal class StaticWeights(dst:Map<String,Int>,private val rest:List<V3>){
    private val links=mutableListOf<Pair<Int,Int>>()
    private val blend:Double
    init {
        fun line(vararg names:String){val ids=names.map{dst.getValue("Bip01 $it")};links+=ids.zipWithNext();links+=ids.last() to ids.last()}
        line("Spine","Spine2","Spine3","Neck","Head")
        for(s in listOf("L ","R ")){line(s+"Clavicle",s+"UpperArm",s+"Forearm",s+"Hand");line(s+"Thigh",s+"Calf",s+"Foot")}
        val length=(rest[dst.getValue("Bip01 Head")]-rest[dst.getValue("Bip01 Spine")]).length();blend=(length*.09)*(length*.09)
    }
    fun weights(p:V3,out:MutableMap<Int,Double>){
        val nearest=links.map{(parent,child)->val start=rest[parent];val v=rest[child]-start;val t=(p-start).dot(v)/v.dot(v).coerceAtLeast(1e-12);val d=p-(start+v*t.coerceIn(0.0,1.0));parent to (blend+d.dot(d)).coerceAtLeast(1e-12)}.sortedBy{it.second}.take(4)
        var sum=0.0;for((i,d) in nearest){val w=1/(d*d);out[i]=w;sum+=w};for(key in out.keys)out[key]=out.getValue(key)/sum
    }
}
