//! EGL/GLES2, owned exclusively by android_main. All pointers/objects below
//! belong to one live EGL context. Dropping the context releases its GPU cache.
use super::texture::{self, Format, Image};
use crate::{
    draw::{pack, vertices, Batch, Layer, SceneDraw, Vertex},
    paint::Display,
};
use android_activity::{ndk::native_window::NativeWindow, AndroidApp};
use std::{
    collections::HashMap,
    ffi::{c_char, c_void, CStr},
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
    fn glUniformMatrix4fv(loc: i32, count: i32, transpose: u8, v: *const f32);
    fn glUniform4fv(loc: i32, count: i32, v: *const f32);
    fn glClearColor(r: f32, g: f32, b: f32, a: f32);
    fn glClear(mask: u32);
    fn glDisableVertexAttribArray(i: u32);
    fn glDrawElements(mode: u32, n: i32, ty: u32, indices: *const c_void);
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
unsafe fn shader(vs: &CStr, fs: &CStr, attrs: &[&CStr]) -> Result<u32, String> {
    let program = glCreateProgram();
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
    for (i, s) in attrs.iter().enumerate() {
        glBindAttribLocation(program, i as u32, s.as_ptr())
    }
    glLinkProgram(program);
    let mut ok = 0;
    glGetProgramiv(program, 0x8b82, &mut ok);
    if ok == 0 {
        return Err("GLES shader link".into());
    }
    Ok(program)
}
struct HouseGpu {
    scratch: Vec<f32>,
    program: u32,
    buf: [u32; 2],
    vp: i32,
    rows: i32,
    cam: i32,
    pages: Vec<u32>,
}
pub struct Gpu {
    program: u32,
    house: Option<HouseGpu>,
    d: Ptr,
    s: Ptr,
    c: Ptr,
    _window: NativeWindow,
    buf: [u32; 3],
    scale: i32,
    contrast: i32,
    blur: i32,
    buffer_age: bool,
    stable_frames: i32,
    textures: HashMap<String, Texture>,
    batches: [Vec<Batch<u32>>; 2],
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
                program: 0,
                house: None,
                d,
                s: null_mut(),
                c: null_mut(),
                _window: window,
                buf: [0; 3],
                scale: -1,
                contrast: -1,
                blur: -1,
                buffer_age: false,
                stable_frames: 0,
                textures: HashMap::new(),
                batches: Default::default(),
            };
            if d.is_null() || eglInitialize(d, null_mut(), null_mut()) == 0 {
                return Err("eglInitialize".into());
            }
            let (mut config, mut n) = (null_mut(), 0);
            let attrs = [
                0x3033, 4, 0x3040, 4, 0x3024, 8, 0x3023, 8, 0x3022, 8, 0x3025, 16, END,
            ];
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
            let vs=c"attribute vec2 p; attribute vec2 uv; attribute vec4 col;
                uniform vec2 size; varying mediump vec2 v; varying lowp vec4 tint;
                void main(){gl_Position=vec4(p*vec2(2.,-2.)/size+vec2(-1.,1.),0.,1.);v=uv;tint=col;}";
            let fs=c"precision mediump float; uniform sampler2D tex; uniform float contrast; uniform vec2 blur;
                varying mediump vec2 v; varying lowp vec4 tint;
                void main(){vec4 c=texture2D(tex,v);
                if(blur.x>0.){c=.25*c+.1875*(texture2D(tex,v+blur)+texture2D(tex,v-blur)+texture2D(tex,v+vec2(blur.x,-blur.y))+texture2D(tex,v+vec2(-blur.x,blur.y)));}
                c*=tint;gl_FragColor=vec4((c.rgb-.5)*contrast+.5,c.a);}";
            let program = shader(vs, fs, &[c"p", c"uv", c"col"])?;
            this.program = program;
            glUseProgram(program);
            this.scale = glGetUniformLocation(program, c"size".as_ptr());
            this.contrast = glGetUniformLocation(program, c"contrast".as_ptr());
            this.blur = glGetUniformLocation(program, c"blur".as_ptr());
            glGenBuffers(3, this.buf.as_mut_ptr());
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
        let t = texture::load(app, key, |img| Ok(Self::from_image(img)))?;
        self.textures.insert(key.into(), t);
        Ok(t)
    }
    pub fn has(&self, key: &str) -> bool {
        self.textures.contains_key(key)
    }
    pub fn preload(&mut self, key: &str, img: Image<'_>) {
        self.textures.insert(key.into(), Self::from_image(img));
    }
    fn from_image(img: Image<'_>) -> Texture {
        Self::upload_pixels(
            img.w as i32,
            img.h as i32,
            match img.format {
                Format::Rgb => RGB,
                Format::Rgba => RGBA,
                Format::La => LA,
                Format::Etc1 => 0x8d64,
            },
            img.bytes,
        )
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
    fn bind(&self, b: u32) {
        unsafe {
            glBindBuffer(ARRAY, b);
            for (i, k, offset) in [(0, 2, 0usize), (1, 2, 8), (2, 4, 16)] {
                glVertexAttribPointer(i, k, 0x1406, 0, 32, offset as *const c_void);
                glEnableVertexAttribArray(i)
            }
        }
    }
    pub fn upload(&mut self, app: &AndroidApp, layer: Layer, d: &Display) -> Result<(), String> {
        let (verts, batches) = pack(d, |key| Ok(self.texture(app, key)?.id))?;
        unsafe {
            glBindBuffer(ARRAY, self.buf[layer as usize]);
            glBufferData(
                ARRAY,
                (verts.len() * 32) as isize,
                verts.as_ptr().cast(),
                0x88e4,
            )
        }
        self.batches[layer as usize] = batches;
        self.stable_frames = 0;
        Ok(())
    }
    fn draw_house(
        &mut self,
        app: &AndroidApp,
        frame: &SceneDraw<'_>,
        game: &crate::house::Game,
        fov: f32,
    ) -> Result<bool, String> {
        if self.house.is_none() {
            let mut pages = vec![];
            for i in 0..game.level.stage.page_count {
                pages.push(self.texture(app, &format!("house-{i}"))?.id)
            }
            unsafe {
                let program=shader(c"attribute vec3 pos;attribute vec2 uv;attribute vec4 tile,color;uniform mat4 vp;uniform vec4 rows[96],cam;varying mediump vec2 v,cell;varying lowp vec4 tint;
                void main(){int j=int(mod(tile.z,32.))*3;vec4 p=vec4(pos,1.);vec3 world=vec3(dot(rows[j],p),dot(rows[j+1],p),dot(rows[j+2],p));gl_Position=vp*vec4(world,1.);if(tile.w>.5){gl_Position=vec4(pos.xy*cam.xy,.05*(pos.z-.015),pos.z);}else{gl_Position.z=.05*gl_Position.w+.95*gl_Position.z;}float dist=max(0.,gl_Position.w);float light=mix(1.,.20+.75/(1.+.055*dist),cam.z);gl_Position.z=2.*gl_Position.z-gl_Position.w;v=uv;cell=tile.xy;tint=vec4(color.rgb*light,color.a);}",c"precision mediump float;uniform sampler2D tex;varying mediump vec2 v,cell;varying lowp vec4 tint;void main(){vec2 uv=fract(vec2(v.x,-v.y));vec4 c=texture2D(tex,(cell+(2.+188.*uv)/192.)/8.)*tint;if(c.a<.34)discard;gl_FragColor=vec4(c.rgb,1.);}",&[c"pos",c"uv",c"tile",c"color"])?;
                let mut buf = [0; 2];
                glGenBuffers(2, buf.as_mut_ptr());
                for (t, id, data) in [
                    (ARRAY, buf[0], &game.level.verts),
                    (0x8893, buf[1], &game.level.indices),
                ] {
                    glBindBuffer(t, id);
                    glBufferData(t, data.len() as isize, data.as_ptr().cast(), 0x88e4)
                }
                self.house = Some(HouseGpu {
                    scratch: vec![0.; crate::house::UNIFORM_FLOATS],
                    program,
                    buf,
                    pages,
                    vp: glGetUniformLocation(program, c"vp".as_ptr()),
                    rows: glGetUniformLocation(program, c"rows[0]".as_ptr()),
                    cam: glGetUniformLocation(program, c"cam".as_ptr()),
                });
            }
        }
        let g = self.house.as_mut().unwrap();
        let v = frame.view;
        let camera = game.camera(v.w / v.h, fov);
        let globals = &mut g.scratch;
        game.write_uniforms(&camera, globals);
        unsafe {
            glViewport(0, 0, v.w as i32, v.h as i32);
            glDisable(0x0be2);
            glEnable(0x0b71);
            glClearColor(0.035, 0.039, 0.046, 1.);
            glClear(0x4100);
            glUseProgram(g.program);
            glUniformMatrix4fv(g.vp, 1, 0, globals.as_ptr());
            glUniform4fv(g.cam, 1, globals[16..].as_ptr());
            let mut bank = None;
            glBindBuffer(ARRAY, g.buf[0]);
            glBindBuffer(0x8893, g.buf[1]);
            for i in 0..4 {
                glEnableVertexAttribArray(i)
            }
            let mut page = None;
            for b in &game.level.stage.batches {
                if !game.visible(b, &camera) {
                    continue;
                }
                let off = (b.4 / 32) * 32;
                if bank != Some(off) {
                    glUniform4fv(g.rows, 96, globals[20 + 12 * off..].as_ptr());
                    bank = Some(off);
                }
                if page != Some(b.3) {
                    glBindTexture(GL2D, g.pages[b.3]);
                    page = Some(b.3)
                }
                let offset = b.0 as usize * 28;
                for (i, k, ty, n, off) in [
                    (0, 3, 0x1406, 0, 0),
                    (1, 2, 0x1406, 0, 12),
                    (2, 4, 0x1401, 0, 20),
                    (3, 4, 0x1401, 1, 24),
                ] {
                    glVertexAttribPointer(i, k, ty, n, 28, (offset + off) as *const c_void)
                }
                glDrawElements(4, b.2 as i32, 0x1403, (b.1 as usize * 2) as *const c_void)
            }
            glDisableVertexAttribArray(3);
            glBindBuffer(0x8893, 0);
            glDisable(0x0b71);
            glEnable(0x0be2);
            glUseProgram(self.program);
            glUniform2f(self.scale, v.w, v.h);
            glUniform1f(self.contrast, 1.);
            glUniform2f(self.blur, 0., 0.);
            for layer in [Layer::Menu, Layer::Meter] {
                self.bind(self.buf[layer as usize]);
                for batch in &self.batches[layer as usize] {
                    glBindTexture(GL2D, batch.page);
                    glDrawArrays(4, batch.start as i32, batch.count as i32)
                }
            }
            if eglSwapBuffers(self.d, self.s) == 0 {
                return Err("eglSwapBuffers(level)".into());
            }
        }
        self.stable_frames = 0;
        Ok(true)
    }
    pub fn draw(
        &mut self,
        app: &AndroidApp,
        frame: &SceneDraw<'_>,
        house: Option<(&crate::house::Game, f32)>,
    ) -> Result<bool, String> {
        if let Some((game, fov)) = house {
            return self.draw_house(app, frame, game, fov);
        }
        let v = frame.view;
        let [first, second] = frame.poses();
        let mut age = 0;
        let partial = first.is_some()
            && self.buffer_age
            && self.stable_frames > 0
            && unsafe { eglQuerySurface(self.d, self.s, 0x313d, &mut age) } != 0
            && age > 0
            && age <= self.stable_frames;
        let damage = first.as_ref().filter(|_| partial).map(|q| q.xy);
        // An opaque pose completely replaces its predecessor. When no UI overlaps
        // the damage and the driver preserves this buffer, that's the *only* draw.
        let isolated =
            damage.is_some_and(|r| self.batches.iter().flatten().all(|b| !b.intersects(r)));
        let tex = self.texture(app, frame.plate())?;
        let bg = (!isolated).then(|| frame.background(tex.w as u32, tex.h as u32));
        let quads = [
            bg.as_ref(),
            first.as_ref(),
            second.as_ref(),
            frame.capsule.as_ref(),
        ];
        let mut stream = [[0.; 8]; 24];
        let mut draws = [None; 4];
        let mut used = 0;
        for (i, q) in quads.into_iter().enumerate() {
            if let Some(q) = q {
                draws[i] = Some((self.texture(app, &q.page)?.id, used as i32));
                stream[used..used + 6].copy_from_slice(&vertices(q));
                used += 6;
            }
        }
        self.bind(self.buf[2]);
        unsafe {
            glBufferData(
                ARRAY,
                (used * std::mem::size_of::<Vertex>()) as isize,
                stream.as_ptr().cast(),
                0x88e0,
            );
            glViewport(0, 0, v.w as i32, v.h as i32);
            glUniform2f(self.scale, v.w, v.h);
            glUniform1f(self.contrast, frame.contrast);
            if let Some([x, y, w, h]) = damage {
                let (l, t, r, b) = (
                    x.floor() as i32,
                    y.floor() as i32,
                    (x + w).ceil() as i32,
                    (y + h).ceil() as i32,
                );
                glEnable(0x0c11);
                glScissor(l, v.h as i32 - b, r - l, b - t)
            }
            glDisable(0x0be2);
            let draw = |cmd: Option<(u32, i32)>| {
                if let Some((id, at)) = cmd {
                    glBindTexture(GL2D, id);
                    glDrawArrays(4, at, 6)
                }
            };
            let spread = if frame.blur { 4. } else { 0. };
            glUniform2f(self.blur, spread / tex.w as f32, spread / tex.h as f32);
            draw(draws[0]);
            glUniform2f(self.blur, 0., 0.);
            draw(draws[1]);
            glEnable(0x0be2);
            draw(draws[2]);
            glUniform1f(self.contrast, 1.);
            for layer in [Layer::Menu, Layer::Meter] {
                if layer == Layer::Meter && draws[3].is_some() {
                    self.bind(self.buf[2]);
                    draw(draws[3])
                }
                if isolated {
                    continue;
                }
                let mut bound = false;
                for batch in &self.batches[layer as usize] {
                    if damage.is_some_and(|r| !batch.intersects(r)) {
                        continue;
                    }
                    if !bound {
                        self.bind(self.buf[layer as usize]);
                        bound = true
                    }
                    glBindTexture(GL2D, batch.page);
                    glDrawArrays(4, batch.start as i32, batch.count as i32)
                }
            }
            if partial {
                glDisable(0x0c11)
            }
            if eglSwapBuffers(self.d, self.s) == 0 {
                return Err("eglSwapBuffers".into());
            }
        }
        self.stable_frames = (self.stable_frames + 1).min(256);
        Ok(true)
    }
}
