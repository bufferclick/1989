//! 3D pass for the recovered level. Buffers and material pages are resident;
//! update one camera/prop uniform block per frame, not the 100k triangles.
use crate::house::{Game, UNIFORM_FLOATS};
use wgpu::{self as w, util::DeviceExt};
pub(super) struct Scene {
    pipeline: w::RenderPipeline,
    scratch: Vec<f32>,
    params: w::Buffer,
    group: w::BindGroup,
    verts: w::Buffer,
    indices: w::Buffer,
    pages: Vec<usize>,
    extent: (u32, u32),
    depth: w::TextureView,
}
impl Scene {
    pub(super) fn new(
        d: &w::Device,
        format: w::TextureFormat,
        atlas: &w::BindGroupLayout,
        pages: Vec<usize>,
        game: &Game,
        w: u32,
        h: u32,
    ) -> Self {
        let globals = d.create_bind_group_layout(&w::BindGroupLayoutDescriptor {
            label: Some("level parameters"),
            entries: &[w::BindGroupLayoutEntry {
                binding: 0,
                visibility: w::ShaderStages::VERTEX,
                ty: w::BindingType::Buffer {
                    ty: w::BufferBindingType::Uniform,
                    has_dynamic_offset: false,
                    min_binding_size: None,
                },
                count: None,
            }],
        });
        let params = d.create_buffer(&w::BufferDescriptor {
            label: Some("level view and props"),
            size: (UNIFORM_FLOATS * 4) as u64,
            usage: w::BufferUsages::COPY_DST | w::BufferUsages::UNIFORM,
            mapped_at_creation: false,
        });
        let group = d.create_bind_group(&w::BindGroupDescriptor {
            label: None,
            layout: &globals,
            entries: &[w::BindGroupEntry {
                binding: 0,
                resource: params.as_entire_binding(),
            }],
        });
        let layout = d.create_pipeline_layout(&w::PipelineLayoutDescriptor {
            label: None,
            bind_group_layouts: &[&globals, atlas],
            push_constant_ranges: &[],
        });
        let shader = d.create_shader_module(w::ShaderModuleDescriptor {
            label: Some("level geometry"),
            source: w::ShaderSource::Wgsl(include_str!("house.wgsl").into()),
        });
        let pipeline=d.create_render_pipeline(&w::RenderPipelineDescriptor{label:Some("depth-tested level"),layout:Some(&layout),vertex:w::VertexState{module:&shader,entry_point:Some("vs"),compilation_options:Default::default(),buffers:&[w::VertexBufferLayout{array_stride:28,step_mode:w::VertexStepMode::Vertex,attributes:&w::vertex_attr_array![0=>Float32x3,1=>Float32x2,2=>Uint8x4,3=>Unorm8x4]}]},fragment:Some(w::FragmentState{module:&shader,entry_point:Some(if format.is_srgb(){"fs_srgb"}else{"fs"}),compilation_options:Default::default(),targets:&[Some(w::ColorTargetState{format,blend:None,write_mask:w::ColorWrites::ALL})]}),primitive:Default::default(),depth_stencil:Some(w::DepthStencilState{format:w::TextureFormat::Depth24Plus,depth_write_enabled:true,depth_compare:w::CompareFunction::LessEqual,stencil:Default::default(),bias:Default::default()}),multisample:Default::default(),multiview:None,cache:None});
        let buffer = |label, data, usage| {
            d.create_buffer_init(&w::util::BufferInitDescriptor {
                label: Some(label),
                contents: data,
                usage,
            })
        };
        Self {
            pipeline,
            scratch: vec![0.; UNIFORM_FLOATS],
            params,
            group,
            verts: buffer(
                "PC house vertices",
                &game.level.verts,
                w::BufferUsages::VERTEX,
            ),
            indices: buffer(
                "PC house indices",
                &game.level.indices,
                w::BufferUsages::INDEX,
            ),
            pages,
            extent: (w, h),
            depth: Self::depth(d, w, h),
        }
    }
    fn depth(d: &w::Device, width: u32, height: u32) -> w::TextureView {
        d.create_texture(&w::TextureDescriptor {
            label: Some("level depth"),
            size: w::Extent3d {
                width,
                height,
                depth_or_array_layers: 1,
            },
            mip_level_count: 1,
            sample_count: 1,
            dimension: w::TextureDimension::D2,
            format: w::TextureFormat::Depth24Plus,
            usage: w::TextureUsages::RENDER_ATTACHMENT,
            view_formats: &[],
        })
        .create_view(&Default::default())
    }
    #[allow(clippy::too_many_arguments)]
    pub(super) fn draw(
        &mut self,
        d: &w::Device,
        q: &w::Queue,
        enc: &mut w::CommandEncoder,
        view: &w::TextureView,
        pages: &[super::vulkan::Page],
        game: &Game,
        fov: f32,
        w: u32,
        h: u32,
    ) {
        if self.extent != (w, h) {
            self.extent = (w, h);
            self.depth = Self::depth(d, w, h)
        }
        let camera = game.camera(w as f32 / h as f32, fov);
        game.write_uniforms(&camera, &mut self.scratch);
        q.write_buffer(&self.params, 0, bytemuck::cast_slice(&self.scratch));
        let mut pass = enc.begin_render_pass(&w::RenderPassDescriptor {
            label: Some("PC level1"),
            color_attachments: &[Some(w::RenderPassColorAttachment {
                view,
                resolve_target: None,
                ops: w::Operations {
                    load: w::LoadOp::Clear(w::Color {
                        r: 0.035,
                        g: 0.039,
                        b: 0.046,
                        a: 1.,
                    }),
                    store: w::StoreOp::Store,
                },
            })],
            depth_stencil_attachment: Some(w::RenderPassDepthStencilAttachment {
                view: &self.depth,
                depth_ops: Some(w::Operations {
                    load: w::LoadOp::Clear(1.),
                    store: w::StoreOp::Discard,
                }),
                stencil_ops: None,
            }),
            timestamp_writes: None,
            occlusion_query_set: None,
        });
        pass.set_pipeline(&self.pipeline);
        pass.set_bind_group(0, &self.group, &[]);
        pass.set_vertex_buffer(0, self.verts.slice(..));
        pass.set_index_buffer(self.indices.slice(..), w::IndexFormat::Uint16);
        let mut page = None;
        for b in &game.level.stage.batches {
            if !game.visible(b, &camera) {
                continue;
            }
            if page != Some(b.3) {
                pass.set_bind_group(1, &pages[self.pages[b.3]].group, &[]);
                page = Some(b.3)
            }
            pass.draw_indexed(b.1..b.1 + b.2, b.0 as i32, 0..1)
        }
    }
}
