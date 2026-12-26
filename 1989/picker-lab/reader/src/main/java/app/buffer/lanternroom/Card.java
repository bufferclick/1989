package app.buffer.lanternroom;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import org.json.JSONArray;
import org.json.JSONObject;
import org.json.JSONTokener;

/** Version 1: small UTF-8 JSON data, not an executable, URL, markup or Android intent. */
final class Card {
    static final List<String> ROOMS = java.util.Collections.unmodifiableList(java.util.Arrays.asList("Hall", "Cellar", "Loft"));
    static final Card DEFAULT = new Card("", ROOMS);
    final String subtitle;
    final List<String> order;
    private Card(String line, List<String> route) { subtitle=line; order=java.util.Collections.unmodifiableList(new ArrayList<>(route)); }
    private static void check(boolean ok) throws IOException { if (!ok) throw new IOException("Unsupported lantern card"); }

    static Card read(InputStream input) throws Exception {
        ByteArrayOutputStream buf = new ByteArrayOutputStream(); byte[] part = new byte[512]; int n;
        while ((n=input.read(part)) != -1) { check(buf.size()+n<=2048); buf.write(part,0,n); }
        String s = StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(buf.toByteArray())).toString();
        JSONTokener tokens = new JSONTokener(s); Object value = tokens.nextValue();
        check(value instanceof JSONObject && tokens.nextClean()==0); JSONObject o=(JSONObject)value;
        check(o.length()==3 && Integer.valueOf(1).equals(o.get("schema")) && o.get("subtitle") instanceof String);
        String line=(String)o.get("subtitle"); check(!line.trim().isEmpty() && line.equals(line.trim()) && line.codePointCount(0,line.length())<=64);
        check(line.codePoints().noneMatch(cp -> Character.isISOControl(cp) || Character.getType(cp)==Character.FORMAT || Character.getType(cp)==Character.SURROGATE || cp==0x2028 || cp==0x2029));
        JSONArray seq=o.getJSONArray("order"); check(seq.length()==ROOMS.size()); ArrayList<String> order=new ArrayList<>();
        for (int i=0;i<seq.length();i++) { Object place=seq.get(i); check(ROOMS.contains(place)); order.add((String)place); }
        check(new HashSet<>(order).size()==ROOMS.size()); return new Card(line, order);
    }
}
