//! Scene clock in seconds, never in draw calls. Advance only while the hallway
//! is visible. Smoothly turn at the two endpoints instead of jumping at a cut.
use crate::{
    layout::{Rect, Viewport},
    paint::{Quad, WHITE},
};
use serde::Deserialize;
#[derive(Deserialize)]
pub struct Idle {
    pub frames: usize,
    pub rate: f32,
    pub cols: usize,
    pub per_page: usize,
    pub crop: [usize; 4],
    pub tile: [usize; 2],
    pub plate: [usize; 2],
}
impl Idle {
    pub fn load() -> Self {
        serde_json::from_str(include_str!(
            "../../app/src/main/assets/native/idle/idle.json"
        ))
        .unwrap()
    }
    pub fn phase(&self, t: f64) -> f32 {
        let end = (self.frames - 1) as f64;
        let t = (t * self.rate as f64).rem_euclid(2. * end);
        let p = t.min(2. * end - t);
        let edge = 8.;
        let ease = |s: f64| s * s * (2. - s / edge) / edge;
        if p < edge {
            ease(p) as f32
        } else if p > end - edge {
            (end - ease(end - p)) as f32
        } else {
            p as f32
        }
    }
    pub fn sample(&self, view: Viewport, frame: usize, alpha: f32) -> Quad {
        let [l, t, r, b] = self.crop;
        let (ww, hh) = ((r - l) as f32, (b - t) as f32);
        let bg = view.cover(self.plate[0] as f32, self.plate[1] as f32);
        let k = bg.2 / self.plate[0] as f32;
        let page = frame / self.per_page;
        let local = frame % self.per_page;
        let [tw, th] = self.tile;
        let w = (self.cols * tw) as f32;
        let h = ((self.frames - page * self.per_page)
            .min(self.per_page)
            .div_ceil(self.cols)
            * th) as f32;
        let x = (local % self.cols * tw + 2) as f32;
        let y = (local / self.cols * th + 2) as f32;
        let mut c = WHITE;
        c[3] = alpha;
        Quad::new(
            &format!("pose-{page}"),
            Rect(bg.0 + l as f32 * k, bg.1 + t as f32 * k, ww * k, hh * k),
            [x / w, y / h, (x + ww) / w, (y + hh) / h],
            c,
            0.,
        )
    }
}
