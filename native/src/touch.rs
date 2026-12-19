//! One physical contact, one action. Only sliders retain the pointer past DOWN.
use crate::paint::Hit;
#[derive(Default)]
pub struct Touch {
    drag: Option<(i32, Hit)>,
}
#[derive(Debug, PartialEq)]
pub enum Response {
    Activate(String),
    Slide(String, f32, bool),
}
impl Touch {
    pub fn cancel(&mut self) {
        self.drag = None
    }
    pub fn dragging(&self) -> Option<i32> {
        self.drag.as_ref().map(|(id, _)| *id)
    }
    pub fn down(&mut self, id: i32, x: f32, hit: Option<&Hit>) -> Option<Response> {
        self.cancel();
        let h = hit?;
        if h.track.is_some() {
            self.drag = Some((id, h.clone()));
            self.motion(id, x, false)
        } else {
            Some(Response::Activate(h.action.clone()))
        }
    }
    pub fn motion(&mut self, id: i32, x: f32, up: bool) -> Option<Response> {
        let (_, hit) = self.drag.as_ref().filter(|(owner, _)| *owner == id)?;
        let r = hit.track?;
        let f = ((x - r.0) / r.2.max(1.)).clamp(0., 1.);
        let update = Response::Slide(hit.action.strip_prefix("slide:")?.into(), f, up);
        if up {
            self.cancel()
        }
        Some(update)
    }
}
