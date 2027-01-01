package app.buffer.n1989.game;

import org.json.*;

/** The signed scene's canvas matches a 1080-unit reference height, not display dp.
 * The editor, drag clamps and pointer ownership all use the same projection. */
public final class HudGeometry {
    public static final class Pad {
        public float x,y;public int size=100,alpha=100;public boolean moved;private boolean stock;
        // Native Controls Positioning saves canvas units from centre, +Y up.
        // This effective pad is never encoded as a Better Controls draft or
        // sent to Unity. The engine already moved the actual input surface.
        static Pad nativeStick(float x,float y,int w,int h,Pad style){
            if(w<1||h<1||!Float.isFinite(x)||!Float.isFinite(y)||Math.abs(x)>540f*w/h||Math.abs(y)>540f)return null;
            Pad p=new Pad();p.stock=true;p.x=x;p.y=y;p.size=style.size;p.alpha=style.alpha;return p;
        }
        float anchor(float authored,int span,int height,boolean vertical){
            if(stock)return span*.5f+(vertical?-y:x)*height/1080f;
            return moved?span*Math.round((vertical?y:x)*256)/256f:authored;
        }
    }
    public static final class Box {
        final int go,family;public final float ax,ay,ox,oy,dx,dy,w,h;
        Box(JSONArray r)throws JSONException{go=r.getInt(0);family=r.getInt(1);ax=f(r,2);ay=f(r,3);ox=f(r,4);oy=f(r,5);dx=f(r,6);dy=f(r,7);w=f(r,8);h=f(r,9);}
        static float f(JSONArray r,int i)throws JSONException{return (float)r.getDouble(i);}
        public float cx(int width,int height,Pad p){return p.anchor(ax*width+ox*height/1080f,width,height,false)+dx*k(height,p);}
        public float cy(int height,Pad p){return p.anchor(ay*height+oy*height/1080f,height,height,true)+dy*k(height,p);}
        public float k(int height,Pad p){return height*p.size/108000f;}
        boolean contains(float x,float y,int width,int height,Pad p){float k=k(height,p);return Math.abs(x-cx(width,height,p))<=w*k*.5f && Math.abs(y-cy(height,p))<=h*k*.5f;}
    }
    public final Box[] faces;final Box[] hits;
    public HudGeometry(JSONObject j)throws JSONException{faces=boxes(j.getJSONArray("faces"));hits=boxes(j.getJSONArray("hits"));if(faces.length!=6||hits.length<6||hits.length>64)throw new JSONException("Different gameplay HUD");for(int i=0;i<6;i++)if(faces[i].family!=i)throw new JSONException("Different control order");for(Box b:hits)if(b.family<0 || b.family>=6 || b.w<=0 || b.h<=0)throw new JSONException("Invalid control rectangle");}
    static Box[] boxes(JSONArray a)throws JSONException{Box[] v=new Box[a.length()];for(int i=0;i<v.length;i++)v[i]=new Box(a.getJSONArray(i));return v;}
}
