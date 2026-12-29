package app.buffer.n1989.game;

import android.media.AudioAttributes;
import android.media.MediaPlayer;
import android.os.ParcelFileDescriptor;
import java.io.IOException;

/** Exactly one user-requested audition, no URI persisted, no background audio. UI thread only. */
public final class TrackPreview {
    private MediaPlayer player;
    public void stop(){MediaPlayer p=player;player=null;if(p!=null)p.release();}
    public void play(ParcelFileDescriptor fd,Runnable failed) throws IOException {
        play(fd,failed,()->{});
    }
    public void play(ParcelFileDescriptor fd,Runnable failed,Runnable ended) throws IOException {
        stop();MediaPlayer p=new MediaPlayer();player=p;
        try(ParcelFileDescriptor owned=fd){
            p.setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA).setContentType(AudioAttributes.CONTENT_TYPE_MUSIC).build());
            p.setDataSource(owned.getFileDescriptor());p.setOnPreparedListener(m->{if(player==m)m.start();});
            p.setOnCompletionListener(m->{if(player==m){stop();ended.run();}});p.setOnErrorListener((m,a,b)->{if(player==m){stop();failed.run();}return true;});p.prepareAsync();
        }catch(IOException|RuntimeException e){stop();throw e;}
    }
}
