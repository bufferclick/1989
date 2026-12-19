//! The layout canvas and the full-screen input test draw the same HUD tiles.
use crate::{
    controls::{Board, Button, HudInput, HudLayout},
    layout::{Rect as R, Viewport},
    menu::Menu,
    paint::{color, Art, Display, Hit, Paint, Quad, Rgba, WHITE},
};

struct Chrome {
    body: R,
    rail: R,
    footer: R,
}
fn chrome(v: Viewport) -> Chrome {
    let u = v.scale;
    let a = v.safe;
    let l = a.0 + 48. * u;
    let r = a.0 + a.2 - 48. * u;
    let y = a.1 + 153. * u;
    let fy = a.1 + a.3 - (v.footer_lift + 14. * u).max(32. * u) - 84. * u;
    let rh = fy - y - 32. * u;
    let rail = R(r - 430. * u, y, 430. * u, rh);
    Chrome {
        body: R(l, y, rail.0 - l - 32. * u, rh),
        rail,
        footer: R(l, fy, r - l, 84. * u),
    }
}
pub fn editor_board(v: Viewport) -> Board {
    let c = chrome(v).body;
    let u = v.scale;
    Board::live(v).fit(R(
        c.0 + 26. * u,
        c.1 + 70. * u,
        c.2 - 52. * u,
        c.3 - 135. * u,
    ))
}
fn ink(code: &str, opacity: f32) -> Rgba {
    let mut c = color(code);
    c[3] *= opacity;
    c
}
fn text(d: &mut Paint, r: R, s: &str, sz: f32, align: &str, c: Rgba) {
    d.styled(r, s, sz, "oswald", align, "center", false, c)
}
fn line(d: &mut Paint, a: [f32; 2], b: [f32; 2], w: f32, c: Rgba) {
    let (dx, dy) = (b[0] - a[0], b[1] - a[1]);
    let len = dx.hypot(dy);
    if len > 0. {
        d.frame.quads.push(Quad::new(
            "",
            R((a[0] + b[0] - len) / 2., (a[1] + b[1] - w) / 2., len, w),
            [0., 0., 1., 1.],
            c,
            dy.atan2(dx).to_degrees(),
        ));
    }
}
fn stroke(d: &mut Paint, r: R, w: f32, c: Rgba) {
    d.solid(R(r.0, r.1, r.2, w), c);
    d.solid(R(r.0, r.1 + r.3 - w, r.2, w), c);
    d.solid(R(r.0, r.1 + w, w, r.3 - 2. * w), c);
    d.solid(R(r.0 + r.2 - w, r.1 + w, w, r.3 - 2. * w), c);
}
fn tile(d: &mut Paint, r: R, c: Rgba) {
    let k = r.2.min(r.3) * 0.09;
    d.solid(R(r.0 + k, r.1, r.2 - 2. * k, k), c);
    d.solid(R(r.0, r.1 + k, r.2, r.3 - 2. * k), c);
    d.solid(R(r.0 + k, r.1 + r.3 - k, r.2 - 2. * k, k), c)
}
fn icon(d: &mut Paint, b: Button, r: R, c: Rgba) {
    // Original geometric HUD symbols; all coordinates are relative to the tile.
    let point = |x: f32, y: f32| [r.0 + x * r.2, r.1 + y * r.3];
    let mut path = |pts: &[(f32, f32)]| {
        for p in pts.windows(2) {
            line(
                d,
                point(p[0].0, p[0].1),
                point(p[1].0, p[1].1),
                r.2 * 0.065,
                c,
            )
        }
    };
    match b {
        Button::Move => {
            path(&[(0.36, 0.25), (0.5, 0.11), (0.64, 0.25)]);
            path(&[(0.36, 0.75), (0.5, 0.89), (0.64, 0.75)]);
            path(&[(0.25, 0.36), (0.11, 0.5), (0.25, 0.64)]);
            path(&[(0.75, 0.36), (0.89, 0.5), (0.75, 0.64)]);
        }
        Button::Pause => {
            d.solid(
                R(r.0 + r.2 * 0.25, r.1 + 0.18 * r.3, r.2 * 0.17, r.3 * 0.64),
                c,
            );
            d.solid(
                R(r.0 + r.2 * 0.58, r.1 + 0.18 * r.3, r.2 * 0.17, r.3 * 0.64),
                c,
            )
        }
        Button::Drop => {
            path(&[(0.5, 0.1), (0.5, 0.64)]);
            path(&[(0.25, 0.43), (0.5, 0.68), (0.75, 0.43)]);
            path(&[(0.16, 0.68), (0.16, 0.86), (0.84, 0.86), (0.84, 0.68)]);
        }
        Button::Crouch => {
            path(&[
                (0.56, 0.30),
                (0.37, 0.53),
                (0.65, 0.62),
                (0.47, 0.83),
                (0.27, 0.83),
            ]);
            path(&[(0.47, 0.41), (0.65, 0.49), (0.81, 0.39)]);
            let p = point(0.53, 0.13);
            d.solid(R(p[0], p[1], r.2 * 0.19, r.3 * 0.18), c)
        }
        Button::Interact => {
            path(&[
                (0.21, 0.51),
                (0.40, 0.78),
                (0.68, 0.78),
                (0.82, 0.55),
                (0.77, 0.38),
                (0.64, 0.37),
                (0.60, 0.27),
                (0.48, 0.28),
                (0.46, 0.12),
                (0.34, 0.12),
                (0.34, 0.53),
                (0.24, 0.43),
                (0.18, 0.46),
            ]);
        }
        Button::Secondary => {
            path(&[(0.29, 0.18), (0.18, 0.18), (0.18, 0.82), (0.29, 0.82)]);
            path(&[(0.71, 0.18), (0.82, 0.18), (0.82, 0.82), (0.71, 0.82)]);
            path(&[(0.32, 0.50), (0.68, 0.50)]);
            path(&[(0.50, 0.32), (0.50, 0.68)]);
        }
        Button::Use => {
            path(&[
                (0.52, 0.10),
                (0.24, 0.56),
                (0.47, 0.56),
                (0.43, 0.89),
                (0.77, 0.41),
                (0.54, 0.41),
                (0.61, 0.10),
                (0.52, 0.10),
            ]);
        }
        Button::Skip => {
            path(&[(0.23, 0.18), (0.62, 0.5), (0.23, 0.82), (0.23, 0.18)]);
            path(&[(0.74, 0.16), (0.74, 0.84)]);
        }
        Button::Info => {
            path(&[(0.4, 0.46), (0.53, 0.46), (0.53, 0.80)]);
            path(&[(0.36, 0.80), (0.67, 0.80)]);
            let p = point(0.46, 0.17);
            d.solid(R(p[0], p[1], r.2 * 0.14, r.3 * 0.14), c);
        }
        Button::Timer => {
            path(&[(0.39, 0.14), (0.61, 0.14)]);
            path(&[
                (0.5, 0.23),
                (0.73, 0.32),
                (0.82, 0.55),
                (0.71, 0.77),
                (0.50, 0.87),
                (0.27, 0.77),
                (0.18, 0.55),
                (0.27, 0.32),
                (0.5, 0.23),
            ]);
            path(&[(0.5, 0.34), (0.5, 0.55), (0.65, 0.61)]);
        }
    }
}
fn draw_button(
    d: &mut Paint,
    m: &Menu,
    l: &HudLayout,
    board: Board,
    b: Button,
    selected: bool,
    input: Option<&HudInput>,
) {
    let r = board.button(l, b);
    let a = l.slot(b).opacity;
    let active = input.is_some_and(|i| i.held(b));
    let border = if selected || active {
        "9cedbeff"
    } else {
        "d3e1daff"
    };
    let w = (3.2 * board.unit).max(1.);
    // Use a single translucent fill so the center doesn't inherit an opaque border.
    tile(d, r, ink(if active { "317654ef" } else { "15231fe3" }, a));
    stroke(d, r, w, ink(border, if selected { 1. } else { a }));
    let labeled = !matches!(
        b,
        Button::Move | Button::Timer | Button::Pause | Button::Info | Button::Skip
    );
    let side = r.2
        * if b == Button::Move {
            0.91
        } else if labeled {
            0.55
        } else {
            0.64
        };
    let ir = R(
        r.cx() - side / 2.,
        r.1 + if labeled {
            r.2 * 0.10
        } else {
            (r.3 - side) / 2.
        },
        side,
        side,
    );
    icon(d, b, ir, ink("f3fff8ff", a));
    if b == Button::Move {
        let mv = input.map(|i| i.movement).unwrap_or([0.; 2]);
        let w = r.2 * 0.16;
        tile(
            d,
            R(
                r.cx() - w / 2. + mv[0] * r.2 * 0.25,
                r.cy() - w / 2. - mv[1] * r.3 * 0.25,
                w,
                w,
            ),
            ink(border, a),
        )
    }
    if labeled {
        text(
            d,
            R(r.0 + 2. * w, r.1 + r.3 * 0.62, r.2 - 4. * w, r.3 * 0.30),
            &m.lang.tr(b.label()),
            r.3 * 0.18,
            "center",
            ink("f6fcf9ff", a),
        )
    }
}
fn grid(d: &mut Paint, r: R, u: f32) {
    let c = color("b2cfb91b");
    for i in 1..12 {
        d.solid(R(r.0 + r.2 * i as f32 / 12., r.1, u.max(1.), r.3), c)
    }
    for i in 1..7 {
        d.solid(R(r.0, r.1 + r.3 * i as f32 / 7., r.2, u.max(1.)), c)
    }
}
fn button(d: &mut Paint, r: R, s: &str, act: &str, u: f32, primary: bool) {
    d.solid(r, color(if primary { "8fdbaeef" } else { "202b27ff" }));
    stroke(
        d,
        r,
        (2. * u).max(1.),
        color(if primary { "adf1c9ff" } else { "55665bff" }),
    );
    text(
        d,
        r,
        s,
        32. * u,
        "center",
        if primary { color("102318ff") } else { WHITE },
    );
    d.hit(r, act)
}
fn slider(d: &mut Paint, r: R, frac: f32, k: &str, u: f32) {
    let f = frac.clamp(0., 1.);
    let rad = 13. * u;
    let track = R(r.0 + rad, r.cy() - 4. * u, r.2 - 2. * rad, 8. * u);
    d.solid(track, color("536159ff"));
    d.solid(R(track.0, track.1, track.2 * f, track.3), color("8fdbaeff"));
    tile(
        d,
        R(
            track.0 + track.2 * f - rad,
            track.cy() - 17. * u,
            2. * rad,
            34. * u,
        ),
        WHITE,
    );
    d.frame.hits.push(Hit {
        rect: r,
        action: format!("slide:{k}"),
        track: Some(track),
    })
}
pub fn build(m: &Menu, art: &Art, v: Viewport) -> Display {
    // HUD rectangles are already in surface pixels. The default menu transform must not be applied twice.
    let px = Viewport {
        safe: R(0., 0., v.w, v.h),
        scale: 1.,
        footer_lift: 0.,
        ..v
    };
    let mut d = Paint::new(art, px);
    d.anchor = [0., 0.];
    let u = v.scale;
    let tr = |s: &str| m.lang.tr(s);
    let accent = color("9de3b8ff");
    let muted = color("b2c0b8ff");
    if matches!(m.panel, "HouseLoading" | "HousePause") {
        let cx = v.safe.cx();
        let cy = v.safe.cy();
        d.solid(R(0., 0., v.w, v.h), color("101312c8"));
        if m.panel == "HousePause" {
            text(
                &mut d,
                R(cx - 380. * u, cy - 218. * u, 760. * u, 110. * u),
                &tr("Pause"),
                74. * u,
                "center",
                WHITE,
            );
            button(
                &mut d,
                R(cx - 212. * u, cy - 60. * u, 424. * u, 92. * u),
                &tr("Resume"),
                "resumeHouse",
                u,
                true,
            );
            button(
                &mut d,
                R(cx - 212. * u, cy + 62. * u, 424. * u, 92. * u),
                &tr("Main menu"),
                "leaveHouse",
                u,
                false,
            );
        } else {
            text(
                &mut d,
                R(cx - 400. * u, cy - 50. * u, 800. * u, 100. * u),
                &tr("Loading the house..."),
                54. * u,
                "center",
                WHITE,
            );
            button(
                &mut d,
                R(cx - 210. * u, cy + 62. * u, 420. * u, 92. * u),
                &tr("Back"),
                "back",
                u,
                false,
            )
        }
        return d.frame;
    }
    if m.panel == "House" {
        let board = Board::live(v);
        let r = board.rect;
        if let Some(game) = &m.game {
            let (cx, cy) = (v.w * 0.5, v.h * 0.5);
            use crate::house::Outcome;
            if game.run.phase != Outcome::Playing {
                d.solid(
                    R(0., 0., v.w, v.h),
                    color(if game.run.phase == Outcome::Caught {
                        "160d0bf2"
                    } else {
                        "0c0b0ce8"
                    }),
                );
                let title = match game.run.phase {
                    Outcome::Dawn => format!("{} {}", tr("Day"), game.run.day),
                    Outcome::Escaped => tr("You escaped"),
                    Outcome::Caught => tr("Granny caught you"),
                    _ => tr("Game over"),
                };
                text(
                    &mut d,
                    R(cx - 440. * u, cy - 140. * u, 880. * u, 160. * u),
                    &title,
                    84. * u,
                    "center",
                    WHITE,
                );
                if game.run.terminal() {
                    text(
                        &mut d,
                        R(cx - 440. * u, cy + 10. * u, 880. * u, 70. * u),
                        &format!(
                            "{} {}  ·  {:02}:{:02}",
                            tr("Day"),
                            game.run.day,
                            game.seconds as u32 / 60,
                            game.seconds as u32 % 60
                        ),
                        40. * u,
                        "center",
                        accent,
                    );
                    button(
                        &mut d,
                        R(cx - 225. * u, cy + 110. * u, 450. * u, 92. * u),
                        &tr("Main menu"),
                        "leaveHouse",
                        u,
                        true,
                    )
                } else {
                    for b in Button::ALL.into_iter().filter(|&b| game.shows(b)) {
                        draw_button(
                            &mut d,
                            m,
                            &m.p.touch_layout,
                            board,
                            b,
                            false,
                            Some(&m.hud_input),
                        )
                    }
                    if game.run.phase == Outcome::Dawn {
                        text(
                            &mut d,
                            R(cx - 450. * u, cy + 30. * u, 900. * u, 72. * u),
                            &tr("Find a way out of the house."),
                            38. * u,
                            "center",
                            muted,
                        )
                    }
                }
                return d.frame;
            }
            if !game.run.notice.is_empty() {
                text(
                    &mut d,
                    R(cx - 460. * u, cy - 142. * u, 920. * u, 78. * u),
                    &tr(&game.run.notice),
                    36. * u,
                    "center",
                    accent,
                );
            }
            let dot = if game.target.is_some() {
                9. * u
            } else {
                5. * u
            };
            d.solid(R(cx - dot, cy - dot, 2. * dot, 2. * dot), color("141513b8"));
            d.solid(
                R(cx - dot * 0.6, cy - dot * 0.6, 1.2 * dot, 1.2 * dot),
                WHITE,
            );
            if game.target.is_some() {
                text(
                    &mut d,
                    R(cx - 380. * u, cy + 18. * u, 760. * u, 68. * u),
                    &tr(game.focus_text()),
                    38. * u,
                    "center",
                    WHITE,
                );
            }
            if !game.context_name().is_empty() {
                text(
                    &mut d,
                    R(cx - 380. * u, cy + 100. * u, 760. * u, 64. * u),
                    &tr(game.context_name()),
                    32. * u,
                    "center",
                    accent,
                );
            }
            if game.held.is_some() {
                text(
                    &mut d,
                    R(cx - 380. * u, r.1 + r.3 - 90. * u, 760. * u, 68. * u),
                    &tr(game.held_name()),
                    34. * u,
                    "center",
                    WHITE,
                );
            }
            if game.timer {
                text(
                    &mut d,
                    R(cx - 200. * u, r.1, 400. * u, 60. * u),
                    &format!(
                        "{:02}:{:02}",
                        game.seconds as u32 / 60,
                        game.seconds as u32 % 60
                    ),
                    35. * u,
                    "center",
                    WHITE,
                )
            }
            if game.info {
                d.solid(
                    R(cx - 370. * u, r.1 + 70. * u, 740. * u, 130. * u),
                    color("101312e0"),
                );
                text(
                    &mut d,
                    R(cx - 350. * u, r.1 + 75. * u, 700. * u, 120. * u),
                    &format!(
                        "{} {}  ·  {} {}\n{}: {} / {}",
                        tr("Day"),
                        game.run.day,
                        tr("Preset"),
                        game.run.config.preset + 1,
                        tr("Door locks"),
                        game.run.locks.count_ones() + u32::from(game.run.plank == 2),
                        game.run.required.count_ones() + 1
                    ),
                    39. * u,
                    "center",
                    WHITE,
                );
            }
        }
        for b in Button::ALL {
            if m.game.as_ref().is_some_and(|g| g.shows(b)) {
                draw_button(
                    &mut d,
                    m,
                    &m.p.touch_layout,
                    board,
                    b,
                    false,
                    Some(&m.hud_input),
                )
            }
        }
        return d.frame;
    }
    if m.panel == "ControlTest" {
        let board = Board::live(v);
        let r = board.rect;
        d.solid(R(0., 0., v.w, v.h), color("0c1813b8"));
        grid(&mut d, r, u);
        text(
            &mut d,
            R(r.0 + r.2 * 0.22, r.1, r.2 * 0.56, 54. * u),
            &tr("CONTROL TEST"),
            38. * u,
            "center",
            accent,
        );
        text(
            &mut d,
            R(r.0 + r.2 * 0.18, r.1 + 52. * u, r.2 * 0.64, 60. * u),
            &tr("Saved layout · Pause returns to menu"),
            29. * u,
            "center",
            WHITE,
        );
        let (x, y) = (r.0 + r.2 * m.aim[0], r.1 + r.3 * m.aim[1]);
        for (dx, dy, w, h) in [
            (-23., -2., 14., 4.),
            (9., -2., 14., 4.),
            (-2., -23., 4., 14.),
            (-2., 9., 4., 14.),
        ] {
            d.solid(R(x + dx * u, y + dy * u, w * u, h * u), accent)
        }
        let feedback = m
            .test_feedback
            .map(|s| tr(s))
            .unwrap_or_else(|| tr("Swipe to look"));
        text(
            &mut d,
            R(r.0 + r.2 * 0.32, r.1 + r.3 - 72. * u, r.2 * 0.36, 68. * u),
            &feedback,
            34. * u,
            "center",
            WHITE,
        );
        for b in Button::ALL {
            draw_button(
                &mut d,
                m,
                &m.p.touch_layout,
                board,
                b,
                false,
                Some(&m.hud_input),
            )
        }
        return d.frame;
    }
    let ch = chrome(v);
    let b = ch.body;
    let rail = ch.rail;
    let footer = ch.footer;
    let board = editor_board(v);
    let sel = m.editor.selected;
    let l = &m.editor.layout;
    let slot = l.slot(sel);
    d.solid(R(0., 0., v.w, v.h), color("101813f8"));
    let x = b.0;
    let y = v.safe.1 + 18. * u;
    d.solid(R(x, y + 13. * u, 44. * u, 6. * u), accent);
    text(
        &mut d,
        R(x + 60. * u, y, b.2 - 60. * u, 34. * u),
        &tr("MOBILE  /  TOUCH CONTROLS"),
        23. * u,
        "left",
        accent,
    );
    text(
        &mut d,
        R(x, y + 35. * u, b.2, 82. * u),
        &tr("Reorder buttons"),
        69. * u,
        "left",
        WHITE,
    );
    d.solid(b, color("1c2720ff"));
    stroke(&mut d, b, 2. * u, color("384d3eff"));
    text(
        &mut d,
        R(b.0 + 26. * u, b.1 + 12. * u, b.2 - 52. * u, 49. * u),
        &tr("LAYOUT PREVIEW"),
        26. * u,
        "left",
        muted,
    );
    d.solid(board.rect, color("101914ff"));
    grid(&mut d, board.rect, u);
    stroke(&mut d, board.rect, (2. * u).max(1.), color("597260ff"));
    for b in Button::ALL.into_iter().filter(|&b| b != sel).chain([sel]) {
        draw_button(&mut d, m, l, board, b, b == sel, None)
    }
    text(
        &mut d,
        R(b.0 + 22. * u, b.1 + b.3 - 62. * u, b.2 - 44. * u, 60. * u),
        &tr("Drag a button to move it"),
        29. * u,
        "center",
        muted,
    );
    d.solid(rail, color("202c25ff"));
    stroke(&mut d, rail, 2. * u, color("3d5144ff"));
    let x = rail.0 + 25. * u;
    let w = rail.2 - 50. * u;
    text(
        &mut d,
        R(x, rail.1 + 20. * u, w, 48. * u),
        &tr("SELECTED CONTROL"),
        25. * u,
        "left",
        accent,
    );
    let sy = rail.1 + rail.3 * 0.14;
    button(&mut d, R(x, sy, 70. * u, 78. * u), "‹", "hudPrev", u, false);
    button(
        &mut d,
        R(x + w - 70. * u, sy, 70. * u, 78. * u),
        "›",
        "hudNext",
        u,
        false,
    );
    text(
        &mut d,
        R(x + 74. * u, sy, w - 148. * u, 78. * u),
        &tr(sel.label()),
        39. * u,
        "center",
        WHITE,
    );
    let hint = if sel == Button::Pause {
        "Pinned to top left"
    } else {
        "Select on the layout or use arrows"
    };
    text(
        &mut d,
        R(x, sy + 90. * u, w, 88. * u),
        &tr(hint),
        26. * u,
        "left",
        muted,
    );
    for (f, label, value, frac, key) in [
        (0.46, "Size", slot.size, l.size_fraction(sel), "hudSize"),
        (
            0.72,
            "Opacity",
            slot.opacity,
            l.opacity_fraction(sel),
            "hudOpacity",
        ),
    ] {
        let y = rail.1 + f * rail.3;
        text(
            &mut d,
            R(x, y, w * 0.61, 53. * u),
            &tr(label),
            36. * u,
            "left",
            WHITE,
        );
        text(
            &mut d,
            R(x + w * 0.61, y, w * 0.39, 53. * u),
            &format!("{}%", (value * 100.).round() as u32),
            33. * u,
            "right",
            accent,
        );
        slider(&mut d, R(x, y + 53. * u, w, 70. * u), frac, key, u)
    }
    for (offset, width, label, act, primary) in [
        (0., 254., "Reset layout", "hudReset", false),
        (276., 202., "Cancel", "back", false),
        ((footer.2 / u) - 594., 202., "Save", "hudSave", false),
        ((footer.2 / u) - 370., 370., "Save & test", "hudTest", true),
    ] {
        button(
            &mut d,
            R(footer.0 + offset * u, footer.1, width * u, footer.3),
            &tr(label),
            act,
            u,
            primary,
        )
    }
    d.frame
}
