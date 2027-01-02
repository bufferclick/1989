package app.buffer.n1989.studio

import org.json.JSONArray
import org.json.JSONObject
import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlin.math.*

private typealias Col=SkinMesh.Companion.Column
private fun Col.vec(i:Int)=V3(f(i,0).toDouble(),f(i,1).toDouble(),f(i,2).toDouble())
private data class Piece(val node:Int,val material:Int,val pos:Col,val normal:Col?,val uv:Col?,val indices:Col,val joints:Col?,val weights:Col?)
private class Mapping(val bone:Int,val affine:Basis){val normal=affine.inverse();fun normal(v:V3)=normal.coords(v)}

internal object SceneSkin {
    fun fit(g:GltfData,rig:JSONArray,pixels:((ByteBuffer,Int)->IntArray)?):SkinMesh {
        val nodes=g.nodes;val doc=g.doc;val parents=IntArray(nodes.length()){-1}
        for(i in parents.indices){val children=nodes.getJSONObject(i).optJSONArray("children")?:continue
            for(k in 0 until children.length()){val j=integer(children.get(k));need(j in parents.indices && parents[j]<0 && i!=j,"Invalid scene hierarchy");parents[j]=i}}
        val roots=doc.optJSONArray("scenes")?.getJSONObject(doc.n("scene",0))?.getJSONArray("nodes")?.let{a->(0 until a.length()).map{integer(a.get(it))}.toSet()}
        fun chain(start:Int):List<Int>{val order=ArrayList<Int>();var i=start;while(i>=0){need(order.size<256 && i !in order,"Invalid scene hierarchy");order+=i;i=parents[i]};return order}
        val meshes=doc.getJSONArray("meshes");val skins=mutableSetOf<Int>();val parts=ArrayList<Piece>()
        fun optional(a:JSONObject,key:String,type:String,width:Int,vararg formats:Int)=if(a.has(key))g.read(a.n(key),type,width,Int.MAX_VALUE,*formats) else null
        for(i in parents.indices){val node=nodes.getJSONObject(i);if(!node.has("mesh") || roots!=null && chain(i).last() !in roots)continue
            val primitives=meshes.getJSONObject(node.n("mesh")).getJSONArray("primitives");if(node.has("skin"))skins+=node.n("skin")
            for(k in 0 until primitives.length()) {val p=primitives.getJSONObject(k);need(p.n("mode",4)==4,"The selected scene must use triangles");val a=p.getJSONObject("attributes")
                val pos=g.read(a.n("POSITION"),"VEC3",3,Int.MAX_VALUE,5126);val mat=if(p.has("material"))p.n("material") else -1
                val desc=SurfaceAtlas.diffuse(doc,mat);val uv=optional(a,"TEXCOORD_"+(desc.first?.n("texCoord",0)?:0),"VEC2",2,5126,5121,5123)
                val norm=optional(a,"NORMAL","VEC3",3,5126);val js=optional(a,"JOINTS_0","VEC4",4,5121,5123);val ws=optional(a,"WEIGHTS_0","VEC4",4,5126,5121,5123)
                val ix=optional(p,"indices","SCALAR",1,5121,5123,5125)?:Col(g.buf,0,pos.count,0,0)
                need(parts.size<256 && ix.count>=3 && ix.count%3==0 && pos.count>=3 && (js!=null)==node.has("skin") && (js!=null)==(ws!=null) && listOfNotNull(norm,uv,js,ws).all{it.count==pos.count} && (desc.first==null||uv!=null),"Incomplete triangle, skin or material data")
                parts+=Piece(i,mat,pos,norm,uv,ix,js,ws)
            }
        }
        need(parts.isNotEmpty(),"The selected scene has no character meshes")
        val dest=(0 until rig.length()).associateBy{rig.getJSONObject(it).getString("name")};need(dest.size==39,"Different game rig")
        val inverseBinds=(0 until rig.length()).map{i->Basis.matrix(rig.getJSONObject(i).getJSONArray("inverseBind")::getDouble)}
        val rest=inverseBinds.map{it.inverse().p}
        val transforms=mutableMapOf<Int,Basis>();fun local(i:Int)=transforms.getOrPut(i){Basis.node(nodes.getJSONObject(i))}
        fun world(i:Int)=chain(i).asReversed().fold(Basis.identity){acc,n->acc.times(local(n))}
        val skinned=mutableMapOf<Int,Mapping>();val binds=mutableMapOf<Int,Basis>();val jointTables=mutableMapOf<Int,IntArray>()
        if(skins.isNotEmpty()){
            // Body, eyes, hair and clothes often have different JOINTS_0 tables
            // referring to the same armature. Indices are local to *each skin*.
            val roles=mutableMapOf<Int,String>();val semantics=RigFit.declaredRoles(doc);var native=true
            for(s in skins){val skin=doc.getJSONArray("skins").getJSONObject(s);val names=skin.getJSONArray("joints");val joints=IntArray(names.length()){integer(names.get(it))};jointTables[s]=joints
                need(joints.isNotEmpty() && joints.all{it in parents.indices} && joints.toSet().size==joints.size,"Repeated or absent skin joint")
                val inv=g.read(skin.n("inverseBindMatrices"),"MAT4",16,nodes.length(),5126);need(inv.count==joints.size,"Inconsistent inverse binds")
                for((k,i) in joints.withIndex()){val name=nodes.getJSONObject(i).optString("name");val ib=Basis.matrix{inv.f(k,it).toDouble()};val bind=ib.inverse()
                    val old=binds.put(i,bind);need(old==null || old.close(bind),"The character uses incompatible bind spaces; apply mesh transforms before exporting")
                    if(name !in dest)native=false;val role=semantics[i] ?: if(name in dest)name else RigFit.role(name);if(role!=null && role in dest)roles[i]=role
                }
            }
            if(native){for((i,bind) in binds){
                val idx=dest.getValue(nodes.getJSONObject(i).getString("name"));val expected=rig.getJSONObject(idx).getJSONArray("inverseBind");need(bind.inverse().close(Basis.matrix(expected::getDouble)),"Visual has a different rest rig");skinned[i]=Mapping(idx,Basis.identity)
            }}else{
                // More source spine joints than destination segments is normal on
                // Mixamo. Collapse only helpers on the SAME anatomical chain.
                for(same in roles.entries.groupBy{it.value}.values.filter{it.size>1}){
                    val ordered=same.map{it.key}.sortedBy{chain(it).size};val top=ordered.first()
                    need(ordered.zipWithNext().all{(a,b)->a in chain(b)},"Two armatures map to the same body part; export one character")
                    same.filter{it.key!=top}.forEach{roles.remove(it.key)}
                }
                need(roles.values.toSet().size==roles.size && listOf("Bip01 Head","Bip01 Spine","Bip01 L UpperArm","Bip01 R UpperArm").all{it in roles.values},"Couldn't identify head, torso and shoulders for automatic retargeting")
                val fit=RigFit(dest,rest,roles.entries.associate{(n,k)->k to binds.getValue(n).p});for((n,k) in roles)skinned[n]=Mapping(dest.getValue(k),fit.bind(k))
            }
        }
        // Attach a separate hat/eyes/prop using its authored joint-local transform.
        // A helper joint with an unused identity bind is NOT a world-space origin.
        val tables=jointTables.mapValues{(_,joints)->joints.map{n->chain(n).firstNotNullOfOrNull{skinned[it]}}}
        val attached=mutableMapOf<Int,Mapping>();val free=mutableMapOf<Int,Basis>()
        for(p in parts.filter{it.joints==null}){val c=chain(p.node);val owner=c.firstOrNull{it in skinned};if(owner==null){free[p.node]=world(p.node);continue}
            val m=skinned.getValue(owner);val rel=c.takeWhile{it!=owner}.asReversed().fold(binds.getValue(owner)){acc,n->acc.times(local(n))};attached[p.node]=Mapping(m.bone,m.affine.times(rel))}
        if(free.isNotEmpty() && skinned.isNotEmpty()){
            // A loose prop beside a rigged body is NOT a second character. Map
            // its centre into the same bind space and keep its original dimensions.
            val ref=skinned.keys.first();val toBind=binds.getValue(ref).times(world(ref).inverse())
            for((node,transform) in free){val at=toBind.times(transform);var center=ORIGIN;var count=0L
                for(p in parts.filter{it.node==node})for(i in 0 until p.pos.count){center+=at.point(p.pos.vec(i));count++}
                center*=1.0/count;val owner=skinned.keys.minBy{(binds.getValue(it).p-center).length()};val m=skinned.getValue(owner);attached[node]=Mapping(m.bone,m.affine.times(at))}
            free.clear()
        }
        val smooth by lazy { StaticWeights(dest,rest) }
        var upright:UprightFit?=null;var staticFit:Basis?=null
        if(free.isNotEmpty()){
            // Fit an unrigged, glTF Y-up scene to the game body. Only its visual gets
            // blended segment weights; this is not importing physics or animation.
            var lo=V3(Double.POSITIVE_INFINITY,Double.POSITIVE_INFINITY,Double.POSITIVE_INFINITY);var hi=lo*(-1.0)
            for(p in parts){val m=free[p.node]?:continue;for(i in 0 until p.pos.count){val v=m.point(p.pos.vec(i));lo=V3(min(lo.x,v.x),min(lo.y,v.y),min(lo.z,v.z));hi=V3(max(hi.x,v.x),max(hi.y,v.y),max(hi.z,v.z))}}
            val head=rest[dest.getValue("Bip01 Head")];val foot=(rest[dest.getValue("Bip01 L Foot")]+rest[dest.getValue("Bip01 R Foot")])*.5
            val frame=Basis.frame(rest[dest.getValue("Bip01 L UpperArm")]-rest[dest.getValue("Bip01 R UpperArm")],head-foot);val scale=(head-foot).length()/max(max(hi.y-lo.y,(hi.x-lo.x)*.35),(hi.z-lo.z)*.35).also{need(it>1e-9,"Empty static mesh bounds")}
            val height=hi.y-lo.y;val wide=(hi.x-lo.x)/height
            if(height>1e-8 && wide in .70..1.23 && hi.z-lo.z<.46*height){
                val poses=if(rig.getJSONObject(0).has("actorPose"))rest.indices.map{Basis.matrix(rig.getJSONObject(it).getJSONArray("actorPose")::getDouble)} else null
                upright=UprightFit(lo,hi,dest,rest,poses, inverseBinds)
            }
            val linear=Basis(frame.x*scale,frame.y*scale,frame.z*scale);staticFit=linear.copy(p=foot-linear.vector(V3((lo.x+hi.x)*.5,lo.y,(lo.z+hi.z)*.5)))
        }
        val materials=parts.map{it.material}.distinct();val atlas=SurfaceAtlas(g,materials,pixels)
        // This compact profile uses one draw. An opaque double-sided static
        // export can have inside-out faces and inward normals by design. Keep
        // its painted exterior without inheriting the old body’s baked lights.
        val paint=skinned.isEmpty() && SurfaceAtlas.twoSidedPaint(doc,materials)
        val vb=ByteBuffer.allocate(SkinMesh.NV*72).order(ByteOrder.LITTLE_ENDIAN);val ib=ByteBuffer.allocate(SkinMesh.NI*2).order(ByteOrder.LITTLE_ENDIAN)
        val sourceV=parts.sumOf{it.pos.count.toLong()};val sourceT=parts.sumOf{it.indices.count/3L};need(sourceV<=Int.MAX_VALUE && sourceT<=Int.MAX_VALUE,"Scene exceeds addressable geometry")
        fun budget(weights:List<Int>,limit:Int,minEach:Int):IntArray {
            val total=weights.sumOf{it.toLong()};if(total<=limit)return weights.toIntArray();val extra=limit-parts.size*minEach;var cum=0L
            return IntArray(parts.size){i->val before=cum;cum+=weights[i]-minEach;minEach+(cum*extra/(total-parts.size*minEach)-before*extra/(total-parts.size*minEach)).toInt()}
        }
        val vertices=budget(parts.map{it.pos.count},SkinMesh.NV,3);val faces=budget(parts.map{it.indices.count/3},SkinMesh.NI/3,1);var base=0
        for((index,p) in parts.withIndex()){
            val rigid=attached[p.node]?:free[p.node]?.let{Mapping(0,requireNotNull(staticFit).times(it))}
            val influences=if(p.joints==null)emptyList() else tables.getValue(nodes.getJSONObject(p.node).n("skin"))
            fun influence(i:Int,c:Int):Mapping{val j=requireNotNull(p.joints).u(i,c);return requireNotNull(influences.getOrNull(j)){"An active bone could not be retargeted"}}
            fun dominant(i:Int):Int{if(rigid!=null)return rigid.bone;val ws=requireNotNull(p.weights);var best=0;for(c in 1..3)if(ws.f(i,c)>ws.f(i,best))best=c;return influence(i,best).bone}
            val corners=if(paint && p.uv!=null)SkinReduction.paintCorners(p.pos,p.uv,p.indices,vertices[index],3*faces[index]) else null
            val reduced=corners ?: SkinReduction.fit(p.pos,p.indices,::dominant,vertices[index],3*faces[index]);need(reduced.indices.isNotEmpty(),"One mesh part contains no usable triangles")
            val positions=ArrayList<V3>();val normals=ArrayList<V3>();val generated=Array(reduced.vertices.size){ORIGIN}
            for((k,i) in reduced.vertices.withIndex()){
                val v=p.pos.vec(i);val n=p.normal?.vec(i);var out=ORIGIN;var normal=ORIGIN;val bones=linkedMapOf<Int,Double>()
                if(upright!=null && p.node in free){val m=free.getValue(p.node);val mapped=upright.place(m.point(v),n?.let{m.inverse().coords(it)},bones);out=mapped.first;normal=mapped.second}
                else if(rigid!=null){out=rigid.affine.point(v);if(n!=null)normal=rigid.normal(n);if(p.node in attached)bones[rigid.bone]=1.0 else smooth.weights(out,bones)}
                else{val ws=requireNotNull(p.weights);var sum=0.0;for(c in 0..3){val w=ws.f(i,c).toDouble();need(w>=0 && w.isFinite(),"Invalid bone weight");if(w==0.0)continue;val m=influence(i,c);sum+=w;out+=m.affine.point(v)*w;if(n!=null)normal+=m.normal(n)*w;bones[m.bone]=(bones[m.bone]?:0.0)+w};need(sum>.0001,"Vertex with no active bone");out*=1/sum;bones.replaceAll{_,v0->v0/sum}}
                need(out.length()<1000,"Model lies outside the fitted character bounds");positions+=out;normals+=normal
                val dst=base+k;for((c,entry) in bones.entries.sortedByDescending{it.value}.withIndex()){val at=SkinMesh.NV*40+dst*32+c*4;vb.putFloat(at,entry.value.toFloat());vb.putInt(at+16,entry.key)}
                val uv=atlas.uv(p.material,p.uv?.f(i,0)?:.5f,p.uv?.f(i,1)?:.5f);for(q in 0..1){val at=SkinMesh.NV*24+dst*16+q*8;vb.putFloat(at,uv.first);vb.putFloat(at+4,uv.second)}
            }
            for(j in reduced.indices.indices step 3){val a=reduced.indices[j];val b=reduced.indices[j+1];val c=reduced.indices[j+2];val normal=(positions[b]-positions[a]).cross(positions[c]-positions[a]);for(k in intArrayOf(a,b,c))generated[k]+=normal;ib.putShort((base+a).toShort());ib.putShort((base+c).toShort());ib.putShort((base+b).toShort())}
            for(i in positions.indices){val v=positions[i];val norm=normals[i].takeIf{it.length()>1e-10}?:generated[i].takeIf{it.length()>1e-10}?:V3(0.0,1.0,0.0);val n=norm.unit();vb.position(24*(base+i));for(x in doubleArrayOf(v.x,v.y,-v.z,n.x,n.y,-n.z))vb.putFloat(x.toFloat())};base+=positions.size
        }
        for((off,stride) in listOf(0 to 24,SkinMesh.NV*24 to 16,SkinMesh.NV*40 to 32))for(i in base until SkinMesh.NV)System.arraycopy(vb.array(),off,vb.array(),off+i*stride,stride)
        return SkinMesh(vb.array(),ib.array(),base,ib.position()/6,sourceV.toInt(),sourceT.toInt(),atlas.rgba,paint)
    }
}
