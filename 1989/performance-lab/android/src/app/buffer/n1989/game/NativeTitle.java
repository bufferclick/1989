package app.buffer.n1989.game;

/** Cold startup on Unity's original SurfaceView, including before routing Stats.
 * No activation callback while Unity is constructing its first frame: ask
 * the active Play branch itself. Only two distinct replies, on the same focused surface, can
 * finish. Elapsed time limits question traffic; it never supplies an answer. */
final class NativeTitle {
    enum Query { NONE, LOCATE, CONFIRM }
    private int generation=-1, attempts;
    private Query next=Query.LOCATE;
    private boolean pending;
    private long due;

    void lost(){generation=-1;next=Query.LOCATE;pending=false;attempts=0;due=0;}
    boolean confirmed(int surface){return surface>=0 && surface==generation && next==Query.NONE;}
    Query poll(int surface,long now){
        if(surface!=generation){lost();generation=surface;}
        if(surface<0 || next==Query.NONE || now<due)return Query.NONE;
        due=now+(250L<<attempts);
        attempts=Math.min(2,attempts+1);pending=true;
        return next;
    }
    boolean accept(Query reply,int surface){
        if(surface<0 || surface!=generation || !pending || next!=reply || reply==Query.NONE)return false;
        next=reply==Query.LOCATE?Query.CONFIRM:Query.NONE;
        due=0;attempts=0;pending=false;return true;
    }
}
