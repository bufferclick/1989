package app.buffer.n1989.game;

import android.content.Context;
import android.content.SharedPreferences;
import android.util.JsonReader;
import android.util.JsonToken;
import android.util.JsonWriter;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;

/** Local game preferences, not an archive of the app sandbox. Never serialize arbitrary
 * Unity/SDK keys, identity, sessions, URIs or signing data. Absent entries must leave the installed save alone. */
final class GlobalSettings {
    static final int LIMIT=65536;
    private static final String FORMAT="1989.global.settings/1", WITH_CONTROLS="1989.global.settings/2", GAME="Granny: Legacy Mobile 1.3.3";
    private static final String PENDING="1989-settings-transfer", APPLIED="app.buffer.n1989/applied-global-document";
    private static final String[] GROUPS={"integers","decimals","switches","text"};
    private static Set<String> words(String s){return s.isEmpty()?Collections.emptySet():new HashSet<>(Arrays.asList(s.split(" ")));}
    // Offline preferences only. A hand-edited document cannot create an arbitrary preference name.
    private static final Set<String> KEYS=words(StockSettingsNames.NUMBER), TEXT=words(StockSettingsNames.TEXT);
    private static final Map<String,String> LABELS=new HashMap<>();
    static {
        LABELS.put("Coins","goldCoins");LABELS.put("FOV","fieldOfViewDegrees");LABELS.put("GRANDPA_BOUGHT","grandpaOptionPurchased");
        LABELS.put("FPSValue","fpsLimitSetting");LABELS.put("GlitchesAndShit","glitchesSetting");LABELS.put("CamSmoothness","cameraSmoothness");
    }
    private static String internal(String label){for(Map.Entry<String,String> e:LABELS.entrySet())if(e.getValue().equals(label))return e.getKey();return label;}
    private static Number sameType(Number original,int value){if(original instanceof Float)return Float.valueOf(value);return Integer.valueOf(value);}
    // The actual mobile slider stores preset 0..7. Show and accept the degrees printed by the game.
    private static Object externalValue(String k,Object v)throws IOException{
        if(!k.equals("FOV"))return v;check(v instanceof Number);Number n=(Number)v;check(n.doubleValue()==n.intValue() && n.intValue()>=0 && n.intValue()<=7);return sameType(n,60+5*n.intValue());
    }
    private static Object internalValue(String label,Object v)throws IOException{
        if(!label.equals("fieldOfViewDegrees"))return v;check(v instanceof Number);Number n=(Number)v;int degrees=n.intValue();
        check(n.doubleValue()==degrees && degrees>=60 && degrees<=95 && (degrees-60)%5==0);return sameType(n,(degrees-60)/5);
    }
    static int excluded(SharedPreferences p){int count=0;for(String k:p.getAll().keySet())if(!KEYS.contains(k)&&!TEXT.contains(k)&&!k.equals(APPLIED))count++;return count;}
    private static int group(Object v){return v instanceof Integer?0:v instanceof Float?1:v instanceof Boolean?2:v instanceof String?3:-1;}
    private static void check(boolean ok)throws IOException{if(!ok)throw new IOException("Invalid global.settings");}
    private static void valid(String key,Object v)throws IOException{
        int group=group(v);check(group>=0 && (group==3?TEXT.contains(key):KEYS.contains(key)||TEXT.contains(key)));
        if(group==1)check(Float.isFinite((Float)v));
        if(group==3){String s=(String)v;check(s.length()<=128 && !s.matches("(?s).*[\\p{Cntrl}].*"));}
    }
    static byte[] encode(SharedPreferences player,String layout)throws IOException{
        Map<String,Object> settings=new TreeMap<>();
        for(Map.Entry<String,?> e:player.getAll().entrySet())if(KEYS.contains(e.getKey())||TEXT.contains(e.getKey())){
            valid(e.getKey(),e.getValue());settings.put(e.getKey(),e.getValue());
        }
        return format(settings,layout);
    }
    private static byte[] format(Map<String,Object> values,String layout)throws IOException{
        StringWriter text=new StringWriter();try(JsonWriter w=new JsonWriter(text)){w.setIndent("  ");w.beginObject();w.name("format").value(layout==null?FORMAT:WITH_CONTROLS);w.name("game").value(GAME);
            for(int i=0;i<GROUPS.length;i++){w.name(GROUPS[i]).beginObject();for(Map.Entry<String,Object> e:values.entrySet()){
                Object v=e.getValue();if(group(v)!=i)continue;w.name(LABELS.getOrDefault(e.getKey(),e.getKey()));v=externalValue(e.getKey(),v);if(v instanceof Number)w.value((Number)v);else if(v instanceof Boolean)w.value((boolean)v);else w.value((String)v);
            }w.endObject();}if(layout!=null){w.name("betterControls");ControlProfile.toDocument(w,layout);}w.endObject();}
        byte[] b=(text+"\n").getBytes(StandardCharsets.UTF_8);check(b.length<=LIMIT);return b;
    }
    private static Map<String,Object> parse(byte[] doc,String[] layout)throws IOException{
        check(doc.length>0&&doc.length<=LIMIT);Map<String,Object> values=new TreeMap<>();Set<String> seen=new HashSet<>();String format=null;
        try(JsonReader r=new JsonReader(new InputStreamReader(new ByteArrayInputStream(doc),StandardCharsets.UTF_8.newDecoder()))){
            r.setLenient(false);r.beginObject();while(r.hasNext()){String field=r.nextName();check(seen.add(field));
                if(field.equals("format")){check(r.peek()==JsonToken.STRING);format=r.nextString();continue;}
                if(field.equals("game")){check(r.peek()==JsonToken.STRING&&GAME.equals(r.nextString()));continue;}
                if(field.equals("betterControls")){check(layout!=null);layout[0]=ControlProfile.fromDocument(r);continue;}
                int g=Arrays.asList(GROUPS).indexOf(field);check(g>=0);r.beginObject();while(r.hasNext()){
                    String label=r.nextName(),k=internal(label);check(!values.containsKey(k));JsonToken tok=r.peek();Object v;
                    if(g==0){check(tok==JsonToken.NUMBER);v=r.nextInt();}else if(g==1){check(tok==JsonToken.NUMBER);v=(float)r.nextDouble();}
                    else if(g==2){check(tok==JsonToken.BOOLEAN);v=r.nextBoolean();}else{check(tok==JsonToken.STRING);v=r.nextString();}
                    v=internalValue(label,v);valid(k,v);if(k.equals("FOV"))externalValue(k,v);values.put(k,v);
                }r.endObject();}r.endObject();boolean custom=layout!=null&&layout[0]!=null;check(seen.size()==(custom?7:6)&&(custom?WITH_CONTROLS:FORMAT).equals(format)&&r.peek()==JsonToken.END_DOCUMENT);
        }return values;
    }
    static String stage(Context c,InputStream in,SharedPreferences player,boolean supportsLayout)throws IOException{
        ByteArrayOutputStream out=new ByteArrayOutputStream();byte[] buf=new byte[4096];int n;
        while((n=in.read(buf))!=-1){check(n>0&&out.size()+n<=LIMIT);out.write(buf,0,n);}String[] layout=supportsLayout?new String[1]:null;Map<String,Object> v=parse(out.toByteArray(),layout);
        for(Map.Entry<String,?> e:player.getAll().entrySet())if(v.containsKey(e.getKey()))check(group(v.get(e.getKey()))==group(e.getValue()));
        check(c.getSharedPreferences(PENDING,0).edit().putString("document",new String(format(v,null),StandardCharsets.UTF_8)).putString("layout",layout==null?null:layout[0]).putString("id",UUID.randomUUID().toString()).commit());return layout==null?null:layout[0];
    }
    static void applyPending(Context c,SharedPreferences player){
        if(player==null)return;SharedPreferences p=c.getSharedPreferences(PENDING,0);String doc=p.getString("document",null),id=p.getString("id",null);
        if(doc==null||id==null)return;
        try{if(!id.equals(player.getString(APPLIED,""))){Map<String,Object> v=parse(doc.getBytes(StandardCharsets.UTF_8),null);SharedPreferences.Editor e=player.edit();
            // A partial or older document is not permission to erase newer settings/progress.
            for(Map.Entry<String,Object> row:v.entrySet()){String k=row.getKey();Object val=row.getValue();switch(group(val)){
                case 0:e.putInt(k,(Integer)val);break;case 1:e.putFloat(k,(Float)val);break;case 2:e.putBoolean(k,(Boolean)val);break;case 3:e.putString(k,(String)val);break;default:throw new IOException();}}
            if(!e.putString(APPLIED,id).commit())return;
        }String pads=p.getString("layout",null);if(pads!=null && !c.getSharedPreferences(PlayerPanel.STORE,0).edit().putString(LiveHud.STORE_KEY,pads).commit())return;p.edit().remove("document").remove("layout").remove("id").commit();}catch(IOException|RuntimeException invalid){android.util.Log.w("RotoGlobalSettings","Saved import was not applied");}
    }
}
