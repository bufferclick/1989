//! Thin calls into the installed OS. There is no application Activity subclass,
//! WebView, Java/Kotlin payload, or downloaded application code.
use crate::board::{self, Reply, Request};
use android_activity::AndroidApp;
use jni::{
    errors::Result as JResult,
    jni_sig, jni_str,
    objects::{Global, JObject, JObjectArray},
    Env, JValue, JavaVM,
};
use std::sync::mpsc::Sender;
macro_rules! call {($e:expr,$o:expr,$n:literal,$s:literal $(,$arg:expr)* )=>{$e.call_method($o,jni_str!($n),jni_sig!($s),&[$($arg),*])}}
pub fn with_activity<T>(
    app: &AndroidApp,
    f: impl FnOnce(&mut Env, &JObject) -> JResult<T>,
) -> JResult<T> {
    // The glue owns this global reference until android_main returns; UI callbacks are synchronized with teardown.
    let vm = unsafe { JavaVM::from_raw(app.vm_as_ptr().cast()) };
    vm.attach_current_thread(|e| {
        let raw = app.activity_as_ptr().cast();
        let a = unsafe { e.as_cast_raw::<JObject>(&raw)? };
        f(e, &a)
    })
}
/// Opt-in local input diagnostics for a physical-device test. Never log text or URLs.
pub fn trace_touches() -> bool {
    extern "C" {
        fn __system_property_get(
            name: *const std::ffi::c_char,
            value: *mut std::ffi::c_char,
        ) -> i32;
    }
    let mut value = [0; 92];
    unsafe {
        __system_property_get(c"debug.rustlegacy.input".as_ptr(), value.as_mut_ptr()) == 1
            && value[0] == 49
    }
}
fn api(e: &mut Env) -> JResult<i32> {
    e.get_static_field(
        jni_str!("android/os/Build$VERSION"),
        jni_str!("SDK_INT"),
        jni_sig!("I"),
    )?
    .i()
}
pub fn immersive(e: &mut Env, a: &JObject) -> JResult<()> {
    let win = call!(e, a, "getWindow", "()Landroid/view/Window;")?.l()?;
    call!(e, &win, "addFlags", "(I)V", JValue::Int(0x400))?;
    let sdk = api(e)?;
    if sdk >= 28 {
        let lp = call!(
            e,
            &win,
            "getAttributes",
            "()Landroid/view/WindowManager$LayoutParams;"
        )?
        .l()?;
        let mode = if sdk >= 30 { 3 } else { 1 }; // ALWAYS / SHORT_EDGES
        if e.get_field(&lp, jni_str!("layoutInDisplayCutoutMode"), jni_sig!("I"))?
            .i()?
            != mode
        {
            e.set_field(
                &lp,
                jni_str!("layoutInDisplayCutoutMode"),
                jni_sig!("I"),
                JValue::Int(mode),
            )?;
            call!(
                e,
                &win,
                "setAttributes",
                "(Landroid/view/WindowManager$LayoutParams;)V",
                JValue::Object(&lp)
            )?;
        }
    }
    if sdk >= 30 {
        call!(
            e,
            &win,
            "setDecorFitsSystemWindows",
            "(Z)V",
            JValue::Bool(jni::sys::JNI_FALSE)
        )?;
        let bars = call!(
            e,
            &win,
            "getInsetsController",
            "()Landroid/view/WindowInsetsController;"
        )?
        .l()?;
        if !bars.is_null() {
            let types = e
                .call_static_method(
                    jni_str!("android/view/WindowInsets$Type"),
                    jni_str!("systemBars"),
                    jni_sig!("()I"),
                    &[],
                )?
                .i()?;
            call!(e, &bars, "setSystemBarsBehavior", "(I)V", JValue::Int(2))?;
            call!(e, &bars, "hide", "(I)V", JValue::Int(types))?;
            return Ok(());
        }
    }
    let decor = call!(e, &win, "getDecorView", "()Landroid/view/View;")?.l()?;
    call!(
        e,
        &decor,
        "setSystemUiVisibility",
        "(I)V",
        JValue::Int(0x1706)
    )?;
    Ok(())
}
fn cutout_edges(e: &mut Env, c: &JObject) -> JResult<[f32; 4]> {
    if c.is_null() {
        return Ok([0.; 4]);
    }
    Ok([
        call!(e, c, "getSafeInsetLeft", "()I")?.i()?,
        call!(e, c, "getSafeInsetTop", "()I")?.i()?,
        call!(e, c, "getSafeInsetRight", "()I")?.i()?,
        call!(e, c, "getSafeInsetBottom", "()I")?.i()?,
    ]
    .map(|x| x as f32))
}
fn safe_edges(e: &mut Env, a: &JObject) -> JResult<[f32; 4]> {
    let sdk = api(e)?;
    if sdk < 28 {
        return Ok([0.; 4]);
    }
    let wm = call!(e, a, "getWindowManager", "()Landroid/view/WindowManager;")?.l()?;
    if sdk >= 30 {
        // WindowMetrics is relative to *this* window (also correct in multi-window),
        // and doesn't depend on the decor already having received its first dispatch.
        let metrics = call!(
            e,
            &wm,
            "getCurrentWindowMetrics",
            "()Landroid/view/WindowMetrics;"
        )?
        .l()?;
        let wi = call!(
            e,
            &metrics,
            "getWindowInsets",
            "()Landroid/view/WindowInsets;"
        )?
        .l()?;
        let ty = e
            .call_static_method(
                jni_str!("android/view/WindowInsets$Type"),
                jni_str!("displayCutout"),
                jni_sig!("()I"),
                &[],
            )?
            .i()?;
        let i = call!(
            e,
            &wi,
            "getInsetsIgnoringVisibility",
            "(I)Landroid/graphics/Insets;",
            JValue::Int(ty)
        )?
        .l()?;
        let edges = [
            e.get_field(&i, jni_str!("left"), jni_sig!("I"))?.i()?,
            e.get_field(&i, jni_str!("top"), jni_sig!("I"))?.i()?,
            e.get_field(&i, jni_str!("right"), jni_sig!("I"))?.i()?,
            e.get_field(&i, jni_str!("bottom"), jni_sig!("I"))?.i()?,
        ]
        .map(|n| n as f32);
        if edges.iter().any(|x| *x > 0.) {
            return Ok(edges);
        }
    }
    let win = call!(e, a, "getWindow", "()Landroid/view/Window;")?.l()?;
    let decor = call!(e, &win, "getDecorView", "()Landroid/view/View;")?.l()?;
    let wi = call!(
        e,
        &decor,
        "getRootWindowInsets",
        "()Landroid/view/WindowInsets;"
    )?
    .l()?;
    if !wi.is_null() {
        let c = call!(e, &wi, "getDisplayCutout", "()Landroid/view/DisplayCutout;")?.l()?;
        let edges = cutout_edges(e, &c)?;
        if edges.iter().any(|x| *x > 0.) {
            return Ok(edges);
        }
    }
    // Some fullscreen NativeActivity windows consume the decor's cutout. Only
    // consult display-wide bounds for a fullscreen (not split-screen) activity.
    if sdk >= 29 && !call!(e, a, "isInMultiWindowMode", "()Z")?.z()? {
        let display = call!(e, &wm, "getDefaultDisplay", "()Landroid/view/Display;")?.l()?;
        let c = call!(e, &display, "getCutout", "()Landroid/view/DisplayCutout;")?.l()?;
        return cutout_edges(e, &c);
    }
    Ok([0.; 4])
}
pub fn insets(app: &AndroidApp, tx: Sender<[f32; 4]>, flags: bool) {
    let a = app.clone();
    app.run_on_java_main_thread(Box::new(move || {
        let r = with_activity(&a, |e, ac| {
            if flags {
                immersive(e, ac)?
            }
            safe_edges(e, ac)
        });
        match r {
            Ok(edges) => {
                let _ = tx.send(edges);
                a.create_waker().wake()
            }
            Err(e) => eprintln!("Insets: {e}"),
        }
    }))
}
/// Request an advertised mode of the *current resolution*. Android retains
/// control over thermal/battery policy; a mode request is not a measured FPS.
pub fn request_rate(app: &AndroidApp, cap: u32) {
    let a = app.clone();
    app.run_on_java_main_thread(Box::new(move || {
        if let Err(err) = with_activity(&a, |e, ac| {
            let wm = call!(e, ac, "getWindowManager", "()Landroid/view/WindowManager;")?.l()?;
            let d = call!(e, &wm, "getDefaultDisplay", "()Landroid/view/Display;")?.l()?;
            let current = call!(e, &d, "getMode", "()Landroid/view/Display$Mode;")?.l()?;
            let w = call!(e, &current, "getPhysicalWidth", "()I")?.i()?;
            let h = call!(e, &current, "getPhysicalHeight", "()I")?.i()?;
            let raw = call!(e, &d, "getSupportedModes", "()[Landroid/view/Display$Mode;")?.l()?;
            let modes = e.cast_local::<JObjectArray>(raw)?;
            let mut options = Vec::new();
            for i in 0..modes.len(e)? {
                let m = modes.get_element(e, i)?;
                if call!(e, &m, "getPhysicalWidth", "()I")?.i()? == w
                    && call!(e, &m, "getPhysicalHeight", "()I")?.i()? == h
                {
                    options.push((
                        call!(e, &m, "getRefreshRate", "()F")?.f()?,
                        call!(e, &m, "getModeId", "()I")?.i()?,
                    ));
                }
            }
            if options.len() == 1 && options[0].0 <= 60.5 {
                return Ok(());
            } // No high-refresh request or window relayout needed on a fixed 60 Hz panel.
            options.sort_by(|a, b| a.0.total_cmp(&b.0));
            let best = options
                .iter()
                .find(|m| cap != 0 && m.0 + 0.5 >= cap as f32)
                .or(options.last());
            if let Some(&(hz, id)) = best {
                let win = call!(e, ac, "getWindow", "()Landroid/view/Window;")?.l()?;
                let lp = call!(
                    e,
                    &win,
                    "getAttributes",
                    "()Landroid/view/WindowManager$LayoutParams;"
                )?
                .l()?;
                if e.get_field(&lp, jni_str!("preferredDisplayModeId"), jni_sig!("I"))?
                    .i()?
                    != id
                {
                    e.set_field(
                        &lp,
                        jni_str!("preferredDisplayModeId"),
                        jni_sig!("I"),
                        JValue::Int(id),
                    )?;
                    call!(
                        e,
                        &win,
                        "setAttributes",
                        "(Landroid/view/WindowManager$LayoutParams;)V",
                        JValue::Object(&lp)
                    )?;
                    eprintln!("LegacyDisplay requested_hz={hz} (system selects mode)");
                }
            }
            Ok(())
        }) {
            eprintln!("Display mode request: {err}")
        }
    }))
}
pub fn launch(app: &AndroidApp, url: Option<String>) {
    let a = app.clone();
    app.run_on_java_main_thread(Box::new(move || {
        if let Err(err) = with_activity(&a, |e, ac| {
            if let Some(u) = url {
                if !u.starts_with("https://") || u.len() > 4096 || u.contains(['\n', '\r']) {
                    return Ok(());
                }
                let s = e.new_string(u)?;
                let uri = e
                    .call_static_method(
                        jni_str!("android/net/Uri"),
                        jni_str!("parse"),
                        jni_sig!("(Ljava/lang/String;)Landroid/net/Uri;"),
                        &[JValue::Object(&s)],
                    )?
                    .l()?;
                let action = e.new_string("android.intent.action.VIEW")?;
                let intent = e.new_object(
                    jni_str!("android/content/Intent"),
                    jni_sig!("(Ljava/lang/String;Landroid/net/Uri;)V"),
                    &[JValue::Object(&action), JValue::Object(&uri)],
                )?;
                call!(
                    e,
                    ac,
                    "startActivity",
                    "(Landroid/content/Intent;)V",
                    JValue::Object(&intent)
                )?;
            } else {
                call!(e, ac, "finish", "()V")?;
            }
            Ok(())
        }) {
            eprintln!("Activity action: {err}")
        }
    }))
}
fn get(url: &str) -> Result<serde_json::Value, String> {
    if !url.starts_with(board::BASE) {
        return Err("Unsupported service".into());
    }
    let vm = JavaVM::singleton().map_err(|e| e.to_string())?;
    let bytes = vm
        .attach_current_thread(|e| -> JResult<Option<Vec<u8>>> {
            let name = e.new_string(url)?;
            let u = e.new_object(
                jni_str!("java/net/URL"),
                jni_sig!("(Ljava/lang/String;)V"),
                &[JValue::Object(&name)],
            )?;
            let conn = call!(e, &u, "openConnection", "()Ljava/net/URLConnection;")?.l()?;
            call!(e, &conn, "setConnectTimeout", "(I)V", JValue::Int(9000))?;
            call!(e, &conn, "setReadTimeout", "(I)V", JValue::Int(12000))?;
            call!(
                e,
                &conn,
                "setInstanceFollowRedirects",
                "(Z)V",
                JValue::Bool(jni::sys::JNI_FALSE)
            )?;
            let result = (|| {
                if call!(e, &conn, "getResponseCode", "()I")?.i()? != 200 {
                    return Ok(None);
                }
                let stream = call!(e, &conn, "getInputStream", "()Ljava/io/InputStream;")?.l()?;
                let buf = e.new_byte_array(8192)?;
                let mut tmp = [0i8; 8192];
                let mut bytes = Vec::new();
                loop {
                    let n = call!(e, &stream, "read", "([B)I", JValue::Object(&buf))?.i()?;
                    if n <= 0 {
                        break;
                    }
                    if bytes.len() + n as usize > 4 * 1024 * 1024 {
                        return Ok(None);
                    }
                    e.get_byte_array_region(&buf, 0, &mut tmp[..n as usize])?;
                    bytes.extend(tmp[..n as usize].iter().map(|v| *v as u8))
                }
                call!(e, &stream, "close", "()V")?;
                Ok(Some(bytes))
            })();
            if result.is_ok() {
                call!(e, &conn, "disconnect", "()V")?;
            }
            result
        })
        .map_err(|e| e.to_string())?
        .ok_or("Unexpected service response")?;
    serde_json::from_slice(&bytes).map_err(|e| e.to_string())
}
pub fn fetch(req: Request) -> Result<Reply, String> {
    match req {
        Request::Directory => Ok(Reply::Directory(board::directory(
            get(&format!("{}games/{}/categories", board::BASE, board::GAME))?,
            get(&format!("{}games/{}/variables", board::BASE, board::GAME))?,
        )?)),
        Request::Runs(url) => Ok(Reply::Runs(board::runs(get(&url)?)?)),
    }
}
// Sound instances stay on their own worker. Preparing a decoder cannot delay a
// touch, animation tick, or first frame. A lifecycle pause silences all streams.
#[derive(Clone, Debug, PartialEq)]
pub struct Mix {
    pub active: bool,
    pub music: bool,
    pub level: f32,
    pub tune: &'static str,
    pub ambient: &'static str,
}
pub enum Audio {
    Mix(Mix),
    Play(&'static str),
    Stop,
}
fn player(
    e: &mut Env,
    a: &JObject,
    track: &str,
    looping: bool,
) -> JResult<Global<JObject<'static>>> {
    let am = call!(e, a, "getAssets", "()Landroid/content/res/AssetManager;")?.l()?;
    let filename = e.new_string(format!("sound/{track}.mp3"))?;
    let asset = call!(
        e,
        &am,
        "openFd",
        "(Ljava/lang/String;)Landroid/content/res/AssetFileDescriptor;",
        JValue::Object(&filename)
    )?
    .l()?;
    let fd = call!(e, &asset, "getFileDescriptor", "()Ljava/io/FileDescriptor;")?.l()?;
    let start = call!(e, &asset, "getStartOffset", "()J")?.j()?;
    let len = call!(e, &asset, "getLength", "()J")?.j()?;
    let p = e.new_object(jni_str!("android/media/MediaPlayer"), jni_sig!("()V"), &[])?;
    call!(
        e,
        &p,
        "setDataSource",
        "(Ljava/io/FileDescriptor;JJ)V",
        JValue::Object(&fd),
        JValue::Long(start),
        JValue::Long(len)
    )?;
    call!(e, &asset, "close", "()V")?;
    call!(
        e,
        &p,
        "setLooping",
        "(Z)V",
        JValue::Bool(if looping {
            jni::sys::JNI_TRUE
        } else {
            jni::sys::JNI_FALSE
        })
    )?;
    call!(e, &p, "prepare", "()V")?;
    e.new_global_ref(p)
}
pub fn audio(app: AndroidApp, rx: std::sync::mpsc::Receiver<Audio>) {
    let mut pool = std::collections::HashMap::<&'static str, Global<JObject<'static>>>::new();
    let mut last = None;
    while let Ok(cmd) = rx.recv() {
        if matches!(cmd, Audio::Stop) {
            break;
        }
        if matches!(&cmd,Audio::Mix(m) if last.as_ref()==Some(m)) {
            continue;
        }
        if let Err(e) = with_activity(&app, |e, ac| {
            match cmd {
                Audio::Mix(m) => {
                    for track in [m.tune, m.ambient] {
                        if m.active && !pool.contains_key(track) {
                            pool.insert(track, player(e, ac, track, true)?);
                        }
                    }
                    for (k, p) in &pool {
                        let active = m.active && ((*k == m.tune && m.music) || *k == m.ambient);
                        let is_loop = matches!(
                            *k,
                            "MainMenu"
                                | "Menu_Christmas"
                                | "Halloween_MenuMusic"
                                | "OutsideBGsound"
                                | "BackgroundNoice1"
                        );
                        if !is_loop && m.active {
                            continue;
                        }
                        let v = m.level * if *k == m.tune { 0.35 } else { 0.12 };
                        call!(
                            e,
                            p,
                            "setVolume",
                            "(FF)V",
                            JValue::Float(v),
                            JValue::Float(v)
                        )?;
                        let playing = call!(e, p, "isPlaying", "()Z")?.z()?;
                        if active && !playing {
                            call!(e, p, "start", "()V")?;
                        }
                        if !active && playing {
                            call!(e, p, "pause", "()V")?;
                        }
                    }
                    last = Some(m)
                }
                Audio::Play(k) => {
                    if let Some(m) = last.as_ref().filter(|m| m.active) {
                        if !pool.contains_key(k) {
                            pool.insert(k, player(e, ac, k, false)?);
                        }
                        let p = &pool[k];
                        let v = m.level * 0.7;
                        call!(
                            e,
                            p,
                            "setVolume",
                            "(FF)V",
                            JValue::Float(v),
                            JValue::Float(v)
                        )?;
                        call!(e, p, "seekTo", "(I)V", JValue::Int(0))?;
                        call!(e, p, "start", "()V")?;
                    }
                }
                Audio::Stop => {}
            }
            Ok(())
        }) {
            eprintln!("Audio: {e}")
        }
    }
    let _ = with_activity(&app, |e, _| {
        for p in pool.values() {
            call!(e, p, "release", "()V")?;
        }
        Ok(())
    });
}
