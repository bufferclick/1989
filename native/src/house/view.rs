//! Conservative bounds for the same projection used by both house renderers.
use super::*;
pub(crate) const UNIFORM_FLOATS: usize = 20 + 12 * MAX_PROPS;
pub(crate) struct Camera {
    eye: V,
    f: V,
    right: V,
    up: V,
    sx: f32,
    sy: f32,
    slope: [f32; 2],
    margin: [f32; 2],
}
impl Camera {
    fn in_view(&self, center: V, radius: f32) -> bool {
        // A rotated/moving prop carries its sphere with it. Plane distances
        // are unnormalised; a sphere touching a side plane must still draw.
        let d = sub(center, self.eye);
        let z = dot(d, self.f);
        let r = radius + 0.002;
        z + r >= 0.
            && z - r <= 280.
            && dot(d, self.right).abs() <= z * self.slope[0] + r * self.margin[0]
            && dot(d, self.up).abs() <= z * self.slope[1] + r * self.margin[1]
    }
}
impl Game {
    pub(crate) fn camera(&self, aspect: f32, fov: f32) -> Camera {
        let f = self.forward();
        let right = [self.yaw.cos(), 0., -self.yaw.sin()];
        let up = cross(f, right);
        let sy = 1. / (0.5 * fov.clamp(40., 110.).to_radians()).tan();
        let sx = sy / aspect;
        let slope = [1. / sx, 1. / sy];
        Camera {
            eye: self.eye(),
            f,
            right,
            up,
            sx,
            sy,
            slope,
            margin: slope.map(|s| s.hypot(1.)),
        }
    }
    pub(crate) fn write_uniforms(&self, camera: &Camera, out: &mut [f32]) {
        let Camera {
            f,
            right,
            up,
            eye,
            sx,
            sy,
            ..
        } = *camera;
        let (zn, zf) = (0.065, 280.);
        let z = zf / (zf - zn);
        let row = |v: V, k: f32, b: f32| [v[0] * k, v[1] * k, v[2] * k, b - k * dot(eye, v)];
        let rows = [
            row(right, sx, 0.),
            row(up, sy, 0.),
            row(f, z, -zn * z),
            row(f, 1., 0.),
        ];
        // Three affine rows per object. Both renderers consume the identical
        // transform as ray/physics; camera-local hand meshes use the projection only.
        for j in 0..4 {
            for i in 0..4 {
                out[j * 4 + i] = rows[i][j]
            }
        }
        out[16..20].copy_from_slice(&[sx, sy, if self.run.config.dark { 1. } else { 0. }, 0.]);
        for (i, &b) in self.bodies.iter().enumerate() {
            let offset = b.transform([0.; 3], self.level.stage.props[i].pivot);
            let e = [
                b.rotate([1., 0., 0.], false),
                b.rotate([0., 1., 0.], false),
                b.rotate([0., 0., 1.], false),
            ];
            for axis in 0..3 {
                let j = 20 + i * 12 + axis * 4;
                out[j..j + 4].copy_from_slice(&[e[0][axis], e[1][axis], e[2][axis], offset[axis]])
            }
        }
    }
    pub(crate) fn visible(&self, b: &Draw, camera: &Camera) -> bool {
        if matches!(b.9, -5 | -6) && (b.9 == -6) != self.charged() {
            return false;
        }
        if matches!(b.9, -4..=-2) {
            if b.9 != -2 && (b.9 == -4) != self.charged() {
                return false;
            }
            return self.run.hiding.is_none()
                && self.run.crossing.is_none()
                // Multiple breakable world planks share one original hand
                // model. Do not clone its geometry or erase their world IDs.
                && self.held.is_some_and(|i| i == b.4 ||
                    self.level.stage.props[b.4].item_id.is_some_and(|item|
                        self.level.stage.props[i].item_id == Some(item)));
        }
        if self.bodies[b.4].hidden
            || b.9 >= 0
                && b.9
                    != if self.level.stage.props[b.4].kind == "mom_crawl" {
                        self.run.mechanisms.mom_pose
                    } else {
                        self.run.pose
                    }
        {
            return false;
        }
        let center = self.bodies[b.4].transform([b.5, b.6, b.7], self.level.stage.props[b.4].pivot);
        camera.in_view(center, b.8)
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    #[ignore = "requires the staged original PC assets"]
    fn staged_frustum_matches_gpu_clip_planes() {
        let mut g = super::super::level_tests::load();
        g.begin(RunConfig {
            granny: false,
            ..Default::default()
        });
        g.press(Button::Skip);
        let mut u = vec![0.; UNIFORM_FLOATS];
        for (aspect, fov, turn) in [
            (16. / 9., 65., 0.),
            (20. / 9., 110., 1.),
            (16. / 9., 40., -0.85),
        ] {
            g.look([turn, 0.1 * turn], 1.);
            let view = g.camera(aspect, fov);
            g.write_uniforms(&view, &mut u);
            let mut saved = 0;
            let mut submitted = 0;
            for b in &g.level.stage.batches {
                if g.visible(b, &view) {
                    submitted += b.2 / 3;
                    continue;
                }
                if matches!(b.9, -4..=-2) {
                    continue;
                } // hand uses its own projection
                let center =
                    g.bodies[b.4].transform([b.5, b.6, b.7], g.level.stage.props[b.4].pivot);
                if view.in_view(center, b.8) {
                    continue;
                }
                if !g.bodies[b.4].hidden
                    && b.9 == -1
                    && dot(sub(center, view.eye), view.f) + b.8 > 0.
                {
                    saved += b.2 / 3;
                }
                // Re-evaluate the actual staged vertices with the uploaded matrix
                // (not the sphere formula). All must miss at least one *common*
                // clip plane for the entire batch to be rejected safely.
                let start = b.1 as usize * 2;
                let mut mask = 0x3fu8;
                for idx in g.level.indices[start..start + 2 * b.2 as usize].chunks_exact(2) {
                    let off = (b.0 as usize + u16::from_le_bytes([idx[0], idx[1]]) as usize) * 28;
                    let local: [f32; 3] = std::array::from_fn(|j| {
                        f32::from_le_bytes(
                            g.level.verts[off + 4 * j..off + 4 * j + 4]
                                .try_into()
                                .unwrap(),
                        )
                    });
                    let p: [f32; 3] = std::array::from_fn(|j| {
                        let o = 20 + b.4 * 12 + j * 4;
                        u[o] * local[0] + u[o + 1] * local[1] + u[o + 2] * local[2] + u[o + 3]
                    });
                    let [x, y, z, w]: [f32; 4] = std::array::from_fn(|j| {
                        u[j] * p[0] + u[4 + j] * p[1] + u[8 + j] * p[2] + u[12 + j]
                    });
                    let planes = [x + w, w - x, y + w, w - y, 0.05 * w + 0.95 * z, w - z];
                    let outside = planes
                        .into_iter()
                        .enumerate()
                        .fold(0, |m, (j, d)| m | (u8::from(d < 0.) << j));
                    mask &= outside;
                    assert_ne!(
                        mask, 0,
                        "culled visible geometry of GO {}",
                        g.level.stage.props[b.4].go
                    );
                }
            }
            eprintln!("{aspect:.2} aspect/{fov} degrees: {submitted} triangles submitted, at least {saved} additional world triangles culled");
            assert!(saved > 0 && submitted > 100);
        }
    }
}
