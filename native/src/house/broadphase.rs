//! Conservative moving-collider index. The mesh and exact ray tests stay in
//! local space; doors rotating, drawers moving their contents, and pickups
//! changing slots must update their broad-phase bounds as well.
use super::*;
const WORDS: usize = MAX_PROPS.div_ceil(64);
type Mask = [u64; WORDS];
#[derive(Clone, Copy, PartialEq)]
struct Rect(i32, i32, i32, i32);
impl Rect {
    fn of(p: V, q: V) -> Self {
        Self(
            cell(p[0].min(q[0])),
            cell(p[0].max(q[0])),
            cell(p[2].min(q[2])),
            cell(p[2].max(q[2])),
        )
    }
    fn size(self) -> i64 {
        (i64::from(self.1) - i64::from(self.0) + 1) * (i64::from(self.3) - i64::from(self.2) + 1)
    }
    fn cells(self) -> impl Iterator<Item = (i32, i32)> {
        (self.0..=self.1).flat_map(move |x| (self.2..=self.3).map(move |z| (x, z)))
    }
}
#[derive(Clone, Copy, Default)]
struct Entry {
    axis: V,
    angle: f32,
    shift: V,
    rect: Option<Rect>,
}
pub(super) struct Grid {
    map: HashMap<(i32, i32), Mask>,
    large: Mask,
    last: Vec<Entry>,
}
impl Grid {
    pub fn new(n: usize) -> Self {
        Self {
            map: HashMap::new(),
            large: [0; WORDS],
            last: vec![Entry::default(); n],
        }
    }
    pub fn update(&mut self, id: usize, b: Body, p: V, (local, r): (V, f32)) {
        if r == 0. {
            return;
        }
        let prev = self.last[id];
        if prev.rect.is_some()
            && prev.axis == b.axis
            && prev.shift == b.shift
            && prev.angle == b.angle
        {
            return;
        }
        let c = b.transform(local, p);
        let rect = Rect::of(sub(c, [r + 0.001; 3]), add(c, [r + 0.001; 3]));
        self.last[id] = Entry {
            axis: b.axis,
            shift: b.shift,
            angle: b.angle,
            rect: Some(rect),
        };
        if prev.rect == Some(rect) {
            return;
        }
        let word = id / 64;
        let bit = 1u64 << (id % 64);
        if let Some(old) = prev.rect {
            if old.size() > 128 {
                self.large[word] &= !bit;
            } else {
                for key in old.cells() {
                    if let std::collections::hash_map::Entry::Occupied(mut e) = self.map.entry(key)
                    {
                        e.get_mut()[word] &= !bit;
                        if e.get().iter().all(|&w| w == 0) {
                            e.remove();
                        }
                    }
                }
            }
        }
        if rect.size() > 128 {
            self.large[word] |= bit;
        } else {
            for key in rect.cells() {
                self.map.entry(key).or_default()[word] |= bit;
            }
        }
    }
    pub fn candidates(&self, p: V, q: V) -> impl Iterator<Item = usize> {
        let r = Rect::of(p, q);
        let mut mask = self.large;
        if r.size() > 64 {
            mask.fill(u64::MAX);
            let n = self.last.len();
            for (i, w) in mask.iter_mut().enumerate() {
                *w = match n.saturating_sub(64 * i) {
                    0 => 0,
                    1..64 => (*w) >> (64 - (n - 64 * i)),
                    _ => *w,
                };
            }
            mask[0] &= !1;
        } else {
            for key in r.cells() {
                if let Some(m) = self.map.get(&key) {
                    for (a, b) in mask.iter_mut().zip(m) {
                        *a |= *b
                    }
                }
            }
        }
        mask.into_iter().enumerate().flat_map(|(i, mut bits)| {
            std::iter::from_fn(move || {
                if bits == 0 {
                    return None;
                }
                let j = bits.trailing_zeros() as usize;
                bits &= bits - 1;
                Some(i * 64 + j)
            })
        })
    }
}
