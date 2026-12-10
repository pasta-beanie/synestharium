// BEYOND THE SELF: topography of a self.
// One point radiates contour rings: a self, the only centre in its map.
// Unseen others arrive; their pull bends the rings, then the rings reconnect around them,
// and the self's own centre goes quiet inside a landscape it turns out to belong to.
// Seed picks the relationship: 0 a ring of equals, 1 a crowd on one side, 2 one large other.
uniform vec4 uA;   // x: time s, y: seed, z: duration s
out vec4 fragColor;

uint pcg(uint v){ uint s = v * 747796405u + 2891336453u; uint w = ((s >> ((s >> 28u) + 4u)) ^ s) * 277803737u; return (w >> 22u) ^ w; }
float h11(float n){ return float(pcg(floatBitsToUint(n))) / 4294967295.0; }   // same on every GPU
float ease(float x){ x = clamp(x, 0.0, 1.0); return x * x * (3.0 - 2.0 * x); }

struct Take { int mode; int n; float spacing; float tBreak; float selfFloor; float spin; };

Take take(float seed) {
    Take k;
    k.mode = int(floor(h11(seed) * 3.0));
    k.n = (k.mode == 2) ? 1 : 3 + int(h11(seed * 2.3) * 5.0);
    k.spacing = 0.038 + 0.026 * h11(seed * 1.7);
    k.tBreak = 0.5 + 0.18 * h11(seed * 5.9);          // when the self lets go (fraction of T)
    k.selfFloor = 0.04 + 0.2 * h11(seed * 8.1);       // how much of it remains
    k.spin = (h11(seed * 3.3) - 0.5) * 0.08;
    return k;
}

float field(vec2 p, float t, float T, float seed, Take k, out float selfW) {
    float sharp = 6.0;
    float ph = t / T;
    selfW = 1.0 - (1.0 - k.selfFloor) * ease((ph - k.tBreak) / 0.2);
    float acc = selfW * exp(-sharp * length(p));
    for (int i = 0; i < 8; i++) {
        if (i >= k.n) break;
        float fi = float(i);
        float arrive = 0.12 + 0.32 * h11(seed * 7.3 + fi);
        float w = ease((ph - arrive) / 0.22);
        vec2 c;
        float weight;
        if (k.mode == 0) {            // a ring of equals around the self
            float ang = 6.2831 * fi / float(k.n) + h11(seed + fi) * 0.8 + k.spin * t;
            float rad = 0.52 + 0.25 * h11(seed * 3.1 + fi);
            c = rad * vec2(cos(ang), sin(ang));
            weight = 0.6 + 0.5 * h11(seed + fi * 9.1);
        } else if (k.mode == 1) {     // a crowd on one side, leaning in
            float side = 6.2831 * h11(seed * 4.4);
            float ang = side + (fi / float(k.n) - 0.5) * 2.2 + k.spin * t;
            float rad = 0.62 + 0.18 * h11(seed * 3.1 + fi) - 0.12 * w;
            c = rad * vec2(cos(ang), sin(ang));
            weight = 0.7 + 0.6 * h11(seed + fi * 9.1);
        } else {                      // one large other, approaching
            float ang = 6.2831 * h11(seed * 4.4) + k.spin * t;
            float rad = mix(1.05, 0.42, ease((ph - 0.1) / 0.75));
            c = rad * vec2(cos(ang), sin(ang));
            weight = 3.5;
            w = ease((ph - 0.08) / 0.3);
        }
        acc += w * weight * exp(-sharp * length(p - c));
    }
    return -log(max(acc, 1e-6)) / sharp;
}

void main() {
    float t = uA.x, seed = uA.y, T = max(uA.z, 1.0);
    Take k = take(seed);
    vec2 p = (vUV.st * 2.0 - 1.0) * 1.05;
    float selfW;
    float f = field(p, t, T, seed, k, selfW);
    float drift = t * 0.03;                                    // rings leave their centres
    float v = (f - drift) / k.spacing;
    float w = fwidth(v);
    float line = 1.0 - smoothstep(0.0, 2.3 * w, abs(fract(v + 0.5) - 0.5));
    float ring = floor(v + 0.5);
    float major = mod(ring, 4.0) < 0.5 ? 1.0 : 0.55;
    // a slow pulse travels outward through the rings, like breath
    float pulse = 0.5 + 0.9 * pow(0.5 + 0.5 * cos((f - t * 0.11) * 6.2831 / 0.42), 6.0);
    float r = length(p);
    float mask = 1.0 - smoothstep(0.6, 0.9, r);
    float centreDot = smoothstep(0.024, 0.012, r) * (0.25 + 0.75 * selfW);
    float c = line * major * pulse * mask * 0.95 + centreDot;
    fragColor = TDOutputSwizzle(vec4(vec3(c), 1.0));
}
