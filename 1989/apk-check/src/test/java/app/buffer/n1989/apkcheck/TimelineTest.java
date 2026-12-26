package app.buffer.n1989.apkcheck;
import org.junit.Test;
import java.util.Arrays;
import static org.junit.Assert.*;

public class TimelineTest {
    @Test public void sampleTimesBoundWorkAndStayInRange(){for(int len:new int[]{1,999,1000,1001,62000,90001,180001,300000}){
        int[] t=Timeline.schedule(len);assertEquals(0,t[0]);assertEquals(len-1,t[t.length-1]);assertTrue(t.length<=91);for(int i=1;i<t.length;i++)assertTrue(t[i]>t[i-1]);}
        assertThrows(IllegalArgumentException.class,()->Timeline.schedule(0));assertThrows(IllegalArgumentException.class,()->Timeline.schedule(300001));}
    @Test public void visibleChangeIsNotAnInputEvent(){byte[] dark=new byte[Timeline.GRID],light=dark.clone();Arrays.fill(light,(byte)255);
        Timeline.Sample s=new Timeline.Sample(1000,dark,light);assertTrue(s.candidate());assertEquals(255,s.mean);assertEquals(100,s.percent);
        assertFalse(new Timeline.Sample(2000,light,light).candidate());dark[0]=(byte)255;assertFalse(new Timeline.Sample(2500,new byte[Timeline.GRID],dark).candidate());
        assertEquals("unreadable",new Timeline.Sample(3000,dark,null).state);assertEquals("baseline",new Timeline.Sample(4000,null,light).state);}
    @Test public void keepsOffsetsAndKindsSeparateFromSampleScores(){Timeline t=new Timeline(10,"fixture",5150,320,180,0);assertTrue(t.mark(5000,2,"Options\npage"));assertTrue(t.mark(0,0,"Title\u202e menu"));
        assertTrue(t.report().contains("(partial; missing intervals unknown)"));assertTrue(t.report().contains("00:05.000 | Visible result | Options page"));assertEquals(0,t.ordered().get(0).ms);
        t.undo();assertEquals(5000,t.ordered().get(0).ms);assertFalse(t.mark(5150,1,"outside"));assertFalse(t.mark(1000,7,"invalid"));assertFalse(t.mark(0,0,"\r\n"));
        while(t.marks.size()<Timeline.MAX_MARKS)assertTrue(t.mark(1000,0,"Menu"));assertFalse(t.mark(1000,0,"extra"));}
}
