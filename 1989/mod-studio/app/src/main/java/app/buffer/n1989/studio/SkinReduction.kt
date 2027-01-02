package app.buffer.n1989.studio

import java.util.BitSet

/** Only the *output* has a triangle budget. Read the source index stream in place;
 * even a dense GLB doesn't need a second copy of its faces or a boxed vertex map.
 * Representatives are real vertices in the same bone group, not every nth face. */
internal object SkinReduction {
    data class Mesh(val vertices:IntArray, val indices:IntArray)
    private data class Corner(val x:Float,val y:Float,val z:Float,val u:Float,val v:Float)
    /** On unlit static geometry, positions (which determine the generated bone
     * weights) and UVs are the attributes that affect the painted result. An
     * exporter may split these vertices further just for hard shading normals.
     * If this fits, keep EVERY triangle and every UV seam, not a spatial LOD.
     * Cap the temporary map; large inputs still use the streaming reducer. */
    fun paintCorners(p:SkinMesh.Companion.Column,uv:SkinMesh.Companion.Column,ix:SkinMesh.Companion.Column,maxV:Int,maxI:Int):Mesh? {
        if(p.count !in maxV+1..2*maxV || ix.count>maxI)return null
        val ids=HashMap<Corner,Int>();val source=IntArray(maxV);val mapped=IntArray(p.count){-1}
        val out=IntArray(ix.count)
        for(i in out.indices){val at=ix.u(i,0);require(at in mapped.indices){"Missing painted vertex"}
            if(mapped[at]<0){val key=Corner(p.f(at,0),p.f(at,1),p.f(at,2),uv.f(at,0),uv.f(at,1))
                mapped[at]=ids[key] ?: run {val n=ids.size;if(n==maxV)return null;ids[key]=n;source[n]=at;n}}
            out[i]=mapped[at]
        }
        return Mesh(source.copyOf(ids.size),out)
    }
    fun fit(p:SkinMesh.Companion.Column, ix:SkinMesh.Companion.Column, bone:(Int)->Int, maxV:Int, maxI:Int):Mesh {
        val used=BitSet(p.count)
        fun index(i:Int)=ix.u(i,0).also { require(it<p.count){"Missing triangle vertex"} }
        for(i in 0 until ix.count)used.set(index(i))
        if(p.count<=maxV && ix.count<=maxI)return Mesh(IntArray(p.count){it},IntArray(ix.count,::index))
        val lo=FloatArray(3){Float.POSITIVE_INFINITY};val hi=FloatArray(3){Float.NEGATIVE_INFINITY}
        var v=used.nextSetBit(0)
        while(v>=0){for(c in 0..2){val f=p.f(v,c);lo[c]=minOf(lo[c],f);hi[c]=maxOf(hi[c],f)};v=used.nextSetBit(v+1)}
        val span=(0..2).maxOf{(hi[it]-lo[it]).toDouble()}.coerceAtLeast(1e-20)
        val rep=IntArray(maxV);val dist=DoubleArray(maxV)
        // Direct-mapped cache: a collision only costs a lookup, never correctness.
        val tags=IntArray(65536);val ids=IntArray(tags.size)
        fun attempt(grid:Int):Mesh? {
            val cells=HashMap<Long,Int>();val factor=grid/span
            var error=0.0
            fun key(i:Int):Long {var k=bone(i).toLong();error=0.0
                for(c in 0..2){val t=(p.f(i,c)-lo[c])*factor;val j=t.toInt().coerceIn(0,grid-1);k=(k shl 12) or j.toLong();val d=t-(j+.5);error+=d*d};return k}
            var i=used.nextSetBit(0)
            while(i>=0){val k=key(i);val prev=cells[k];val id=prev?:cells.size
                if(prev==null){if(id==maxV)return null;cells[k]=id;dist[id]=Double.POSITIVE_INFINITY}
                if(error<dist[id]){rep[id]=i;dist[id]=error};i=used.nextSetBit(i+1)}
            tags.fill(-1)
            fun vertex(at:Int):Int {val src=index(at);val s=src and (tags.size-1)
                if(tags[s]!=src){ids[s]=cells.getValue(key(src));tags[s]=src};return ids[s]}
            val out=IntArray(maxI);var count=0;val seen=HashSet<Long>()
            for(t in 0 until ix.count step 3){val a=vertex(t);val b=vertex(t+1);val c=vertex(t+2)
                if(a==b||b==c||a==c)continue
                val u=minOf(a,b,c);val v2=if(u==a)b else if(u==b)c else a;val w=a+b+c-u-v2
                if(!seen.add((u.toLong() shl 32) or (v2.toLong() shl 16) or w.toLong()))continue
                if(count+3>maxI)return null;out[count++]=a;out[count++]=b;out[count++]=c}
            return Mesh(rep.copyOf(cells.size),out.copyOf(count))
        }
        var low=1;var high=4095;var best:Mesh?=null
        while(low<=high){val grid=(low+high)/2;val m=attempt(grid);if(m==null)high=grid-1 else {if(m.indices.isNotEmpty())best=m;low=grid+1}}
        return requireNotNull(best){"No visible triangles survive optimization. Check the model’s scale and topology."}
    }
}
