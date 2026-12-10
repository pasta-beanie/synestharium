// PATTERNS OF EXISTENCE: a growing seed head.
// Seeds are born at the centre, each turned by one fixed angle from the last, and pushed
// outward as new ones arrive; every seed keeps the angle it was born with. At the golden
// angle they pack evenly and spirals emerge that no single seed is following. The angle at
// the centre drifts toward a simple fraction: the change is made in the middle and grows
// outward through the field, stepping through other spiral families until a few continuous
// arms bloom from the centre and push the old field out as a ring. Then the angle returns,
// and the golden field regrows inside the arms: the field keeps its own history.
// Seed picks the fraction (number of arms), the density, the birth rate, timing and ending.
uniform vec4 uA;   // x: time s, y: seed, z: duration s
out vec4 fragColor;

uint pcg(uint v){ uint s = v * 747796405u + 2891336453u; uint w = ((s >> ((s >> 28u) + 4u)) ^ s) * 277803737u; return (w >> 22u) ^ w; }
float h11(float n){ return float(pcg(floatBitsToUint(n))) / 4294967295.0; }   // same on every GPU
float ease(float x){ x = clamp(x, 0.0, 1.0); return x * x * (3.0 - 2.0 * x); }
float smoother(float x){ x = clamp(x, 0.0, 1.0); return x * x * x * (x * (6.0 * x - 15.0) + 10.0); }
// integrals of ease and smoother (past 1 they keep growing at slope 1)
float E(float x){ return x <= 0.0 ? 0.0 : (x >= 1.0 ? x - 0.5 : x * x * x - 0.5 * x * x * x * x); }
float S(float x){ return x <= 0.0 ? 0.0 : (x >= 1.0 ? x - 0.5 : x * x * x * x * (x * (x - 3.0) + 2.5)); }

void main() {
    float t = uA.x, seed = uA.y, T = max(uA.z, 1.0);
    vec2 p = (vUV.st * 2.0 - 1.0) * 1.05;

    // ---- the take
    float golden = 0.38196601125;                  // fraction of a turn (1 - 1/phi)
    int pick = int(floor(h11(seed) * 6.0));
    float target = pick == 0 ? 3.0 / 8.0           // 8 arms
                 : pick == 1 ? 2.0 / 5.0           // 5 arms
                 : pick == 2 ? 5.0 / 13.0          // 13 arms
                 : pick == 3 ? 1.0 / 3.0           // 3 arms
                 : pick == 4 ? 3.0 / 8.0
                 :             0.5;                // 2 arms: a split
    float N = 650.0 + floor(h11(seed * 2.1) * 450.0);
    float tIn = 0.08 + 0.08 * h11(seed * 3.7);     // when the drift begins (fraction of T)
    float dIn = 0.3 + 0.1 * h11(seed * 2.9);       // a slow drift through other spiral families
    float hold = 0.1 + 0.1 * h11(seed * 5.3);      // how long the centre holds the fraction
    bool returns = true;                           // the centre always lets go: the arms leave as a ring
    float growth = 25.0 + 15.0 * h11(seed * 4.2);  // seeds born per second: the field renews in ~30 s
    float spin = (h11(seed * 6.6) < 0.5 ? -1.0 : 1.0) * (0.015 + 0.02 * h11(seed * 7.7));
    float tInS = tIn * T, dInS = dIn * T, tBackS = (tIn + dIn + hold) * T, dBackS = 0.16 * T;
    float delta = target - golden;

    // ---- nearest seed. Seed k was born at tau = -k / growth (negative tau: before frame one).
    // Its angle is the sum of the divergence angle at every birth so far: an integral of a(t).
    float c = 0.8 / sqrt(N);
    float s = growth * t;
    float rot = spin * t;                          // a slow rigid turn of the whole head
    float r = length(p);
    float k0 = (r / c) * (r / c) - s;
    float best = 1e9, bk = 0.0, bp = 0.0;
    for (int dk = -70; dk <= 70; dk++) {
        float k = floor(k0) + float(dk);
        float idx = k + s;                         // its distance from the centre grows with time
        if (idx < 0.5 || idx > N) continue;
        float tau = -k / growth;
        float intP = dInS * S((tau - tInS) / dInS) - (returns ? dBackS * E((tau - tBackS) / dBackS) : 0.0);
        float wob = 0.00025 * (1.0 - cos(0.43 * tau)) / 0.43;
        float turns = fract(-k * golden) + fract(growth * (delta * intP + wob));
        float ang = 6.2831853 * turns + rot;
        vec2 q = c * sqrt(idx) * vec2(cos(ang), sin(ang));
        float d = length(p - q);
        if (d < best) {
            best = d; bk = idx;
            bp = smoother((tau - tInS) / dInS) * (1.0 - (returns ? ease((tau - tBackS) / dBackS) : 0.0));
        }
    }
    float u = bk / N;                              // 0 centre .. 1 rim
    float rad = c * (0.16 + 0.24 * sqrt(u)) * (1.0 + 0.35 * bp);   // seeds born in the arms are fuller
    float aa = max(fwidth(r) * 1.25, 1e-4);
    float dotv = 1.0 - smoothstep(rad - aa, rad + aa, best);
    float birth = smoothstep(0.5, 6.0, bk);        // new seeds grow in at the centre
    float rim = 1.0 - smoothstep(0.82, 1.0, u);    // old seeds fade at the rim
    float bright = (0.4 + 0.6 * (1.0 - u)) * birth * rim * (1.0 + 0.25 * bp);
    fragColor = TDOutputSwizzle(vec4(vec3(dotv * bright), 1.0));
}
