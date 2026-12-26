mod gpu;
mod house_vk;
mod platform;
mod preload;
mod renderer;
mod texture;
mod vulkan;
use crate::{
    board::{Reply, Request},
    controls::Phase,
    draw::{Layer, SceneDraw},
    idle::Idle,
    layout::Viewport,
    menu::{Dialog, Effect, Menu},
    pacing::{FrameCap, FrameMeter, Reading},
    paint::{self, Art, Display},
    profile::{MobileRenderer, Profile, ProfileWriter},
    touch::{Response, Touch},
    ui,
};
use android_activity::{
    input::{InputEvent, KeyAction, Keycode, MotionAction, MotionEvent},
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
    level_rx: Option<std::sync::mpsc::Receiver<Result<crate::house::Level, String>>>,
    art: Art,
    idle: Idle,
    gpu: Option<renderer::Renderer>,
    size_dirty: bool,
    redraw: bool,
    preload: Option<preload::Preload>,
    present_retry: Option<Instant>,
    meter: FrameMeter,
    hud: Option<Reading>,
    cap: FrameCap,
    requested_rate: Option<u32>,
    frame: Display,
    drawn: u64,
    edges: [f32; 4],
    dpi: u32,
    inset_tx: Sender<[f32; 4]>,
    last_size: (i32, i32),
    touch: Touch,
    trace_input: bool,
    down_received: Option<Instant>,
    report_scene: bool,
    active: bool,
    focus: bool,
    ready: bool,
    writer: ProfileWriter,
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
            music: m.p.on("Option_Music")
                && !matches!(m.panel, "House" | "HousePause" | "HouseLoading"),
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
                Effect::LoadHouse => {
                    if self.menu.game.is_some() {
                        self.menu.start_house()
                    } else if self.level_rx.is_none() {
                        let (tx, rx) = mpsc::channel();
                        self.level_rx = Some(rx);
                        let app = a.clone();
                        let wake = a.create_waker();
                        std::thread::spawn(move || {
                            let am = app.asset_manager();
                            let read = |name: &str| -> Result<Vec<u8>, String> {
                                am.open(
                                    &std::ffi::CString::new(format!("native/house/{name}"))
                                        .unwrap(),
                                )
                                .ok_or_else(|| format!("Missing PC scene asset {name}"))?
                                .buffer()
                                .map(|v| v.to_vec())
                                .map_err(|e| e.to_string())
                            };
                            let r = (|| {
                                crate::house::Level::load(
                                    &read("level.json")?,
                                    read("vertices.bin")?,
                                    read("indices.bin")?,
                                    &read("collision.bin")?,
                                )
                            })();
                            let _ = tx.send(r);
                            wake.wake()
                        });
                    }
                }
                Effect::Save => self.writer.save(&self.menu.p),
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
        // Menu navigation (including Android Back) invalidates any old slider track.
        self.touch.cancel();
        let fx = self.menu.activate(act);
        self.effects(a, fx)
    }
    // Return false in the editor for an uncaptured primary pointer: tools and
    // size/opacity sliders go through the same on-DOWN/drag route as the menu.
    fn hud_event(&mut self, m: &MotionEvent<'_>) -> bool {
        if self.menu.panel == "House" && self.menu.game.as_ref().is_some_and(|g| g.run.terminal()) {
            return false;
        }
        let testing = match self.menu.panel {
            "ControlTest" | "House" => true,
            "ControlsEditor" => false,
            _ => return false,
        };
        let (w, h) = self.last_size;
        if w <= 0 || h <= 0 {
            return false;
        }
        let v = Viewport::phone(w as f32, h as f32, self.edges, self.dpi);
        let action = m.action();
        if action == MotionAction::Move {
            // MOVE carries *all* contacts, not just pointer 0 or the action index.
            let mut handled = false;
            for i in 0..m.pointer_count() {
                let p = m.pointer_at_index(i);
                handled |= self
                    .menu
                    .hud_contact(v, Phase::Move, p.pointer_id(), p.x(), p.y());
            }
            return testing || handled;
        }
        let phase = match action {
            MotionAction::Down => Phase::Down,
            MotionAction::PointerDown if testing => Phase::Down,
            MotionAction::Up | MotionAction::PointerUp => Phase::Up,
            _ => return false,
        };
        let i = m.pointer_index();
        if i >= m.pointer_count() {
            return false;
        }
        let p = m.pointer_at_index(i);
        self.menu
            .hud_contact(v, phase, p.pointer_id(), p.x(), p.y())
    }
    fn input(&mut self, a: &AndroidApp) {
        if let Ok(mut iter) = a.input_events_iter() {
            while iter.next(|e| match e {
                InputEvent::MotionEvent(m) => {
                    let action = m.action();
                    if action == MotionAction::Cancel {
                        self.touch.cancel();
                        self.menu.cancel_contacts();
                        if matches!(self.menu.panel, "ControlTest" | "House") {
                            self.menu.revision += 1
                        }
                        return InputStatus::Handled;
                    }
                    if self.hud_event(m) {
                        return InputStatus::Handled;
                    }
                    let ix = if action == MotionAction::Move {
                        let Some(id) = self.touch.dragging() else {
                            return InputStatus::Handled;
                        };
                        let Some(ix) = (0..m.pointer_count())
                            .find(|&i| m.pointer_at_index(i).pointer_id() == id)
                        else {
                            return InputStatus::Handled;
                        };
                        ix
                    } else {
                        m.pointer_index()
                    };
                    if ix >= m.pointer_count() {
                        return InputStatus::Unhandled;
                    }
                    let p = m.pointer_at_index(ix);
                    let (x, y, id) = (p.x(), p.y(), p.pointer_id());
                    let response = match action {
                        MotionAction::Down => {
                            let received = self.trace_input.then(Instant::now);
                            if self.drawn != self.menu.revision && self.last_size.0 > 0 {
                                let v = Viewport::phone(
                                    self.last_size.0 as f32,
                                    self.last_size.1 as f32,
                                    self.edges,
                                    self.dpi,
                                );
                                self.frame = ui::build(&self.menu, &self.art, v);
                            }
                            let h = self.frame.hit(x, y);
                            if self.trace_input {
                                eprintln!("LegacyPointer down {x:.0},{y:.0} hit={}", h.is_some())
                            }
                            if h.is_some_and(|h| h.track.is_none()) {
                                self.down_received = received;
                            }
                            self.touch.down(id, x, h)
                        }
                        MotionAction::Move => self.touch.motion(id, x, false),
                        MotionAction::PointerUp | MotionAction::Up => {
                            self.touch.motion(id, x, true)
                        }
                        _ => None,
                    };
                    match response {
                        Some(Response::Activate(act)) => self.activate(a, &act),
                        Some(Response::Slide(k, f, commit)) => {
                            self.menu.slide(&k, f);
                            if k == "VolumeSlider" {
                                self.mix()
                            }
                            if commit && !matches!(k.as_str(), "hudSize" | "hudOpacity") {
                                self.effects(a, vec![Effect::Save, Effect::Click("ButtonClick")])
                            }
                        }
                        None => {}
                    }
                    InputStatus::Handled
                }
                InputEvent::KeyEvent(k)
                    if matches!(k.key_code(), Keycode::Back | Keycode::Escape) =>
                {
                    if k.action() == KeyAction::Down && k.repeat_count() == 0 {
                        self.activate(a, "back")
                    }
                    InputStatus::Handled
                }
                _ => InputStatus::Unhandled,
            }) {}
        }
    }
    fn init(&mut self, a: &AndroidApp) {
        self.preload = None;
        self.gpu = None;
        self.drawn = 0;
        self.last = None;
        self.meter.reset();
        self.hud = None;
        self.touch.cancel();
        self.menu.cancel_contacts();
        self.size_dirty = true;
        self.present_retry = None;
        self.perf = Some((Instant::now(), 0));
        self.next_try = None;
        if let Some(window) = a.native_window() {
            let driver = self.menu.p.renderer();
            let opened = renderer::Renderer::open(window.clone(), driver).or_else(|err| {
                if driver == MobileRenderer::Gl {
                    return Err(err);
                }
                eprintln!("Vulkan unavailable: {err}");
                self.use_gl();
                renderer::Renderer::open(window, MobileRenderer::Gl)
            });
            match opened {
                Ok(g) => {
                    eprintln!("LegacyRenderer active={}", g.kind().name());
                    self.gpu = Some(g)
                }
                Err(e) => {
                    eprintln!("Renderer init: {e}");
                    self.next_try = Some(Instant::now() + Duration::from_millis(500))
                }
            }
        }
    }
    fn use_gl(&mut self) {
        self.menu.p.set("mobileRenderer", 0.);
        self.menu.draft.set("mobileRenderer", 0.);
        self.writer.save(&self.menu.p);
        self.menu.say("Vulkan unavailable. Using OpenGL ES.");
        self.menu.revision += 1;
    }
    fn animated(&self) -> bool {
        self.focus
            && self.active
            && ((self.menu.panel == "FirstPart" && matches!(self.menu.dialog, Dialog::None))
                || self.menu.panel == "House"
                    && self.menu.game.as_ref().is_some_and(|g| !g.run.terminal())
                || self.menu.capsule_end.is_some())
    }
    fn render(&mut self, a: &AndroidApp) -> Result<(), String> {
        let animated = self.animated();
        let Some(g) = &mut self.gpu else {
            return Ok(());
        };
        self.redraw = false;
        let (w, h) = if self.size_dirty {
            self.size_dirty = false;
            g.size()
        } else {
            self.last_size
        };
        if self.last_size != (w, h) {
            self.last_size = (w, h);
            self.touch.cancel();
            self.menu.cancel_contacts();
            self.hud = None;
            self.menu.revision += 1;
            platform::insets(a, self.inset_tx.clone(), false)
        }
        let v = Viewport::phone(w as f32, h as f32, self.edges, self.dpi);
        let now = Instant::now();
        if self.menu.panel == "House" && self.focus && self.active {
            if let Some(game) = &mut self.menu.game {
                let dt = game
                    .last
                    .replace(now)
                    .map(|t| now.duration_since(t).as_secs_f32().min(0.15))
                    .unwrap_or(0.);
                let before = (game.target, game.seconds as u32, game.run.revision);
                let n = (dt * 60.).ceil().max(1.) as u32;
                for _ in 0..n {
                    game.step(dt / n as f32, self.menu.hud_input.movement)
                }
                if let Some(sound) = game.run.sound.take() {
                    let _ = self.sound.send(Audio::Play(sound));
                }
                if game.run.revision != before.2
                    || game.target != before.0
                    || game.timer && game.seconds as u32 != before.1
                {
                    self.menu.revision += 1
                }
            }
        }
        let changed = self.drawn != self.menu.revision;
        if changed {
            self.frame = ui::build(&self.menu, &self.art, v);
            g.upload(a, Layer::Menu, &self.frame)?;
            self.drawn = self.menu.revision;
            self.report_scene = true;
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
        let reading = self.meter.reading(animated);
        if self.hud != Some(reading) {
            g.upload(a, Layer::Meter, &paint::fps_bar(v, reading))?;
            self.hud = Some(reading)
        }
        let drawing = SceneDraw {
            view: v,
            camera: self.menu.camera(),
            idle: &self.idle,
            seconds: self.seconds,
            capsule: progress.and_then(|t| self.art.coin(v, t)),
            contrast,
            blur: self.menu.p.on("postProcessing")
                && self.menu.p.on("pauseBlur")
                && !matches!(self.menu.dialog, Dialog::None),
        };
        let game = if matches!(self.menu.panel, "House" | "HousePause") {
            self.menu
                .game
                .as_ref()
                .map(|game| (game, 60. + 5. * self.menu.p.val("FOVSlider")))
        } else {
            None
        };
        if !g.draw(a, &drawing, game)? {
            self.size_dirty = true;
            self.present_retry = Some(Instant::now() + Duration::from_millis(16));
            return Ok(());
        }
        let presented = Instant::now();
        if self.active && self.focus && (changed || self.preload.is_none()) {
            let pre = self
                .preload
                .get_or_insert_with(|| preload::Preload::new(a, g.kind()));
            pre.plan(g, self.menu.panel);
        }
        let api = g.kind().name();
        self.present_retry = None;
        if animated {
            self.meter.presented(presented)
        } else {
            self.meter.reset()
        }
        if !self.ready {
            self.ready = true;
            eprintln!(
                "LegacyFirstFrame ms={}",
                presented.duration_since(self.start).as_millis()
            );
            self.mix()
        }
        if self.report_scene
            && (self.trace_input || !matches!(self.menu.panel, "ControlTest" | "ControlsEditor"))
        {
            self.report_scene = false;
            eprintln!(
                "LegacyScene {} | surface={w}x{h} cutout={:?} footer_lift={} lang={} flags={} api={} diff={} preset={}",
                self.menu.name(),
                self.edges,
                v.footer_lift,
                self.menu.p.lang,
                self.menu.flags,api,self.menu.p.val("DiffSlider") as i32,self.menu.p.val("PresetSlider") as i32
            )
        }
        if self.trace_input
            && self.menu.panel == "House"
            && (changed || self.menu.hud_input.movement != [0.; 2])
        {
            if let Some(g) = &self.menu.game {
                eprintln!("LegacyLevel feet={:.3},{:.3},{:.3} yaw={:.4} pitch={:.4} crouch={} held={} target={} draws={} api={api} phase={:?} day={} granny={:.2},{:.2},{:.2} hand_id={} focus_id={} locks={} moving={} clock={:.3} loaded={}",g.feet[0],g.feet[1],g.feet[2],g.yaw,g.pitch,g.crouched,g.held.unwrap_or(0),g.target.unwrap_or(0),g.level.stage.batches.len(),g.run.phase,g.run.day,g.run.agent[0],g.run.agent[1],g.run.agent[2],g.held.and_then(|i|g.level.stage.props[i].item_id).unwrap_or(0),g.target.and_then(|i|g.level.stage.props[i].item_id).unwrap_or(0),g.run.locks,self.menu.hud_input.movement!=[0.;2],g.seconds,g.charged())
            }
        }
        if self.trace_input && self.menu.panel == "ControlsEditor" && changed {
            let b = self.menu.editor.selected;
            let slot = self.menu.editor.layout.slot(b);
            eprintln!(
                "LegacyLayout selected={} x={:.3} y={:.3} size={} opacity={}",
                b.key(),
                slot.pos[0],
                slot.pos[1],
                (slot.size * 100.).round() as i32,
                (slot.opacity * 100.).round() as i32
            );
        }
        if self.trace_input && self.menu.panel == "ControlTest" && changed {
            eprintln!(
                "LegacyControl input={} walking={} using={} aim={:.3},{:.3} stick={:.2},{:.2}",
                self.menu.test_feedback.unwrap_or("None"),
                self.menu.hud_input.held(crate::controls::Button::Move),
                self.menu.hud_input.held(crate::controls::Button::Use),
                self.menu.aim[0],
                self.menu.aim[1],
                self.menu.hud_input.movement[0],
                self.menu.hud_input.movement[1]
            );
        }
        if let Some(start) = self.down_received.take() {
            eprintln!(
                "LegacyInputFrame scene={} us={} api={}",
                self.menu.name(),
                presented.duration_since(start).as_micros(),
                api
            );
        }
        if hall && self.active && self.focus {
            if let Some((t, n)) = &mut self.perf {
                *n += 1;
                if *n == 121 {
                    eprintln!(
                        "LegacyIdle intervals=120 elapsed_ms={}",
                        presented.duration_since(*t).as_millis()
                    );
                    self.perf = None
                } else if *n == 1 {
                    *t = presented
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
        level_rx: None,
        art: Art::load(),
        idle: Idle::load(),
        gpu: None,
        size_dirty: true,
        redraw: false,
        preload: None,
        present_retry: None,
        meter: Default::default(),
        hud: None,
        cap: Default::default(),
        requested_rate: None,
        frame: Display::default(),
        drawn: 0,
        edges: [0.; 4],
        dpi: a.config().density().unwrap_or(160),
        inset_tx: itx.clone(),
        last_size: (0, 0),
        touch: Default::default(),
        trace_input: platform::trace_touches(),
        down_received: None,
        report_scene: false,
        active: false,
        focus: false,
        ready: false,
        writer: ProfileWriter::new(dir),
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
                        rt.preload = None;
                        rt.gpu = None;
                        rt.present_retry = None;
                        rt.touch.cancel();
                        rt.menu.cancel_contacts();
                        rt.meter.reset();
                        rt.down_received = None;
                        rt.next_try = None;
                        rt.last = None
                    }
                    MainEvent::Resume { .. } => {
                        rt.active = true;
                        rt.requested_rate = None;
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
                        rt.touch.cancel();
                        rt.menu.cancel_contacts();
                        rt.meter.reset();
                        rt.down_received = None;
                        rt.mix()
                    }
                    MainEvent::Pause | MainEvent::Stop => {
                        rt.active = false;
                        rt.last = None;
                        rt.touch.cancel();
                        rt.menu.cancel_contacts();
                        rt.meter.reset();
                        rt.down_received = None;
                        rt.mix();
                        rt.writer.save(&rt.menu.p);
                    }
                    MainEvent::InputAvailable => has_input = true,
                    MainEvent::WindowResized { .. }
                    | MainEvent::ContentRectChanged { .. }
                    | MainEvent::ConfigChanged { .. }
                    | MainEvent::InsetsChanged { .. } => {
                        rt.redraw = true;
                        rt.size_dirty = true;
                        let dpi = a.config().density().unwrap_or(160);
                        if dpi != rt.dpi {
                            rt.touch.cancel();
                            rt.menu.cancel_contacts();
                            rt.dpi = dpi;
                            rt.hud = None;
                            rt.menu.revision += 1;
                        }
                        platform::insets(&a, itx.clone(), false)
                    }
                    MainEvent::RedrawNeeded { .. } => {
                        rt.redraw = true;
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
                rt.touch.cancel();
                rt.menu.cancel_contacts();
                rt.edges = v;
                rt.hud = None;
                rt.menu.revision += 1
            }
        }
        for (t, r) in reply_rx.try_iter() {
            let fx = rt.menu.reply(t, r);
            rt.effects(&a, fx)
        }
        // An empty Android input queue is not a reason to poll it every frame.
        if let Some(result) = rt.level_rx.as_ref().and_then(|rx| rx.try_recv().ok()) {
            rt.level_rx = None;
            match result {
                Ok(level) => {
                    rt.menu.game = Some(crate::house::Game::new(level));
                    if rt.menu.panel == "HouseLoading" {
                        rt.menu.start_house();
                        rt.mix()
                    }
                }
                Err(error) => {
                    eprintln!("Level load: {error}");
                    if rt.menu.panel == "HouseLoading" {
                        rt.menu.go("LoadItUpPart");
                        rt.menu.dialog =
                            Dialog::Message("Level unavailable".into(), error, String::new());
                        rt.menu.revision += 1
                    }
                }
            }
        }
        if has_input {
            rt.input(&a)
        }
        let fx = rt.menu.tick(now);
        rt.effects(&a, fx);
        let tick = VSYNC.with(|v| v.replace(false)) || (pending && timed_out);
        if tick {
            pending = false
        }
        let hz = rt.menu.p.val("fps") as u32;
        if rt.active && rt.requested_rate != Some(hz) {
            rt.requested_rate = Some(hz);
            platform::request_rate(&a, hz)
        }
        if rt
            .gpu
            .as_ref()
            .is_some_and(|g| g.kind() != rt.menu.p.renderer())
        {
            rt.init(&a)
        }
        let animated = rt.animated();
        // Request the following vsync BEFORE swapping; scheduling after a blocking
        // swap can skip a whole refresh on a busy driver.
        if animated && rt.gpu.is_some() && !pending && !choreo.is_null() {
            unsafe { AChoreographer_postFrameCallback(choreo, vblank, std::ptr::null_mut()) }
            pending = true
        }
        if rt.gpu.is_some()
            && (rt.redraw
                || rt.drawn != rt.menu.revision
                || rt.present_retry.is_some_and(|t| t <= now)
                || (animated && (tick || choreo.is_null()) && rt.cap.due(now, hz)))
        {
            if let Err(e) = rt.render(&a) {
                eprintln!("Renderer: {e}");
                if rt
                    .gpu
                    .as_ref()
                    .is_some_and(|g| g.kind() == MobileRenderer::Vulkan)
                {
                    rt.use_gl()
                }
                rt.preload = None;
                rt.present_retry = None;
                rt.gpu = None;
                rt.next_try = Some(now + Duration::from_millis(500))
            }
        }
        if rt.active && rt.focus {
            if let (Some(pre), Some(g)) = (&rt.preload, &mut rt.gpu) {
                pre.accept_one(g)
            }
        }
        timeout = [
            rt.next_try,
            rt.present_retry,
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
