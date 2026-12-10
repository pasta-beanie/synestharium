// THE DIGITAL SOUL: one bit of difference.
// A rule computes row after row, printing upward as a tape of dim bits. A second copy runs
// the same rule from the same start, so it is invisible: only where the two disagree is lit.
// Just before frame one a bit flips in the copy; the take opens close up on it, already branching,
// and pulls back over 6 s. The bright figure that grows is the
// shape of that single difference (an exact Sierpinski fractal for the linear rules, a torn
// lattice or a travelling particle for the complex ones). At the turn a second bit flips on
// the far side: the two differences meet, and in the linear rules they cancel into clean holes.
// Near the end the copy becomes the original again: the figure is cut by one clean edge and
// rises away, leaving only the quiet computation it came from (a near-still close that loops).
// Input 0: the tape (digital_soul_tape.glsl). The seed's rule and flips: digital_soul_take.py.
uniform vec4 uA;    // x: time s, y: seed, z: duration s
uniform vec4 uCA;   // x: rule, y: rows per second, z: flip row, w: flip column
uniform vec4 uCB;   // x: second flip row, y: second flip column, z: resync row
out vec4 fragColor;
float ease(float x){ x = clamp(x, 0.0, 1.0); return x * x * (3.0 - 2.0 * x); }

uvec2 rowBits(int run, int row) {
    vec4 v = texelFetch(sTD2DInputs[0], ivec2(run, row), 0);
    uvec4 h = uvec4(v + 0.5);
    return uvec2(h.x | (h.y << 16), h.z | (h.w << 16));
}
uint bitOf(uvec2 b, int col) { return col < 32 ? (b.x >> uint(col)) & 1u : (b.y >> uint(col - 32)) & 1u; }

void main() {
    float t = uA.x;
    vec2 p = (vUV.st * 2.0 - 1.0) * 1.05;          // y up
    const float W = 64.0, VIS = 72.0;
    vec2 size = vec2(1.04, 1.04 * VIS / W);
    vec2 g = (vec2(p.x, -p.y) / size + 0.5) * vec2(W, VIS);    // cell coords, y down
    // opening: a close-up on the first difference, already branching, then the view pulls
    // back to reveal it is one small event in a whole tape of computation
    float zk = ease((t - 1.0) / 6.0);
    float z = mix(3.4, 1.0, zk);
    vec2 C = vec2(W, VIS) * 0.5;
    vec2 F = vec2(uCA.w + 0.5, VIS - 7.0);
    g = mix(F, C, zk) + (g - C) / z;
    if (g.x < 0.0 || g.x >= W || g.y < 0.0 || g.y >= VIS) { fragColor = TDOutputSwizzle(vec4(0, 0, 0, 1)); return; }
    float yRow = g.y + t * uCA.y;                   // newest row at the bottom; the tape rises
    int row = int(floor(yRow));
    int col = int(floor(g.x));
    uint a = bitOf(rowBits(0, row), col);
    uint b = bitOf(rowBits(1, row), col);
    bool diff = a != b;
    vec2 f = vec2(fract(g.x), fract(yRow)) - 0.5;
    float aa = fwidth(g.x);
    float sq = 1.0 - smoothstep(0.34 - aa, 0.34 + aa, max(abs(f.x), abs(f.y)));
    float rd = 1.0 - smoothstep(0.36 - aa, 0.36 + aa, length(f));
    // dim computation, bright difference
    float glow = exp(-dot(f, f) * 5.0);                 // a soft halo inside the cell
    float c = diff ? 1.0 * rd + 0.3 * glow : (a == 1u ? 0.065 * sq : 0.0);
    // the second flipped bit (the turn) is announced by a ring that closes onto it as it prints
    {
        vec2 cell = vec2(uCB.y, uCB.x);
        vec2 fc = vec2(cell.x + 0.5, cell.y + 0.5 - t * uCA.y);
        float age = (VIS - fc.y) / uCA.y + 0.4;    // seconds since the ring began (0.4 s before it prints)
        float rr = mix(9.0, 0.7, ease(age / 1.0));
        float ring = abs(length(g - fc) - rr);
        c += (1.0 - smoothstep(0.0, 0.14, ring)) * (1.0 - ease((age - 1.0) / 1.8)) * step(0.0, age);
    }
    // soft edges: new rows ease in at the bottom, old rows dissolve at the top
    float edge = smoothstep(0.0, 14.0, g.y) * (1.0 - smoothstep(VIS - 2.5, VIS, g.y))
               * smoothstep(0.0, 1.5, g.x) * (1.0 - smoothstep(W - 1.5, W, g.x));
    fragColor = TDOutputSwizzle(vec4(vec3(c * edge), 1.0));
}
