"""Subdivide our wide *test* figure in its bind pose. No stock shape data or new bones."""
import struct


def subdivide(shape):
    faces=shape['triangles'];n=1
    while len(faces)*(n+1)*(n+2)//2<=65536:n+=1
    verts=[];tri=[]
    for ai,bi,ci in faces:
        a,b,c=[shape['vertices'][k] for k in (ai,bi,ci)]
        assert a['normal']==b['normal']==c['normal'] and a['weights']==b['weights']==c['weights']
        rows=[]
        for i in range(n+1):
            row=[]
            for j in range(n-i+1):
                def mix(key):return [(x*(n-i-j)+y*i+z*j)/n for x,y,z in zip(a[key],b[key],c[key])]
                row.append(len(verts));verts.append(dict(position=mix('position'),normal=a['normal'],uv=mix('uv'),weights=a['weights']))
            rows.append(row)
        for i in range(n):
            for j in range(n-i):
                tri.append([rows[i][j],rows[i+1][j],rows[i][j+1]])
                if j+1<n-i:tri.append([rows[i+1][j],rows[i+1][j+1],rows[i][j+1]])
    assert 65536<len(verts)<=500000 and 8192<len(tri)<=1000000
    return dict(vertices=verts,triangles=tri)


def installed_mesh(mesh, shape, names):
    # The actual draw range, not padding, must index bound, representative input
    # vertices across the figure. The independent two-camera test checks its appearance.
    count=mesh['m_SubMeshes'][0]['indexCount'];ib=bytes(mesh['m_IndexBuffer']);vb=bytes(mesh['m_VertexData']['m_DataSize'])
    indices=struct.unpack_from(f'<{count}H',ib);used=set(indices)
    assert count%3==0 and 3072<count<=24576 and max(used)<4096 and not any(ib[2*count:])
    assert all(len(set(indices[i:i+3]))==3 for i in range(0,count,3))
    def key(v):
        x,y,z=v['position'];name,=[p[0] for p in v['weights']]
        return struct.pack('<3f',x,y,-z),names.index(name)
    originals={key(v) for v in shape['vertices']};bones=set()
    for i in used:
        w=struct.unpack_from('<4f4i',vb,4096*40+i*32);assert w[:4]==(1.,0.,0.,0.) and w[5:]==(0,0,0)
        assert (vb[i*24:i*24+12],w[4]) in originals,'Unrelated mesh in the signed copy'
        bones.add(w[4])
    assert len(bones)>10
    return dict(inputVertices=len(shape['vertices']),inputTriangles=len(shape['triangles']),drawnVertices=len(used),drawnTriangles=count//3,bonesDrawn=len(bones))
