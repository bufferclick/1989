package app.buffer.n1989.game;

/** A scene load is not a disconnected renderer. Distinguish a route with no
 * first buffer from one that has actually rendered. If a driver really drops
 * the route, spread retries over time instead of spending the only retry in
 * the same loading stall. Times are monotonic milliseconds. */
final class FrameRouteHealth {
    static final long STARTING=3200, ESTABLISHED=10000;
    private long last, retryAt;
    private int buffers, failures;
    void attached(long now){last=now;buffers=0;}
    void image(long now){last=now;if(buffers<6)buffers++;if(buffers==6)failures=0;}
    void focused(long now){last=now;}
    long remaining(long now){return Math.max(0,(buffers>1?ESTABLISHED:STARTING)-(now-last));}
    void lost(long now){long delay=failures==0?3000:failures==1?10000:30000;retryAt=now+delay;failures=Math.min(3,failures+1);buffers=0;}
    boolean mayRetry(long now,boolean missingProducer,boolean ready){return missingProducer && ready && now>=retryAt;}
}
