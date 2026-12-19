//! Texture atlas, glyph layout and draw list shared by real rendering and tests.
//! Only rebuild the UI mesh after input/layout changes, never once per idle pose.
use crate::layout::{Rect, Viewport};
use serde::{Deserialize, Serialize};
use std::collections::HashMap;
#[derive(Deserialize)]
struct Sheet {
    pages: HashMap<String, [u32; 2]>,
    sprites: HashMap<String, (String, f32, f32, f32, f32)>,
}
#[derive(Deserialize)]
struct Face {
    em: f32,
    glyphs: HashMap<char, (String, f32, f32, f32, f32, f32, f32, f32)>,
}
pub struct Art {
    atlas: Sheet,
    faces: HashMap<String, Face>,
}
impl Art {
    pub fn load() -> Self {
        Self {
            atlas: serde_json::from_str(include_str!("../data/atlas.json")).unwrap(),
            faces: serde_json::from_str(include_str!("../data/fonts.json")).unwrap(),
        }
    }
    fn glyph(&self, font: &str, c: char) -> (&Face, &(String, f32, f32, f32, f32, f32, f32, f32)) {
        let face = &self.faces[if c as u32 >= 0x3000 { "cjk" } else { font }];
        if let Some(g) = face.glyphs.get(&c) {
            (face, g)
        } else {
            let f = &self.faces["regular"];
            (f, f.glyphs.get(&c).unwrap_or(&f.glyphs[&'?']))
        }
    }
    /// Toss the actual PC coin rather than painting a generic effect over the machine.
    pub fn coin(&self, v: Viewport, t: f32) -> Option<Quad> {
        let (page, x, y, w, h) = self.atlas.sprites.get("GrannyCoin")?;
        let r = v.map(
            Rect(
                940.,
                285. + 410. * t * t,
                48. * (7. * t).cos().abs().max(0.18),
                48.,
            ),
            [0.5; 2],
        );
        Some(Quad::new(
            page,
            r,
            self.uv(page, *x, *y, *w, *h),
            WHITE,
            t * 110.,
        ))
    }
    fn uv(&self, page: &str, x: f32, y: f32, w: f32, h: f32) -> [f32; 4] {
        let [sw, sh] = self.atlas.pages[page];
        [
            x / sw as f32,
            y / sh as f32,
            (x + w) / sw as f32,
            (y + h) / sh as f32,
        ]
    }
}
/// A separate, non-interactive layer: updating digits does not touch menu geometry.
pub fn fps_bar(art: &Art, view: Viewport, reading: crate::pacing::Reading) -> Display {
    use crate::pacing::Reading::*;
    // Unlike the language button, this readout can live below the gesture gutter.
    let mut d = Paint::new(
        art,
        Viewport {
            footer_lift: 0.,
            ..view
        },
    );
    d.anchor = [0., 1.];
    let label = match reading {
        Idle => "FPS idle".into(),
        Sampling => "-- FPS".into(),
        Fps(f) => format!("{f} FPS"),
    };
    d.solid(Rect(12., 1033., 134., 35.), color("09130eeb"));
    d.solid(Rect(12., 1033., 5., 35.), color("68ef90ff"));
    d.styled(
        Rect(24., 1033., 116., 34.),
        &label,
        23.,
        "oswald",
        "left",
        "center",
        false,
        color("82f5a0ff"),
    );
    d.frame
}
pub type Rgba = [f32; 4];
pub const WHITE: Rgba = [1.; 4];
pub const BLACK: Rgba = [0., 0., 0., 1.];
pub fn color(s: &str) -> Rgba {
    let hex = u32::from_str_radix(s.trim_start_matches('#'), 16).unwrap_or(0xffffffff);
    [24, 16, 8, 0].map(|i| ((hex >> i) & 255) as f32 / 255.)
}
#[derive(Clone, Serialize)]
pub struct Quad {
    pub page: String,
    pub xy: [f32; 4],
    pub uv: [f32; 4],
    pub color: Rgba,
    pub angle: f32,
}
impl Quad {
    pub fn new(page: &str, r: Rect, uv: [f32; 4], color: Rgba, angle: f32) -> Self {
        Self {
            page: page.into(),
            xy: [r.0, r.1, r.2, r.3],
            uv,
            color,
            angle,
        }
    }
}
#[derive(Debug, Clone)]
pub struct Hit {
    pub rect: Rect,
    pub action: String,
    pub track: Option<Rect>,
}
#[derive(Default)]
pub struct Display {
    pub quads: Vec<Quad>,
    pub hits: Vec<Hit>,
}
impl Display {
    pub fn hit(&self, x: f32, y: f32) -> Option<&Hit> {
        self.hits.iter().rev().find(|h| h.rect.contains(x, y))
    }
}
pub struct Paint<'a> {
    pub art: &'a Art,
    pub view: Viewport,
    pub anchor: [f32; 2],
    pub frame: Display,
}
impl<'a> Paint<'a> {
    pub fn new(art: &'a Art, view: Viewport) -> Self {
        Self {
            art,
            view,
            anchor: [0.5, 0.5],
            frame: Display::default(),
        }
    }
    pub fn hit(&mut self, r: Rect, action: impl Into<String>) {
        self.frame.hits.push(Hit {
            rect: self.view.map(r, self.anchor),
            action: action.into(),
            track: None,
        })
    }
    pub fn solid(&mut self, r: Rect, c: Rgba) {
        self.frame.quads.push(Quad::new(
            "",
            self.view.map(r, self.anchor),
            [0., 0., 1., 1.],
            c,
            0.,
        ))
    }
    pub fn image(&mut self, r: Rect, name: &str, c: Rgba, flip: [bool; 2], angle: f32) {
        let (page, mut uv) = if name.is_empty() {
            ("", [0., 0., 1., 1.])
        } else if let Some((p, x, y, w, h)) = self.art.atlas.sprites.get(name) {
            (p.as_str(), self.art.uv(p, *x, *y, *w, *h))
        } else {
            return;
        };
        if flip[0] {
            uv.swap(0, 2)
        }
        if flip[1] {
            uv.swap(1, 3)
        }
        self.frame
            .quads
            .push(Quad::new(page, self.view.map(r, self.anchor), uv, c, angle))
    }
    pub fn sprite(&mut self, r: Rect, name: &str) {
        self.image(r, name, WHITE, [false; 2], 0.)
    }
    pub fn text(&mut self, r: Rect, s: &str, size: f32, bold: bool, under: bool) {
        self.styled(
            r,
            s,
            size,
            if bold { "bold" } else { "regular" },
            "center",
            "center",
            under,
            WHITE,
        )
    }
    #[allow(clippy::too_many_arguments)]
    pub fn styled(
        &mut self,
        r: Rect,
        s: &str,
        size: f32,
        font: &str,
        align: &str,
        vertical: &str,
        under: bool,
        col: Rgba,
    ) {
        if size <= 0. || r.2 <= 0. {
            return;
        }
        let advance = |c: char| {
            let (f, g) = self.art.glyph(font, c);
            g.7 * size / f.em
        };
        let mut lines = vec![];
        for para in s.trim_end().split('\n') {
            let mut l = String::new();
            let mut w = 0.;
            for word in para.split_whitespace() {
                let ww: f32 = word.chars().map(advance).sum();
                if !l.is_empty() {
                    let sp = advance(' ');
                    if w + sp + ww > r.2 {
                        lines.push((std::mem::take(&mut l), w));
                        w = 0.
                    } else {
                        l.push(' ');
                        w += sp
                    }
                }
                for ch in word.chars() {
                    let a = advance(ch);
                    if w + a > r.2 + 0.1 && !l.is_empty() {
                        lines.push((std::mem::take(&mut l), w));
                        w = 0.
                    }
                    l.push(ch);
                    w += a
                }
            }
            lines.push((l, w));
        }
        let pitch = size * 0.99;
        let blk = pitch * lines.len() as f32;
        let mut base =
            r.1 + match vertical {
                "start" => 0.,
                "end" => r.3 - blk,
                _ => (r.3 - blk) * 0.5,
            } + size * 0.77;
        for (l, w) in lines {
            let x0 = match align {
                "left" => r.0,
                "right" => r.0 + r.2 - w,
                _ => r.cx() - w / 2.,
            };
            let mut x = x0;
            for ch in l.chars() {
                let (f, (page, u, v, gw, gh, left, top, a)) = self.art.glyph(font, ch);
                let k = size / f.em;
                if ch != ' ' {
                    let gr = Rect(x + left * k, base + top * k, gw * k, gh * k);
                    self.frame.quads.push(Quad::new(
                        page,
                        self.view.map(gr, self.anchor),
                        self.art.uv(page, *u, *v, *gw, *gh),
                        col,
                        0.,
                    ));
                }
                x += a * k
            }
            if under && !l.is_empty() {
                self.solid(Rect(x0, base + size * 0.09, w, (size / 25.).max(1.5)), col)
            }
            base += pitch
        }
    }
    pub fn button(&mut self, r: Rect, label: &str, action: &str) {
        self.image(
            r,
            "ContinueBuy",
            WHITE,
            [action == "back" || action == "close", false],
            0.,
        );
        self.text(
            Rect(r.0 + r.2 * 0.09, r.1, r.2 * 0.82, r.3),
            label,
            (r.3 * 0.63).min(43.),
            true,
            false,
        );
        self.hit(r.grow(0., ((80. - r.3) * 0.5).max(0.)), action)
    }
    pub fn text_button(&mut self, r: Rect, label: &str, action: &str) {
        self.text(r, label, 35., false, true);
        self.hit(r, action)
    }
    pub fn check(&mut self, r: Rect, on: bool) {
        self.sprite(r, "UISprite");
        if on {
            self.image(r, "Checkmark", BLACK, [false; 2], 0.)
        }
    }
    pub fn slider(&mut self, r: Rect, k: &str, f: f32) {
        let hh = r.3 * 0.31;
        let rad = r.3 * 0.48;
        let track = Rect(r.0 + rad, r.cy() - hh * 0.5, (r.2 - 2. * rad).max(1.), hh);
        self.solid(track, [0.69, 0.69, 0.69, 1.]);
        self.solid(Rect(track.0, track.1, track.2 * f, hh), WHITE);
        self.sprite(
            Rect(
                track.0 + track.2 * f - rad,
                r.cy() - rad,
                2. * rad,
                2. * rad,
            ),
            "Knob",
        );
        self.frame.hits.push(Hit {
            rect: self.view.map(r.grow(10., 24.), self.anchor),
            action: format!("slide:{k}"),
            track: Some(self.view.map(track, self.anchor)),
        })
    }
}
