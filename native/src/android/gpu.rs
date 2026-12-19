//! EGL/GLES2, owned exclusively by android_main. All pointers/objects below
//! belong to one live EGL context. Dropping the context releases its GPU cache.
use crate::{
    idle::Idle,
    layout::Viewport,
    paint::{Display, Quad, WHITE},
};
use android_activity::{ndk::native_window::NativeWindow, AndroidApp};
use std::{
    collections::HashMap,
    ffi::{c_char, c_void, CStr, CString},
    ptr::{null, null_mut},
};
type Ptr = *mut c_void;
#[link(name = "EGL")]
extern "C" {
    fn eglGetDisplay(d: Ptr) -> Ptr;
    fn eglQueryString(d: Ptr, key: i32) -> *const c_char;
    fn eglInitialize(d: Ptr, a: *mut i32, b: *mut i32) -> u32;
    fn eglChooseConfig(d: Ptr, attribs: *const i32, c: *mut Ptr, n: i32, count: *mut i32) -> u32;
    fn eglGetConfigAttrib(d: Ptr, c: Ptr, a: i32, v: *mut i32) -> u32;
    fn eglCreateContext(d: Ptr, c: Ptr, share: Ptr, attribs: *const i32) -> Ptr;
    fn eglCreateWindowSurface(d: Ptr, c: Ptr, w: Ptr, attr: *const i32) -> Ptr;
    fn eglMakeCurrent(d: Ptr, draw: Ptr, read: Ptr, ctx: Ptr) -> u32;
    fn eglSwapInterval(d: Ptr, interval: i32) -> u32;
    fn eglQuerySurface(d: Ptr, s: Ptr, a: i32, v: *mut i32) -> u32;
    fn eglSwapBuffers(d: Ptr, s: Ptr) -> u32;
    fn eglDestroyContext(d: Ptr, c: Ptr) -> u32;
    fn eglDestroySurface(d: Ptr, s: Ptr) -> u32;
    fn eglTerminate(d: Ptr) -> u32;
}
#[link(name = "android")]
extern "C" {
    fn ANativeWindow_setBuffersGeometry(w: Ptr, width: i32, height: i32, format: i32) -> i32;
}
#[link(name = "GLESv2")]
extern "C" {
    fn glCreateShader(ty: u32) -> u32;
    fn glShaderSource(s: u32, n: i32, strs: *const *const c_char, lens: *const i32);
    fn glCompileShader(s: u32);
    fn glGetShaderiv(s: u32, p: u32, v: *mut i32);
    fn glCreateProgram() -> u32;
    fn glAttachShader(p: u32, s: u32);
    fn glBindAttribLocation(p: u32, i: u32, s: *const c_char);
    fn glLinkProgram(p: u32);
    fn glGetProgramiv(p: u32, n: u32, v: *mut i32);
    fn glDeleteShader(s: u32);
    fn glUseProgram(p: u32);
    fn glGetUniformLocation(p: u32, s: *const c_char) -> i32;
    fn glUniform2f(loc: i32, x: f32, y: f32);
    fn glUniform1f(loc: i32, x: f32);
    fn glGenTextures(n: i32, out: *mut u32);
    fn glBindTexture(t: u32, id: u32);
    fn glTexParameteri(t: u32, k: u32, v: i32);
    fn glPixelStorei(k: u32, v: i32);
    fn glTexImage2D(
        t: u32,
        l: i32,
        internal: i32,
        w: i32,
        h: i32,
        b: i32,
        fmt: u32,
        ty: u32,
        data: *const c_void,
    );
    fn glCompressedTexImage2D(
        t: u32,
        l: i32,
        fmt: u32,
        w: i32,
        h: i32,
        b: i32,
        size: i32,
        data: *const c_void,
    );
    fn glGenBuffers(n: i32, out: *mut u32);
    fn glBindBuffer(t: u32, b: u32);
    fn glBufferData(t: u32, size: isize, p: *const c_void, usage: u32);
    fn glVertexAttribPointer(i: u32, size: i32, t: u32, n: u8, stride: i32, p: *const c_void);
    fn glEnableVertexAttribArray(i: u32);
    fn glEnable(k: u32);
    fn glDisable(k: u32);
    fn glScissor(x: i32, y: i32, w: i32, h: i32);
    fn glBlendFunc(a: u32, b: u32);
    fn glViewport(x: i32, y: i32, w: i32, h: i32);
    fn glDrawArrays(m: u32, first: i32, n: i32);
}
const GL2D: u32 = 0x0de1;
const ARRAY: u32 = 0x8892;
const END: i32 = 0x3038;
const RGB: u32 = 0x1907;
const RGBA: u32 = 0x1908;
const LA: u32 = 0x190a;
#[derive(Clone, Copy)]
struct Texture {
    id: u32,
    w: i32,
    h: i32,
}
pub struct Gpu {
    d: Ptr,
    s: Ptr,
    c: Ptr,
    _window: NativeWindow,
    buf: [u32; 2],
    scale: i32,
    contrast: i32,
    blur: i32,
    buffer_age: bool,
    stable_frames: i32,
    textures: HashMap<String, Texture>,
    batches: Vec<(u32, i32, i32)>,
}
impl Drop for Gpu {
    fn drop(&mut self) {
        unsafe {
            if !self.d.is_null() {
                eglMakeCurrent(self.d, null_mut(), null_mut(), null_mut());
                if !self.s.is_null() {
                    eglDestroySurface(self.d, self.s);
                }
                if !self.c.is_null() {
                    eglDestroyContext(self.d, self.c);
                }
                eglTerminate(self.d);
            }
        }
    }
}
impl Gpu {
    pub fn new(window: NativeWindow) -> Result<Self, String> {
        unsafe {
            let d = eglGetDisplay(null_mut());
            let mut this = Self {
                d,
                s: null_mut(),
                c: null_mut(),
                _window: window,
                buf: [0; 2],
                scale: -1,
                contrast: -1,
                blur: -1,
                buffer_age: false,
                stable_frames: 0,
                textures: HashMap::new(),
                batches: vec![],
            };
            if d.is_null() || eglInitialize(d, null_mut(), null_mut()) == 0 {
                return Err("eglInitialize".into());
            }
            let (mut config, mut n) = (null_mut(), 0);
            let attrs = [0x3033, 4, 0x3040, 4, 0x3024, 8, 0x3023, 8, 0x3022, 8, END];
            if eglChooseConfig(d, attrs.as_ptr(), &mut config, 1, &mut n) == 0 || n == 0 {
                return Err("No GLES2 window config".into());
            }
            let mut format = 0;
            eglGetConfigAttrib(d, config, 0x302e, &mut format);
            let w = this._window.ptr().as_ptr().cast();
            ANativeWindow_setBuffersGeometry(w, 0, 0, format);
            this.s = eglCreateWindowSurface(d, config, w, null());
            this.c = eglCreateContext(d, config, null_mut(), [0x3098, 2, END].as_ptr());
            if this.s.is_null()
                || this.c.is_null()
                || eglMakeCurrent(d, this.s, this.s, this.c) == 0
            {
                return Err("eglMakeCurrent".into());
            }
            // Choreographer already paces the producer. Do not add another
            // refresh-period wait on drivers that support nonblocking swaps.
            eglSwapInterval(d, i32::from(super::AChoreographer_getInstance().is_null()));
            let ext = eglQueryString(d, 0x3055);
            this.buffer_age = !ext.is_null()
                && CStr::from_ptr(ext)
                    .to_bytes()
                    .split(|b| *b == b' ')
                    .any(|s| s == b"EGL_EXT_buffer_age" || s == b"EGL_KHR_partial_update");
            let program = glCreateProgram();
            let vs=c"attribute vec2 p; attribute vec2 uv; attribute vec4 col;
                uniform vec2 size; varying mediump vec2 v; varying lowp vec4 tint;
                void main(){gl_Position=vec4(p*vec2(2.,-2.)/size+vec2(-1.,1.),0.,1.);v=uv;tint=col;}";
            let fs=c"precision mediump float; uniform sampler2D tex; uniform float contrast; uniform vec2 blur;
                varying mediump vec2 v; varying lowp vec4 tint;
                void main(){vec4 c=texture2D(tex,v);
                if(blur.x>0.){c=.25*c+.1875*(texture2D(tex,v+blur)+texture2D(tex,v-blur)+texture2D(tex,v+vec2(blur.x,-blur.y))+texture2D(tex,v+vec2(-blur.x,blur.y)));}
                c*=tint;gl_FragColor=vec4((c.rgb-.5)*contrast+.5,c.a);}";
            for (ty, src) in [(0x8b31, vs), (0x8b30, fs)] {
                let sh = glCreateShader(ty);
                glShaderSource(sh, 1, &src.as_ptr(), null());
                glCompileShader(sh);
                let mut ok = 0;
                glGetShaderiv(sh, 0x8b81, &mut ok);
                if ok == 0 {
                    return Err("GLES shader compile".into());
                }
                glAttachShader(program, sh);
                glDeleteShader(sh);
            }
            for (i, s) in [c"p", c"uv", c"col"].iter().enumerate() {
                glBindAttribLocation(program, i as u32, s.as_ptr())
            }
            glLinkProgram(program);
            let mut ok = 0;
            glGetProgramiv(program, 0x8b82, &mut ok);
            if ok == 0 {
                return Err("GLES shader link".into());
            }
            glUseProgram(program);
            this.scale = glGetUniformLocation(program, c"size".as_ptr());
            this.contrast = glGetUniformLocation(program, c"contrast".as_ptr());
            this.blur = glGetUniformLocation(program, c"blur".as_ptr());
            glGenBuffers(2, this.buf.as_mut_ptr());
            glEnable(0x0be2);
            glBlendFunc(0x0302, 0x0303);
            glPixelStorei(0x0cf5, 1);
            Ok(this)
        }
    }
    pub fn size(&self) -> (i32, i32) {
        let (mut w, mut h) = (1, 1);
        unsafe {
            eglQuerySurface(self.d, self.s, 0x3057, &mut w);
            eglQuerySurface(self.d, self.s, 0x3056, &mut h)
        };
        (w.max(1), h.max(1))
    }
    fn texture(&mut self, app: &AndroidApp, key: &str) -> Result<Texture, String> {
        if let Some(t) = self.textures.get(key) {
            return Ok(*t);
        }
        let cam = key.strip_prefix("cam-");
        let pose = key.starts_with("pose-");
        let glyph = ["regular-", "bold-", "oswald-", "cjk-"]
            .iter()
            .any(|p| key.starts_with(p));
        let raw = key == "cam-hall"
            || ["home-", "bold-", "regular-"]
                .iter()
                .any(|p| key.starts_with(p));
        let path = if key == "cam-hall" {
            "native/idle/hall.rtex".into()
        } else if let Some(c) = cam {
            format!("native/camera/{c}.jpg")
        } else if pose {
            format!("native/idle/{key}.pkm")
        } else {
            format!(
                "native/pages/{key}.{}",
                if raw {
                    "rtex"
                } else if glyph {
                    "png"
                } else {
                    "webp"
                }
            )
        };
        let t = if key.is_empty() {
            Self::upload_pixels(1, 1, RGBA, &[255; 4])
        } else {
            let am = app.asset_manager();
            let mut file = am
                .open(&CString::new(path.as_str()).unwrap())
                .ok_or_else(|| format!("Missing texture {path}"))?;
            let bytes = file.buffer().map_err(|e| e.to_string())?;
            if raw {
                if bytes.len() < 9 || &bytes[..4] != b"RTX1" {
                    return Err(path);
                }
                let w = u16::from_le_bytes([bytes[4], bytes[5]]) as i32;
                let h = u16::from_le_bytes([bytes[6], bytes[7]]) as i32;
                let channels = bytes[8];
                let fmt = match channels {
                    2 => LA,
                    3 => RGB,
                    4 => RGBA,
                    _ => return Err(path),
                };
                if w == 0
                    || h == 0
                    || bytes.len() != 9 + w as usize * h as usize * channels as usize
                {
                    return Err(path);
                }
                Self::upload_pixels(w, h, fmt, &bytes[9..])
            } else if pose {
                if bytes.len() < 16 || &bytes[..6] != b"PKM 10" {
                    return Err(path);
                }
                let w = u16::from_be_bytes([bytes[12], bytes[13]]) as i32;
                let h = u16::from_be_bytes([bytes[14], bytes[15]]) as i32;
                if w <= 0 || h <= 0 || bytes.len() != 16 + w as usize * h as usize / 2 {
                    return Err(path);
                }
                Self::upload_pixels(w, h, 0x8d64, &bytes[16..])
            } else {
                let img = image::load_from_memory(bytes).map_err(|e| format!("{path}: {e}"))?;
                let (w, h) = (img.width() as i32, img.height() as i32);
                if glyph {
                    let la: Vec<u8> = img
                        .into_luma8()
                        .into_raw()
                        .into_iter()
                        .flat_map(|a| [255, a])
                        .collect();
                    Self::upload_pixels(w, h, LA, &la)
                } else if cam.is_some() {
                    Self::upload_pixels(w, h, RGB, &img.into_rgb8().into_raw())
                } else {
                    Self::upload_pixels(w, h, RGBA, &img.into_rgba8().into_raw())
                }
            }
        };
        self.textures.insert(key.into(), t);
        Ok(t)
    }
    fn upload_pixels(w: i32, h: i32, fmt: u32, pixels: &[u8]) -> Texture {
        let mut id = 0;
        unsafe {
            glGenTextures(1, &mut id);
            glBindTexture(GL2D, id);
            for (k, v) in [
                (0x2800, 0x2601),
                (0x2801, 0x2601),
                (0x2802, 0x812f),
                (0x2803, 0x812f),
            ] {
                glTexParameteri(GL2D, k, v)
            }
            if fmt == 0x8d64 {
                glCompressedTexImage2D(
                    GL2D,
                    0,
                    fmt,
                    w,
                    h,
                    0,
                    pixels.len() as i32,
                    pixels.as_ptr().cast(),
                )
            } else {
                glTexImage2D(
                    GL2D,
                    0,
                    fmt as i32,
                    w,
                    h,
                    0,
                    fmt,
                    0x1401,
                    pixels.as_ptr().cast(),
                )
            }
        }
        Texture { id, w, h }
    }
    fn vertices(q: &Quad) -> [[f32; 8]; 6] {
        let [x, y, w, h] = q.xy;
        let [u, v, r, b] = q.uv;
        let [cr, cg, cb, ca] = q.color;
        let (sn, cs) = q.angle.to_radians().sin_cos();
        [
            (0., 0., u, v),
            (1., 0., r, v),
            (0., 1., u, b),
            (0., 1., u, b),
            (1., 0., r, v),
            (1., 1., r, b),
        ]
        .map(|(i, j, s, t)| {
            let (dx, dy) = ((i - 0.5) * w, (j - 0.5) * h);
            [
                x + w * 0.5 + cs * dx - sn * dy,
                y + h * 0.5 + sn * dx + cs * dy,
                s,
                t,
                cr,
                cg,
                cb,
                ca,
            ]
        })
    }
    fn bind(&self, b: u32) {
        unsafe {
            glBindBuffer(ARRAY, b);
            for (i, k, offset) in [(0, 2, 0usize), (1, 2, 8), (2, 4, 16)] {
                glVertexAttribPointer(i, k, 0x1406, 0, 32, offset as *const c_void);
                glEnableVertexAttribArray(i)
            }
        }
    }
    pub fn upload(&mut self, app: &AndroidApp, frame: &Display) -> Result<(), String> {
        let mut verts = Vec::with_capacity(frame.quads.len() * 6);
        let mut batches: Vec<(u32, i32, i32)> = vec![];
        for q in &frame.quads {
            let id = self.texture(app, &q.page)?.id;
            if let Some(batch) = batches.last_mut().filter(|b| b.0 == id) {
                batch.2 += 6
            } else {
                batches.push((id, verts.len() as i32, 6))
            }
            verts.extend(Self::vertices(q))
        }
        self.bind(self.buf[0]);
        unsafe {
            glBufferData(
                ARRAY,
                (verts.len() * 32) as isize,
                verts.as_ptr().cast(),
                0x88e4,
            )
        }
        self.stable_frames = 0;
        self.batches = batches;
        Ok(())
    }
    fn one(&mut self, app: &AndroidApp, q: &Quad) -> Result<(), String> {
        let t = self.texture(app, &q.page)?;
        let v = Self::vertices(q);
        self.bind(self.buf[1]);
        unsafe {
            glBufferData(ARRAY, 192, v.as_ptr().cast(), 0x88e0);
            glBindTexture(GL2D, t.id);
            glDrawArrays(4, 0, 6)
        }
        Ok(())
    }
    #[allow(clippy::too_many_arguments)]
    pub fn draw(
        &mut self,
        app: &AndroidApp,
        v: Viewport,
        camera: &str,
        idle: &Idle,
        seconds: f64,
        capsule: Option<Quad>,
        contrast: f32,
        blur: bool,
    ) -> Result<(), String> {
        unsafe {
            glViewport(0, 0, v.w as i32, v.h as i32);
            glUniform2f(self.scale, v.w, v.h);
            glUniform1f(self.contrast, contrast)
        }
        // When the acquired swapchain buffer already contains this exact layout,
        // only the character bounds can have changed. On drivers without buffer
        // age (or after resize/input), repaint the full frame as usual.
        let mut age = 0;
        let partial = self.buffer_age
            && self.stable_frames > 0
            && camera == "hall"
            && !blur
            && unsafe { eglQuerySurface(self.d, self.s, 0x313d, &mut age) } != 0
            && age > 0
            && age <= self.stable_frames;
        if partial {
            let [x, y, w, h] = idle.sample(v, 0, 1.).xy;
            let x0 = x.floor() as i32;
            let y0 = y.floor() as i32;
            let x1 = (x + w).ceil() as i32;
            let y1 = (y + h).ceil() as i32;
            unsafe {
                glEnable(0x0c11);
                glScissor(x0, v.h as i32 - y1, x1 - x0, y1 - y0)
            }
        }
        unsafe { glDisable(0x0be2) } // Opaque plate and first pose do not need blending.
        let key = format!("cam-{camera}");
        let tex = self.texture(app, &key)?;
        let spread = if blur { 4. } else { 0. };
        unsafe { glUniform2f(self.blur, spread / tex.w as f32, spread / tex.h as f32) }
        self.one(
            app,
            &Quad::new(
                &key,
                v.cover(tex.w as f32, tex.h as f32),
                [0., 0., 1., 1.],
                WHITE,
                0.,
            ),
        )?;
        unsafe { glUniform2f(self.blur, 0., 0.) };
        if camera == "hall" && !blur {
            let f = idle.phase(seconds);
            self.one(app, &idle.sample(v, f as usize, 1.))?;
            unsafe { glEnable(0x0be2) };
            let a = f.fract();
            if a > 0.005 {
                self.one(
                    app,
                    &idle.sample(v, (f.ceil() as usize).min(idle.frames - 1), a),
                )?
            }
        }
        unsafe {
            glEnable(0x0be2);
            glUniform1f(self.contrast, 1.)
        }
        self.bind(self.buf[0]);
        for (t, start, n) in &self.batches {
            unsafe {
                glBindTexture(GL2D, *t);
                glDrawArrays(4, *start, *n)
            }
        }
        if let Some(q) = capsule {
            self.one(app, &q)?
        }
        if partial {
            unsafe { glDisable(0x0c11) }
        }
        self.stable_frames = (self.stable_frames + 1).min(256);
        if unsafe { eglSwapBuffers(self.d, self.s) } == 0 {
            Err("eglSwapBuffers".into())
        } else {
            Ok(())
        }
    }
}
