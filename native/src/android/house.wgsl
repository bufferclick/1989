// Same left-handed PC world, texture tiling, pivots and clip convention as GLES.
struct Scene { vp: mat4x4<f32>, cam:vec4<f32>, rows:array<vec4<f32>,576> }
@group(0) @binding(0) var<uniform> scene: Scene;
@group(1) @binding(0) var atlas:texture_2d<f32>;
@group(1) @binding(1) var filtering:sampler;
struct Out { @builtin(position) clip:vec4<f32>, @location(0) uv:vec2<f32>, @location(1) cell:vec2<f32>, @location(2) tint:vec4<f32> }
@vertex fn vs(@location(0) vertex:vec3<f32>, @location(1) uv:vec2<f32>, @location(2) tile:vec4<u32>, @location(3) tint:vec4<f32>)->Out {
 let j=tile.z*3u;let v=vec4<f32>(vertex,1);let world=vec3<f32>(dot(scene.rows[j],v),dot(scene.rows[j+1u],v),dot(scene.rows[j+2u],v));
 var o:Out;o.clip=scene.vp*vec4<f32>(world,1);if tile.w!=0u {
  // A small foreground depth range, not a constant NDC depth: back faces of
  // the held mesh must not overwrite its front faces in submission order.
  o.clip=vec4<f32>(vertex.xy*scene.cam.xy,.05*(vertex.z-.015),vertex.z);
 } else {o.clip.z=.05*o.clip.w+.95*o.clip.z;}let light=mix(1.,.20+.75/(1.+.055*max(0.,o.clip.w)),scene.cam.z);o.uv=uv;o.cell=vec2<f32>(tile.xy);o.tint=vec4<f32>(tint.rgb*light,tint.a);return o;
}
fn surface(v:Out)->vec4<f32>{let uv=fract(vec2<f32>(v.uv.x,-v.uv.y));let c=textureSample(atlas,filtering,(v.cell+(2.+188.*uv)/192.)/8.)*v.tint;if c.a<0.34{discard;}return vec4<f32>(c.rgb,1.);}
@fragment fn fs(v:Out)->@location(0) vec4<f32>{return surface(v);}
@fragment fn fs_srgb(v:Out)->@location(0) vec4<f32>{let c=surface(v);let rgb=c.rgb;return vec4<f32>(select(rgb/12.92,pow((rgb+.055)/1.055,vec3<f32>(2.4)),rgb>vec3<f32>(.04045)),1);}
