// THE DIGITAL SOUL, pass 1: the tape. Two runs of the same 64-cell cellular automaton (fixed ends),
// one row per pixel (y). Column 0: the original run. Column 1: the same run with one bit
// flipped at row uCA.z, column uCA.w, a second at row uCB.x, column uCB.y, and from row uCB.z
// on it is the original again (the difference is forgotten). Each row: four exact 16-bit halves.
// Row n is computed from the seed by n steps, so any row is reproducible from (seed, rule).
uniform vec4 uA;    // x: time s, y: seed, z: duration s
uniform vec4 uCA;   // x: rule, y: rows per second, z: flip row, w: flip column
uniform vec4 uCB;   // x: second flip row, y: second flip column, z: resync row
out vec4 fragColor;

uint pcg(uint v){ uint s = v * 747796405u + 2891336453u; uint w = ((s >> ((s >> 28u) + 4u)) ^ s) * 277803737u; return (w >> 22u) ^ w; }

uvec2 stepCA(uvec2 c, uint rule) {
    // 64 cells in two words (x: cells 0-31, y: cells 32-63), dead cells beyond both ends.
    // (Not a ring: on a ring of 64 the linear rules empty themselves out after 32 steps.)
    uvec2 l = uvec2(c.x << 1, (c.y << 1) | (c.x >> 31));     // left neighbour, cell i-1
    uvec2 r = uvec2((c.x >> 1) | (c.y << 31), c.y >> 1);     // right neighbour, cell i+1
    uvec2 o = uvec2(0u);
    for (uint pat = 0u; pat < 8u; pat++) {          // Wolfram numbering: pattern = l c r
        if (((rule >> pat) & 1u) == 0u) continue;
        uvec2 ml = ((pat & 4u) != 0u) ? l : ~l;
        uvec2 mc = ((pat & 2u) != 0u) ? c : ~c;
        uvec2 mr = ((pat & 1u) != 0u) ? r : ~r;
        o |= ml & mc & mr;
    }
    return o;
}

void main() {
    ivec2 px = ivec2(gl_FragCoord.xy);
    int row = px.y;
    bool perturbed = px.x == 1;
    uint seed = uint(uA.y);
    uint rule = uint(uCA.x + 0.5);
    int flipRow = int(uCA.z + 0.5);
    int flipCol = int(uCA.w + 0.5);
    int flipRow2 = int(uCB.x + 0.5);
    int flipCol2 = int(uCB.y + 0.5);
    int syncRow = int(uCB.z + 0.5);
    uvec2 c = uvec2(pcg(seed * 2u + 11u), pcg(seed * 2u + 12u));
    uvec2 o = c;                                    // the original, kept alongside the copy
    for (int n = 0; n < row; n++) {
        c = stepCA(c, rule);
        if (perturbed) o = stepCA(o, rule);
        if (perturbed && n + 1 >= syncRow) c = o;
        if (perturbed && n + 1 == flipRow) {
            if (flipCol < 32) c.x ^= (1u << uint(flipCol)); else c.y ^= (1u << uint(flipCol - 32));
        }
        if (perturbed && n + 1 == flipRow2) {
            if (flipCol2 < 32) c.x ^= (1u << uint(flipCol2)); else c.y ^= (1u << uint(flipCol2 - 32));
        }
    }
    fragColor = vec4(float(c.x & 0xFFFFu), float(c.x >> 16), float(c.y & 0xFFFFu), float(c.y >> 16));
}
