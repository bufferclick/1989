//! Timed mechanisms in the PC book room, courtyard and old house. A station
//! can only release the item assigned to its trigger by the selected preset.
use super::*;
#[derive(Deserialize)]
pub(super) struct Frame(f32, V, [f32; 4]);
impl Body {
    pub(super) fn sample(&mut self, frames: &[Frame], t: f32) {
        let i = frames.partition_point(|f| f.0 < t);
        let a = &frames[i.saturating_sub(1)];
        let b = &frames[i.min(frames.len() - 1)];
        let k = if b.0 > a.0 {
            ((t - a.0) / (b.0 - a.0)).clamp(0., 1.)
        } else {
            0.
        };
        self.shift = add(a.1, scale(sub(b.1, a.1), k));
        let flip = a.2.iter().zip(b.2).map(|(x, y)| x * y).sum::<f32>() < 0.;
        let q: [f32; 4] =
            std::array::from_fn(|j| a.2[j] * (1. - k) + b.2[j] * if flip { -k } else { k });
        let v = [q[0], q[1], q[2]];
        let n = dot(v, v).sqrt();
        self.axis = if n > 1e-6 { scale(v, 1. / n) } else { up() };
        self.angle = 2. * n.atan2(q[3]);
    }
}
#[derive(Deserialize, PartialEq, Copy, Clone)]
#[serde(rename_all = "snake_case")]
pub(super) enum Slot {
    Free,
    Melon,
    Toy,
    Nest,
}
#[derive(Deserialize)]
pub(super) struct BookRoom {
    hz: f32,
    end: f32,
    detach: f32,
    key_at: V,
    motion: Vec<Frame>,
    poses: Vec<i32>,
    triggers: Vec<traversal::Trigger>,
}
impl BookRoom {
    pub(super) fn valid(&self) -> bool {
        self.hz > 0.
            && self.end > self.detach
            && self.detach > 0.
            && !self.motion.is_empty()
            && self.poses.len() == self.motion.len()
            && !self.triggers.is_empty()
    }
}
#[derive(Default)]
pub(super) struct Mechanisms {
    book_placed: bool,
    crawl: Option<f32>,
    pub(super) mom_pose: i32,
    melon_item: Option<usize>,
    toy_item: Option<usize>,
    nest_item: Option<usize>,
    cutting: Option<f32>,
    feeding: Option<f32>,
}
impl Game {
    fn named(&self, kind: &str) -> usize {
        self.level
            .stage
            .props
            .iter()
            .position(|p| p.kind == kind)
            .expect("missing staged mechanism")
    }
    fn show(&mut self, kind: &str, visible: bool) {
        let id = self.named(kind);
        self.bodies[id].hidden = !visible;
    }
    fn drive_part(&mut self, kind: &str, open: bool) {
        let id = self.named(kind);
        self.bodies[id].goal = open;
    }
    fn play_part(&mut self, kind: &str) {
        let i = self.named(kind);
        self.bodies[i].open = 0.;
        self.bodies[i].goal = true;
    }
    pub(super) fn init_mechanisms(&mut self) {
        let slot = self.run.config.preset % 5 * 2 + usize::from(self.run.config.extras);
        let m = &mut self.run.mechanisms;
        for (i, p) in self.level.stage.props.iter().enumerate() {
            if self.bodies[i].hidden {
                continue;
            }
            match p.slots.get(slot) {
                Some(Slot::Melon) => {
                    m.melon_item = Some(i);
                    self.bodies[i].hidden = true;
                }
                Some(Slot::Toy) => {
                    m.toy_item = Some(i);
                    self.bodies[i].hidden = true;
                }
                Some(Slot::Nest) => m.nest_item = Some(i),
                _ => {}
            }
        }
    }
    pub(super) fn nest_blocks(&mut self, i: usize) -> bool {
        let m = &mut self.run.mechanisms;
        if m.nest_item != Some(i) {
            return false;
        }
        if m.feeding.is_none() {
            true
        } else {
            m.nest_item = None;
            false
        }
    }
    pub(super) fn warn_crow(&mut self) {
        self.run.word("The crow is guarding its nest.");
        self.run.sound = Some("HouseCrow");
        let i = self.named("nest_guard");
        self.hear(self.level.stage.props[i].pivot);
    }
    pub(super) fn use_mechanism(&mut self, i: usize, held: i32) -> bool {
        match self.level.stage.props[i].kind.as_str() {
            "wheel_socket" if !self.run.opened[i] => {
                self.run.opened[i] = true;
                self.held = None;
                self.bodies[i].hidden = true;
                self.show("cellar_wheel", true);
                self.drive_part("cellar_gate", true);
                self.drive_part("cellar_wheel", true);
                self.run.sound = Some("HouseUnlock");
                self.run.word("The cellar grille is opening.");
            }
            "book_switch" => {
                self.drive_part("book_lever", true);
                self.drive_part("bookshelf", true);
                self.run.sound = Some("HouseDoor");
            }
            "book_stand" => {
                self.held = None;
                self.show("book_placed", true);
                self.run.mechanisms.book_placed = true;
                self.run.sound = Some("HouseBook");
                self.run.word("Book placed.");
            }
            "cellar_hatch" if !self.run.opened[i] => {
                self.run.opened[i] = true;
                self.bodies[i].goal = true;
                self.held = None;
                self.run.sound = Some("HouseUnlock");
            }
            "feed" if self.run.mechanisms.feeding.is_none() => {
                self.held = None;
                self.show("bird_food", true);
                self.show("crow_nest", false);
                self.show("nest_guard", false);
                self.drive_part("nest", true);
                self.show("crow_out", true);
                self.play_part("crow_out");
                self.run.mechanisms.feeding = Some(0.);
                self.run.sound = Some("HouseCrow");
                self.run.word("The crow is flying to the plate.");
            }
            "nest_guard" | "crow_nest" => self.warn_crow(),
            "secret_switch" => {
                self.drive_part("secret_panel", true);
                self.run.sound = Some("HouseDoor");
            }
            "melon_slot" => {
                self.held = None;
                self.show("melon_placed", true);
                self.run.word("Melon placed.");
            }
            "cutter" if self.run.mechanisms.cutting.is_none() => {
                for k in ["blade", "cutter_base", "cutter"] {
                    self.play_part(k)
                }
                self.show("melon_slot", false);
                self.run.mechanisms.cutting = Some(0.);
                self.run.sound = Some("HouseCutter");
                self.hear(self.level.stage.props[i].pivot);
            }
            "gear_slot" => {
                let gear = match held {
                    17 => "gear_red",
                    18 => "gear_orange",
                    _ => {
                        self.run.word("A cogwheel fits here.");
                        return true;
                    }
                };
                self.show(gear, true);
                self.held = None;
                if ["gear_red", "gear_orange"]
                    .iter()
                    .all(|k| !self.bodies[self.named(k)].hidden)
                {
                    for k in ["gear_red", "gear_orange", "toy_lid"] {
                        self.drive_part(k, true)
                    }
                    if let Some(id) = self.run.mechanisms.toy_item.take() {
                        self.bodies[id].hidden = false;
                    }
                    self.run.word("The compartment is opening.");
                } else {
                    self.run.word("One more cogwheel.");
                }
            }
            _ => return false,
        }
        true
    }
    pub(super) fn check_crawl_trigger(&mut self, p: V, half: f32, r: f32) {
        if self.run.mechanisms.book_placed
            && self.run.mechanisms.crawl.is_none()
            && self
                .level
                .stage
                .book
                .triggers
                .iter()
                .any(|t| t.touches(p, half, r))
        {
            self.run.mechanisms.crawl = Some(0.);
            self.show("mom_hang", false);
            self.show("mom_crawl", true);
            let id = self.named("mom_crawl");
            self.bodies[id].sample(&self.level.stage.book.motion, 0.);
        }
    }
    fn tick_book(&mut self, dt: f32) {
        let Some(was) = self.run.mechanisms.crawl else {
            return;
        };
        let cfg = &self.level.stage.book;
        if was >= cfg.end {
            return;
        }
        let t = (was + dt).min(cfg.end);
        let i = self.named("mom_crawl");
        self.bodies[i].sample(&cfg.motion, t);
        self.run.mechanisms.mom_pose =
            cfg.poses[((t * cfg.hz).round() as usize).min(cfg.poses.len() - 1)];
        self.run.mechanisms.crawl = Some(t);
        // MomCrawlHandle.DetachKey reads CURVERSION. The PC export returns
        // Detach (1) only for version 8; all other versions hide THEN detach.
        if was < cfg.detach && t >= cfg.detach && self.run.config.version == 8 {
            let key = self
                .level
                .stage
                .props
                .iter()
                .position(|p| p.item_id == Some(36))
                .unwrap();
            let b = &mut self.bodies[key];
            b.hidden = false;
            b.awake = true;
            b.shift = sub(cfg.key_at, self.level.stage.props[key].pivot);
        }
        if t >= cfg.end {
            self.bodies[i].hidden = true;
        }
    }
    fn tick_feeder(&mut self, dt: f32) {
        let Some(was) = self.run.mechanisms.feeding else {
            return;
        };
        let t = was + dt;
        let out = self.level.stage.props[self.named("crow_out")].seconds;
        let back = self.level.stage.props[self.named("crow_back")].seconds;
        self.run.mechanisms.feeding = Some(t);
        if was < out && t >= out {
            self.show("crow_out", false);
            self.show("crow_eating", true);
        }
        if was < out + 8. && t >= out + 8. {
            self.show("crow_eating", false);
            self.show("bird_food", false);
            self.show("crow_back", true);
            self.play_part("crow_back");
        }
        if t >= out + 8. + back {
            self.show("crow_back", false);
            self.show("crow_nest", true);
            self.show("nest_guard", true);
            self.run.mechanisms.feeding = None;
        }
    }
    fn tick_cutter(&mut self, dt: f32) {
        let Some(was) = self.run.mechanisms.cutting else {
            return;
        };
        let t = was + dt;
        self.run.mechanisms.cutting = Some(t);
        // First low blade key in the PC clip; CutArea stays off during the return stroke.
        if was < 5. / 6. && t >= 5. / 6. && !self.bodies[self.named("melon_placed")].hidden {
            self.show("melon_placed", false);
            self.show("melon_cut", true);
            if let Some(id) = self.run.mechanisms.melon_item.take() {
                let p = &self.level.stage.props[id];
                let (at, [x, y, z, a]) = p.melon_drop.unwrap();
                let b = &mut self.bodies[id];
                b.hidden = false;
                b.shift = sub(at, p.pivot);
                b.axis = [x, y, z];
                b.angle = a;
                b.awake = true;
            }
            self.run.word("Melon cut.");
        }
        if t >= self.level.stage.props[self.named("blade")].seconds {
            self.show("melon_slot", true);
            self.run.mechanisms.cutting = None;
        }
    }
    pub(super) fn tick_mechanisms(&mut self, dt: f32) {
        self.tick_book(dt);
        self.tick_feeder(dt);
        self.tick_cutter(dt);
    }
}
