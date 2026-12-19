//! Vulkan WSI on Android via wgpu. No offscreen demo or GL substitution: the
//! selected device renders the same camera, poses, atlas batches and HUD directly
//! to images acquired from the NativeActivity's VkSwapchainKHR.
use super::texture::{self, Format, Image};
use crate::{
    draw::{pack, vertices, Batch, Layer, SceneDraw, Vertex},
    paint::Display,
};
use android_activity::{ndk::native_window::NativeWindow, AndroidApp};
use raw_window_handle::{AndroidDisplayHandle, AndroidNdkWindowHandle};
use std::{borrow::Cow, collections::HashMap};
use wgpu as w;

pub(super) struct Page {
    pub(super) group: w::BindGroup,
    w: u32,
    h: u32,
}
struct Mesh {
    buffer: w::Buffer,
    batches: Vec<Batch<usize>>,
}
impl Mesh {
    fn new(d: &w::Device, size: u64) -> Self {
        Self {
            buffer: d.create_buffer(&w::BufferDescriptor {
                label: Some("quad vertices"),
                size,
                usage: w::BufferUsages::VERTEX | w::BufferUsages::COPY_DST,
                mapped_at_creation: false,
            }),
            batches: vec![],
        }
    }
}
struct Globals {
    buf: w::Buffer,
    group: w::BindGroup,
    last: [f32; 4],
}
impl Globals {
    fn new(d: &w::Device, layout: &w::BindGroupLayout) -> Self {
        let buf = d.create_buffer(&w::BufferDescriptor {
            label: Some("frame parameters"),
            size: 16,
            usage: w::BufferUsages::UNIFORM | w::BufferUsages::COPY_DST,
            mapped_at_creation: false,
        });
        let group = d.create_bind_group(&w::BindGroupDescriptor {
            label: None,
            layout,
            entries: &[w::BindGroupEntry {
                binding: 0,
                resource: buf.as_entire_binding(),
            }],
        });
        Self {
            buf,
            group,
            last: [0.; 4],
        }
    }
    fn set(&mut self, q: &w::Queue, data: [f32; 4]) {
        if self.last != data {
            q.write_buffer(&self.buf, 0, bytemuck::cast_slice(&data));
            self.last = data
        }
    }
}
pub struct Vulkan {
    surface: w::Surface<'static>,
    config: w::SurfaceConfiguration,
    device: w::Device,
    queue: w::Queue,
    pipeline: w::RenderPipeline,
    house: Option<super::house_vk::Scene>,
    layout: w::BindGroupLayout,
    sampler: w::Sampler,
    etc: bool,
    ids: HashMap<String, usize>,
    pages: Vec<Page>,
    meshes: [Mesh; 2],
    stream: Mesh,
    world: Globals,
    ui: Globals,
    // Fields drop in declaration order. Own the native reference past Surface's drop.
    window: NativeWindow,
}
impl Vulkan {
    pub fn new(window: NativeWindow) -> Result<Self, String> {
        pollster::block_on(Self::open(window))
    }
    async fn open(window: NativeWindow) -> Result<Self, String> {
        let instance = w::Instance::new(&w::InstanceDescriptor {
            backends: w::Backends::VULKAN,
            ..Default::default()
        });
        // SAFETY: `window` owns a reference to this ANativeWindow until after the
        // wgpu surface is dropped, including all error paths during setup.
        let surface = unsafe {
            instance.create_surface_unsafe(w::SurfaceTargetUnsafe::RawHandle {
                raw_display_handle: AndroidDisplayHandle::new().into(),
                raw_window_handle: AndroidNdkWindowHandle::new(window.ptr().cast()).into(),
            })
        }
        .map_err(|e| e.to_string())?;
        let adapter = instance
            .request_adapter(&w::RequestAdapterOptions {
                compatible_surface: Some(&surface),
                power_preference: w::PowerPreference::HighPerformance,
                force_fallback_adapter: false,
            })
            .await
            .map_err(|e| e.to_string())?;
        let info = adapter.get_info();
        if info.backend != w::Backend::Vulkan {
            return Err("No Vulkan adapter".into());
        }
        let features = adapter.features() & w::Features::TEXTURE_COMPRESSION_ETC2;
        let (device, queue) = adapter
            .request_device(&w::DeviceDescriptor {
                label: Some("Rust Legacy Vulkan"),
                required_features: features,
                required_limits: w::Limits::downlevel_defaults().using_resolution(adapter.limits()),
                memory_hints: w::MemoryHints::MemoryUsage,
                trace: w::Trace::Off,
            })
            .await
            .map_err(|e| e.to_string())?;
        let caps = surface.get_capabilities(&adapter);
        let mut config = surface
            .get_default_config(
                &adapter,
                window.width().max(1) as u32,
                window.height().max(1) as u32,
            )
            .ok_or("No Vulkan presentation format")?;
        if let Some(fmt) = caps.formats.iter().find(|f| {
            matches!(
                f,
                w::TextureFormat::Rgba8Unorm | w::TextureFormat::Bgra8Unorm
            )
        }) {
            config.format = *fmt;
        }
        if caps.present_modes.contains(&w::PresentMode::Mailbox) {
            config.present_mode = w::PresentMode::Mailbox;
        }
        config.desired_maximum_frame_latency = 2;
        device.push_error_scope(w::ErrorFilter::Validation);
        surface.configure(&device, &config);
        let shader = device.create_shader_module(w::ShaderModuleDescriptor {
            label: Some("atlas quads"),
            source: w::ShaderSource::Wgsl(include_str!("quads.wgsl").into()),
        });
        let params = device.create_bind_group_layout(&w::BindGroupLayoutDescriptor {
            label: None,
            entries: &[w::BindGroupLayoutEntry {
                binding: 0,
                visibility: w::ShaderStages::VERTEX_FRAGMENT,
                ty: w::BindingType::Buffer {
                    ty: w::BufferBindingType::Uniform,
                    has_dynamic_offset: false,
                    min_binding_size: None,
                },
                count: None,
            }],
        });
        let layout = device.create_bind_group_layout(&w::BindGroupLayoutDescriptor {
            label: None,
            entries: &[
                w::BindGroupLayoutEntry {
                    binding: 0,
                    visibility: w::ShaderStages::FRAGMENT,
                    ty: w::BindingType::Texture {
                        sample_type: w::TextureSampleType::Float { filterable: true },
                        view_dimension: w::TextureViewDimension::D2,
                        multisampled: false,
                    },
                    count: None,
                },
                w::BindGroupLayoutEntry {
                    binding: 1,
                    visibility: w::ShaderStages::FRAGMENT,
                    ty: w::BindingType::Sampler(w::SamplerBindingType::Filtering),
                    count: None,
                },
            ],
        });
        let pl = device.create_pipeline_layout(&w::PipelineLayoutDescriptor {
            label: None,
            bind_group_layouts: &[&params, &layout],
            push_constant_ranges: &[],
        });
        let pipeline = device.create_render_pipeline(&w::RenderPipelineDescriptor {
            label: Some("menu pipeline"),
            layout: Some(&pl),
            vertex: w::VertexState {
                module: &shader,
                entry_point: Some("vs"),
                compilation_options: Default::default(),
                buffers: &[w::VertexBufferLayout {
                    array_stride: 32,
                    step_mode: w::VertexStepMode::Vertex,
                    attributes: &w::vertex_attr_array![0=>Float32x2,1=>Float32x2,2=>Float32x4],
                }],
            },
            fragment: Some(w::FragmentState {
                module: &shader,
                entry_point: Some(if config.format.is_srgb() {
                    "fs_srgb"
                } else {
                    "fs"
                }),
                compilation_options: Default::default(),
                targets: &[Some(w::ColorTargetState {
                    format: config.format,
                    blend: Some(w::BlendState::ALPHA_BLENDING),
                    write_mask: w::ColorWrites::ALL,
                })],
            }),
            primitive: Default::default(),
            depth_stencil: None,
            multisample: Default::default(),
            multiview: None,
            cache: None,
        });
        if let Some(err) = device.pop_error_scope().await {
            return Err(err.to_string());
        }
        let sampler = device.create_sampler(&w::SamplerDescriptor {
            min_filter: w::FilterMode::Linear,
            mag_filter: w::FilterMode::Linear,
            ..Default::default()
        });
        let meshes = std::array::from_fn(|_| Mesh::new(&device, 192));
        let stream = Mesh::new(&device, 24 * 32);
        let world = Globals::new(&device, &params);
        let ui = Globals::new(&device, &params);
        eprintln!(
            "LegacyVulkan adapter={} present={:?}",
            info.name, config.present_mode
        );
        Ok(Self {
            surface,
            config,
            device,
            queue,
            pipeline,
            house: None,
            layout,
            sampler,
            etc: !features.is_empty(),
            ids: HashMap::new(),
            pages: vec![],
            meshes,
            stream,
            world,
            ui,
            window,
        })
    }
    pub fn size(&self) -> (i32, i32) {
        (self.window.width().max(1), self.window.height().max(1))
    }
    fn page(&mut self, a: &AndroidApp, key: &str) -> Result<usize, String> {
        if let Some(i) = self.ids.get(key) {
            return Ok(*i);
        }
        let p = texture::load(a, key, |im| self.texture(key, im))?;
        Ok(self.keep(key, p))
    }
    fn keep(&mut self, key: &str, p: Page) -> usize {
        let index = self.pages.len();
        self.pages.push(p);
        self.ids.insert(key.into(), index);
        index
    }
    pub fn has(&self, key: &str) -> bool {
        self.ids.contains_key(key)
    }
    pub fn preload(&mut self, key: &str, img: Image<'_>) -> Result<(), String> {
        let p = self.texture(key, img)?;
        self.keep(key, p);
        Ok(())
    }
    fn texture(&self, key: &str, im: Image<'_>) -> Result<Page, String> {
        let (w, h) = (im.w, im.h);
        let (format, stride, bytes): (w::TextureFormat, u32, Cow<'_, [u8]>) = match im.format {
            Format::Etc1 if self.etc => (
                w::TextureFormat::Etc2Rgb8Unorm,
                w / 4 * 8,
                Cow::Borrowed(im.bytes),
            ), // ETC1 is a subset of ETC2 RGB.
            Format::Rgba => (w::TextureFormat::Rgba8Unorm, 4 * w, Cow::Borrowed(im.bytes)),
            fmt => {
                let data = match fmt {
                    Format::Etc1 => {
                        let mut out = vec![0; w as usize * h as usize];
                        texture2ddecoder::decode_etc1(im.bytes, w as usize, h as usize, &mut out)
                            .map_err(str::to_string)?;
                        out.into_iter()
                            .flat_map(|n| {
                                let [b, g, r, a] = n.to_le_bytes();
                                [r, g, b, a]
                            })
                            .collect()
                    }
                    Format::La => im
                        .bytes
                        .chunks_exact(2)
                        .flat_map(|p| [p[0], p[0], p[0], p[1]])
                        .collect(),
                    Format::Rgb => im
                        .bytes
                        .chunks_exact(3)
                        .flat_map(|p| [p[0], p[1], p[2], 255])
                        .collect(),
                    _ => unreachable!(),
                };
                (w::TextureFormat::Rgba8Unorm, 4 * w, Cow::Owned(data))
            }
        };
        let size = w::Extent3d {
            width: w,
            height: h,
            depth_or_array_layers: 1,
        };
        let tex = self.device.create_texture(&w::TextureDescriptor {
            label: Some(key),
            size,
            mip_level_count: 1,
            sample_count: 1,
            dimension: w::TextureDimension::D2,
            format,
            usage: w::TextureUsages::COPY_DST | w::TextureUsages::TEXTURE_BINDING,
            view_formats: &[],
        });
        self.queue.write_texture(
            tex.as_image_copy(),
            &bytes,
            w::TexelCopyBufferLayout {
                offset: 0,
                bytes_per_row: Some(stride),
                rows_per_image: None,
            },
            size,
        );
        let view = tex.create_view(&Default::default());
        let group = self.device.create_bind_group(&w::BindGroupDescriptor {
            label: Some(key),
            layout: &self.layout,
            entries: &[
                w::BindGroupEntry {
                    binding: 0,
                    resource: w::BindingResource::TextureView(&view),
                },
                w::BindGroupEntry {
                    binding: 1,
                    resource: w::BindingResource::Sampler(&self.sampler),
                },
            ],
        });
        Ok(Page { group, w, h })
    }
    pub fn upload(&mut self, a: &AndroidApp, layer: Layer, d: &Display) -> Result<(), String> {
        let (v, batches) = pack(d, |key| self.page(a, key))?;
        let mesh = &mut self.meshes[layer as usize];
        let bytes = bytemuck::cast_slice(&v);
        if mesh.buffer.size() < bytes.len() as u64 {
            *mesh = Mesh::new(&self.device, bytes.len().next_power_of_two() as u64)
        }
        if !bytes.is_empty() {
            self.queue.write_buffer(&mesh.buffer, 0, bytes)
        }
        mesh.batches = batches;
        Ok(())
    }
    pub fn draw(
        &mut self,
        a: &AndroidApp,
        frame: &SceneDraw<'_>,
        house: Option<(&crate::house::Game, f32)>,
    ) -> Result<bool, String> {
        let v = frame.view;
        let (w, h) = (v.w as u32, v.h as u32);
        if (w, h) != (self.config.width, self.config.height) {
            self.config.width = w;
            self.config.height = h;
            self.surface.configure(&self.device, &self.config)
        }
        let bg = if let Some((game, _)) = house {
            if self.house.is_none() {
                let mut ids = vec![];
                for i in 0..game.level.stage.page_count {
                    ids.push(self.page(a, &format!("house-{i}"))?)
                }
                self.device.push_error_scope(w::ErrorFilter::Validation);
                let level = super::house_vk::Scene::new(
                    &self.device,
                    self.config.format,
                    &self.layout,
                    ids,
                    game,
                    w,
                    h,
                );
                if let Some(err) = pollster::block_on(self.device.pop_error_scope()) {
                    return Err(err.to_string());
                }
                self.house = Some(level);
            }
            None
        } else {
            let plate = self.page(a, frame.plate())?;
            Some(frame.background(self.pages[plate].w, self.pages[plate].h))
        };
        let [first, second] = frame.poses();
        let mut verts: [Vertex; 24] = [[0.; 8]; 24];
        let mut used = 0;
        let mut draws = [None; 4];
        for (i, q) in [
            bg.as_ref(),
            first.as_ref(),
            second.as_ref(),
            frame.capsule.as_ref(),
        ]
        .into_iter()
        .enumerate()
        {
            if let Some(q) = q {
                draws[i] = Some((self.page(a, &q.page)?, used as u32));
                verts[used..used + 6].copy_from_slice(&vertices(q));
                used += 6
            }
        }
        let target = match self.surface.get_current_texture() {
            Ok(t) => t,
            Err(w::SurfaceError::Timeout) => return Ok(false),
            Err(w::SurfaceError::Lost | w::SurfaceError::Outdated) => {
                let (w, h) = self.size();
                self.config.width = w as u32;
                self.config.height = h as u32;
                self.surface.configure(&self.device, &self.config);
                return Ok(false);
            }
            Err(e) => return Err(e.to_string()),
        };
        if used > 0 {
            self.queue
                .write_buffer(&self.stream.buffer, 0, bytemuck::cast_slice(&verts[..used]));
        }
        self.world.set(
            &self.queue,
            [v.w, v.h, frame.contrast, if frame.blur { 4. } else { 0. }],
        );
        self.ui.set(&self.queue, [v.w, v.h, 1., 0.]);
        let view = target.texture.create_view(&Default::default());
        let mut enc = self.device.create_command_encoder(&Default::default());
        if let Some((game, fov)) = house {
            self.house.as_mut().unwrap().draw(
                &self.device,
                &self.queue,
                &mut enc,
                &view,
                &self.pages,
                game,
                fov,
                w,
                h,
            );
        }
        {
            let mut pass = enc.begin_render_pass(&w::RenderPassDescriptor {
                label: Some("title and menu"),
                color_attachments: &[Some(w::RenderPassColorAttachment {
                    view: &view,
                    resolve_target: None,
                    ops: w::Operations {
                        load: if house.is_some() {
                            w::LoadOp::Load
                        } else {
                            w::LoadOp::Clear(w::Color::BLACK)
                        },
                        store: w::StoreOp::Store,
                    },
                })],
                depth_stencil_attachment: None,
                timestamp_writes: None,
                occlusion_query_set: None,
            });
            pass.set_pipeline(&self.pipeline);
            pass.set_bind_group(0, &self.world.group, &[]);
            pass.set_vertex_buffer(0, self.stream.buffer.slice(..));
            for &(id, at) in draws[..3].iter().flatten() {
                pass.set_bind_group(1, &self.pages[id].group, &[]);
                pass.draw(at..at + 6, 0..1)
            }
            pass.set_bind_group(0, &self.ui.group, &[]);
            for (layer, mesh) in self.meshes.iter().enumerate() {
                if layer == Layer::Meter as usize {
                    if let Some((id, at)) = draws[3] {
                        pass.set_vertex_buffer(0, self.stream.buffer.slice(..));
                        pass.set_bind_group(1, &self.pages[id].group, &[]);
                        pass.draw(at..at + 6, 0..1)
                    }
                }
                pass.set_vertex_buffer(0, mesh.buffer.slice(..));
                for b in &mesh.batches {
                    pass.set_bind_group(1, &self.pages[b.page].group, &[]);
                    pass.draw(b.start..b.start + b.count, 0..1)
                }
            }
        }
        self.queue.submit(Some(enc.finish()));
        target.present();
        Ok(true)
    }
}
