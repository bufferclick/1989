mod gpu;
mod platform;
use crate::{
    board::{Reply, Request},
    idle::Idle,
    layout::Viewport,
    menu::{Dialog, Effect, Menu},
    paint::{Art, Display, Hit},
    profile::Profile,
    ui,
};
use android_activity::{
    input::{InputEvent, KeyAction, Keycode, MotionAction},
    AndroidApp, InputStatus, MainEvent, OnCreateState, PollEvent,
};
use platform::{Audio, Mix};
use std::{
    cell::Cell,
    ffi::{c_long, c_void},
    sync::mpsc::{self, Sender},
    time::{Duration, Instant},
};
// Callback executes on this Looper only. No borrowed application pointer crosses
// the FFI boundary and a pending callback is harmless after a window is lost.
thread_local! {static VSYNC:Cell<bool>=const{Cell::new(false)};}
#[link(name = "android")]
extern "C" {
    fn AChoreographer_getInstance() -> *mut c_void;
    fn AChoreographer_postFrameCallback(
        c: *mut c_void,
        f: extern "C" fn(c_long, *mut c_void),
        data: *mut c_void,
    );
}
extern "C" fn vblank(_: c_long, _: *mut c_void) {
    VSYNC.with(|v| v.set(true))
}
#[no_mangle]
fn android_on_create(s: &OnCreateState) {
    let vm = unsafe { jni::JavaVM::from_raw(s.vm_as_ptr().cast()) };
    let r = vm.attach_current_thread(|e| {
        let raw = s.activity_as_ptr().cast();
        let a = unsafe { e.as_cast_raw::<jni::objects::JObject>(&raw)? };
        platform::immersive(e, &a)
    });
    if let Err(e) = r {
        eprintln!("Fullscreen setup: {e}")
    }
}
struct Runtime {
    menu: Menu,
    art: Art,
    idle: Idle,
    gpu: Option<gpu::Gpu>,
    frame: Display,
    drawn: u64,
    edges: [f32; 4],
    dpi: u32,
    inset_tx: Sender<[f32; 4]>,
    last_size: (i32, i32),
    grip: Option<(i32, Hit)>,
    trace_input: bool,
    active: bool,
    focus: bool,
    ready: bool,
    dir: std::path::PathBuf,
    sound: Sender<Audio>,
    net: Sender<(u64, Request)>,
    start: Instant,
    seconds: f64,
    last: Option<Instant>,
    perf: Option<(Instant, usize)>,
    next_try: Option<Instant>,
}
impl Runtime {
    fn mix(&self) {
        let m = &self.menu;
        let holiday = if m.p.has("HolidayStuff") {
            m.p.val("Option_HolidayStuff") as i32
        } else {
            0
        };
        let _ = self.sound.send(Audio::Mix(Mix {
            active: self.active && self.focus && self.ready,
            music: m.p.on("Option_Music"),
            level: m.p.val("VolumeSlider"),
            tune: match holiday {
                1 => "Menu_Christmas",
                2 => "Halloween_MenuMusic",
                _ => "MainMenu",
            },
            ambient: if m.panel == "LoadItUpPart" {
                "OutsideBGsound"
            } else {
                "BackgroundNoice1"
            },
        }));
    }
    fn effects(&mut self, a: &AndroidApp, fx: Vec<Effect>) {
        for e in fx {
            match e {
                Effect::Save => {
                    if let Err(e) = self.menu.p.save(&self.dir) {
                        eprintln!("Profile save: {e}")
                    }
                }
                Effect::Click(k) => {
                    let _ = self.sound.send(Audio::Play(k));
                }
                Effect::Mix => self.mix(),
                Effect::Quit => platform::launch(a, None),
                Effect::Open(u) => platform::launch(a, Some(u)),
                Effect::Fetch(t, req) => {
                    let _ = self.net.send((t, req));
                }
            }
        }
    }
    fn activate(&mut self, a: &AndroidApp, act: &str) {
        let fx = self.menu.activate(act);
        self.effects(a, fx)
    }
    fn input(&mut self, a: &AndroidApp) {
        if let Ok(mut iter) = a.input_events_iter() {
            while iter.next(|e| match e {
                InputEvent::MotionEvent(m) => {
                    let action = m.action();
                    if action == MotionAction::Cancel {
                        self.grip = None;
                        return InputStatus::Handled;
                    }
                    if m.pointer_count() == 0 {
                        return InputStatus::Unhandled;
                    }
                    let idx = if action == MotionAction::Move {
                        let id = self.grip.as_ref().map(|g| g.0);
                        (0..m.pointer_count())
                            .find(|&i| Some(m.pointer_at_index(i).pointer_id()) == id)
                            .unwrap_or(0)
                    } else {
                        m.pointer_index()
                    };
                    if idx >= m.pointer_count() {
                        return InputStatus::Unhandled;
                    }
                    let ptr = m.pointer_at_index(idx);
                    let (x, y, id) = (ptr.x(), ptr.y(), ptr.pointer_id());
                    if action == MotionAction::Down {
                        // A second finger gesture can arrive in the same input batch
                        // as a navigation change, before the next swap.
                        if self.drawn != self.menu.revision && self.last_size.0 > 0 {
                            let v = Viewport::phone(
                                self.last_size.0 as f32,
                                self.last_size.1 as f32,
                                self.edges,
                                self.dpi,
                            );
                            self.frame = ui::build(&self.menu, &self.art, v);
                        }
                        self.grip = self.frame.hit(x, y).cloned().map(|h| (id, h));
                        if self.trace_input {
                            eprintln!(
                                "LegacyPointer down {x:.0},{y:.0} hit={}",
                                self.grip.is_some()
                            )
                        }
                    }
                    if let Some((_, h)) = self.grip.clone().filter(|g| g.0 == id) {
                        let up = matches!(action, MotionAction::Up | MotionAction::PointerUp);
                        if let Some(track) = h.track {
                            let f = ((x - track.0) / track.2).clamp(0., 1.);
                            if let Some(k) = h.action.strip_prefix("slide:") {
                                self.menu.slide(k, f);
                                if k == "VolumeSlider" {
                                    self.mix()
                                }
                            }
                            if up {
                                self.effects(a, vec![Effect::Save, Effect::Click("ButtonClick")])
                            }
                        } else if up && h.rect.grow(5., 5.).contains(x, y) {
                            self.activate(a, &h.action)
                        }
                        if up {
                            if self.trace_input {
                                eprintln!("LegacyPointer up {x:.0},{y:.0}")
                            }
                            self.grip = None
                        }
                    }
                    InputStatus::Handled
                }
                InputEvent::KeyEvent(k)
                    if matches!(k.key_code(), Keycode::Back | Keycode::Escape) =>
                {
                    if k.action() == KeyAction::Up {
                        self.activate(a, "back")
                    }
                    InputStatus::Handled
                }
                _ => InputStatus::Unhandled,
            }) {}
        }
    }
    fn init(&mut self, a: &AndroidApp) {
        self.gpu = None;
        self.drawn = 0;
        self.last = None;
        if let Some(w) = a.native_window() {
            match gpu::Gpu::new(w) {
                Ok(g) => {
                    self.gpu = Some(g);
                    self.next_try = None
                }
                Err(e) => {
                    eprintln!("Renderer init: {e}");
                    self.next_try = Some(Instant::now() + Duration::from_millis(500));
                }
            }
        }
    }
    fn render(&mut self, a: &AndroidApp) -> Result<(), String> {
        let Some(g) = &mut self.gpu else {
            return Ok(());
        };
        let (w, h) = g.size();
        if self.last_size != (w, h) {
            self.last_size = (w, h);
            self.grip = None;
            self.menu.revision += 1;
            platform::insets(a, self.inset_tx.clone(), false)
        }
        let v = Viewport::phone(w as f32, h as f32, self.edges, self.dpi);
        let changed = self.drawn != self.menu.revision;
        if changed {
            self.frame = ui::build(&self.menu, &self.art, v);
            g.upload(a, &self.frame)?;
            self.drawn = self.menu.revision
        }
        let now = Instant::now();
        let hall = self.menu.panel == "FirstPart" && matches!(self.menu.dialog, Dialog::None);
        if hall && self.focus && self.active {
            if let Some(t) = self.last {
                self.seconds += now.duration_since(t).as_secs_f64().min(0.1)
            }
            self.last = Some(now)
        } else {
            self.last = None
        }
        let progress = self
            .menu
            .capsule_end
            .filter(|_| {
                self.menu.shop == "ShopItemSkins" && matches!(self.menu.dialog, Dialog::None)
            })
            .map(|end| {
                (1. - end.saturating_duration_since(now).as_secs_f32() / 0.85).clamp(0., 1.)
            });
        let contrast = if self.menu.p.on("postProcessing") && self.menu.p.on("sharpening") {
            1.09
        } else {
            1.
        };
        g.draw(
            a,
            v,
            self.menu.camera(),
            &self.idle,
            self.seconds,
            progress.and_then(|t| self.art.coin(v, t)),
            contrast,
            self.menu.p.on("postProcessing")
                && self.menu.p.on("pauseBlur")
                && !matches!(self.menu.dialog, Dialog::None),
        )?;
        if !self.ready {
            self.ready = true;
            eprintln!("LegacyFirstFrame ms={}", self.start.elapsed().as_millis());
            self.mix()
        }
        if changed {
            eprintln!(
                "LegacyScene {} | surface={w}x{h} cutout={:?} footer_lift={} lang={} flags={}",
                self.menu.name(),
                self.edges,
                v.footer_lift,
                self.menu.p.lang,
                self.menu.flags
            )
        }
        if hall && self.active && self.focus {
            if let Some((t, n)) = &mut self.perf {
                *n += 1;
                if *n == 121 {
                    eprintln!(
                        "LegacyIdle intervals=120 elapsed_ms={}",
                        t.elapsed().as_millis()
                    );
                    self.perf = None
                } else if *n == 1 {
                    *t = now
                }
            }
        }
        Ok(())
    }
}
#[no_mangle]
fn android_main(a: AndroidApp) {
    let start = Instant::now();
    let Some(dir) = a.internal_data_path() else {
        eprintln!("No private data directory");
        platform::launch(&a, None);
        return;
    };
    let (sound, arx) = mpsc::channel();
    let audio_app = a.clone();
    let audio_thread = std::thread::spawn(move || platform::audio(audio_app, arx));
    let (net, nrx) = mpsc::channel::<(u64, Request)>();
    let (replies, reply_rx) = mpsc::channel::<(u64, Result<Reply, String>)>();
    let wake = a.create_waker();
    std::thread::spawn(move || {
        while let Ok(mut req) = nrx.recv() {
            // Discard superseded queries before doing network I/O.
            for newer in nrx.try_iter() {
                req = newer
            }
            let res = platform::fetch(req.1);
            if replies.send((req.0, res)).is_err() {
                break;
            }
            wake.wake()
        }
    });
    let (itx, irx) = mpsc::channel();
    let mut rt = Runtime {
        menu: Menu::new(Profile::read(&dir)),
        art: Art::load(),
        idle: Idle::load(),
        gpu: None,
        frame: Display::default(),
        drawn: 0,
        edges: [0.; 4],
        dpi: a.config().density().unwrap_or(160),
        inset_tx: itx.clone(),
        last_size: (0, 0),
        grip: None,
        trace_input: platform::trace_touches(),
        active: false,
        focus: false,
        ready: false,
        dir,
        sound,
        net,
        start,
        seconds: 0.,
        last: None,
        perf: Some((start, 0)),
        next_try: None,
    };
    let choreo = unsafe { AChoreographer_getInstance() };
    let (mut pending, mut quit) = (false, false);
    let mut timeout = None;
    while !quit {
        let mut has_input = false;
        let mut timed_out = false;
        a.poll_events(timeout, |event| {
            if matches!(event, PollEvent::Timeout) {
                timed_out = true
            }
            if let PollEvent::Main(ev) = event {
                match ev {
                    MainEvent::InitWindow { .. } => {
                        rt.init(&a);
                        platform::insets(&a, itx.clone(), true)
                    }
                    MainEvent::TerminateWindow { .. } => {
                        rt.gpu = None;
                        rt.grip = None;
                        rt.next_try = None;
                        rt.last = None
                    }
                    MainEvent::Resume { .. } => {
                        rt.active = true;
                        rt.menu.revision += 1;
                        rt.mix();
                        platform::insets(&a, itx.clone(), true)
                    }
                    MainEvent::GainedFocus => {
                        rt.focus = true;
                        rt.last = None;
                        rt.menu.revision += 1;
                        rt.mix();
                        platform::insets(&a, itx.clone(), true)
                    }
                    MainEvent::LostFocus => {
                        rt.focus = false;
                        rt.last = None;
                        rt.grip = None;
                        rt.mix()
                    }
                    MainEvent::Pause | MainEvent::Stop => {
                        rt.active = false;
                        rt.last = None;
                        rt.grip = None;
                        rt.mix();
                        let _ = rt.menu.p.save(&rt.dir);
                    }
                    MainEvent::InputAvailable => has_input = true,
                    MainEvent::WindowResized { .. }
                    | MainEvent::ContentRectChanged { .. }
                    | MainEvent::ConfigChanged { .. }
                    | MainEvent::InsetsChanged { .. } => {
                        rt.dpi = a.config().density().unwrap_or(160);
                        rt.menu.revision += 1;
                        platform::insets(&a, itx.clone(), false)
                    }
                    MainEvent::RedrawNeeded { .. } => {
                        rt.menu.revision += 1;
                    }
                    MainEvent::LowMemory => {
                        if rt.gpu.is_some() && !rt.active {
                            rt.init(&a)
                        }
                    }
                    MainEvent::Destroy => quit = true,
                    _ => {}
                }
            }
        });
        if quit {
            break;
        }
        let now = Instant::now();
        if rt.next_try.is_some_and(|t| t <= now) {
            rt.init(&a)
        }
        if let Some(v) = irx.try_iter().last() {
            if v != rt.edges {
                rt.edges = v;
                rt.menu.revision += 1
            }
        }
        for (t, r) in reply_rx.try_iter() {
            let fx = rt.menu.reply(t, r);
            rt.effects(&a, fx)
        }
        // An empty Android input queue is not a reason to poll it every frame.
        if has_input {
            rt.input(&a)
        }
        let fx = rt.menu.tick(now);
        rt.effects(&a, fx);
        let tick = VSYNC.with(|v| v.replace(false)) || (pending && timed_out);
        if tick {
            pending = false
        }
        let animated = rt.active
            && rt.focus
            && ((rt.menu.panel == "FirstPart" && matches!(rt.menu.dialog, Dialog::None))
                || rt.menu.capsule_end.is_some());
        // Request the following vsync BEFORE swapping; scheduling after a blocking
        // swap can skip a whole refresh on a busy driver.
        if animated && rt.gpu.is_some() && !pending && !choreo.is_null() {
            unsafe { AChoreographer_postFrameCallback(choreo, vblank, std::ptr::null_mut()) }
            pending = true
        }
        if rt.gpu.is_some()
            && (rt.drawn != rt.menu.revision || animated && (tick || choreo.is_null()))
        {
            if let Err(e) = rt.render(&a) {
                eprintln!("Renderer: {e}");
                rt.gpu = None;
                rt.next_try = Some(now + Duration::from_millis(500))
            }
        }
        timeout = [
            rt.next_try,
            rt.menu.notice.as_ref().map(|n| n.1),
            rt.menu.capsule_end,
        ]
        .into_iter()
        .flatten()
        .min()
        .map(|t| t.saturating_duration_since(Instant::now()) + Duration::from_millis(1));
        if animated && rt.gpu.is_some() && !choreo.is_null() {
            // Recover after a lost display callback (screen off/on or queue
            // replacement); ordinarily the next vsync wakes us well before this.
            timeout = Some(
                timeout
                    .unwrap_or(Duration::from_millis(150))
                    .min(Duration::from_millis(150)),
            );
        }
        if animated && choreo.is_null() {
            timeout = Some(Duration::from_millis(16));
        }
    }
    let _ = rt.sound.send(Audio::Stop);
    let _ = audio_thread.join();
}
