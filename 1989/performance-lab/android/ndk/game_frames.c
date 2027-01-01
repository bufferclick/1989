/* Read-only producer frame ID on the game's existing EGL window. No hooks,
 * replacement EGL context, shell permissions, private Android/Unity symbols or
 * writes to the surface. A driver without this EGL extension isn't a reading. */
#include <jni.h>
#include <stdint.h>
#include <EGL/egl.h>
#include <EGL/eglext.h>
JNIEXPORT jlong JNICALL Java_app_buffer_n1989_game_GameFrames_next(JNIEnv *env,jclass cls,jlong display,jlong surface) {
    (void)env; (void)cls;
    PFNEGLGETNEXTFRAMEIDANDROIDPROC get=(PFNEGLGETNEXTFRAMEIDANDROIDPROC)eglGetProcAddress("eglGetNextFrameIdANDROID");
    EGLuint64KHR id=0;
    if (!get || !display || !surface || !get((EGLDisplay)(uintptr_t)display,(EGLSurface)(uintptr_t)surface,&id) || id>INT64_MAX) return -1;
    return (jlong)id;
}
