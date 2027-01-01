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

/** For an unrigged, outstretched upright figure, first weight its OWN stance.
 * The game's bind feet are very far apart and the arm pivots long. Assigning
 * close-set source legs by distance to those already-splayed bones crossed knees
 * and assigned boots to calves. Retarget after weighting, just like a rigged GLB.
 * Coordinates are glTF: +Y up, +Z forward, anatomical left is +X. */
internal class UprightFit(lo:V3,hi:V3,private val dst:Map<String,Int>,rest:List<V3>,pose:List<Basis>?,bind:List<Basis>){
    private val roles=mutableMapOf<String,V3>()
    private val h=hi.y-lo.y;private val w=(hi.x-lo.x)*.5
    private val center=V3((hi.x+lo.x)*.5,lo.y,(hi.z+lo.z)*.5)
    private fun joint(name:String,x:Double,y:Double){roles["Bip01 $name"]=center+V3(x*w,y*h,0.0)}
    private val weights:StaticWeights;private val mapping:Map<Int,Basis>
    private val posed:Map<Int,Basis>?;private val skin=pose?.mapIndexed{i,m->m.times(bind[i])}
    init{
        joint("Spine",0.0,.52);joint("Spine2",0.0,.65);joint("Spine3",0.0,.75);joint("Neck",0.0,.858);joint("Head",0.0,.90)
        for((side,sign) in listOf("L " to 1.0,"R " to -1.0)){
            joint(side+"Thigh",sign*.125,.51);joint(side+"Calf",sign*.137,.275);joint(side+"Foot",sign*.14,.07)
            joint(side+"Clavicle",sign*.075,.80);joint(side+"UpperArm",sign*.23,.805);joint(side+"Forearm",sign*.53,.805);joint(side+"Hand",sign*.82,.805)
        }
        val source=rest.toMutableList();for((key,v) in roles)source[dst.getValue(key)]=v
        weights=StaticWeights(dst,source);val fit=RigFit(dst,rest,roles);mapping=roles.keys.associate{dst.getValue(it) to fit.bind(it)}
        posed=pose?.let{actual->
            val visual=actual.map(Basis::p).toMutableList()
            // Keep the game shoulder and elbow pivots. Granny's wrist is nearly
            // two upper arms away from her elbow, which stretches a regular
            // humanoid's sleeves, hands and painted seams. Size the drawn lower
            // arm from the source upper/lower ratio, along the real forearm.
            for(side in listOf("L ","R ")){
                val names=listOf("UpperArm","Forearm","Hand").map{"Bip01 $side$it"}
                val (shoulder,elbow,wrist)=names.map(dst::getValue)
                val (a,b,c)=names.map(roles::getValue)
                visual[wrist]=visualWrist(visual[shoulder],visual[elbow],visual[wrist],(b-a).length(),(c-b).length())
            }
            val f=RigFit(dst,visual,roles);roles.keys.associate{key->dst.getValue(key) to f.bind(key)}
        }
    }
    fun place(p:V3,n:V3?,out:MutableMap<Int,Double>):Pair<V3,V3>{
        weights.weights(p,out)
        fun placeIn(transforms:Map<Int,Basis>):Pair<V3,V3>{var point=ORIGIN;var normal=ORIGIN
            for((bone,weight) in out){val t=transforms.getValue(bone);point+=t.point(p)*weight;if(n!=null)normal+=t.inverse().coords(n)*weight}
            return point to normal
        }
        if(skin!=null && posed!=null){val (point,normal)=placeIn(posed);unpose(skin,out,point,normal)?.let{return it}}
        return placeIn(mapping)
    }
}

// This is a visual landmark, never a write to the player's bone hierarchy.
internal fun visualWrist(shoulder:V3,elbow:V3,wrist:V3,upper:Double,lower:Double):V3 {
    val axis=wrist-elbow;val target=(elbow-shoulder).length()
    if(upper<=1e-9 || lower<=1e-9 || target<=1e-9 || axis.length()<=1e-9)return wrist
    return elbow+axis.unit()*(target*lower/upper)
}

/** Fit in the actor's authored pose, then solve for the vertex Unity actually
 * stores. Averaging *inverted* transforms is not the inverse of skinning. A
 * shoulder, elbow or coat seam often has several influences. Keep the stock
 * bones, inverse binds, animator and renderer; only the private mesh changes. */
internal fun unpose(skin:List<Basis>,weights:Map<Int,Double>,point:V3,normal:V3):Pair<V3,V3>? {
    var x=ORIGIN;var y=ORIGIN;var z=ORIGIN;var at=ORIGIN
    for((i,w) in weights){val m=skin[i];x+=m.x*w;y+=m.y*w;z+=m.z*w;at+=m.p*w}
    val basis=Basis(x,y,z,at);val size=maxOf(x.length(),y.length(),z.length())
    if(size==0.0 || kotlin.math.abs(x.dot(y.cross(z)))<1e-4*size*size*size)return null
    val rest=basis.inverse().point(point)
    return if(rest.length()<1000)rest to basis.coords(normal) else null
}
