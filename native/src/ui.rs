use crate::{
    layout::{Rect as R, Viewport},
    menu::{Dialog, Menu, MODES},
    paint::{color, Art, Display, Paint, WHITE},
    profile::{item_name, COLORS, WEIGHTS},
    scene::{part, Row},
};
fn label(m: &Menu, r: &Row, parent: Option<&Row>) -> String {
    let n = r.name.as_str();
    match n {
        "LegacyText" => "Granny: Legacy".into(),
        "GameJoltName" => "Not signed in".into(),
        "TextOption" if parent.is_some_and(|p| p.control.as_deref() == Some("slider")) => {
            m.slide_label(&parent.unwrap().name)
        }
        "ListCounterShop" => format!("{} / 5", m.page),
        "ListCounter" => format!("{} / 4", m.ach),
        "CountCoins" if r.path == "Shop/CoinHolder/CountCoins" => {
            format!("{}", m.p.units as f32 / 2.)
        }
        "RarityColor" => format!(
            "Color Rarity :\n{}",
            COLORS
                .iter()
                .zip(WEIGHTS)
                .map(|(c, w)| format!("- {c} ({:.1}%)", 100. * w as f32 / 258.))
                .collect::<Vec<_>>()
                .join("\n")
        ),
        "GotNewItemText" => m
            .reward
            .as_ref()
            .map(|(i, c)| format!("> {c} {} <", item_name(i)))
            .unwrap_or_default(),
        "HintKeyBind" => "[ Back ]".into(),
        "TheTips" => r
            .text
            .as_deref()
            .unwrap_or_default()
            .replace(
                "Hold (F) to free yourself from beartraps.",
                "Hold Secondary to free yourself from beartraps.",
            )
            .replace(
                "To have an ingame timer, make sure to press \"L\".",
                "Tap Timer to show the in-game timer.",
            ),
        "NothingUnlockedText" => {
            "Earn coins by escaping, then spend them in the Shop. Use Back to return.".into()
        }
        "SeedNumber" => {
            if m.p.on("Option_RandomSeed") {
                "Random".into()
            } else {
                m.p.seed.to_string()
            }
        }
        n if n.starts_with("ColorText_") => {
            let c = &n[10..];
            let count = m.p.count(part(&r.path, "Item_").unwrap_or(""), c);
            format!(
                "* {} : {}",
                if c == "White" { "Default" } else { c },
                if c != "White" && count > 0 {
                    count.to_string()
                } else {
                    String::new()
                }
            )
        }
        _ => r.text.clone().unwrap_or_default(),
    }
}
fn anchor(m: &Menu, r: &Row) -> [f32; 2] {
    let root = r.path.split('/').nth(1).unwrap_or("");
    match m.panel {
        "FirstPart" => match root {
            "GrannyText" | "LegacyText" | "ChristmasDecoMenu" => [1., 0.],
            "GameJolt" | "Speedrun.com" | "GameJoltName" => [1., 1.],
            "PlayB" | "QuitB" => [0., 0.5],
            _ => [0., 0.],
        },
        "SecondPart" => match root {
            "ContinueB" => [1., 1.],
            "DiffSlider" | "DifficultiesBox" | "PresetSlider" | "SeedSystemStuff" => [1., 0.5],
            "OptionsT" => [0.5, 0.],
            _ => [0., 0.5],
        },
        "PartVisuals" | "ProMenu" => match root {
            "Back" => [0., 0.],
            "BackB" => [0., 1.],
            "VisualsT" => [0.5, 0.],
            "ArrowNext" | "ArrowBack" | "ListCounter" => [1., 0.],
            _ => [0.5, 0.5],
        },
        "LoadItUpPart" if root == "ContinueB" => [0.5, 1.],
        _ => [0.5, 0.5],
    }
}
fn shade(c: &str) -> [f32; 4] {
    color(match c {
        "Pink" => "ff8ebcff",
        "Purple" => "bb79d5ff",
        "Red" => "d55353ff",
        "Yellow" => "ffe24dff",
        "Orange" => "ffa545ff",
        "Green" => "6ec452ff",
        "Blue" => "458fedff",
        "Gray" => "979797ff",
        "Brown" => "935d3dff",
        "Rainbow" => "e78fc9ff",
        _ => "ffffffff",
    })
}
pub fn build(m: &Menu, a: &Art, view: Viewport) -> Display {
    if matches!(
        m.panel,
        "ControlsEditor" | "ControlTest" | "House" | "HousePause" | "HouseLoading"
    ) {
        return crate::controls_view::build(m, a, view);
    }
    let mut d = Paint::new(a, view);
    let tr = |s: &str| m.lang.tr(s);
    if m.panel == "Advanced" {
        advanced(&mut d, m)
    } else {
        let rows = &m.scene.panels[m.panel];
        let mut vis = vec![false; rows.len()];
        for (i, r) in rows.iter().enumerate() {
            let parent = rows.get(r.parent as usize);
            let n = r.name.as_str();
            vis[i] = (r.parent < 0 || vis[r.parent as usize]) && m.visible(r, parent);
            if !vis[i] {
                continue;
            }
            let mut rect = R::from(r.rect);
            d.anchor = anchor(m, r);
            if m.panel == "PartVisuals" {
                rect.0 += match r.path.split('/').nth(1) {
                    Some("Option_OcclusionCulling") => -137.,
                    Some("Option_MotionBlur") => -172.,
                    Some("Option_ChaseEffect") => -158.,
                    Some("Option_AmbientOcc") => -194.,
                    _ => 0.,
                }
            }
            let item = part(&r.path, "Item_");
            let selected = m.p.equipped(item.unwrap_or(""));
            let locked = m.panel == "SecondPart"
                && r.path.split('/').nth(1).is_some_and(|k| m.p.required(k));
            let tint = match n {
                "Checkmark" if locked => color("383838ff"),
                _ if locked => color("999999ff"),
                "IconAc" if !m.p.trophies.contains(r.sprite.as_deref().unwrap_or("")) => {
                    if m.p.on("colorblind") {
                        color("888888ff")
                    } else {
                        color("ff0000ff")
                    }
                }
                "ItemDisplayColor" => shade(selected),
                "Background"
                    if item.is_some()
                        && parent.is_some_and(|p| {
                            p.name.starts_with("Option")
                                && m.p
                                    .count(item.unwrap(), p.name.trim_start_matches("Option"))
                                    == 0
                        }) =>
                {
                    color("aaaaaa90")
                }
                _ => r.tint.as_deref().map(color).unwrap_or(WHITE),
            };
            if m.p.lang != "EN" && matches!(n, "PlayB" | "QuitB" | "ContinueB") {
                if n == "ContinueB" {
                    d.sprite(rect, "ContinueBuy")
                }
                d.text(
                    rect,
                    &tr(n.trim_end_matches('B')),
                    if n == "ContinueB" { 62. } else { 88. },
                    true,
                    false,
                )
            } else if let Some(s) = &r.sprite {
                let spr = if n == "ImageOption" {
                    let v = m.p.val("OutlinesS") as i32;
                    format!("OutlineExample_{}", if v == 0 { 0 } else { v + 1 })
                } else {
                    s.clone()
                };
                d.image(rect, &spr, tint, [r.flip, r.flip_y], r.angle)
            }
            if r.text.is_some() {
                let v = label(m, r, parent);
                let f = if r.font.as_deref() == Some("Oswald") {
                    "oswald"
                } else if r.bold {
                    "bold"
                } else {
                    "regular"
                };
                d.styled(
                    rect,
                    &if n == "LegacyText" { v } else { tr(&v) },
                    r.size,
                    f,
                    r.align.as_deref().unwrap_or("center"),
                    r.vertical.as_deref().unwrap_or("center"),
                    r.underline,
                    if locked {
                        color("aaaaaaff")
                    } else {
                        r.ink.as_deref().map(color).unwrap_or(WHITE)
                    },
                )
            }
            match r.control.as_deref() {
                Some("button") => {
                    let act = part(&r.path, "Product-")
                        .map(|s| format!("buy:{s}"))
                        .unwrap_or_else(|| format!("pc:{n}"));
                    d.hit(rect.grow(0., ((82. - rect.3) * 0.5).max(0.)), act)
                }
                Some("slider") => d.slider(rect, n, m.p.slider_fraction(n)),
                Some("toggle") if locked => {}
                Some("toggle") => {
                    if let Some(item) = item {
                        d.hit(
                            R(rect.0 - 205., rect.1 - 4., rect.2 + 210., rect.3 + 8.),
                            format!("equip:{item}:{}", n.trim_start_matches("Option")),
                        )
                    } else {
                        d.hit(
                            R(rect.cx() - 72., rect.1 - 65., 144., rect.3 + 83.),
                            format!("toggle:{n}"),
                        )
                    }
                }
                _ => match n {
                    "Warn" => {
                        let hint = match parent.map(|p| p.name.as_str()) {
                            Some("Option_Spiders") => "TextArachnoYes",
                            Some("Option_NewStuff") => "TextExtrasYes",
                            Some("Option_VarietyItems") => "TextDynamicSpawns",
                            Some("Option_EXTRAP") => "TextExtraTraps",
                            Some("Option_Glitches") => "TextGlitchesWarn",
                            Some("Option_OcclusionCulling") => "TextOcclusionCullingWarn",
                            _ => "",
                        };
                        if !hint.is_empty() {
                            d.hit(
                                R(rect.cx() - 42., rect.cy() - 27., 84., 54.),
                                format!("hint:{hint}"),
                            )
                        }
                    }
                    "UnlockedT" => d.hit(R(42., 548., 390., 58.), "hint:NothingUnlockedText"),
                    "IconAc" => d.hit(
                        R(rect.0, rect.1, rect.2 + 275., rect.3),
                        format!("badge:{}", r.path.rsplit_once('/').unwrap().0),
                    ),
                    "ItemDisplay" => {
                        if let Some(i) = item {
                            d.hit(rect, format!("inventory:{i}"))
                        }
                    }
                    _ => {}
                },
            }
        }
        match m.panel {
            "FirstPart" => {
                d.anchor = [0., 0.];
                d.button(R(176., 202., 390., 78.), &tr("Reorder buttons"), "controls");
                d.anchor = [1., 0.];
                d.text(
                    R(1180., 443., 778., 58.),
                    "Buffer's Mobile Rust Port",
                    39.,
                    true,
                    false,
                );
                d.anchor = [0., 1.];
                for (i, code) in std::iter::once(m.p.lang.as_str())
                    .chain(if m.flags {
                        vec!["ZH", "ES", "PT", "RU", "EN"]
                    } else {
                        vec![]
                    })
                    .enumerate()
                {
                    let (name, flag) = match code {
                        "ZH" => ("中文", "china"),
                        "ES" => ("Español", "spain"),
                        "PT" => ("Português", "brazil"),
                        "RU" => ("Русский", "russia"),
                        _ => ("English", "united-kingdom"),
                    };
                    let y = 982. - i as f32 * 72.;
                    let w = if i == 0 { 204. } else { 295. };
                    d.solid(R(34., y, w, 66.), color("090909ce"));
                    d.sprite(R(42., y + 7., 76., 52.), flag);
                    d.text(
                        R(122., y, w - 94., 66.),
                        if i == 0 { code } else { name },
                        38.,
                        true,
                        false,
                    );
                    d.hit(
                        R(34., y, w, 66.),
                        if i == 0 {
                            "flag".into()
                        } else {
                            format!("lang:{code}")
                        },
                    )
                }
            }
            "SecondPart" | "LoadItUpPart" => {
                d.anchor = [0., 1.];
                d.button(R(32., 986., 184., 62.), &tr("Back"), "back")
            }
            "PartVisuals" => {
                d.anchor = [0.5, 0.5];
                extra_check(&mut d, m, 1510., 874., "Colorblind", "colorblind");
                d.anchor = [1., 0.];
                d.button(R(1577., 60., 266., 66.), &tr("NEXT"), "advanced")
            }
            "Shop" if m.shop == "ShopItemSkins" => {
                d.anchor = [0.5, 0.5];
                extra_check(&mut d, m, 614., 987., "Skip Animations", "skip")
            }
            _ => {}
        }
    }
    if !matches!(m.dialog, Dialog::None) {
        dialog(&mut d, m)
    }
    if let Some((s, _)) = &m.notice {
        d.anchor = [0.5, 1.];
        d.solid(R(395., 897., 1130., 76.), color("080808ec"));
        d.text(R(395., 897., 1130., 76.), &tr(s), 42., true, false)
    }
    d.frame
}
fn extra_check(d: &mut Paint, m: &Menu, cx: f32, cy: f32, label: &str, k: &str) {
    d.text(
        R(cx - 175., cy - 97., 350., 68.),
        &m.lang.tr(label),
        44.,
        false,
        false,
    );
    d.check(R(cx - 19., cy - 19., 38., 38.), m.p.on(k));
    d.hit(R(cx - 90., cy - 90., 180., 124.), format!("toggle:{k}"))
}
fn advanced(d: &mut Paint, m: &Menu) {
    let tr = |s: &str| m.lang.tr(s);
    let g = &m.draft;
    d.anchor = [0., 0.];
    d.button(R(80., 60., 266., 66.), &tr("BACK"), "back");
    d.anchor = [0.5, 0.];
    d.text(R(620., 40., 680., 62.), &tr("VISUALS"), 66.8, true, true);
    d.anchor = [0.5; 2];
    for (l, r) in [
        ("Screen Mode", R(210., 268., 320., 88.)),
        ("FPS Cap", R(936., 268., 285., 88.)),
        ("Resolution", R(222., 424., 278., 80.)),
        ("Sensitivity", R(950., 424., 250., 80.)),
        ("Graphics API", R(680., 522., 296., 80.)),
    ] {
        d.text(r, &tr(l), 35., false, false)
    }
    d.text_button(
        R(604., 274., 314., 78.),
        &tr(MODES[g.val("screenMode") as usize]),
        "mode",
    );
    let fps = g.val("fps") as i32;
    let label = if fps == 0 {
        tr("Unlimited")
    } else {
        fps.to_string()
    };
    d.text_button(R(1292., 274., 226., 78.), &label, "caps");
    d.text_button(R(1518., 274., 124., 78.), &fps.to_string(), "fps");
    let sizes = [
        format!("{} x {}", d.view.w as u32, d.view.h as u32),
        "960 x 540".into(),
        "1280 x 720".into(),
        "1366 x 768".into(),
        "1600 x 900".into(),
        "1920 x 1080".into(),
        "2560 x 1440".into(),
        "3840 x 2160".into(),
    ];
    for (x, y, w, k, val) in [
        (
            582.,
            422.,
            348.,
            "resolution",
            sizes[g.val("resolution") as usize].as_str(),
        ),
        (940., 520., 294., "mobileRenderer", g.renderer().name()),
    ] {
        d.text_button(R(x, y, 70., 76.), "‹", &format!("step:{k}:-1"));
        d.text(R(x + 60., y, w - 120., 76.), val, 32., false, false);
        d.text_button(R(x + w - 70., y, 70., 76.), "›", &format!("step:{k}:1"))
    }
    d.slider(
        R(1256., 444., 232., 40.),
        "sensitivity",
        (g.val("sensitivity") - 0.1) / 7.9,
    );
    d.text(
        R(1510., 424., 116., 80.),
        &format!("{:.3}", g.val("sensitivity")),
        32.,
        false,
        false,
    );
    d.solid(R(288., 604., 1344., 2.), WHITE);
    d.text(
        R(660., 614., 600., 76.),
        &tr("Image Effects"),
        45.,
        false,
        true,
    );
    for (i, (k, l)) in [
        ("postProcessing", "Post-Processing"),
        ("filmGrain", "Film Grain"),
        ("pauseBlur", "Pause Blur"),
        ("sharpening", "Sharpening"),
        ("fxaa", "Anti-Aliasing (FXAA)"),
    ]
    .iter()
    .enumerate()
    {
        let x = 384. + i as f32 * 288.;
        d.text(
            R(x - 154., 700., 308., 100.),
            &tr(l),
            if i == 4 { 32. } else { 43. },
            false,
            false,
        );
        d.check(R(x - 20., 796., 40., 40.), g.on(k));
        d.hit(R(x - 136., 700., 272., 172.), format!("effect:{k}"))
    }
    for (x, w, l, k) in [
        (314., 320., "Reset Defaults", "reset"),
        (848., 230., "Cancel", "back"),
        (1276., 360., "Apply & Save", "apply"),
    ] {
        d.text_button(R(x, 940., w, 90.), &tr(l), k)
    }
}
fn dialog(d: &mut Paint, m: &Menu) {
    let tr = |s: &str| m.lang.tr(s);
    d.frame.hits.clear();
    d.anchor = [0.5; 2];
    d.solid(R(-5000., -5000., 12000., 11000.), color("000000aa"));
    let wide = matches!(m.dialog, Dialog::Board | Dialog::Run(_));
    let (x, w) = if wide { (110., 1700.) } else { (300., 1320.) };
    let rect = R(x, 74., w, 932.);
    d.solid(rect, color("d0cabeff"));
    d.solid(R(x + 3., 77., w - 6., 926.), color("161412fa"));
    let title = match &m.dialog {
        Dialog::Message(t, ..) => t,
        Dialog::Account => "Game Jolt",
        Dialog::Quit => "Are you sure you want to quit?",
        Dialog::Board => "Speedrun Leaderboard",
        Dialog::Run(_) => "Verified run",
        Dialog::Choices { title, .. } => title,
        Dialog::Number { key, .. } => {
            if key == "fps" {
                "FPS Cap"
            } else {
                "Current Seed"
            }
        }
        Dialog::None => return,
    };
    d.text(R(x + 30., 98., w - 60., 100.), &tr(title), 62., true, true);
    match &m.dialog {
        Dialog::Message(_, body, icon) => {
            if !icon.is_empty() {
                d.sprite(R(840., 218., 240., 240.), icon)
            }
            d.text(
                R(
                    x + 90.,
                    if icon.is_empty() { 285. } else { 470. },
                    w - 180.,
                    300.,
                ),
                &tr(body),
                46.,
                false,
                false,
            );
            d.button(R(810., 855., 300., 78.), &tr("Back"), "back")
        }
        Dialog::Quit => {
            d.button(R(500., 590., 334., 90.), &tr("Cancel"), "close");
            d.button(R(1086., 590., 334., 90.), &tr("Quit"), "exit")
        }
        Dialog::Account => {
            d.sprite(R(754., 208., 412., 180.), "GJAPILogo");
            d.text(
                R(480., 405., 960., 100.),
                &tr("Not signed in"),
                52.,
                true,
                false,
            );
            d.text(R(455.,500.,1010.,155.),&tr("Use Game Jolt in your browser. Coins, skins and achievements stay on this device."),40.,false,false);
            for (i, (s, u)) in [
                ("Sign In", "https://gamejolt.com/login"),
                ("Create Account", "https://gamejolt.com/join"),
                (
                    "Granny: Legacy",
                    "https://gamejolt.com/games/granny-legacy-rust-edition/1129518",
                ),
            ]
            .into_iter()
            .enumerate()
            {
                d.button(
                    R(360. + 400. * i as f32, 705., 390., 76.),
                    &tr(s),
                    &format!("open:{u}"),
                )
            }
            d.button(R(810., 867., 300., 70.), &tr("Close"), "close")
        }
        Dialog::Choices { choices, page, .. } => {
            for (i, (s, k)) in choices.iter().skip(page * 10).take(10).enumerate() {
                d.text_button(
                    R(
                        375. + 600. * (i % 2) as f32,
                        226. + 112. * (i / 2) as f32,
                        560.,
                        96.,
                    ),
                    &tr(s),
                    k,
                )
            }
            if *page > 0 {
                d.button(R(460., 860., 210., 70.), "‹", "choicepage:-1")
            }
            if (page + 1) * 10 < choices.len() {
                d.button(R(1250., 860., 210., 70.), "›", "choicepage:1")
            }
            d.button(R(810., 860., 300., 70.), &tr("Back"), "back")
        }
        Dialog::Number { key, text } => {
            d.text(R(490., 210., 940., 85.), text, 62., false, true);
            for (i, s) in ["1", "2", "3", "4", "5", "6", "7", "8", "9", "±", "0", "‹"]
                .iter()
                .enumerate()
            {
                if *s == "±" && key != "seed" {
                    continue;
                }
                d.button(
                    R(
                        622. + (i % 3) as f32 * 235.,
                        330. + (i / 3) as f32 * 106.,
                        206.,
                        76.,
                    ),
                    s,
                    &format!(
                        "digit:{}",
                        match *s {
                            "±" => "sign",
                            "‹" => "del",
                            s => s,
                        }
                    ),
                )
            }
            d.button(R(458., 850., 350., 76.), &tr("Cancel"), "back");
            d.button(R(1020., 850., 450., 76.), &tr("Apply & Save"), "digit:save")
        }
        Dialog::Board => {
            let b = &m.board;
            if let Some(c) = b.cats.get(b.selected) {
                d.text_button(
                    R(185., 204., 900., 68.),
                    &format!("{}: {}", tr("Category"), c.label),
                    "category",
                );
                if !c.filters.is_empty() {
                    d.text_button(R(1240., 204., 420., 68.), &tr("Filters"), "filters")
                }
            }
            if !b.status.is_empty() {
                d.text(
                    R(264., 400., 1390., 244.),
                    &tr(&b.status),
                    43.,
                    false,
                    false,
                )
            } else {
                for (j, head) in ["#", "Runner", "Date", "Time", "Video"]
                    .into_iter()
                    .enumerate()
                {
                    let (x, w) = [
                        (180., 94.),
                        (310., 500.),
                        (824., 370.),
                        (1200., 242.),
                        (1470., 220.),
                    ][j];
                    d.text(R(x, 280., w, 54.), &tr(head), 35., true, true)
                }
                for (i, r) in b.runs.iter().skip(b.page * 10).take(10).enumerate() {
                    let y = 345. + 49. * i as f32;
                    for (x, w, s) in [
                        (180., 94., r.place.to_string()),
                        (310., 500., r.runner.chars().take(30).collect()),
                        (824., 370., r.date.clone()),
                        (1200., 242., r.time.clone()),
                    ] {
                        d.text(R(x, y, w, 46.), &s, 34., false, false)
                    }
                    d.text_button(
                        R(1470., y, 220., 48.),
                        &tr("Watch"),
                        &format!("run:{}", 10 * b.page + i),
                    )
                }
            }
            d.button(R(180., 882., 280., 72.), &tr("Refresh"), "refresh");
            if b.page > 0 {
                d.button(R(520., 882., 180., 72.), "‹", "boardpage:-1")
            }
            d.text(
                R(727., 881., 490., 72.),
                &format!(
                    "{} {} / {}",
                    tr("Page"),
                    b.page + 1,
                    b.runs.len().max(1).div_ceil(10)
                ),
                40.,
                false,
                false,
            );
            if (b.page + 1) * 10 < b.runs.len() {
                d.button(R(1220., 882., 180., 72.), "›", "boardpage:1")
            }
            d.button(R(1435., 882., 285., 72.), &tr("Close"), "close")
        }
        Dialog::Run(i) => {
            if let Some(r) = m.board.runs.get(*i) {
                d.text(
                    R(240., 246., 1440., 85.),
                    &format!("{} · {}", r.runner, r.time),
                    48.,
                    true,
                    false,
                );
                d.text(
                    R(250., 385., 1420., 270.),
                    &r.comment.chars().take(440).collect::<String>(),
                    36.,
                    false,
                    false,
                );
                if r.video.starts_with("https://") {
                    d.button(
                        R(395., 746., 430., 74.),
                        &tr("Open Video"),
                        &format!("open:{}", r.video),
                    )
                } else {
                    d.text(
                        R(265., 722., 650., 100.),
                        &tr("No video was submitted."),
                        38.,
                        false,
                        false,
                    )
                }
                if r.url.starts_with("https://") {
                    d.button(
                        R(1080., 746., 430., 74.),
                        &tr("Open Run"),
                        &format!("open:{}", r.url),
                    )
                }
                d.button(R(810., 875., 300., 70.), &tr("Back"), "back")
            }
        }
        Dialog::None => {}
    }
}
