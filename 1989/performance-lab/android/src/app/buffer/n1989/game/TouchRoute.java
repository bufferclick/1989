package app.buffer.n1989.game;

/** Immutable ownership of one physical contact, established only at DOWN.
 * Moving into/out of a control does not reassign it to walking or looking. */
final class TouchRoute {
    final boolean stick;private final float downX,downY,x,y,radius;
    TouchRoute(boolean stick,float dx,float dy,float x,float y,float radius){this.stick=stick;downX=dx;downY=dy;this.x=x;this.y=y;this.radius=radius;}
    float coordinate(float px,float py,boolean horizontal){float dx=px-downX,dy=py-downY;float k=stick?(float)Math.min(1,radius/Math.max(.001,Math.hypot(dx,dy))):0;return horizontal?x+dx*k:y+dy*k;}
    // Signed, balanced base-16 digits weighted 4, 1/4 and 1/64 of a
    // diameter. uGUI applies these directly to its two drawables on DOWN/UP.
    static int[] digits(float distance,float diameter){
        if(!(diameter>0))throw new IllegalArgumentException("Empty joystick");
        int q=Math.max(-2048,Math.min(2048,Math.round(64*distance/diameter)));
        int hi=Math.round(q/256f);q-=256*hi;int mid=Math.round(q/16f);
        return new int[]{hi,mid,q-mid*16};
    }
    static boolean zone(int zone,float x,float y,int w,int h){
        if(x<0||y<0||x>=w||y>=h)return false;boolean left=x<w*.5f,bottom=y>=h*.5f;
        switch(zone){case 1:return !left&&bottom;case 2:return left&&!bottom;case 3:return !left&&!bottom;case 4:return left;case 5:return !left;case 6:return true;default:return left&&bottom;}
    }
}
