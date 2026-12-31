package app.buffer.n1989.game;

/** Cold startup on Unity's original SurfaceView, including before routing Stats.
 * Do not send Unity messages to a receiver that has not been instantiated.
 * A one-way scene announcement merely opens the channel. Only two subsequent
 * replies, on the same focused surface, can finish. Time never supplies an answer. */
final class NativeTitle {
    enum Query { NONE, LOCATE, CONFIRM }
    private int generation=-1, attempts;
    private Query next=Query.LOCATE;
    private boolean listening, pending;
    // Goes away with the player instance. Focus/surface changes invalidate
    // both challenges, not the fact that the receiver was instantiated.
    boolean announce(){if(listening)return false;listening=true;return true;}
    private long due;

    void lost(){generation=-1;next=Query.LOCATE;pending=false;attempts=0;due=0;}
    boolean confirmed(int surface){return surface>=0 && surface==generation && next==Query.NONE;}
    Query poll(int surface,long now){
        if(surface!=generation){lost();generation=surface;}
        if(!listening || surface<0 || next==Query.NONE || now<due)return Query.NONE;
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
