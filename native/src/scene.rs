use serde::Deserialize;
use std::collections::BTreeMap;

#[derive(Clone, Debug, Deserialize)]
pub struct Row {
    pub name: String,
    pub parent: i32,
    pub rect: [f32; 4],
    #[serde(default)]
    pub off: bool,
    #[serde(default)]
    pub flip: bool,
    #[serde(default, rename = "flipY")]
    pub flip_y: bool,
    #[serde(default)]
    pub angle: f32,
    pub sprite: Option<String>,
    pub tint: Option<String>,
    pub text: Option<String>,
    #[serde(default)]
    pub size: f32,
    #[serde(default)]
    pub bold: bool,
    #[serde(default)]
    pub underline: bool,
    pub font: Option<String>,
    pub align: Option<String>,
    pub vertical: Option<String>,
    pub ink: Option<String>,
    pub control: Option<String>,
    #[serde(skip)]
    pub path: String,
}
#[derive(Clone, Debug)]
pub struct Product {
    pub id: String,
    pub name: String,
    pub cost: i32,
    pub page: usize,
}
#[derive(Clone, Debug)]
pub struct Badge {
    pub name: String,
    pub desc: String,
    pub icon: String,
}
pub struct Scene {
    pub panels: BTreeMap<String, Vec<Row>>,
    pub products: Vec<Product>,
    pub badges: BTreeMap<String, Badge>,
}
impl Scene {
    pub fn load() -> Self {
        let mut panels: BTreeMap<String, Vec<Row>> =
            serde_json::from_str(include_str!("../data/scene.json"))
                .expect("validated PC menu data");
        for rows in panels.values_mut() {
            for i in 0..rows.len() {
                let r = &rows[i];
                let p = if r.parent < 0 {
                    r.name.clone()
                } else {
                    format!("{}/{}", rows[r.parent as usize].path, r.name)
                };
                rows[i].path = p;
            }
        }
        let shop = &panels["Shop"];
        let products = shop
            .iter()
            .filter_map(|r| {
                let id = r.name.strip_prefix("Product-")?;
                let prefix = format!("{}/", r.path);
                let children = || shop.iter().filter(|c| c.path.starts_with(&prefix));
                Some(Product {
                    id: id.into(),
                    name: children()
                        .find(|x| x.name.starts_with("Buyable_"))?
                        .text
                        .clone()?,
                    cost: 2 * children()
                        .find(|x| x.name == "CountCoins")?
                        .text
                        .as_ref()?
                        .parse::<i32>()
                        .ok()?,
                    page: part(&r.path, "List_")?.parse().ok()?,
                })
            })
            .collect();
        let ach = &panels["ProMenu"];
        let badges = ach
            .iter()
            .filter(|r| r.name == "IconAc")
            .map(|r| {
                let p = r.path.rsplit_once('/').unwrap().0;
                let val = |n: &str| {
                    ach.iter()
                        .find(|x| x.path == format!("{p}/{n}"))
                        .unwrap()
                        .text
                        .clone()
                        .unwrap()
                };
                (
                    p.into(),
                    Badge {
                        name: val("A_Name"),
                        desc: val("A_Desc"),
                        icon: r.sprite.clone().unwrap(),
                    },
                )
            })
            .collect();
        Self {
            panels,
            products,
            badges,
        }
    }
}
pub fn part<'a>(path: &'a str, prefix: &str) -> Option<&'a str> {
    path.split('/').find_map(|s| s.strip_prefix(prefix))
}
