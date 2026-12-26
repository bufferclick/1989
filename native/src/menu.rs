use crate::{
    board::{Board, Reply, Request},
    controls::{Board as HudBoard, Command, Editor, HudInput, Phase},
    layout::Viewport,
    locale::Locale,
    profile::*,
    scene::{part, Scene},
};
use std::time::{Duration, Instant};
pub const MODES: [&str; 4] = [
    "Windowed",
    "Fullscreen",
    "Borderless Fullscreen",
    "Exclusive Fullscreen",
];
pub const CAPS: [i32; 9] = [0, 30, 60, 75, 90, 120, 144, 240, 360];
pub const OUTLINES: [&str; 11] = [
    "off", "white", "black", "red", "green", "blue", "yellow", "orange", "cyan", "lime", "magenta",
];
#[derive(Clone, Debug)]
pub enum Dialog {
    None,
    Message(String, String, String),
    Quit,
    Account,
    Board,
    Run(usize),
    Choices {
        title: String,
        choices: Vec<(String, String)>,
        page: usize,
        board: bool,
    },
    Number {
        key: String,
        text: String,
    },
}
#[derive(Clone, Debug)]
pub enum Effect {
    LoadHouse,
    Save,
    Click(&'static str),
    Mix,
    Quit,
    Open(String),
    Fetch(u64, Request),
}
pub struct Menu {
    pub scene: Scene,
    pub p: Profile,
    pub lang: Locale,
    pub editor: Editor,
    pub hud_input: HudInput,
    pub test_feedback: Option<&'static str>,
    pub aim: [f32; 2],
    pub game: Option<crate::house::Game>,
    pub panel: &'static str,
    pub shop: &'static str,
    pub page: i32,
    pub ach: i32,
    pub flags: bool,
    pub dialog: Dialog,
    pub draft: Profile,
    pub notice: Option<(String, Instant)>,
    pub reward: Option<(String, String)>,
    pub capsule_end: Option<Instant>,
    pub board: Board,
    pub revision: u64,
    rng: u64,
    run_index: u32,
}
impl Menu {
    pub fn new(p: Profile) -> Self {
        let lang = Locale::new(&p.lang);
        let rng = std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .unwrap_or_default()
            .as_nanos() as u64
            | 1;
        Self {
            scene: Scene::load(),
            editor: Editor::open(&p.touch_layout),
            hud_input: Default::default(),
            test_feedback: None,
            aim: [0.5; 2],
            game: None,
            p,
            lang,
            panel: "FirstPart",
            shop: "ShopMain",
            page: 1,
            ach: 1,
            flags: false,
            dialog: Dialog::None,
            draft: Profile::default(),
            notice: None,
            reward: None,
            capsule_end: None,
            board: Board::default(),
            revision: 1,
            rng,
            run_index: 0,
        }
    }
    pub fn start_house(&mut self) {
        let cfg = crate::house::RunConfig::profile(&self.p, self.rng as u32, self.run_index);
        self.rng = self.rng.wrapping_mul(6364136223846793005).wrapping_add(1);
        self.run_index = self.run_index.wrapping_add(1);
        if let Some(game) = &mut self.game {
            game.begin(cfg);
            self.go("House");
            self.revision += 1
        }
    }
    pub fn go(&mut self, where_: &'static str) {
        self.cancel_contacts();
        self.panel = where_;
        self.dialog = Dialog::None;
        self.flags = false;
        self.notice = None;
        self.reward = None;
        self.capsule_end = None;
    }
    pub fn say(&mut self, s: impl Into<String>) {
        self.notice = Some((s.into(), Instant::now() + Duration::from_millis(2300)))
    }
    pub fn tick(&mut self, t: Instant) -> Vec<Effect> {
        if self.notice.as_ref().is_some_and(|n| n.1 <= t) {
            self.notice = None;
            self.revision += 1
        }
        if self.capsule_end.is_some_and(|e| e <= t) {
            self.capsule_end = None;
            self.revision += 1;
            return vec![Effect::Click("LandBall")];
        }
        vec![]
    }
    pub fn name(&self) -> &str {
        match &self.dialog {
            Dialog::None => {
                if self.panel == "Shop" {
                    self.shop
                } else {
                    self.panel
                }
            }
            Dialog::Message(t, ..) => t,
            Dialog::Quit => "Quit?",
            Dialog::Account => "Game Jolt",
            Dialog::Board => "Leaderboard",
            Dialog::Run(_) => "Run",
            Dialog::Choices { title, .. } => title,
            Dialog::Number { key, .. } => key,
        }
    }
    fn back(&mut self) {
        match self.dialog {
            Dialog::Run(_) | Dialog::Choices { board: true, .. } => {
                self.dialog = Dialog::Board;
                return;
            }
            Dialog::None => {}
            _ => {
                self.board.ticket += 1;
                self.dialog = Dialog::None;
                return;
            }
        }
        if self.flags {
            self.flags = false;
            return;
        }
        match (self.panel, self.shop) {
            ("House", _) if self.game.as_ref().is_some_and(|g| g.run.terminal()) => {
                self.go("FirstPart")
            }
            ("House", _) => self.go("HousePause"),
            ("HousePause", _) => self.go("House"),
            ("HouseLoading", _) => self.go("LoadItUpPart"),
            ("FirstPart", _) => self.dialog = Dialog::Quit,
            ("Advanced", _) => self.go("PartVisuals"),
            ("PartVisuals" | "LoadItUpPart", _) => self.go("SecondPart"),
            ("Shop", "InventorySkins") => self.shop = "ShopItemSkins",
            ("Shop", "ShopItemSkins") => {
                self.shop = "ShopMain";
                self.capsule_end = None;
                self.reward = None
            }
            _ => self.go("FirstPart"),
        }
    }
    fn message(&mut self, t: &str, b: &str, i: &str) {
        self.dialog = Dialog::Message(t.into(), b.into(), i.into())
    }
    fn choices(&mut self, title: &str, choices: Vec<(String, String)>, board: bool) {
        self.dialog = Dialog::Choices {
            title: title.into(),
            choices,
            page: 0,
            board,
        }
    }
    fn request(&mut self, dir: bool) -> Effect {
        let (t, r) = self.board.start(dir);
        Effect::Fetch(t, r)
    }
    pub fn reply(&mut self, t: u64, r: Result<Reply, String>) -> Vec<Effect> {
        if t != self.board.ticket {
            return vec![];
        }
        self.revision += 1;
        match r {
            Ok(Reply::Directory(c)) => {
                self.board.cats = c;
                if self.board.cats.is_empty() {
                    self.board.status = "No data.".into()
                } else {
                    self.board.select(self.board.selected);
                    return vec![self.request(false)];
                }
            }
            Ok(Reply::Runs(r)) => {
                self.board.runs = r;
                self.board.status = if self.board.runs.is_empty() {
                    "No verified runs in this category.".into()
                } else {
                    String::new()
                }
            }
            Err(_) => self.board.status = "Could not connect to Speedrun.com. Try Refresh.".into(),
        }
        vec![]
    }
    pub fn cancel_contacts(&mut self) {
        self.editor.cancel_contact();
        self.hud_input.clear();
        if let Some(g) = &mut self.game {
            g.last = None;
        }
    }
    pub fn hud_contact(&mut self, v: Viewport, phase: Phase, id: i32, x: f32, y: f32) -> bool {
        if self.panel == "ControlsEditor" {
            if self
                .editor
                .contact(crate::controls_view::editor_board(v), phase, id, x, y)
            {
                self.revision += 1;
                return true;
            }
            return false;
        }
        if !matches!(self.panel, "ControlTest" | "House") {
            return false;
        }
        self.hud_input.in_house = self.panel == "House";
        if self.hud_input.in_house {
            if let Some(game) = &self.game {
                self.hud_input.visible_buttons = crate::controls::Button::ALL
                    .into_iter()
                    .filter(|&b| game.shows(b))
                    .fold(0, |m, b| m | (1 << b as u32));
            }
        }
        let board = HudBoard::live(v);
        if let Some(cmd) = self
            .hud_input
            .contact(&self.p.touch_layout, board, phase, id, x, y)
        {
            if self.panel == "House" {
                let sensitivity = self.p.val("sensitivity");
                if let Some(g) = &mut self.game {
                    match cmd {
                        Command::Pause => self.go("HousePause"),
                        Command::Look(d) if g.run.playing() => g.look(d, sensitivity),
                        Command::Button(b, true) => g.press(b),
                        _ => {}
                    }
                }
                self.revision += 1;
                return true;
            }
            match cmd {
                Command::Pause => self.go("FirstPart"),
                Command::Button(b, true) => self.test_feedback = Some(b.label()),
                Command::Move(_) => self.test_feedback = Some("Move"),
                Command::Look(delta) => {
                    self.test_feedback = Some("Swipe to look");
                    self.aim[0] =
                        (self.aim[0] + delta[0] * board.rect.3 / board.rect.2).clamp(0.08, 0.92);
                    self.aim[1] = (self.aim[1] + delta[1]).clamp(0.12, 0.9);
                }
                Command::Button(_, false) => {}
            }
            self.revision += 1
        }
        true
    }
    pub fn slide(&mut self, k: &str, f: f32) {
        if matches!(k, "hudSize" | "hudOpacity") {
            if self.panel != "ControlsEditor" {
                return;
            }
            self.editor
                .layout
                .adjust(self.editor.selected, k == "hudSize", f)
        } else if k == "sensitivity" {
            self.draft.set(k, 0.1 + 7.9 * f)
        } else {
            self.p.move_slider(k, f)
        }
        self.revision += 1;
    }
    pub fn activate(&mut self, action: &str) -> Vec<Effect> {
        let mut fx = vec![Effect::Click("ButtonClick")];
        self.revision += 1;
        let (act, arg) = action.split_once(':').unwrap_or((action, ""));
        match act {
            "resumeHouse" if self.panel == "HousePause" => self.go("House"),
            "leaveHouse"
                if self.panel == "HousePause"
                    || self.panel == "House"
                        && self.game.as_ref().is_some_and(|g| g.run.terminal()) =>
            {
                self.go("FirstPart")
            }
            "controls" => {
                self.go("ControlsEditor");
                self.editor = Editor::open(&self.p.touch_layout);
            }
            "hudNext" | "hudPrev" if self.panel == "ControlsEditor" => {
                self.editor.cycle(if act == "hudNext" { 1 } else { -1 })
            }
            "hudReset" if self.panel == "ControlsEditor" => {
                self.editor.layout = Default::default();
                self.editor.cancel_contact();
            }
            "hudSave" | "hudTest" if self.panel == "ControlsEditor" => {
                self.p.touch_layout = self.editor.layout.clone();
                fx.push(Effect::Save);
                if act == "hudTest" {
                    self.go("ControlTest");
                    self.aim = [0.5; 2];
                    self.test_feedback = None;
                } else {
                    self.go("FirstPart");
                    self.say("Layout saved");
                }
            }
            "back" => self.back(),
            "close" => {
                self.board.ticket += 1;
                self.dialog = Dialog::None
            }
            "exit" => fx.push(Effect::Quit),
            "open" => {
                if arg.starts_with("https://") {
                    fx.push(Effect::Open(arg.into()))
                }
            }
            "flag" => self.flags = !self.flags,
            "lang" => {
                if LANGS.contains(&arg) {
                    self.p.lang = arg.into();
                    self.lang = Locale::new(arg);
                    self.flags = false;
                    fx.push(Effect::Save)
                }
            }
            "toggle" => {
                if self.p.required(arg) {
                    self.say("Required by this difficulty.")
                } else {
                    self.p.set(arg, (!self.p.on(arg)) as u8 as f32);
                    fx.push(Effect::Save)
                }
            }
            "equip" => {
                if let Some((i, c)) = arg.split_once(':') {
                    if self.p.equip(i, c) {
                        fx.push(Effect::Save);
                        self.dialog = Dialog::None
                    } else {
                        self.say("Unlock this color in the Toy Capsule.")
                    }
                }
            }
            "inventory" => self.choices(
                item_name(arg),
                std::iter::once("White")
                    .chain(COLORS)
                    .map(|c| {
                        (
                            format!(
                                "{} · {}",
                                if c == "White" { "Default" } else { c },
                                self.p.count(arg, c)
                            ),
                            format!("equip:{arg}:{c}"),
                        )
                    })
                    .collect(),
                false,
            ),
            "hint" => {
                if let Some(r) = self.scene.panels[self.panel].iter().find(|r| r.name == arg) {
                    let body = r.text.clone().unwrap_or_default();
                    self.message("Game Info", &body, "")
                }
            }
            "badge" => {
                if let Some(b) = self.scene.badges.get(arg).cloned() {
                    let s = if self.p.trophies.contains(&b.icon) {
                        "Unlocked"
                    } else {
                        "Locked"
                    };
                    self.message(&b.name, &format!("{}\n\n{s}", b.desc), &b.icon)
                }
            }
            "buy" => {
                if let Some(p) = self.scene.products.iter().find(|p| p.id == arg) {
                    let old = self.p.units;
                    let msg = self.p.purchase(p);
                    if old != self.p.units {
                        fx.push(Effect::Click("Purchase"));
                        fx.push(Effect::Save)
                    }
                    self.say(msg)
                }
            }
            "pc" => match arg {
                "PlayB" => self.go("SecondPart"),
                "ContinueB" => {
                    if self.panel == "SecondPart" {
                        self.go("LoadItUpPart")
                    } else {
                        self.go("HouseLoading");
                        fx.push(Effect::LoadHouse);
                    }
                }
                "Visuals" => self.go("PartVisuals"),
                "Back" | "BackB" => self.back(),
                "ShopB" => {
                    self.page = 1;
                    self.shop = "ShopMain";
                    self.go("Shop")
                }
                "Pro" => {
                    self.ach = 1;
                    self.go("ProMenu")
                }
                "QuitB" => self.dialog = Dialog::Quit,
                "GameJolt" => self.dialog = Dialog::Account,
                "Speedrun.com" => {
                    self.dialog = Dialog::Board;
                    fx.push(self.request(self.board.cats.is_empty()))
                }
                "ArrowBack" | "ArrowNext" => {
                    let n = if arg == "ArrowNext" { 1 } else { -1 };
                    if self.panel == "Shop" {
                        self.page = (self.page + n).clamp(1, 5)
                    } else {
                        self.ach = (self.ach + n).clamp(1, 4)
                    }
                }
                "ButtonToyCapsule" => self.shop = "ShopItemSkins",
                "InventoryB" => self.shop = "InventorySkins",
                "InsertCoinB" => {
                    if self.capsule_end.is_none() {
                        self.rng ^= self.rng << 13;
                        self.rng ^= self.rng >> 7;
                        self.rng ^= self.rng << 17;
                        self.reward = self.p.roll(self.rng);
                        if self.reward.is_some() {
                            fx.push(Effect::Save);
                            fx.push(Effect::Click("InsertCoin1"));
                            self.capsule_end = Some(
                                Instant::now()
                                    + Duration::from_millis(if self.p.on("skip") {
                                        0
                                    } else {
                                        850
                                    }),
                            )
                        } else {
                            self.say("Not enough coins!")
                        }
                    }
                }
                "TypeSeedButton" => {
                    self.dialog = Dialog::Number {
                        key: "seed".into(),
                        text: self.p.seed.to_string(),
                    }
                }
                _ => {}
            },
            "advanced" => {
                self.draft = self.p.clone();
                self.go("Advanced")
            }
            "reset" => self.draft = Profile::default(),
            "apply" => {
                for k in ADV.into_iter().chain(["fxaa"]) {
                    self.p.set(k, self.draft.val(k))
                }
                self.go("PartVisuals");
                fx.push(Effect::Save)
            }
            "effect" => self.draft.set(arg, (!self.draft.on(arg)) as u8 as f32),
            "mode" => self.choices(
                "Screen Mode",
                MODES
                    .iter()
                    .enumerate()
                    .map(|(i, m)| (m.to_string(), format!("set:screenMode:{i}")))
                    .collect(),
                false,
            ),
            "caps" => self.choices(
                "FPS Cap",
                CAPS.iter()
                    .map(|c| {
                        (
                            if *c == 0 {
                                "Unlimited".into()
                            } else {
                                c.to_string()
                            },
                            format!("set:fps:{c}"),
                        )
                    })
                    .collect(),
                false,
            ),
            "set" => {
                if let Some((k, v)) = arg.split_once(':') {
                    if let Ok(v) = v.parse() {
                        self.draft.set(k, v);
                        self.dialog = Dialog::None
                    }
                }
            }
            "step" => {
                if let Some((k, d)) = arg.split_once(':') {
                    let n = self.draft.max(k) as i32 + 1;
                    self.draft.set(
                        k,
                        (self.draft.val(k) as i32 + d.parse::<i32>().unwrap_or(0)).rem_euclid(n)
                            as f32,
                    )
                }
            }
            "fps" => {
                self.dialog = Dialog::Number {
                    key: "fps".into(),
                    text: self.draft.val("fps").to_string(),
                }
            }
            "digit" => {
                if let Dialog::Number { key, text } = &mut self.dialog {
                    match arg {
                        "del" => {
                            text.pop();
                        }
                        "sign" if key == "seed" => {
                            if text.starts_with('-') {
                                text.remove(0);
                            } else {
                                text.insert(0, '-')
                            }
                        }
                        "save" => {
                            if let Ok(v) = text.parse::<i32>() {
                                if key == "seed" {
                                    self.p.seed = v;
                                    self.p.set("Option_RandomSeed", 0.);
                                    fx.push(Effect::Save)
                                } else {
                                    self.draft.set("fps", v as f32)
                                }
                                self.dialog = Dialog::None
                            } else {
                                self.say("Enter a 32-bit integer.")
                            }
                        }
                        d if d.len() == 1
                            && d.as_bytes()[0].is_ascii_digit()
                            && text.len() < 11 =>
                        {
                            if text == "0" {
                                text.clear()
                            }
                            text.push_str(d)
                        }
                        _ => {}
                    }
                }
            }
            "choicepage" => {
                if let Dialog::Choices { page, choices, .. } = &mut self.dialog {
                    *page = (*page as i32 + arg.parse::<i32>().unwrap_or(0))
                        .clamp(0, (choices.len().saturating_sub(1) / 10) as i32)
                        as usize
                }
            }
            "refresh" => fx.push(self.request(true)),
            "category" => self.choices(
                "Category",
                self.board
                    .cats
                    .iter()
                    .enumerate()
                    .map(|(i, c)| (c.label.clone(), format!("cat:{i}")))
                    .collect(),
                true,
            ),
            "cat" => {
                self.board.select(arg.parse().unwrap_or(0));
                self.dialog = Dialog::Board;
                fx.push(self.request(false))
            }
            "filters" => {
                if let Some(c) = self.board.cats.get(self.board.selected) {
                    self.choices(
                        "Filters",
                        c.filters
                            .iter()
                            .map(|f| {
                                (
                                    format!(
                                        "{}: {}",
                                        f.label,
                                        f.values
                                            .iter()
                                            .find(|x| Some(&x.0) == self.board.values.get(&f.id))
                                            .map_or("All", |v| &v.1)
                                    ),
                                    format!("filter:{}", f.id),
                                )
                            })
                            .collect(),
                        true,
                    )
                }
            }
            "filter" => {
                if let Some(f) = self
                    .board
                    .cats
                    .get(self.board.selected)
                    .and_then(|c| c.filters.iter().find(|f| f.id == arg))
                {
                    let name = f.label.clone();
                    let opts = std::iter::once((String::new(), "All".into()))
                        .chain(f.values.clone())
                        .map(|(v, l)| (l, format!("filterval:{arg}:{v}")))
                        .collect();
                    self.choices(&name, opts, true)
                }
            }
            "filterval" => {
                if let Some((k, v)) = arg.split_once(':') {
                    self.board.values.insert(k.into(), v.into());
                    self.dialog = Dialog::Board;
                    fx.push(self.request(false))
                }
            }
            "run" => {
                if let Ok(i) = arg.parse::<usize>() {
                    if i < self.board.runs.len() {
                        self.dialog = Dialog::Run(i)
                    }
                }
            }
            "boardpage" => {
                self.board.page = (self.board.page as i32 + arg.parse::<i32>().unwrap_or(0))
                    .clamp(0, self.board.runs.len().saturating_sub(1) as i32 / 10)
                    as usize
            }
            _ => {}
        }
        fx.push(Effect::Mix);
        fx
    }
    pub fn slide_label(&self, k: &str) -> String {
        let v = self.p.val(k) as usize;
        match k {
            "VolumeSlider" => "Audio volume".into(),
            "DiffSlider" => format!("Difficulty - {}", DIFF[v]),
            "PresetSlider" => format!(
                "Item Preset Chooser ({})",
                ["in order", "1", "2", "3", "4", "5", "Random"][v]
            ),
            "FOVSlider" => format!(
                "Field of view ({}f{})",
                60 + 5 * v,
                if v == 1 { " - Default" } else { "" }
            ),
            "QualitySlider" => format!(
                "Texture quality ({})",
                ["very low", "low", "medium", "high"][v]
            ),
            "OutlinesS" => format!("Outlines ({})", OUTLINES[v]),
            "GrandpaSlider" => format!(
                "Grandpa ({})",
                ["off", "on with cane", "on with shotgun"][v]
            ),
            "Option_HolidayStuff" => format!(
                "H.D : {}",
                [
                    "Off",
                    "Christmas",
                    "Halloween",
                    "Valentines",
                    "Easter",
                    "Summer",
                    "St. Patrick",
                    "Pride"
                ][v]
            ),
            "ChasesSlider" => format!("Chase Music ({})", ["default", "1", "2", "3"][v]),
            "GrannyWP" => format!("Granny Weapon ({})", ["Bat", "Cane", "Pepper spray"][v]),
            "VersionSlider" => format!("Game Version (1.{v})"),
            _ => k.into(),
        }
    }
    pub fn camera(&self) -> &'static str {
        match self.panel {
            "FirstPart" => "hall",
            "ProMenu" => "achievements",
            "Shop" if self.shop == "ShopMain" => "shop",
            "Shop" => "capsule",
            "LoadItUpPart" => "tips",
            _ => "options",
        }
    }
    pub fn visible(&self, r: &crate::scene::Row, parent: Option<&crate::scene::Row>) -> bool {
        let Some(p) = parent else { return true };
        let n = r.name.as_str();
        if p.control.as_deref() == Some("slider")
            && matches!(n, "Background" | "Fill Area" | "Handle Slide Area")
        {
            return false;
        }
        if n == "Checkmark" {
            let k = r.path.rsplit('/').nth(2).unwrap_or("");
            return if let Some(item) = part(&r.path, "Item_") {
                self.p.equipped(item) == k.trim_start_matches("Option")
            } else {
                self.p.on(k)
            };
        }
        match self.panel {
            "SecondPart" => {
                if let Some(g) = gate(n) {
                    return self.p.has(g);
                }
                match n {
                    "Option_Slendrina" => return self.p.trophies.contains("Ach_6"),
                    "PresetSlider" => {
                        return !(self.p.has("CustomItemSpawns")
                            && self.p.on("Option_VarietyItems"))
                    }
                    "SeedSystemStuff" => {
                        return self.p.has("CustomItemSpawns") && self.p.on("Option_VarietyItems")
                    }
                    "SeedNumber" => return true,
                    "TypeSeed" | "SaveEnterSeed" => return false,
                    _ if p.name == "DifficultiesBox" => {
                        return n == format!("{}Holder", DIFF[self.p.val("DiffSlider") as usize])
                    }
                    _ => {}
                }
            }
            "ProMenu" => match n {
                "List1" | "List2" | "List3" | "List4" => return n == format!("List{}", self.ach),
                "ArrowBack" => return self.ach > 1,
                "ArrowNext" => return self.ach < 4,
                "RouteAchievementsNotice" => return self.ach == 2 || self.ach == 4,
                _ => {}
            },
            "Shop" => match n {
                "ShopMain" | "ShopItemSkins" | "InventorySkins" => return n == self.shop,
                "ArrowBack" => return self.page > 1,
                "ArrowNext" => return self.page < 5,
                "CoverShotgunOption" => return !self.p.has("Grandpa"),
                "CoverHollowOption" => return !self.p.has("Impossible"),
                "CoverPurchase" => return self.p.has(part(&r.path, "Product-").unwrap_or("")),
                "GotNewItemText" => return self.reward.is_some() && self.capsule_end.is_none(),
                "ShopT" | "HowToEarn" | "CoinHolder" => return self.shop != "InventorySkins",
                n if n.starts_with("List_") => return n == format!("List_{}", self.page),
                _ => {}
            },
            _ => {}
        }
        !r.off
    }
}
