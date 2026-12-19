//! Decode the nearest navigation targets after the current screen is visible.
//! CPU work runs off the input/render Looper. The render thread accepts at most
//! one prepared page per wake, *after* draining input and presenting changes.
use super::{
    renderer::Renderer,
    texture::{self, Format, Image},
};
use crate::profile::MobileRenderer;
use android_activity::AndroidApp;
use std::{
    collections::HashSet,
    sync::mpsc::{channel, sync_channel, Receiver, Sender},
    thread::JoinHandle,
};

pub struct Page {
    key: &'static str,
    w: u32,
    h: u32,
    format: Format,
    bytes: Vec<u8>,
}
impl Page {
    fn prepare(key: &'static str, im: Image<'_>, driver: MobileRenderer) -> Self {
        // wgpu does not expose RGB8 or luminance-alpha sampling; expand on
        // this worker, not when the user first touches Play or Continue.
        let (format, bytes) = match (driver, im.format) {
            (MobileRenderer::Vulkan, Format::Rgb) => (
                Format::Rgba,
                im.bytes
                    .chunks_exact(3)
                    .flat_map(|p| [p[0], p[1], p[2], 255])
                    .collect(),
            ),
            (MobileRenderer::Vulkan, Format::La) => (
                Format::Rgba,
                im.bytes
                    .chunks_exact(2)
                    .flat_map(|p| [p[0], p[0], p[0], p[1]])
                    .collect(),
            ),
            _ => (im.format, im.bytes.to_vec()),
        };
        Self {
            key,
            w: im.w,
            h: im.h,
            format,
            bytes,
        }
    }
    fn image(&self) -> Image<'_> {
        Image {
            w: self.w,
            h: self.h,
            format: self.format,
            bytes: &self.bytes,
        }
    }
}
pub struct Preload {
    requested: HashSet<&'static str>,
    jobs: Option<Sender<&'static str>>,
    ready: Option<Receiver<Page>>,
    worker: Option<JoinHandle<()>>,
}
impl Preload {
    pub fn new(app: &AndroidApp, driver: MobileRenderer) -> Self {
        let (jobs, requests) = channel();
        let (tx, ready) = sync_channel(1);
        let wake = app.create_waker();
        let assets = app.asset_manager();
        let worker = std::thread::spawn(move || {
            while let Ok(key) = requests.recv() {
                match texture::read(&assets, key, |im| Ok(Page::prepare(key, im, driver))) {
                    Ok(p) => {
                        if tx.send(p).is_err() {
                            break;
                        }
                        wake.wake()
                    }
                    Err(e) => eprintln!("Preload {key}: {e}"),
                }
            }
        });
        Self {
            requested: Default::default(),
            jobs: Some(jobs),
            ready: Some(ready),
            worker: Some(worker),
        }
    }
    pub fn plan(&mut self, g: &Renderer, panel: &str) {
        let keys: &[&'static str] = match panel {
            "FirstPart" => &[
                "cam-options",
                "common-0",
                "regular-0",
                "oswald-0", // localized touch-layout editor, after Play
                "cam-shop",
                "cam-achievements",
            ],
            "SecondPart" => &["cam-tips", "visuals-0"],
            "Shop" => &["cam-capsule"],
            _ => &[],
        };
        for &k in keys {
            if !g.has(k) && self.requested.insert(k) {
                if let Some(tx) = &self.jobs {
                    let _ = tx.send(k);
                }
            }
        }
    }
    pub fn accept_one(&self, g: &mut Renderer) {
        if let Some(page) = self.ready.as_ref().and_then(|r| r.try_recv().ok()) {
            if !g.has(page.key) {
                if let Err(e) = g.preload(page.key, page.image()) {
                    eprintln!("GPU preload {}: {e}", page.key)
                }
            }
        }
    }
}
impl Drop for Preload {
    fn drop(&mut self) {
        // Disconnect both ends before join: a paused window may have a full queue.
        self.ready.take();
        self.jobs.take();
        if let Some(t) = self.worker.take() {
            let _ = t.join();
        }
    }
}
