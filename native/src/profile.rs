use crate::scene::{Product, Scene};
use serde::{Deserialize, Serialize};
use std::{
    collections::{BTreeMap, BTreeSet},
    fs, io,
    path::Path,
};
pub const COLORS: [&str; 10] = [
    "Rainbow", "Pink", "Purple", "Red", "Yellow", "Orange", "Green", "Blue", "Gray", "Brown",
];
pub const ITEMS: [&str; 5] = [
    "WeaponKey",
    "CarKey",
    "Screwdriver",
    "ChainCutter",
    "CuttingPliers",
];
pub const WEIGHTS: [u32; 10] = [1, 6, 14, 18, 18, 22, 28, 36, 48, 67];
pub const DIFF: [&str; 6] = ["Easy", "Normal", "Hard", "Extreme", "Impossible", "Hollow"];
pub const ADV: [&str; 9] = [
    "screenMode",
    "resolution",
    "fps",
    "sensitivity",
    "graphicsApi",
    "postProcessing",
    "filmGrain",
    "pauseBlur",
    "sharpening",
];
pub const LANGS: [&str; 5] = ["EN", "RU", "PT", "ES", "ZH"];
pub fn item_name(s: &str) -> &str {
    match s {
        "WeaponKey" => "Weapon Key",
        "CarKey" => "Car Key",
        "ChainCutter" => "Chain Cutter",
        "CuttingPliers" => "Cutting Pliers",
        _ => s,
    }
}
pub fn gate(k: &str) -> Option<&'static str> {
    Some(match k {
        "GrandpaSlider" => "Grandpa",
        "Option_NewStuff" => "Extras",
        "Option_NM" => "NightmareOption",
        "Option_HolidayStuff" => "HolidayStuff",
        "ChasesSlider" => "CC",
        "Option_VarietyItems" => "CustomItemSpawns",
        "VersionSlider" => "VersionControl",
        "GrannyWP" => "GrannyWP",
        "Option_EXTRAP" => "Extra Traps",
        "Option_LavaMode" => "Lava Mode",
        _ => return None,
    })
}
pub fn default_value(k: &str) -> f32 {
    match k {
        "Option_Music"
        | "Option_Granny"
        | "Option_RandomSeed"
        | "Option_Limping"
        | "Option_OcclusionCulling"
        | "DiffSlider"
        | "VolumeSlider"
        | "FOVSlider"
        | "screenMode"
        | "sensitivity"
        | "postProcessing"
        | "filmGrain" => 1.,
        "QualitySlider" => 3.,
        "VersionSlider" => 8.,
        _ => 0.,
    }
}
fn en() -> String {
    "EN".into()
}
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(default)]
pub struct Profile {
    pub lang: String,
    pub seed: i32,
    pub settings: BTreeMap<String, f32>,
    pub units: i32,
    pub owned: BTreeSet<String>,
    pub trophies: BTreeSet<String>,
    pub skins: BTreeMap<String, u32>,
    pub equipped: BTreeMap<String, String>,
}
impl Default for Profile {
    fn default() -> Self {
        Self {
            lang: en(),
            seed: 0,
            settings: Default::default(),
            units: 0,
            owned: Default::default(),
            trophies: Default::default(),
            skins: Default::default(),
            equipped: Default::default(),
        }
    }
}
impl Profile {
    pub fn read(dir: &Path) -> Self {
        let mut p: Self = fs::read(dir.join("menu-v2.json"))
            .ok()
            .and_then(|b| serde_json::from_slice(&b).ok())
            .unwrap_or_default();
        if !LANGS.contains(&p.lang.as_str()) {
            p.lang = en()
        };
        p.units = p.units.max(0);
        p
    }
    pub fn save(&self, dir: &Path) -> io::Result<()> {
        fs::create_dir_all(dir)?;
        let tmp = dir.join("menu-v2.tmp");
        fs::write(&tmp, serde_json::to_vec(self)?)?;
        fs::rename(tmp, dir.join("menu-v2.json"))
    }
    pub fn has(&self, k: &str) -> bool {
        self.owned.contains(k)
    }
    pub fn max(&self, k: &str) -> f32 {
        match k {
            "DiffSlider" => {
                if self.has("Impossible") {
                    if self.has("Hollow") {
                        5.
                    } else {
                        4.
                    }
                } else {
                    3.
                }
            }
            "GrandpaSlider" => {
                if self.has("GrandpaShotgun") {
                    2.
                } else {
                    1.
                }
            }
            "Option_HolidayStuff" | "resolution" | "FOVSlider" => 7.,
            "QualitySlider" | "ChasesSlider" | "screenMode" => 3.,
            "VersionSlider" | "sensitivity" => 8.,
            "GrannyWP" | "graphicsApi" => 2.,
            "PresetSlider" => 6.,
            "OutlinesS" => 10.,
            "fps" => 1000.,
            _ => 1.,
        }
    }
    pub fn val(&self, k: &str) -> f32 {
        self.settings
            .get(k)
            .copied()
            .unwrap_or_else(|| default_value(k))
            .clamp(if k == "sensitivity" { 0.1 } else { 0. }, self.max(k))
    }
    pub fn on(&self, k: &str) -> bool {
        (k == "Option_Dark" && self.val("DiffSlider") >= 3.)
            || (k == "Option_ExtraLocks" && self.val("DiffSlider") >= 2.)
            || self.val(k) > 0.5
    }
    pub fn set(&mut self, k: &str, v: f32) {
        if v.is_finite() {
            let v = match k {
                "VolumeSlider" => (v * 100.).round() / 100.,
                "sensitivity" => (v * 1000.).round() / 1000.,
                _ => v.round(),
            }
            .clamp(if k == "sensitivity" { 0.1 } else { 0. }, self.max(k));
            self.settings.insert(k.into(), v);
        }
    }
    pub fn purchase(&mut self, p: &Product) -> &'static str {
        if self.has(&p.id) {
            return "Purchased!";
        }
        if p.id == "Hollow" && !self.has("Impossible") {
            return "IMPOSSIBLE REQUIRED";
        }
        if p.id == "GrandpaShotgun" && !self.has("Grandpa") {
            return "GRANDPA REQUIRED";
        }
        if self.units < p.cost {
            return "Not enough coins!";
        }
        self.units -= p.cost;
        self.owned.insert(p.id.clone());
        "Purchased!"
    }
    pub fn count(&self, item: &str, color: &str) -> u32 {
        if color == "White" {
            1
        } else {
            *self.skins.get(&format!("{item}:{color}")).unwrap_or(&0)
        }
    }
    pub fn equipped(&self, item: &str) -> &str {
        self.equipped
            .get(item)
            .filter(|c| self.count(item, c) > 0)
            .map(String::as_str)
            .unwrap_or("White")
    }
    pub fn equip(&mut self, item: &str, color: &str) -> bool {
        if ITEMS.contains(&item)
            && (color == "White" || COLORS.contains(&color))
            && self.count(item, color) > 0
        {
            self.equipped.insert(item.into(), color.into());
            true
        } else {
            false
        }
    }
    pub fn roll(&mut self, random: u64) -> Option<(String, String)> {
        if self.units < 1 {
            return None;
        }
        let item = ITEMS[(random as u32 % 5) as usize];
        let mut n = (random >> 32) as u32 % 258;
        let idx = WEIGHTS
            .iter()
            .position(|&w| {
                if n < w {
                    true
                } else {
                    n -= w;
                    false
                }
            })
            .unwrap();
        let color = COLORS[idx];
        self.units -= 1;
        *self.skins.entry(format!("{item}:{color}")).or_default() += 1;
        Some((item.into(), color.into()))
    }
    pub fn product<'a>(&self, s: &'a Scene, id: &str) -> Option<&'a Product> {
        s.products.iter().find(|p| p.id == id)
    }
}
