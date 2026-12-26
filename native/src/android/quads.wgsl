struct Globals { size: vec2<f32>, contrast: f32, blur_px: f32 }
@group(0) @binding(0) var<uniform> globals: Globals;
@group(1) @binding(0) var page: texture_2d<f32>;
@group(1) @binding(1) var filtering: sampler;
struct Varying {
    @builtin(position) position: vec4<f32>,
    @location(0) uv: vec2<f32>,
    @location(1) tint: vec4<f32>,
}
@vertex fn vs(@location(0) xy:vec2<f32>, @location(1) uv:vec2<f32>, @location(2) tint:vec4<f32>) -> Varying {
    var v: Varying;
    v.position=vec4<f32>(xy/globals.size*vec2<f32>(2,-2)+vec2<f32>(-1,1),0,1);
    v.uv=uv;v.tint=tint;return v;
}
fn shade(v:Varying)->vec4<f32> {
    var c=textureSample(page,filtering,v.uv);
    if globals.blur_px>0.0 {
        let b=globals.blur_px/vec2<f32>(textureDimensions(page));
        c=c*0.25+0.1875*(textureSample(page,filtering,v.uv+b)+textureSample(page,filtering,v.uv-b)+textureSample(page,filtering,v.uv+vec2<f32>(b.x,-b.y))+textureSample(page,filtering,v.uv+vec2<f32>(-b.x,b.y)));
    }
    c=c*v.tint;return vec4<f32>((c.rgb-0.5)*globals.contrast+0.5,c.a);
}
@fragment fn fs(v:Varying)->@location(0) vec4<f32>{return shade(v);}
// The PC art contains display-referred RGB. If the swapchain requires sRGB,
// undo its transfer function before the automatic encoding on store.
@fragment fn fs_srgb(v:Varying)->@location(0) vec4<f32>{
    let c=shade(v);let rgb=clamp(c.rgb,vec3<f32>(0),vec3<f32>(1));
    return vec4<f32>(select(rgb/12.92,pow((rgb+0.055)/1.055,vec3<f32>(2.4)),rgb>vec3<f32>(0.04045)),c.a);
}
