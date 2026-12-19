use super::{
    board,
    idle::Idle,
    layout::{Rect, Viewport},
    menu::{Dialog, Effect, Menu},
    paint::Art,
    profile::{Profile, WEIGHTS},
    scene::Scene,
    ui,
};
fn menu() -> Menu {
    Menu::new(Profile::default())
}
#[test]
fn fresh_profile_and_pc_scene() {
    let m = menu();
    assert_eq!(m.scene.badges.len(), 34);
    assert_eq!(m.scene.products.len(), 13);
    assert_eq!(m.p.units, 0);
    assert!(m.p.on("Option_Music"));
    assert_eq!(m.slide_label("DiffSlider"), "Difficulty - Normal");
    assert_eq!(m.slide_label("FOVSlider"), "Field of view (65f - Default)");
    assert_eq!(WEIGHTS.iter().sum::<u32>(), 258)
}
#[test]
fn actual_touch_path_on_four_phone_shapes() {
    let art = Art::load();
    for (w, h, edges) in [
        (960., 540., [0.; 4]),
        (2400., 1080., [76., 0., 0., 0.]),
        (800., 600., [0.; 4]),
        (3200., 1440., [0., 4., 100., 7.]),
    ] {
        let v = Viewport::new(w, h, edges);
        let plate = v.cover(960., 540.);
        assert!(
            plate.0 <= 0.01
                && plate.1 <= 0.01
                && plate.0 + plate.2 >= w - 0.01
                && plate.1 + plate.3 >= h - 0.01
        );
        let mut m = menu();
        for (action, name) in [
            ("pc:PlayB", "SecondPart"),
            ("pc:Visuals", "PartVisuals"),
            ("advanced", "Advanced"),
            ("back", "PartVisuals"),
            ("pc:Back", "SecondPart"),
            ("pc:ContinueB", "LoadItUpPart"),
            ("pc:ContinueB", "Coming soon"),
            ("back", "LoadItUpPart"),
        ] {
            let d = ui::build(&m, &art, v);
            let r = d
                .hits
                .iter()
                .find(|h| h.action == action)
                .unwrap_or_else(|| panic!("missing {action} on {}", m.name()))
                .rect;
            assert!(v.safe.contains(r.cx(), r.cy()));
            let picked = &d.hit(r.cx(), r.cy()).unwrap().action;
            assert_eq!(picked, action);
            m.activate(picked);
            assert_eq!(m.name(), name)
        }
    }
}
#[test]
fn store_and_profile_survive_restart() {
    let scene = Scene::load();
    let mut p = Profile::default();
    let find = |k: &str| scene.products.iter().find(|p| p.id == k).unwrap();
    assert!(p.roll(0).is_none());
    assert_eq!(p.purchase(find("Grandpa")), "Not enough coins!");
    p.units = 64;
    assert_ne!(p.purchase(find("GrandpaShotgun")), "Purchased!");
    assert_eq!(p.purchase(find("Grandpa")), "Purchased!");
    let balance = p.units;
    p.purchase(find("Grandpa"));
    assert_eq!(p.units, balance);
    p.purchase(find("GrandpaShotgun"));
    assert_eq!(p.max("GrandpaSlider"), 2.);
    assert_eq!(p.roll(0).unwrap(), ("WeaponKey".into(), "Rainbow".into()));
    assert!(p.equip("WeaponKey", "Rainbow"));
    assert!(!p.equip("WeaponKey", "Blue"));
    p.set("VolumeSlider", 0.43);
    p.seed = -7;
    p.lang = "RU".into();
    let path = std::env::temp_dir().join(format!("legacy-menu-profile-{}", std::process::id()));
    p.save(&path).unwrap();
    let q = Profile::read(&path);
    assert_eq!(
        (
            q.seed,
            q.units,
            q.val("VolumeSlider"),
            q.equipped("WeaponKey")
        ),
        (-7, 43, 0.43, "Rainbow")
    );
    std::fs::remove_dir_all(path).unwrap()
}
#[test]
fn all_catalog_and_achievement_pages_have_real_controls() {
    let mut m = menu();
    let art = Art::load();
    let v = Viewport::new(960., 540., [0.; 4]);
    m.activate("pc:ShopB");
    let mut buys = std::collections::BTreeSet::new();
    for page in 1..=5 {
        assert_eq!(m.page, page);
        for h in ui::build(&m, &art, v).hits {
            if h.action.starts_with("buy:") {
                buys.insert(h.action);
            }
        }
        m.activate("pc:ArrowNext");
    }
    assert_eq!(buys.len(), 13);
    m.activate("pc:ButtonToyCapsule");
    m.activate("pc:InventoryB");
    assert_eq!(
        ui::build(&m, &art, v)
            .hits
            .iter()
            .filter(|h| h.action.starts_with("equip:"))
            .count(),
        55
    );
    m.activate("back");
    assert_eq!(m.shop, "ShopItemSkins");
    m.activate("back");
    assert_eq!(m.shop, "ShopMain");
    m.activate("pc:Pro");
    let mut n = 0;
    for _ in 1..=4 {
        n += ui::build(&m, &art, v)
            .hits
            .iter()
            .filter(|h| h.action.starts_with("badge:"))
            .count();
        m.activate("pc:ArrowNext");
    }
    assert_eq!(n, 34)
}
#[test]
fn seed_advanced_draft_and_localization() {
    let mut m = menu();
    m.activate("pc:Visuals");
    m.activate("advanced");
    m.p.settings.insert("graphicsApi".into(), 2.); // A legacy, nonfunctional PC preference.
    assert_eq!(m.p.renderer().name(), "OpenGL ES");
    m.activate("step:mobileRenderer:1");
    assert_eq!(m.draft.renderer().name(), "Vulkan");
    m.activate("effect:sharpening");
    m.activate("back");
    assert!(!m.p.on("sharpening"));
    assert_eq!(m.p.renderer().name(), "OpenGL ES");
    m.activate("advanced");
    m.activate("step:mobileRenderer:-1");
    m.activate("set:fps:75");
    m.activate("effect:pauseBlur");
    m.activate("apply");
    assert!(m.p.on("pauseBlur"));
    assert_eq!(m.p.renderer().name(), "Vulkan");
    assert_eq!(m.p.val("fps"), 75.);
    m.activate("advanced");
    m.activate("reset");
    m.activate("back");
    assert_eq!(m.p.val("fps"), 75.);
    m.activate("pc:TypeSeedButton");
    m.activate("digit:7");
    m.activate("digit:sign");
    m.activate("digit:save");
    assert_eq!(m.p.seed, -7);
    assert!(!m.p.on("Option_RandomSeed"));
    for (l, t) in [
        ("ES", "Próximamente"),
        ("PT", "Em breve"),
        ("ZH", "即将推出"),
        ("RU", "Скоро"),
    ] {
        m.activate(&format!("lang:{l}"));
        assert_eq!(m.lang.tr("Coming soon"), t);
        assert_ne!(m.lang.tr("Difficulty - Normal"), "Difficulty - Normal")
    }
}
#[test]
fn offline_leaderboard_fixture_and_stale_reply() {
    use serde_json::json;
    let mut m = menu();
    m.activate("pc:Speedrun.com");
    let t = m.board.ticket;
    let cats=board::directory(json!({"data":[{"id":"game1","name":"Escape","type":"per-game"}]}),json!({"data":[{"id":"var1","name":"Difficulty","is-subcategory":true,"scope":{"type":"global"},"values":{"default":"easy","values":{"easy":{"label":"Easy"}}}}]})).unwrap();
    let fx = m.reply(t, Ok(board::Reply::Directory(cats)));
    assert!(
        matches!(&fx[0],Effect::Fetch(_,board::Request::Runs(u)) if u.ends_with("&var-var1=easy"))
    );
    let rows=board::runs(json!({"data":{"runs":[{"place":1,"run":{"times":{"primary_t":61.234},"players":[{"id":"p"}],"videos":{"links":[{"uri":"https://example.com/run"}]}}}],"players":{"data":[{"id":"p","names":{"international":"A runner"}}]}}})).unwrap();
    assert_eq!(rows[0].time, "1:01.234");
    assert_eq!(rows[0].runner, "A runner");
    m.reply(m.board.ticket, Ok(board::Reply::Runs(rows)));
    m.activate("run:0");
    assert!(matches!(m.dialog, Dialog::Run(0)));
    m.activate("back");
    let t = m.board.ticket;
    m.activate("close");
    m.reply(t, Err("old reply".into()));
    assert!(m.board.status.is_empty())
}
#[test]
fn title_phase_and_prebaked_pages() {
    let idle = Idle::load();
    let v = Viewport::new(2400., 1080., [44., 0., 0., 0.]);
    let mut previous = 0.;
    for i in 1..2400 {
        let f = idle.phase(i as f64 / 120.);
        assert!((f - previous).abs() < 0.72 && f < idle.frames as f32);
        previous = f;
        let q = idle.sample(v, f as usize, 1.);
        assert!(q.uv.iter().all(|u| (0.0..=1.0).contains(u)));
    }
    let track = v.map(Rect(10., 0., 600., 2.), [0., 0.]);
    assert!(track.0 >= 44.);
    assert!(idle.frames >= 180 && idle.rate >= 60.)
}
#[test]
fn touching_language_rows_changes_the_visible_title() {
    let mut m = menu();
    let art = Art::load();
    let v = Viewport::phone(960., 540., [0.; 4], 160);
    assert_eq!(v.footer_lift, 32.);
    for (x, y, act) in [
        (53., 476., "flag"),
        (72., 405., "lang:ES"),
        (195., 265., "pc:PlayB"),
        (62., 475., "back"),
        (50., 476., "flag"),
        (72., 296., "lang:EN"),
    ] {
        let ui = ui::build(&m, &art, v);
        let h = ui.hit(x, y).unwrap();
        assert_eq!(h.action, act);
        m.activate(&h.action);
    }
    assert!(!m.flags);
    assert_eq!(m.lang.code, "EN");
}

#[test]
fn phone_footer_does_not_move_the_camera_or_centered_art() {
    for (w, h, edges, dpi) in [
        (960., 540., [0.; 4], 160),
        (1068., 480., [48., 0., 0., 0.], 160),
        (2400., 1080., [0., 0., 65., 0.], 420),
        (1280., 720., [0., 0., 0., 82.], 220),
    ] {
        let authored = Viewport::new(w, h, edges);
        let v = Viewport::phone(w, h, edges, dpi);
        assert_eq!(authored.cover(960., 540.), v.cover(960., 540.));
        for anchor in [[0., 0.5], [1., 0.]] {
            assert_eq!(
                v.map(Rect(1100., 70., 680., 230.), anchor),
                authored.map(Rect(1100., 70., 680., 230.), anchor)
            );
        }
        let flag = v.map(Rect(34., 982., 204., 66.), [0., 1.]);
        assert!(h - flag.1 - flag.3 + 0.001 >= (48. * dpi as f32 / 160.).min(v.safe.3 / 8.));
        assert!(flag.0 >= edges[0] && flag.0 + flag.2 <= w - edges[2]);
    }
}

#[test]
fn difficulty_locks_share_state_paint_and_hit_testing() {
    let mut m = menu();
    m.go("SecondPart");
    m.p.owned.extend(["Impossible".into(), "Hollow".into()]);
    let art = Art::load();
    let v = Viewport::phone(960., 540., [0.; 4], 160);
    for key in ["Option_Dark", "Option_ExtraLocks", "Option_Granny"] {
        m.p.set(key, 0.)
    }
    for level in [0, 1, 2, 3, 4, 5, 1] {
        m.p.set("DiffSlider", level as f32);
        let display = ui::build(&m, &art, v);
        for (key, minimum) in [
            ("Option_Granny", 3),
            ("Option_Dark", 3),
            ("Option_ExtraLocks", 2),
        ] {
            let locked = level >= minimum;
            assert_eq!(m.p.on(key), locked);
            assert_eq!(
                display
                    .hits
                    .iter()
                    .any(|h| h.action == format!("toggle:{key}")),
                !locked
            );
            let r = &m.scene.panels["SecondPart"]
                .iter()
                .find(|r| r.path == format!("SecondPart/{key}/Background"))
                .unwrap()
                .rect;
            let rect = v.map(Rect::from(*r), [0., 0.5]);
            let q = display
                .quads
                .iter()
                .find(|q| q.xy == [rect.0, rect.1, rect.2, rect.3])
                .unwrap();
            assert_eq!(
                q.color,
                if locked {
                    crate::paint::color("999999ff")
                } else {
                    crate::paint::WHITE
                }
            );
            if locked {
                m.activate(&format!("toggle:{key}"));
                assert!(m.p.on(key));
                assert_eq!(m.p.val(key), 0.)
            }
        }
    }
}
#[test]
fn preset_positions_roundtrip_existing_ids() {
    let mut m = menu();
    for (pos, (id, label)) in [
        (0, "in order"),
        (6, "Random"),
        (1, "1"),
        (2, "2"),
        (3, "3"),
        (4, "4"),
        (5, "5"),
    ]
    .into_iter()
    .enumerate()
    {
        m.slide("PresetSlider", pos as f32 / 6.);
        assert_eq!(m.p.val("PresetSlider"), id as f32);
        assert_eq!(
            m.slide_label("PresetSlider"),
            format!("Item Preset Chooser ({label})")
        );
        let reloaded: Profile =
            serde_json::from_value(serde_json::to_value(&m.p).unwrap()).unwrap();
        assert_eq!(reloaded.slider_fraction("PresetSlider"), pos as f32 / 6.);
    }
}
#[test]
fn buttons_fire_on_down_and_slider_owns_its_finger() {
    use crate::{
        paint::Hit,
        touch::{Response::*, Touch},
    };
    let mut t = Touch::default();
    let mut h = Hit {
        rect: Rect(10., 10., 40., 40.),
        action: "back".into(),
        track: None,
    };
    assert_eq!(t.down(2, 30., Some(&h)), Some(Activate("back".into())));
    assert!(t.motion(2, 30., true).is_none());
    h.action = "slide:DiffSlider".into();
    h.track = Some(Rect(10., 10., 40., 2.));
    assert_eq!(
        t.down(3, 30., Some(&h)),
        Some(Slide("DiffSlider".into(), 0.5, false))
    );
    assert!(t.motion(8, 10., true).is_none());
    assert_eq!(
        t.motion(3, 64., true),
        Some(Slide("DiffSlider".into(), 1., true))
    );
    assert!(t.dragging().is_none());
    t.down(5, 32., Some(&h));
    t.cancel();
    assert!(t.motion(5, 40., true).is_none());
}
#[test]
fn meter_measures_submitted_intervals_not_a_target() {
    use crate::pacing::{FrameCap, FrameMeter, Reading};
    use std::time::{Duration, Instant};
    let start = Instant::now();
    let mut m = FrameMeter::default();
    for i in 0..=20 {
        m.presented(start + Duration::from_millis(i * 25))
    }
    assert_eq!(m.reading(true), Reading::Fps(40));
    assert_eq!(m.reading(false), Reading::Idle);
    m.reset();
    assert_eq!(m.reading(true), Reading::Sampling);
    let mut c = FrameCap::default();
    assert!(c.due(start, 30));
    assert!(!c.due(start + Duration::from_millis(16), 30));
    assert!(c.due(start + Duration::from_millis(34), 30));
    assert!(c.due(start + Duration::from_millis(35), 0));
    let v = Viewport::phone(1068., 480., [48., 0., 0., 0.], 160);
    let d = crate::paint::fps_bar(v, Reading::Fps(40));
    assert!(d.quads.iter().all(|q| q.page.is_empty()));
    assert!(d.hits.is_empty());
    assert!(d
        .quads
        .iter()
        .all(|q| q.xy[0] >= 48. && q.xy[1] > 0.8 * v.h && q.xy[1] + q.xy[3] <= v.h));
}
