//! Mobile HUD geometry and input are independent of the renderer and of any
//! level/physics code. Preview, hit testing and editing share the same layout.
use crate::layout::{Rect, Viewport};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Button {
    Move,
    Interact,
    Secondary,
    Use,
    Drop,
    Crouch,
    Timer,
    Info,
    Skip,
    Pause,
}
impl Button {
    pub const ALL: [Self; 10] = [
        Self::Move,
        Self::Interact,
        Self::Secondary,
        Self::Use,
        Self::Drop,
        Self::Crouch,
        Self::Timer,
        Self::Info,
        Self::Skip,
        Self::Pause,
    ];
    pub fn key(self) -> &'static str {
        match self {
            Self::Move => "move",
            Self::Interact => "interact",
            Self::Secondary => "secondary",
            Self::Use => "use",
            Self::Drop => "drop",
            Self::Crouch => "crouch",
            Self::Timer => "timer",
            Self::Info => "info",
            Self::Skip => "skip",
            Self::Pause => "pause",
        }
    }
    pub fn house_visible(self) -> bool {
        !matches!(self, Self::Use | Self::Secondary | Self::Skip)
    }
    pub fn label(self) -> &'static str {
        match self {
            Self::Move => "Move",
            Self::Interact => "Interact",
            Self::Secondary => "Secondary",
            Self::Use => "Use item",
            Self::Drop => "Drop",
            Self::Crouch => "Crouch",
            Self::Timer => "Timer",
            Self::Info => "Game info",
            Self::Skip => "Skip intro",
            Self::Pause => "Pause",
        }
    }
    fn home(self) -> Slot {
        let pos = match self {
            Self::Move => [0.055, 0.93],
            Self::Interact => [0.965, 0.63],
            Self::Secondary => [0.805, 0.52],
            Self::Use => [0.965, 0.34],
            Self::Drop => [0.805, 0.92],
            Self::Crouch => [0.965, 0.98],
            Self::Timer => [1., 0.],
            Self::Info => [0.918, 0.],
            Self::Skip => [0.836, 0.],
            Self::Pause => [0., 0.],
        };
        Slot {
            pos,
            size: 1.,
            opacity: 0.78,
        }
    }
    fn side(self) -> f32 {
        match self {
            Self::Move => 292.,
            Self::Pause | Self::Timer | Self::Info | Self::Skip => 108.,
            _ => 152.,
        }
    }
}
const MIN_SIZE: f32 = 0.65;
const MAX_SIZE: f32 = 1.65;
fn finite(v: f32, default: f32, lo: f32, hi: f32) -> f32 {
    if v.is_finite() {
        v.clamp(lo, hi)
    } else {
        default
    }
}
#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
pub struct Slot {
    // Fraction of the button's available travel (not device pixels).
    pub pos: [f32; 2],
    pub size: f32,
    pub opacity: f32,
}
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
#[serde(transparent)]
pub struct HudLayout(BTreeMap<String, Slot>);
impl HudLayout {
    pub fn slot(&self, b: Button) -> Slot {
        let home = b.home();
        let mut s = self.0.get(b.key()).copied().unwrap_or(home);
        for i in 0..2 {
            s.pos[i] = finite(s.pos[i], home.pos[i], 0., 1.)
        }
        if b == Button::Pause {
            s.pos = [0.; 2]
        }
        s.size = finite(s.size, home.size, MIN_SIZE, MAX_SIZE);
        s.opacity = finite(
            s.opacity,
            home.opacity,
            if b == Button::Pause { 0.4 } else { 0.1 },
            1.,
        );
        s
    }
    fn put(&mut self, b: Button, s: Slot) {
        if let Some(slot) = self.0.get_mut(b.key()) {
            *slot = s;
        } else {
            self.0.insert(b.key().into(), s);
        }
    }
    pub fn size_fraction(&self, b: Button) -> f32 {
        (self.slot(b).size - MIN_SIZE) / (MAX_SIZE - MIN_SIZE)
    }
    pub fn opacity_fraction(&self, b: Button) -> f32 {
        let min = if b == Button::Pause { 0.4 } else { 0.1 };
        (self.slot(b).opacity - min) / (1. - min)
    }
    pub fn adjust(&mut self, b: Button, size: bool, f: f32) {
        if !f.is_finite() {
            return;
        }
        let f = f.clamp(0., 1.);
        let mut s = self.slot(b);
        if size {
            s.size = ((MIN_SIZE + f * (MAX_SIZE - MIN_SIZE)) * 100.).round() / 100.
        } else {
            let min = if b == Button::Pause { 0.4 } else { 0.1 };
            s.opacity = ((min + f * (1. - min)) * 100.).round() / 100.
        }
        self.put(b, s);
    }
}
#[derive(Clone, Copy)]
pub struct Board {
    pub rect: Rect,
    pub unit: f32,
}
impl Board {
    pub fn live(v: Viewport) -> Self {
        let p = 24. * v.scale;
        let bottom = p.max(v.footer_lift + 14. * v.scale);
        Self {
            rect: Rect(
                v.safe.0 + p,
                v.safe.1 + p,
                (v.safe.2 - 2. * p).max(1.),
                (v.safe.3 - p - bottom).max(1.),
            ),
            unit: v.scale,
        }
    }
    /// A scaled copy of the *same* safe playfield, not another layout with its own anchors.
    pub fn fit(self, inside: Rect) -> Self {
        let k = (inside.2 / self.rect.2).min(inside.3 / self.rect.3);
        let (w, h) = (self.rect.2 * k, self.rect.3 * k);
        Self {
            rect: Rect(inside.cx() - w / 2., inside.cy() - h / 2., w, h),
            unit: self.unit * k,
        }
    }
    fn size(self, b: Button, s: Slot) -> f32 {
        (b.side() * s.size * self.unit)
            .min(self.rect.2)
            .min(self.rect.3)
    }
    pub fn button(self, layout: &HudLayout, b: Button) -> Rect {
        let s = layout.slot(b);
        let side = self.size(b, s);
        let a = self.rect;
        let mut r = Rect(
            a.0 + (a.2 - side) * s.pos[0],
            a.1 + (a.3 - side) * s.pos[1],
            side,
            side,
        );
        if b != Button::Pause {
            let edge = self.size(Button::Pause, layout.slot(Button::Pause)) + 6. * self.unit;
            if r.0 < a.0 + edge && r.1 < a.1 + edge {
                if r.0 - a.0 > r.1 - a.1 {
                    r.0 = (a.0 + edge).min(a.0 + a.2 - side)
                } else {
                    r.1 = (a.1 + edge).min(a.1 + a.3 - side)
                }
            }
        }
        r
    }
    fn place(self, layout: &mut HudLayout, b: Button, left: f32, top: f32) {
        if b == Button::Pause || !left.is_finite() || !top.is_finite() {
            return;
        }
        let mut s = layout.slot(b);
        let side = self.size(b, s);
        let a = self.rect;
        s.pos = [
            ((left - a.0) / (a.2 - side).max(1.)).clamp(0., 1.),
            ((top - a.1) / (a.3 - side).max(1.)).clamp(0., 1.),
        ];
        layout.put(b, s)
    }
    pub fn hit(self, l: &HudLayout, x: f32, y: f32) -> Option<Button> {
        Button::ALL
            .into_iter()
            .rev()
            .find(|&b| self.button(l, b).contains(x, y))
    }
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Phase {
    Down,
    Move,
    Up,
}
#[derive(Clone, Copy)]
struct Grab {
    id: i32,
    offset: [f32; 2],
}
pub struct Editor {
    pub layout: HudLayout,
    pub selected: Button,
    grab: Option<Grab>,
}
impl Editor {
    pub fn open(saved: &HudLayout) -> Self {
        Self {
            layout: saved.clone(),
            selected: Button::Move,
            grab: None,
        }
    }
    pub fn cancel_contact(&mut self) {
        self.grab = None
    }
    pub fn cycle(&mut self, delta: i32) {
        self.cancel_contact();
        let i = Button::ALL
            .iter()
            .position(|&b| b == self.selected)
            .unwrap();
        self.selected =
            Button::ALL[(i as i32 + delta).rem_euclid(Button::ALL.len() as i32) as usize]
    }
    pub fn contact(&mut self, board: Board, phase: Phase, id: i32, x: f32, y: f32) -> bool {
        match phase {
            Phase::Down => {
                if self.grab.is_some() {
                    return false;
                }
                let b = if board.button(&self.layout, self.selected).contains(x, y) {
                    self.selected
                } else if let Some(b) = board.hit(&self.layout, x, y) {
                    b
                } else {
                    return false;
                };
                self.selected = b;
                let r = board.button(&self.layout, b);
                self.grab = Some(Grab {
                    id,
                    offset: [x - r.0, y - r.1],
                });
                true
            }
            Phase::Move | Phase::Up => {
                let Some(g) = self.grab.filter(|g| g.id == id) else {
                    return false;
                };
                board.place(
                    &mut self.layout,
                    self.selected,
                    x - g.offset[0],
                    y - g.offset[1],
                );
                if phase == Phase::Up {
                    self.grab = None
                }
                true
            }
        }
    }
}
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Command {
    Pause,
    Button(Button, bool),
    Move([f32; 2]),
    Look([f32; 2]),
}
#[derive(Clone, Copy)]
enum Owner {
    Button(Button),
    Look([f32; 2]),
}
#[derive(Default)]
pub struct HudInput {
    pub in_house: bool,
    owners: BTreeMap<i32, Owner>,
    pub movement: [f32; 2],
}
impl HudInput {
    pub fn clear(&mut self) {
        self.owners.clear();
        self.movement = [0.; 2]
    }
    pub fn held(&self, b: Button) -> bool {
        self.owners
            .values()
            .any(|o| matches!(o,Owner::Button(c) if *c==b))
    }
    /// One owner per button/axis. Move, look and action contacts can coexist.
    pub fn contact(
        &mut self,
        layout: &HudLayout,
        board: Board,
        phase: Phase,
        id: i32,
        x: f32,
        y: f32,
    ) -> Option<Command> {
        if !x.is_finite() || !y.is_finite() {
            return None;
        }
        if phase == Phase::Down {
            if self.owners.contains_key(&id) {
                return None;
            }
            if let Some(b) = Button::ALL.into_iter().rev().find(|&b| {
                (!self.in_house || b.house_visible()) && board.button(layout, b).contains(x, y)
            }) {
                if b == Button::Pause {
                    self.clear();
                    return Some(Command::Pause);
                }
                if self.held(b) {
                    return None;
                }
                self.owners.insert(id, Owner::Button(b));
                if b != Button::Move {
                    return Some(Command::Button(b, true));
                }
            } else if board.rect.contains(x, y)
                && !self.owners.values().any(|o| matches!(o, Owner::Look(_)))
            {
                self.owners.insert(id, Owner::Look([x, y]));
                return Some(Command::Look([0.; 2]));
            } else {
                return None;
            }
        }
        let owner = if phase == Phase::Up {
            self.owners.remove(&id)?
        } else {
            *self.owners.get(&id)?
        };
        match owner {
            Owner::Button(Button::Move) => {
                let r = board.button(layout, Button::Move);
                let ax = (x - r.cx()) / (r.2 * 0.36);
                let ay = (r.cy() - y) / (r.3 * 0.36);
                let len = ax.hypot(ay).max(1.);
                self.movement = if phase == Phase::Up {
                    [0.; 2]
                } else {
                    [ax / len, ay / len]
                };
                Some(Command::Move(self.movement))
            }
            Owner::Button(b) => {
                if phase == Phase::Up {
                    Some(Command::Button(b, false))
                } else {
                    None
                }
            }
            Owner::Look(prev) => {
                if phase != Phase::Up {
                    self.owners.insert(id, Owner::Look([x, y]));
                }
                Some(Command::Look([
                    (x - prev[0]) / board.rect.3,
                    (y - prev[1]) / board.rect.3,
                ]))
            }
        }
    }
}
