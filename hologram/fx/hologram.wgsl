//! blend = "alpha"
//!
//! [[param]]
//! name = "speed"
//! default = 1.0

// A hologram over a track surface: the material's own picture, with scanlines, a travelling
// sweep of colour and a small flicker. The alpha is the material's, so a see-through material
// stays one.
fn mod_fragment(input: ModInput) -> vec4<f32> {
    let art = surface_texture(input.uv) * input.colour;
    let t = input.time * param_speed();
    let scan = 0.72 + 0.28 * sin(input.world.y * 3.0 - t * 9.0);
    let flicker = 0.93 + 0.07 * sin(t * 37.0) * sin(t * 13.0);
    let band = pow(0.5 + 0.5 * sin(input.world.x * 0.07 + input.world.y * 0.12 + t * 3.2), 10.0);
    let hue = 0.5 + 0.5 * cos(6.2832 * (vec3<f32>(0.0, 0.33, 0.67) + input.uv.x * 0.6 + t * 0.12));
    let rgb = art.rgb * scan * flicker * (0.55 + 0.9 * hue) + hue * band * 0.7;
    return vec4<f32>(rgb, art.a);
}
