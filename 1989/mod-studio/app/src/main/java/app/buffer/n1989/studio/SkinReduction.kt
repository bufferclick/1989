package app.buffer.n1989.studio

/** Input and runtime budgets are independent. Cluster referenced positions in bind space,
 * not consecutive triangle numbers (dropping every nth face leaves holes). Keep different
 * dominant bones separate, and use an actual vertex's UV, normal and four weights.
 * A bounded search retains the finest successful grid; never truncate an index stream. */
internal object SkinReduction {
    data class Mesh(val vertices:IntArray,val indices:IntArray)
    fun fit(p:SkinMesh.Companion.Column,bone:ByteArray,indices:IntArray,maxV:Int,maxI:Int):Mesh {
        if(p.count<=maxV && indices.size<=maxI)return Mesh(IntArray(p.count){it},indices)
        val lo=FloatArray(3){Float.POSITIVE_INFINITY};val hi=FloatArray(3){Float.NEGATIVE_INFINITY}
        val used=BooleanArray(p.count);for(i in indices)used[i]=true
        for(i in used.indices)if(used[i])for(c in 0..2){val v=p.f(i,c);lo[c]=minOf(lo[c],v);hi[c]=maxOf(hi[c],v)}
        val span=(0..2).maxOf{(hi[it]-lo[it]).toDouble()}.coerceAtLeast(1e-20)
        val remap=IntArray(p.count);val representative=IntArray(maxV);val distance=DoubleArray(maxV)
        fun attempt(grid:Int):Mesh? {
            val cells=HashMap<Long,Int>();val factor=grid/span
            for(i in used.indices)if(used[i]){
                var key=bone[i].toLong();var error=0.0
                for(c in 0..2){val scaled=(p.f(i,c)-lo[c])*factor;val j=scaled.toInt().coerceIn(0,grid-1);key=(key shl 12) or j.toLong();val d=scaled-(j+.5);error+=d*d}
                val existing=cells[key];val to=existing ?: cells.size
                if(existing==null){if(to==maxV)return null;cells[key]=to;distance[to]=Double.POSITIVE_INFINITY}
                if(error<distance[to]){distance[to]=error;representative[to]=i};remap[i]=to
            }
            val out=IntArray(maxI);var count=0;val seen=HashSet<Long>()
            for(t in indices.indices step 3){val a=remap[indices[t]];val b=remap[indices[t+1]];val c=remap[indices[t+2]]
                if(a==b||b==c||a==c)continue
                val u=minOf(a,b,c);val v=if(u==a)b else if(u==b)c else a;val w=a+b+c-u-v
                if(!seen.add((u.toLong() shl 32) or (v.toLong() shl 16) or w.toLong()))continue
                if(count+3>maxI)return null;out[count++]=a;out[count++]=b;out[count++]=c
            }
            return Mesh(representative.copyOf(cells.size),out.copyOf(count))
        }
        var low=1;var high=4095;var best:Mesh?=null
        while(low<=high){val grid=(low+high)/2;val m=attempt(grid);if(m==null)high=grid-1 else {if(m.indices.isNotEmpty())best=m;low=grid+1}}
        return requireNotNull(best){"No visible triangles survive optimization. Check the model’s scale and topology."}
    }
}
