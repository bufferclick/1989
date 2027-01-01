package app.buffer.n1989.game;

import android.opengl.EGL14;
import android.opengl.EGLContext;
import android.opengl.EGLDisplay;
import android.opengl.EGLSurface;
import android.os.Looper;

/** A fallback for the original SurfaceView. Bind only on a game callback
 * with an existing current draw context; never sample the activity's HWUI. */
final class GameFrames {
    private boolean loaded,unsupported;private long display,surface;
    private static native long next(long display,long surface);
    synchronized void capture(){
        if(unsupported || Looper.myLooper()==Looper.getMainLooper())return;
        EGLDisplay d=EGL14.eglGetCurrentDisplay();EGLSurface s=EGL14.eglGetCurrentSurface(EGL14.EGL_DRAW);EGLContext c=EGL14.eglGetCurrentContext();
        if(EGL14.EGL_NO_DISPLAY.equals(d)||EGL14.EGL_NO_SURFACE.equals(s)||EGL14.EGL_NO_CONTEXT.equals(c))return;
        String exts=EGL14.eglQueryString(d,EGL14.EGL_EXTENSIONS);if(exts==null || !(" "+exts+" ").contains(" EGL_ANDROID_get_frame_timestamps "))return;
        if(!loaded){try{System.loadLibrary("n1989frames");loaded=true;}catch(UnsatisfiedLinkError absent){unsupported=true;return;}}
        long ds=d.getNativeHandle(),ss=s.getNativeHandle();if(next(ds,ss)>=0){display=ds;surface=ss;}
    }
    synchronized long id(){return surface==0?-1:next(display,surface);}
    synchronized void lost(){display=surface=0;}
}
