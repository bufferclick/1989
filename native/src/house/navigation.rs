//! Pathfinding over the original agent's DNAV surface, not a 2-D grid.
use super::{add, dot, scale, sub, V};
use serde::Deserialize;
use std::{cmp::Reverse, collections::BinaryHeap};
#[derive(Deserialize)]
pub struct Portal(usize, f32, f32, f32);
#[derive(Deserialize)]
pub struct Nav {
    pub polys: Vec<Vec<V>>,
    links: Vec<Vec<Portal>>,
    #[serde(skip)]
    centers: Vec<V>,
}
fn closest(p: V, a: V, b: V, c: V) -> V {
    let (ab, ac, ap) = (sub(b, a), sub(c, a), sub(p, a));
    let (d1, d2) = (dot(ab, ap), dot(ac, ap));
    if d1 <= 0. && d2 <= 0. {
        return a;
    }
    let bp = sub(p, b);
    let (d3, d4) = (dot(ab, bp), dot(ac, bp));
    if d3 >= 0. && d4 <= d3 {
        return b;
    }
    let vc = d1 * d4 - d3 * d2;
    if vc <= 0. && d1 >= 0. && d3 <= 0. {
        return add(a, scale(ab, d1 / (d1 - d3)));
    }
    let cp = sub(p, c);
    let (d5, d6) = (dot(ab, cp), dot(ac, cp));
    if d6 >= 0. && d5 <= d6 {
        return c;
    }
    let vb = d5 * d2 - d1 * d6;
    if vb <= 0. && d2 >= 0. && d6 <= 0. {
        return add(a, scale(ac, d2 / (d2 - d6)));
    }
    let va = d3 * d6 - d5 * d4;
    if va <= 0. && d4 >= d3 && d5 >= d6 {
        return add(b, scale(sub(c, b), (d4 - d3) / ((d4 - d3) + (d5 - d6))));
    }
    let den = va + vb + vc;
    if den.abs() < 1e-12 {
        return a;
    }
    add(a, add(scale(ab, vb / den), scale(ac, vc / den)))
}
fn distance(a: V, b: V) -> f32 {
    let v = sub(a, b);
    dot(v, v).sqrt()
}
impl Nav {
    pub(super) fn prepare(&mut self) -> Result<(), String> {
        let n = self.polys.len();
        if !(1..20_000).contains(&n)
            || self.links.len() != n
            || self.links.iter().flatten().any(|e| e.0 >= n)
        {
            return Err("Invalid PC navigation links".into());
        }
        for v in &self.polys {
            if !(3..=6).contains(&v.len()) || v.iter().flatten().any(|x| !x.is_finite()) {
                return Err("Invalid PC navigation polygon".into());
            }
            self.centers.push(scale(
                v.iter().copied().fold([0.; 3], add),
                1. / v.len() as f32,
            ))
        }
        Ok(())
    }
    pub fn nearest(&self, p: V) -> (usize, V) {
        let mut best = (f32::INFINITY, 0, p);
        for (i, v) in self.polys.iter().enumerate() {
            for j in 2..v.len() {
                let q = closest(p, v[0], v[j - 1], v[j]);
                let d = sub(p, q);
                let cost = dot(d, d);
                if cost < best.0 {
                    best = (cost, i, q)
                }
            }
        }
        (best.1, best.2)
    }
    pub fn route(&self, from: V, to: V) -> Vec<V> {
        let (src, _) = self.nearest(from);
        let (end, target) = self.nearest(to);
        if src == end {
            return vec![target];
        }
        let heuristic = |n: usize| distance(self.centers[n], self.centers[end]);
        let mut open = BinaryHeap::from([Reverse((0u32, src))]);
        let mut cost = vec![f32::INFINITY; self.polys.len()];
        let mut parent = vec![None; cost.len()];
        cost[src] = 0.;
        while let Some(Reverse((_, n))) = open.pop() {
            if n == end {
                let mut rev = vec![target];
                let mut node = n;
                while let Some((prev, mid)) = parent[node] {
                    rev.push(mid);
                    node = prev
                }
                rev.reverse();
                return rev;
            }
            for portal in &self.links[n] {
                let next = portal.0;
                let mid = [portal.1, portal.2, portal.3];
                let v =
                    cost[n] + distance(self.centers[n], mid) + distance(mid, self.centers[next]);
                if v < cost[next] {
                    cost[next] = v;
                    parent[next] = Some((n, mid));
                    open.push(Reverse(((v + heuristic(next)).to_bits(), next)))
                }
            }
        }
        vec![]
    }
}
