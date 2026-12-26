//! PC units for authored art, screen units for presentation AND hit testing. The
//! camera covers the physical surface; only interactive controls observe cutouts.
#[derive(Debug, Clone, Copy, PartialEq, Default)]
pub struct Rect(pub f32, pub f32, pub f32, pub f32);
impl From<[f32; 4]> for Rect {
    fn from([x, y, w, h]: [f32; 4]) -> Self {
        Self(x, y, w, h)
    }
}
impl Rect {
    pub fn cx(self) -> f32 {
        self.0 + self.2 * 0.5
    }
    pub fn cy(self) -> f32 {
        self.1 + self.3 * 0.5
    }
    pub fn contains(self, x: f32, y: f32) -> bool {
        x >= self.0 && x <= self.0 + self.2 && y >= self.1 && y <= self.1 + self.3
    }
    pub fn grow(self, dx: f32, dy: f32) -> Self {
        Self(self.0 - dx, self.1 - dy, self.2 + 2. * dx, self.3 + 2. * dy)
    }
}
#[derive(Debug, Clone, Copy)]
pub struct Viewport {
    pub w: f32,
    pub h: f32,
    pub safe: Rect,
    pub scale: f32,
    /// Additional lift for bottom-anchored controls only; never crops the camera.
    pub footer_lift: f32,
}
impl Viewport {
    pub fn new(w: f32, h: f32, [l, t, r, b]: [f32; 4]) -> Self {
        let safe = Rect(l, t, (w - l - r).max(1.), (h - t - b).max(1.));
        Self {
            w,
            h,
            safe,
            scale: (safe.2 / 1920.).min(safe.3 / 1080.),
            footer_lift: 0.,
        }
    }
    pub fn phone(w: f32, h: f32, edges: [f32; 4], dpi: u32) -> Self {
        let mut v = Self::new(w, h, edges);
        // A hidden Home handle does not mean the launcher has relinquished its
        // swipe-up band. Leave one 48dp touch target below the language picker.
        // Count the PC footer's own 32-unit margin and the cutout only once.
        let gutter = (48. * dpi as f32 / 160.).min(v.safe.3 / 8.);
        v.footer_lift = (gutter - edges[3] - 32. * v.scale).max(0.);
        v
    }
    pub fn map(&self, r: Rect, a: [f32; 2]) -> Rect {
        let s = self.scale;
        Rect(
            self.safe.0 + r.0 * s + (self.safe.2 - 1920. * s) * a[0],
            self.safe.1 + r.1 * s + (self.safe.3 - 1080. * s) * a[1]
                - if a[1] == 1. { self.footer_lift } else { 0. },
            r.2 * s,
            r.3 * s,
        )
    }
    pub fn cover(&self, w: f32, h: f32) -> Rect {
        let s = (self.w / w).max(self.h / h);
        Rect((self.w - w * s) * 0.5, (self.h - h * s) * 0.5, w * s, h * s)
    }
}
