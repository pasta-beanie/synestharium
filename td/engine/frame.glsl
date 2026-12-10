// Synestharium engine: the one shared 1080x1920 output.
// Places the selected sketch's square artwork on the vertical canvas:
//   uniform scale (uScale of the canvas width), horizontally centred,
//   vertical centre at canvas centre + uOffsetY px (negative = up),
//   strictly monochrome, gentle filmic roll-off, dithered against banding.
// Opening: the reel title band (pipeline: title_band_px 376..483, margins 30/45,
// on screen until 3.3 s) is kept dark, then released over half a second.

uniform vec4 uFrame;   // x: scale, y: offsetY px, z: time s, w: title-safe on (1/0)
uniform vec4 uTitle;   // x: band top px, y: band bottom px, z: until s, w: release s

out vec4 fragColor;

float hash12(vec2 p) {
    vec3 p3 = fract(vec3(p.xyx) * 0.1031);
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.x + p3.y) * p3.z);
}

void main() {
    // positions in the 1080 x 1920 reel frame, whatever the output size (drafts are 540 x 960)
    vec2 res = vec2(1080.0, 1920.0);
    vec2 px = vec2(vUV.x * res.x, (1.0 - vUV.y) * res.y);   // y down, like the pipeline
    float side = uFrame.x * res.x;                 // art square side in px
    vec2 centre = vec2(res.x * 0.5, res.y * 0.5 + uFrame.y);
    vec2 a = (px - centre) / side + 0.5;           // 0..1 inside the square, y down
    float v = 0.0;
    if (all(greaterThanEqual(a, vec2(0.0))) && all(lessThanEqual(a, vec2(1.0)))) {
        vec4 s = texture(sTD2DInputs[0], vec2(a.x, 1.0 - a.y));
        v = max(dot(s.rgb, vec3(0.2126, 0.7152, 0.0722)), 0.0);
        // soft vignette at the square's own edge so nothing ever shows a hard border
        vec2 e = min(a, 1.0 - a);
        v *= smoothstep(0.0, 0.03, min(e.x, e.y));
    }
    // exposure + filmic roll-off: a full-strength line reaches ~90% white, highlights compress
    v = 1.0 - exp(-v * 2.1);
    // title-safe opening
    if (uFrame.w > 0.5) {
        float t = uFrame.z;
        float band = smoothstep(uTitle.x - 30.0 - 24.0, uTitle.x - 30.0, px.y)
                   * (1.0 - smoothstep(uTitle.y + 45.0, uTitle.y + 45.0 + 24.0, px.y));
        float release = smoothstep(uTitle.z, uTitle.z + uTitle.w, t);
        v *= 1.0 - band * (1.0 - release);
    }
    // gamma to display, then 1/255 triangular dither against banding in dark gradients
    v = pow(clamp(v, 0.0, 1.0), 1.0 / 1.15);
    vec2 opx = floor(vUV.st * uTDOutputInfo.res.zw);  // dither per output pixel
    float d = (hash12(opx) + hash12(opx + 17.31) - 1.0) / 255.0;
    v = clamp(v + d, 0.0, 1.0);
    fragColor = TDOutputSwizzle(vec4(vec3(v), 1.0));
}
