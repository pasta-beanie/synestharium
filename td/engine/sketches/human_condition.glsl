// THE HUMAN CONDITION: ensō.
// One dry brush tries to draw a circle, again and again. Every attempt lands heavy, thins to a
// dry tail of bristle streaks and leaves a gap; each fades to a ghost under the next, so the
// failures pile up into a palimpsest. Late in the take one attempt is slower, and it closes.
// Cold open: frame one is that finished circle, eroding into dry bristle dust as the first
// attempt begins, so the take ends where it started and loops as one cycle of trying.
// Seed picks how the attempts relate (0 the same circle, 1 each one smaller, like growth rings,
// 2 each one landing somewhere else until the one that closes is centred), the brush (weight,
// dryness), the rhythm, the direction, the gaps, and whether the ghosts stay or let go.
uniform vec4 uA;   // x: time s, y: seed, z: duration s
out vec4 fragColor;

uint pcg(uint v){ uint s = v * 747796405u + 2891336453u; uint w = ((s >> ((s >> 28u) + 4u)) ^ s) * 277803737u; return (w >> 22u) ^ w; }
float h11(float n){ return float(pcg(floatBitsToUint(n))) / 4294967295.0; }   // same on every GPU
float ease(float x){ x = clamp(x, 0.0, 1.0); return x * x * (3.0 - 2.0 * x); }
float ihash(vec2 q){ uvec2 u = uvec2(ivec2(q) + 32768); return float(pcg(u.x * 1973u + pcg(u.y))) / 4294967295.0; }
float vnoise(vec2 p){
    vec2 i = floor(p), f = fract(p); vec2 u = f * f * (3.0 - 2.0 * f);
    return mix(mix(ihash(i), ihash(i + vec2(1, 0)), u.x), mix(ihash(i + vec2(0, 1)), ihash(i + vec2(1, 1)), u.x), u.y);
}

void main() {
    float t = uA.x, seed = uA.y, T = max(uA.z, 1.0);
    vec2 p = (vUV.st * 2.0 - 1.0) * 1.05;
    // ---- the take
    int mode = int(floor(h11(seed * 8.3) * 3.0));
    float period = 3.6 + 1.4 * h11(seed * 1.3);              // seconds between attempts
    float lead = 0.7;                                         // frame one: the first attempt mid-stroke
    float dir = h11(seed * 2.9) < 0.5 ? 1.0 : -1.0;
    float weight = 0.034 + 0.026 * h11(seed * 3.1);           // brush load
    float dryness = 0.55 + 0.4 * h11(seed * 4.7);
    float gapScale = 0.35 + 0.6 * h11(seed * 5.3);
    bool letGo = h11(seed * 6.1) < 0.45;                      // ghosts fade once it closes
    float tLast = 0.72 * T;                                   // the attempt that closes
    int nBefore = int(floor((tLast + lead) / period));
    float tc = t + lead;
    float c = 0.0;
    for (int k = -1; k <= 16; k++) {
        if (k > nBefore) break;
        bool echo = k < 0;                                    // the cold open: the closed circle, eroding
        int kk = echo ? nBefore : k;
        bool last = (kk == nBefore);
        float fk = float(kk);
        float t0 = last ? tLast + lead : fk * period;
        float lt = echo ? 1000.0 : tc - t0;
        if (lt < 0.0) continue;
        float drawS = last ? 3.4 : 1.9 + 0.5 * h11(seed + fk * 3.7);
        float gap = last ? 0.0 : gapScale * (0.25 + 0.6 * h11(seed + fk));
        float span = 6.2831853 - gap + (last ? 0.06 : 0.0);    // the closing one overlaps its start
        float th0 = 6.2831853 * h11(seed * 2.0 + fk);
        // where this attempt is drawn
        vec2 ctr = vec2(0.0);
        float Rk = (k == 0) ? 0.58 : 0.47;                    // the first attempt is close and big
        if (mode == 1) Rk = last ? 0.2 : 0.62 - 0.4 * fk / max(float(nBefore), 1.0);
        if (mode == 2 && !last) ctr = 0.11 * (vec2(h11(seed * 3.3 + fk), h11(seed * 4.4 + fk)) - 0.5) * 2.0;
        vec2 q = p - ctr;
        float r = length(q);
        float th = dir * atan(q.y, q.x);
        float head = ease(lt / drawS) * span;
        float u = mod(th - th0, 6.2831853);
        if (last && u < 0.06 && head > 6.2831853) u += 6.2831853;   // the overlap
        float headSoft = 1.0 - smoothstep(head - 0.05, head, u);
        if (headSoft <= 0.0) continue;
        float un = clamp(u / span, 0.0, 1.0);
        float R = Rk + (last ? 0.0 : (0.03 * sin(th * 2.0 + fk * 1.7) + 0.035 * (vnoise(vec2(th * 1.2, fk * 7.0)) - 0.5)
                                       - 0.05 * un * (h11(seed * 7.0 + fk) - 0.4)));
        float land = ease(un / 0.035);                         // the brush lands
        float lift = 1.0 - ease((un - 0.94) / 0.06);
        float load = (k == 0) ? 1.5 : (last ? 1.3 : 1.0);
        float press = load * weight * (mode == 1 ? mix(0.6, 1.1, Rk / 0.62) : 1.0) * mix(1.0, 0.3, pow(un, 0.7)) * mix(0.25, 1.0, land) * mix(0.35, 1.0, lift);
        if (last && !echo) press *= 1.0 + 0.35 * ease((tc - t0 - drawS) / 14.0);   // the ink wicks outward
        float across = (r - R) / press;
        if (abs(across) > (last ? 4.0 : 1.0)) continue;   // the last keeps room for its bloom
        // bristles: streaks along the stroke; the ink runs out toward the tail
        float streak = vnoise(vec2(u * 3.0 + fk * 17.0, across * 11.0 + fk * 5.0));
        float fine = vnoise(vec2(u * 40.0, across * 26.0 + fk * 9.0));
        float ink = 1.0 - dryness * smoothstep(0.15, 1.0, un);
        if (echo) ink *= 1.0 - ease(t / 2.4);                 // the ink dries out of it
        float b = smoothstep(1.0 - ink - 0.12, 1.0 - ink + 0.12, streak * 0.75 + fine * 0.25);
        float edge = 1.0 - smoothstep(0.7, 1.0, abs(across));
        float body = (0.78 + 0.22 * fine) * edge * b * headSoft;
        // older attempts fade toward ghosts; after closing, they may let go entirely
        float age = (tc - t0) / period;
        float fade = last ? 1.0 : mix(1.0, 0.16, ease((age - 1.0) / 1.5));
        if (!last) fade *= 1.0 - 0.6 * ease((tc - (tLast + lead) - 2.0) / 10.0);   // the ghosts keep receding
        if (echo) fade = 1.0 - ease((t - 0.6) / 2.0);
        if (letGo && !last) fade *= 1.0 - ease((tc - (tLast + lead) - drawS - 0.8) / 2.5);
        float v = body * fade * (last ? 1.25 : 1.0);
        // the moment the last one closes: a brief bloom along the whole ring
        if (last && !echo) {
            float closeT = t0 + drawS;
            float bloom = exp(-pow((tc - closeT - 0.25) / 0.45, 2.0));
            v += bloom * 0.5 * exp(-pow((r - R) / (press * 2.5), 2.0));
        }
        c = max(c, v);
    }
    fragColor = TDOutputSwizzle(vec4(vec3(c), 1.0));
}
