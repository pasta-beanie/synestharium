// THE INNER UNIVERSE: an iris whose pupil holds another iris, without end.
// Log-polar self-similarity: every eye is the pupil of a larger one and contains a smaller one,
// so travelling inward or outward never reaches a bottom or a top.
// Seed picks the journey (0: fall in, then turn and rise back out past where we began;
// 1: a steady fall until the pupil dilates and swallows its iris; 2: near-stillness, then a
// sudden plunge several eyes deep, then settling), the scale ratio and the fibre density.
// The turn: when the fall comes to rest, every nested eye lines up its fibres and the tunnel is,
// for a moment, one continuous starburst from the centre to the rim.
uniform vec4 uA;   // x: time s, y: seed, z: duration s
out vec4 fragColor;

uint pcg(uint v){ uint s = v * 747796405u + 2891336453u; uint w = ((s >> ((s >> 28u) + 4u)) ^ s) * 277803737u; return (w >> 22u) ^ w; }
float h11(float n){ return float(pcg(floatBitsToUint(n))) / 4294967295.0; }   // same on every GPU
float ease(float x){ x = clamp(x, 0.0, 1.0); return x * x * (3.0 - 2.0 * x); }
float E(float x){ return x <= 0.0 ? 0.0 : (x >= 1.0 ? x - 0.5 : x * x * x - 0.5 * x * x * x * x); }  // integral of ease
float ihash(vec2 q){ uvec2 u = uvec2(ivec2(q) + 32768); return float(pcg(u.x * 1973u + pcg(u.y))) / 4294967295.0; }
float vnoise(vec2 p){
    vec2 i = floor(p), f = fract(p); vec2 u = f * f * (3.0 - 2.0 * f);
    return mix(mix(ihash(i), ihash(i + vec2(1, 0)), u.x), mix(ihash(i + vec2(0, 1)), ihash(i + vec2(1, 1)), u.x), u.y);
}

// one iris, u: 0 at the pupil edge .. 1 at its rim; a: angle in turns
// align 0..1: at the turn every level's fibres line up into one continuous starburst
float iris(float u, float a, float lvl, float seed, float density, float align) {
    float n = floor(density);
    float wob = (vnoise(vec2(u * 2.5, lvl * 11.0 + a * 6.0)) - 0.5) * 1.6 * (1.0 - align);   // fibres wander
    float x = a * n + wob;
    float cell = floor(x);
    float fx = fract(x) - 0.5;
    float len0 = 0.12 + 0.5 * ihash(vec2(cell, lvl * 7.0 + 3.0));           // each fibre starts...
    float len1 = len0 + 0.25 + 0.55 * ihash(vec2(cell, lvl * 7.0 + 9.0));   // ...and ends somewhere
    float on = smoothstep(len0 - 0.04, len0 + 0.04, u) * (1.0 - smoothstep(len1 - 0.08, len1, u));
    on = mix(on, 1.0, align * 0.9);
    float w = fwidth(x);
    float thin = 0.06 + 0.1 * ihash(vec2(cell, lvl * 7.0 + 1.0));
    float fibre = (1.0 - smoothstep(thin, thin + 1.2 * w, abs(fx))) * on;
    float bright = 0.35 + 0.65 * ihash(vec2(cell, mix(lvl * 7.0 + 5.0, 5.0, step(0.5, align))));
    float collar = exp(-pow((u - 0.3) / 0.012, 2.0));                      // the collarette
    float rim = exp(-pow((u - 0.985) / 0.008, 2.0));
    float pupilEdge = exp(-pow(u / 0.012, 2.0));
    return fibre * bright * (0.55 + 0.45 * (1.0 - u)) + collar * 0.45 + rim * 0.8 + pupilEdge * 0.9;
}

void main() {
    float t = uA.x, seed = uA.y, T = max(uA.z, 1.0), ph = t / T;
    vec2 p = (vUV.st * 2.0 - 1.0) * 1.05;
    float r = max(length(p), 1e-6);
    float a = atan(p.y, p.x) / 6.2831853;

    // ---- the take
    int mode = int(floor(h11(seed * 1.9) * 3.0));
    float Z = 2.7 + 1.3 * h11(seed * 2.7);            // each iris is Z times its pupil
    float density = 70.0 + 90.0 * h11(seed * 3.9);
    float v = 0.045 + 0.03 * h11(seed * 4.6);         // levels per second
    float tb = (0.42 + 0.14 * h11(seed * 5.2)) * T;   // the turn
    float dist;
    float dilate = 0.0;
    float align = 0.0;
    if (mode == 0) {                                   // fall, then turn and rise past the start
        float w = 4.0;
        dist = v * (t - 2.0 * w * E((t - tb) / w));
        // at the stillness, every eye lines up into one starburst for a moment
        float tz = tb + w * 0.5;
        align = ease((t - tz + 2.2) / 1.6) * (1.0 - ease((t - tz - 1.2) / 1.8));
    } else if (mode == 1) {                            // steady fall; the pupil opens at the turn
        dist = v * t;
        dilate = ease((t - tb) / 3.0) * (1.0 - ease((t - tb - 7.0) / 5.0));
    } else {                                           // stillness, then a plunge, then settling
        float w = 1.6, L = 3.0, V = 0.9;
        dist = 0.25 * v * t + V * w * (E((t - tb) / w) - E((t - tb - L) / w));
        // the plunge lands in alignment, then lets go
        float tz = tb + L + w;
        align = ease((t - tz + 1.0) / 1.0) * (1.0 - ease((t - tz - 1.5) / 2.0));
    }

    float s = log(r / 0.8) / log(Z) + dist;           // 0 at the outermost rim
    float lvl = floor(s);
    float u = fract(s);
    // dilation: the black pupil widens over the iris, which compresses toward its rim
    float dp = 0.6 * dilate;
    float inPupil = step(u, dp);
    u = (u - dp) / (1.0 - dp);
    // each eye sits a fraction of a fibre spacing off its neighbours; lining up never moves
    // anything more than half a spacing (a bigger turn strobes like a wagon wheel)
    float rot = (h11(seed * 2.0 + lvl) - 0.5) / floor(density) * (1.0 - align);
    float c = (1.0 - inPupil) * iris(u, a + rot, lvl, seed, density, align);
    // the deep is dark: detail finer than the eye can hold fades to a black pupil
    float depth = smoothstep(0.012, 0.06, r);
    float outer = 1.0 - smoothstep(0.79, 0.84, r);
    fragColor = TDOutputSwizzle(vec4(vec3(c * depth * outer), 1.0));
}
