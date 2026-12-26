use std::collections::HashMap;
#[derive(Default)]
pub struct Locale {
    pub code: String,
    map: HashMap<String, String>,
    phrases: Vec<(String, String)>,
}
impl Locale {
    pub fn new(code: &str) -> Self {
        let src = match code {
            "RU" => include_str!("../data/locales/RU.txt"),
            "PT" => include_str!("../data/locales/PT.txt"),
            "ZH" => include_str!("../data/locales/ZH.txt"),
            "ES" => include_str!("../data/locales/ES.txt"),
            _ => "",
        };
        let mut map: HashMap<_, _> = src
            .lines()
            .filter_map(|l| l.trim_end().split_once('\t'))
            .map(|(k, v)| (k.to_lowercase(), v.to_owned()))
            .collect();
        if !map.is_empty() {
            map.insert(
                "coming soon".into(),
                match code {
                    "ES" => "Próximamente",
                    "PT" => "Em breve",
                    "ZH" => "即将推出",
                    _ => "Скоро",
                }
                .into(),
            );
        }
        let mut phrases: Vec<_> = map
            .iter()
            .filter(|(k, _)| k.is_ascii())
            .map(|(k, v)| (k.clone(), v.clone()))
            .collect();
        phrases.sort_by_key(|x| std::cmp::Reverse(x.0.len()));
        Self {
            code: code.into(),
            map,
            phrases,
        }
    }
    pub fn tr(&self, s: &str) -> String {
        if self.map.is_empty() {
            return s.into();
        }
        if let Some(v) = self.map.get(&s.trim().to_lowercase()) {
            return if s.len() > 1 && s.chars().all(|c| c.is_ascii_uppercase() || c == ' ') {
                v.to_uppercase()
            } else {
                v.clone()
            };
        }
        let low = s.to_ascii_lowercase();
        let mut out = String::new();
        let mut i = 0;
        while i < s.len() {
            let cur = &s[i..];
            let c = cur.chars().next().unwrap();
            if c.is_ascii_alphabetic() && (i == 0 || !s.as_bytes()[i - 1].is_ascii_alphanumeric()) {
                if let Some((k, v)) = self.phrases.iter().find(|(k, _)| {
                    low[i..].starts_with(k)
                        && !s
                            .as_bytes()
                            .get(i + k.len())
                            .is_some_and(u8::is_ascii_alphanumeric)
                }) {
                    out.push_str(v);
                    i += k.len();
                    continue;
                }
            }
            out.push(c);
            i += c.len_utf8();
        }
        out
    }
}
