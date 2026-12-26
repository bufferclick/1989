package app.buffer.n1989.apkcheck;

import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.List;
import java.util.Locale;

/** Pure data about a player-selected clip. A pixel change is never classified as a tap or a game event. */
final class Timeline {
    static final int MAX_MS=300_000, MAX_MARKS=48, MAX_TEXT=180, GRID=32*18;
    static final String[] KINDS={"Screen", "Action (player recollection)", "Visible result", "File prompt"};
    static String time(int ms) {return String.format(Locale.ROOT,"%02d:%02d.%03d",ms/60_000,(ms/1000)%60,ms%1000);}
    static int[] schedule(int duration) {
        if (duration<1 || duration>MAX_MS) throw new IllegalArgumentException("Clip must be at most five minutes.");
        int last=duration-1, step=Math.max(1,(last+89_999)/90_000)*1000;
        int[] t=new int[(last+step-1)/step+1]; for(int i=0;i<t.length;i++) t[i]=Math.min(last,i*step);return t;
    }
    static final class Sample {
        final int ms, mean, percent; final String state;
        Sample(int ms, byte[] previous, byte[] current) {
            this.ms=ms;
            if (current==null || previous==null) {state=current==null?"unreadable":"baseline";mean=percent=-1;return;}
            if (previous.length!=GRID || current.length!=GRID) throw new IllegalArgumentException("Invalid frame grid");
            int sum=0,n=0;for(int i=0;i<GRID;i++){int d=Math.abs((current[i]&255)-(previous[i]&255));sum+=d;if(d>=24)n++;}
            mean=(sum+GRID/2)/GRID;percent=(100*n+GRID/2)/GRID;
            state=(mean>=12 && percent>=15)?"visual change candidate":"sample";
        }
        boolean candidate(){return state.equals("visual change candidate");}
        String line(){return time(ms)+" | "+state+(mean<0?"":" | mean delta "+mean+"/255 | changed cells "+percent+"%");}
    }
    static final class Mark {
        final int ms,kind;final String text;
        Mark(int ms,int kind,String text){this.ms=ms;this.kind=kind;this.text=text;}
        String line(){return time(ms)+" | "+KINDS[kind]+" | "+text;}
    }
    final long bytes; final String sha;final int duration,width,height,rotation;final int[] times;
    final List<Sample> samples=new ArrayList<>();final List<Mark> marks=new ArrayList<>();
    Timeline(long bytes,String sha,int duration,int width,int height,int rotation){
        this.bytes=bytes;this.sha=sha;this.duration=duration;this.width=width;this.height=height;this.rotation=rotation;times=schedule(duration);
    }
    static String clean(String input){
        if(input==null)return "";
        // Single-line, bounded user-authored value, never a new report heading or bidi instruction.
        String s=input.substring(0,Math.min(input.length(),MAX_TEXT*2)).replaceAll("[\\p{Cc}\\p{Cf}\\p{Zl}\\p{Zp}]+"," ").trim();
        int end=s.offsetByCodePoints(0,Math.min(s.codePointCount(0,s.length()),MAX_TEXT));return s.substring(0,end).trim();
    }
    boolean mark(int ms,int kind,String value){String s=clean(value);if(ms<0||ms>=duration||kind<0||kind>=KINDS.length||s.isEmpty()||marks.size()>=MAX_MARKS)return false;marks.add(new Mark(ms,kind,s));return true;}
    void undo(){if(!marks.isEmpty())marks.remove(marks.size()-1);}
    List<Mark> ordered(){List<Mark> copy=new ArrayList<>(marks);Collections.sort(copy,Comparator.comparingInt(m->m.ms));return copy;}
    int candidateAfter(int ms){int first=-1;for(Sample s:samples)if(s.candidate()){if(first<0)first=s.ms;if(s.ms>ms)return s.ms;}return first;}
    int readable(){int count=0;for(Sample s:samples)if(!s.state.equals("unreadable"))count++;return count;}
    String report(){StringBuilder b=new StringBuilder("PLAYTEST RECORDING | selected separately by the player\n");
        b.append("Video bytes: ").append(bytes).append("\nVideo SHA-256: ").append(sha).append("\nDuration: ").append(time(duration));
        b.append("\nEncoded size: ").append(width).append('x').append(height).append("; rotation: ").append(rotation).append(" degrees\n");
        b.append("Source: local video, not a live trace. Game/build association is supplied by the player, not verified from video.\n\n");
        b.append("AUTOMATIC VISUAL SAMPLES | ").append(readable()).append('/').append(times.length).append(" frames decoded");
        if(readable()!=times.length)b.append(" (partial; missing intervals unknown)");
        b.append("\nRequested clip offsets; nearest decoded frame. Adjacent 32x18 luma grids; changed cell = delta >=24/255. Candidate = mean >=12 and >=15% changed. Animation can trigger it; a small menu label may not.\n");
        for(Sample s:samples)b.append(s.line()).append('\n');
        b.append("\nPLAYER ANNOTATIONS | ").append(marks.size()).append(" | manually entered at displayed clip offsets\n");
        for(Mark m:ordered())b.append(m.line()).append('\n');
        if(marks.isEmpty())b.append("None supplied.\n");
        return b.append("\nThis log contains no frames, audio, input events, game calls, network traffic or system logs. It does not establish mod compatibility.\n").toString();
    }
}
