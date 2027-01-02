package app.buffer.n1989.game;
public final class FrameRouteHealthTest {
    private static void check(boolean ok){if(!ok)throw new AssertionError();}
    public static void main(String[] a){FrameRouteHealth h=new FrameRouteHealth();h.attached(100);check(h.remaining(3300)==0);
        h.image(500);h.image(900);check(h.remaining(4300)>0); // real multi-second intro gap, no display switch
        check(h.remaining(10900)==0);h.lost(10900);check(!h.mayRetry(13899,true,true));check(h.mayRetry(13900,true,true));
        check(!h.mayRetry(14000,false,true)&&!h.mayRetry(14000,true,false));h.attached(14000);h.lost(17200);check(!h.mayRetry(20200,true,true)&&h.mayRetry(27200,true,true));
        h.attached(28000);for(int i=0;i<6;i++)h.image(28100+i*50);h.focused(46000);check(h.remaining(46000)==FrameRouteHealth.ESTABLISHED);h.lost(47000);check(h.mayRetry(50000,true,true));
    }
}
