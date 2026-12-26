//! Read-only Speedrun.com model. Networking lives on a worker; only verified API
//! data is displayed. Tickets prevent late replies replacing a newer selection.
use serde_json::Value;
use std::collections::BTreeMap;
pub const BASE: &str = "https://www.speedrun.com/api/v1/";
pub const GAME: &str = "w6jg0ex6";
#[derive(Clone, Debug)]
pub struct Filter {
    pub id: String,
    pub label: String,
    pub values: Vec<(String, String)>,
    pub default: String,
}
#[derive(Clone, Debug)]
pub struct Category {
    pub id: String,
    pub label: String,
    pub filters: Vec<Filter>,
}
#[derive(Clone, Debug)]
pub struct Run {
    pub place: u64,
    pub runner: String,
    pub time: String,
    pub date: String,
    pub comment: String,
    pub video: String,
    pub url: String,
}
#[derive(Clone, Debug)]
pub enum Request {
    Directory,
    Runs(String),
}
pub enum Reply {
    Directory(Vec<Category>),
    Runs(Vec<Run>),
}
fn s(v: &Value) -> String {
    v.as_str().unwrap_or("").into()
}
fn id(v: &str) -> bool {
    !v.is_empty() && v.len() < 64 && v.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-')
}
pub fn directory(c: Value, vars: Value) -> Result<Vec<Category>, String> {
    let vars = vars["data"].as_array().ok_or("variables")?;
    Ok(c["data"]
        .as_array()
        .ok_or("categories")?
        .iter()
        .filter(|c| c["type"] == "per-game" && id(&s(&c["id"])))
        .map(|c| Category {
            id: s(&c["id"]),
            label: s(&c["name"]),
            filters: vars
                .iter()
                .filter(|v| {
                    v["is-subcategory"] == true
                        && (v["category"].is_null() || v["category"] == c["id"])
                        && matches!(v["scope"]["type"].as_str(), Some("global" | "full-game"))
                        && id(&s(&v["id"]))
                })
                .map(|v| Filter {
                    id: s(&v["id"]),
                    label: s(&v["name"]),
                    values: v["values"]["values"]
                        .as_object()
                        .into_iter()
                        .flatten()
                        .filter(|(k, _)| id(k))
                        .map(|(k, x)| (k.clone(), s(&x["label"])))
                        .collect(),
                    default: s(&v["values"]["default"]),
                })
                .collect(),
        })
        .collect())
}
pub fn runs(v: Value) -> Result<Vec<Run>, String> {
    let d = &v["data"];
    Ok(d["runs"]
        .as_array()
        .ok_or("runs")?
        .iter()
        .take(1000)
        .map(|r| {
            let x = &r["run"];
            let ms = (x["times"]["primary_t"].as_f64().unwrap_or(0.) * 1000.).round() as u64;
            Run {
                place: r["place"].as_u64().unwrap_or(0),
                runner: x["players"]
                    .as_array()
                    .into_iter()
                    .flatten()
                    .map(|p| {
                        p["name"]
                            .as_str()
                            .or_else(|| {
                                d["players"]["data"]
                                    .as_array()?
                                    .iter()
                                    .find(|k| !p["id"].is_null() && k["id"] == p["id"])?["names"]
                                    ["international"]
                                    .as_str()
                            })
                            .unwrap_or("—")
                    })
                    .collect::<Vec<_>>()
                    .join(", "),
                time: format!("{}:{:02}.{:03}", ms / 60000, ms / 1000 % 60, ms % 1000),
                date: x["date"].as_str().unwrap_or("—").into(),
                comment: s(&x["comment"]),
                url: s(&x["weblink"]),
                video: s(&x["videos"]["links"][0]["uri"]),
            }
        })
        .collect())
}
#[derive(Default)]
pub struct Board {
    pub ticket: u64,
    pub cats: Vec<Category>,
    pub selected: usize,
    pub values: BTreeMap<String, String>,
    pub runs: Vec<Run>,
    pub page: usize,
    pub status: String,
}
impl Board {
    pub fn select(&mut self, i: usize) {
        self.selected = i.min(self.cats.len().saturating_sub(1));
        self.values.clear();
        if let Some(c) = self.cats.get(self.selected) {
            for f in &c.filters {
                self.values.insert(f.id.clone(), f.default.clone());
            }
        }
        self.page = 0
    }
    pub fn start(&mut self, directory: bool) -> (u64, Request) {
        self.ticket += 1;
        self.runs.clear();
        self.page = 0;
        self.status = "Loading Speedrun.com…".into();
        let req = if directory || self.cats.is_empty() {
            Request::Directory
        } else {
            let mut u = format!(
                "{BASE}leaderboards/{GAME}/category/{}?embed=players&top=100",
                self.cats[self.selected].id
            );
            for (k, v) in &self.values {
                if id(k) && id(v) {
                    u.push_str(&format!("&var-{k}={v}"))
                }
            }
            Request::Runs(u)
        };
        (self.ticket, req)
    }
}
