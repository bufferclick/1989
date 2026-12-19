use super::{gpu::Gpu, vulkan::Vulkan};
use crate::{
    draw::{Layer, SceneDraw},
    paint::Display,
    profile::MobileRenderer,
};
use android_activity::{ndk::native_window::NativeWindow, AndroidApp};
pub enum Renderer {
    Gl(Gpu),
    Vulkan(Box<Vulkan>),
}
impl Renderer {
    pub fn open(window: NativeWindow, driver: MobileRenderer) -> Result<Self, String> {
        if driver == MobileRenderer::Vulkan {
            Vulkan::new(window).map(Box::new).map(Self::Vulkan)
        } else {
            Gpu::new(window).map(Self::Gl)
        }
    }
    pub fn kind(&self) -> MobileRenderer {
        match self {
            Self::Gl(_) => MobileRenderer::Gl,
            Self::Vulkan(_) => MobileRenderer::Vulkan,
        }
    }
    pub fn size(&self) -> (i32, i32) {
        match self {
            Self::Gl(g) => g.size(),
            Self::Vulkan(g) => g.size(),
        }
    }
    pub fn upload(&mut self, a: &AndroidApp, layer: Layer, d: &Display) -> Result<(), String> {
        match self {
            Self::Gl(g) => g.upload(a, layer, d),
            Self::Vulkan(g) => g.upload(a, layer, d),
        }
    }
    pub fn draw(&mut self, a: &AndroidApp, f: &SceneDraw<'_>) -> Result<bool, String> {
        match self {
            Self::Gl(g) => g.draw(a, f),
            Self::Vulkan(g) => g.draw(a, f),
        }
    }
}
