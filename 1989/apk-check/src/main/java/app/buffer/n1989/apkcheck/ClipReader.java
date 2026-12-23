package app.buffer.n1989.apkcheck;

import android.content.Context;
import android.graphics.Bitmap;
import android.media.MediaMetadataRetriever;
import android.net.Uri;
import android.os.CancellationSignal;
import android.os.ParcelFileDescriptor;
import android.os.SystemClock;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;

/** A single immutable private copy of a user-picked MP4. No capture APIs, audio decoding or URL inputs. */
final class ClipReader implements AutoCloseable {
    static final long LIMIT=192L*1024*1024, RESERVE=24L*1024*1024;
    private final File file;private final MediaMetadataRetriever decoder;final Timeline timeline;
    static final class BadClip extends IOException {BadClip(String msg){super(msg);}}
    private ClipReader(File f,MediaMetadataRetriever d,Timeline t){file=f;decoder=d;timeline=t;}
    private static int number(MediaMetadataRetriever d,int key,int fallback){try{return Integer.parseInt(d.extractMetadata(key));}catch(NumberFormatException e){return fallback;}}
    static ClipReader open(Context c,Uri uri,CancellationSignal cancel,Inspection.Progress progress) throws IOException {
        if(uri==null||!"content".equals(uri.getScheme()))throw new BadClip("Choose a local MP4 in Android Files.");
        File f=File.createTempFile("review-",".mp4",c.getCacheDir());MediaMetadataRetriever d=null;boolean success=false;
        try{
            BoundedRead.Fingerprint fp;
            try(ParcelFileDescriptor fd=c.getContentResolver().openFileDescriptor(uri,"r",cancel)){
                if(fd==null)throw new BadClip("Android could not open the recording.");long size=fd.getStatSize();
                if(size>LIMIT)throw new BadClip("Choose a clip of 192 MiB or less.");
                if(size>=0 && c.getCacheDir().getUsableSpace()-RESERVE<size)throw new BadClip("Free some temporary space or trim the clip.");
                long[] next={0};try(InputStream in=new ParcelFileDescriptor.AutoCloseInputStream(fd);FileOutputStream out=new FileOutputStream(f)){
                    fp=BoundedRead.copy(in,out,LIMIT,n->{cancel.throwIfCanceled();if(n>=next[0]){if(f.getUsableSpace()<=RESERVE)throw new BadClip("Not enough temporary space.");next[0]=n+8L*1024*1024;progress.show("Reading recording · "+n/(1024*1024)+" MiB");}});
                }catch(BoundedRead.Limit e){throw new BadClip("Choose a clip of 192 MiB or less.");}
                if(size>=0 && size!=fp.bytes)throw new BadClip("The document changed while reading it. Choose it again.");
            }
            cancel.throwIfCanceled();d=new MediaMetadataRetriever();try(FileInputStream in=new FileInputStream(f)){d.setDataSource(in.getFD());}
            String mime=d.extractMetadata(MediaMetadataRetriever.METADATA_KEY_MIMETYPE);
            if(!"video/mp4".equalsIgnoreCase(mime) || !"yes".equalsIgnoreCase(d.extractMetadata(MediaMetadataRetriever.METADATA_KEY_HAS_VIDEO)))throw new BadClip("Choose an MP4 with a video track.");
            int ms=number(d,MediaMetadataRetriever.METADATA_KEY_DURATION,0),w=number(d,MediaMetadataRetriever.METADATA_KEY_VIDEO_WIDTH,0),h=number(d,MediaMetadataRetriever.METADATA_KEY_VIDEO_HEIGHT,0),rot=number(d,MediaMetadataRetriever.METADATA_KEY_VIDEO_ROTATION,0);
            if(ms<1||ms>Timeline.MAX_MS)throw new BadClip("Trim the recording to five minutes or less.");
            if(w<1||h<1||w>4096||h>4096||(long)w*h>9_000_000)throw new BadClip("Choose a recording at 4K or lower.");
            ClipReader out=new ClipReader(f,d,new Timeline(fp.bytes,fp.sha,ms,w,h,rot));out.scan(cancel,progress);success=true;return out;
        }finally{if(!success){try{if(d!=null)d.release();}finally{f.delete();}}}
    }
    private void scan(CancellationSignal cancel,Inspection.Progress progress){
        long start=SystemClock.elapsedRealtime();byte[] prev=null;int index=0;
        for(int ms:timeline.times){cancel.throwIfCanceled();if(SystemClock.elapsedRealtime()-start>60_000)break;
            if(index++%4==0)progress.show("Sampling visible frames · "+index+" / "+timeline.times.length);
            Bitmap image=null;byte[] current=null;
            try{image=decoder.getScaledFrameAtTime(ms*1000L,MediaMetadataRetriever.OPTION_CLOSEST,32,18);
                if(image!=null&&image.getConfig()==Bitmap.Config.HARDWARE){Bitmap soft=image.copy(Bitmap.Config.ARGB_8888,false);image.recycle();image=soft;}
                if(image!=null){current=new byte[Timeline.GRID];int w=image.getWidth(),h=image.getHeight();
                    for(int y=0;y<18;y++)for(int x=0;x<32;x++){int p=image.getPixel(Math.min(w-1,(2*x+1)*w/64),Math.min(h-1,(2*y+1)*h/36));current[32*y+x]=(byte)((77*((p>>16)&255)+150*((p>>8)&255)+29*(p&255)+128)>>8);}}
            }catch(RuntimeException ignored){current=null;}finally{if(image!=null)image.recycle();}
            timeline.samples.add(new Timeline.Sample(ms,prev,current));prev=current;
        }
    }
    Bitmap frame(int ms){int w=timeline.width,h=timeline.height;if(timeline.rotation==90||timeline.rotation==270){int t=w;w=h;h=t;}
        double k=Math.min(1,1024.0/Math.max(w,h));return decoder.getScaledFrameAtTime(ms*1000L,MediaMetadataRetriever.OPTION_CLOSEST,Math.max(1,(int)(w*k)),Math.max(1,(int)(h*k)));
    }
    @Override public void close(){try{decoder.release();}catch(IOException|RuntimeException ignored){}finally{file.delete();}}
}
