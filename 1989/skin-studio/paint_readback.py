"""Observe two known opaque, single-texture character fixtures. Check every
triangle's signed UVs against the *source document*, not against a second run
of the Kotlin fitter. Nothing from the input is published by this check.
"""
import io,json,struct
from PIL import Image,ImageChops,ImageStat


def check(path,vertices,indices,draw,atlas):
    b=path.read_bytes();assert len(b)<1_000_000 and b[:4]==b'glTF'
    length,=struct.unpack_from('<I',b,12);doc=json.loads(b[20:20+length]);data=memoryview(b)[28+length:]
    mesh,=doc['meshes'];part,=mesh['primitives'];mat=doc['materials'][part['material']];assert mat['doubleSided'] and mat.get('alphaMode','OPAQUE')=='OPAQUE'
    def view(i):
        v=doc['bufferViews'][i];start=v.get('byteOffset',0);return data[start:start+v['byteLength']],v.get('byteStride')
    def column(i,fmt,kind,code):
        a=doc['accessors'][i];assert a['type']==kind and a['componentType']==code
        buf,stride=view(a['bufferView']);step=stride or struct.calcsize(fmt);start=a.get('byteOffset',0)
        return [struct.unpack_from(fmt,buf,start+j*step) for j in range(a['count'])]
    source=column(part['indices'],'<I','SCALAR',5125);uv=column(part['attributes']['TEXCOORD_0'],'<ff','VEC2',5126)
    assert len(source)==draw and draw%3==0
    # The serialized Unity triangle is (a,c,b). World transforms and merged
    # hard normals cannot change ANY painted corner's texture coordinate.
    actual=struct.unpack_from('<'+str(draw)+'H',indices);worst=0.
    for i,vert in enumerate(actual):
        at=(i//3)*3+(0,2,1)[i%3];s,t=uv[source[at][0]];assert min(s,t)>=-.5/1024 and max(s,t)<=1+.5/1024
        def tile(x):return (1.5+1021*min(1.,max(0.,x)))/1024
        u,v=struct.unpack_from('<2f',vertices,4096*24+16*vert);worst=max(worst,abs(u-tile(s)),abs(v-(1.-tile(t))))
    assert worst<1e-6,('Installed atlas seam changed',worst)
    tex=mat['pbrMetallicRoughness']['baseColorTexture'];image=doc['images'][doc['textures'][tex['index']]['source']];raw,_=view(image['bufferView']);assert image['mimeType']=='image/png'
    with Image.open(io.BytesIO(raw)) as im:
        assert im.size==(1024,1024);paint=im.convert('RGB').resize((128,128),Image.Resampling.BOX)
    # Blow away high-frequency decoder/filter differences equally, not the
    # position of parts or their colours. A grey stock texture cannot match.
    signed=Image.frombytes('RGBA',(1024,1024),bytes(atlas)).transpose(Image.Transpose.FLIP_TOP_BOTTOM).crop((1,1,1023,1023)).convert('RGB').resize(paint.size,Image.Resampling.BOX)
    error=sum(ImageStat.Stat(ImageChops.difference(paint,signed)).mean)/3
    assert error<3. and min(ImageStat.Stat(signed).stddev)>15,('Wrong character paint',error)
    return dict(drawnCorners=draw,distinctPaintedVertices=len(set(actual)),worstUvError=round(worst,8),textureMeanError=round(error,3))
