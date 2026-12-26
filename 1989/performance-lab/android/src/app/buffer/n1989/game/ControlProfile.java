package app.buffer.n1989.game;

import android.util.JsonReader;
import android.util.JsonToken;
import android.util.JsonWriter;
import java.io.*;
import java.util.Arrays;

/** The manager's six Better Controls rows, never Unity pref names. Bound and
 * validate both directions before touching either app's state. On disk, use names
 * instead of relying on JSON object order. A v1 document has no such section. */
final class ControlProfile {
    private static final String[] KEYS={"Joystick","Settings","Crouch","Main","Drop","Use"};
    private static void need(boolean ok)throws IOException{if(!ok)throw new IOException("Invalid control layout");}
    private static double position(JsonReader r)throws IOException{
        need(r.peek()==JsonToken.NUMBER);double value=r.nextDouble();need(value>=0 && value<=1);return value;
    }
    private static int percent(JsonReader r,int lo,int hi)throws IOException{
        need(r.peek()==JsonToken.NUMBER);int n=r.nextInt();need(n>=lo&&n<=hi);return n;
    }
    private static final class Row {
        final double x,y;final int size,alpha;final boolean moved;
        Row(JsonReader r)throws IOException{
            r.beginArray();x=position(r);y=position(r);size=percent(r,50,200);alpha=percent(r,0,100);
            need(r.peek()==JsonToken.BOOLEAN);moved=r.nextBoolean();r.endArray();
        }
        void write(JsonWriter out)throws IOException{out.beginArray().value(x).value(y).value(size).value(alpha).value(moved).endArray();}
    }
    static String fromDocument(JsonReader in)throws IOException{
        Row[] pads=new Row[KEYS.length];in.beginObject();while(in.hasNext()){
            int i=Arrays.asList(KEYS).indexOf(in.nextName());need(i>=0&&pads[i]==null);pads[i]=new Row(in);
        }in.endObject();StringWriter s=new StringWriter();try(JsonWriter w=new JsonWriter(s)){
            w.beginArray();for(Row p:pads){need(p!=null);p.write(w);}w.endArray();
        }return s.toString();
    }
    static void toDocument(JsonWriter out,String encoded)throws IOException{
        need(encoded.length()<=2048);try(JsonReader r=new JsonReader(new StringReader(encoded))){
            r.beginArray();out.beginObject();for(String k:KEYS){out.name(k);new Row(r).write(out);}r.endArray();out.endObject();need(r.peek()==JsonToken.END_DOCUMENT);
        }
    }
}
