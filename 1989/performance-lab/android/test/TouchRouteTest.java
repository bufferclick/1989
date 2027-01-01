package app.buffer.n1989.game;

/** Projection is relative to DOWN, never to another pointer or the display density. */
public final class TouchRouteTest {
    private static void check(boolean b){if(!b)throw new AssertionError();}
    public static void main(String[] args){
        for(int w:new int[]{720,1440,2160})for(int h:new int[]{540,720,1080}){
            int cx=w/2,cy=h/2;check(TouchRoute.zone(0,0,cy,w,h));check(TouchRoute.zone(0,cx-1,h-1,w,h));
            check(!TouchRoute.zone(0,cx,cy,w,h)&&!TouchRoute.zone(0,cx-1,cy-1,w,h));
            for(int mode=0;mode<=6;mode++){
                int n=0;for(int x:new int[]{0,cx})for(int y:new int[]{0,cy})if(TouchRoute.zone(mode,x,y,w,h))n++;
                check(n==(mode<4?1:mode<6?2:4));check(!TouchRoute.zone(mode,w,h-1,w,h)&&!TouchRoute.zone(mode,-1,0,w,h));
            }
        }
        // Export + full-disk centre in the SAME installed stock-positioning trial.
        HudGeometry.Pad normal=new HudGeometry.Pad();HudGeometry.Pad moved=HudGeometry.Pad.nativeStick(-457.74243f,-155.72498f,1440,720,normal);
        check(Math.abs(moved.anchor(210,1440,720,false)-414)<3 && Math.abs(moved.anchor(522,720,720,true)-462)<3);
        check(Math.abs(moved.anchor(0,2160,1080,false)-(1080-457.74243f))<.001);
        check(HudGeometry.Pad.nativeStick(Float.NaN,0,1440,720,normal)==null && HudGeometry.Pad.nativeStick(0,600,1440,720,normal)==null);
        check(normal.anchor(210,1440,720,false)==210);normal.moved=true;normal.x=.423f;
        check(normal.anchor(210,1440,720,false)==1440*Math.round(.423f*256)/256f);
        for(int q=-2048;q<=2048;q++){
            int[] digits=TouchRoute.digits(q*4f,256f);int total=0;
            for(int d:digits){check(d>=-8 && d<=8);total=16*total+d;}check(total==q);
        }
        TouchRoute button=new TouchRoute(false,80,60,80,60,0),stick=new TouchRoute(true,330,460,120,480,50);
        check(button.coordinate(-220,720,true)==80 && button.coordinate(612,12,false)==60);
        check(stick.coordinate(330,460,true)==120 && stick.coordinate(330,460,false)==480);
        check(stick.coordinate(330,449,false)==469 && stick.coordinate(330,660,false)==530);
        check(Math.abs(stick.coordinate(390,540,true)-150)<.001 && Math.abs(stick.coordinate(390,540,false)-520)<.001);
        check(button.coordinate(390,540,true)==80);
    }
}
