package app.buffer.n1989.game;

/** Elapsed time per NEW producer frame. Several polls can see the same ID on
 * a slow device. Those intervals belong to the next real frame, not to 0 FPS
 * samples interleaved with spuriously fast frames. */
final class ProducerWindow {
    private long base=-1,at;
    void reset(){base=-1;at=0;}
    double sample(long id,long now){
        if(id<0 || now<=0){reset();return Double.NaN;}
        double ms=Double.NaN;
        if(base>=0 && now>at && id>=base){
            if(id==base)return Double.NaN;
            if(id-base<2000)ms=(now-at)/(1e6*(id-base));
        }
        base=id;at=now;return ms;
    }
    boolean stale(long now){return base<0 || now-at>=4_000_000_000L;}
}
