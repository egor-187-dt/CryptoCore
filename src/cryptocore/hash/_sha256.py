"""Eight SHA-256 rounds per loop; same FIPS 180-4 equations and register rotation."""

def rounds(state, words, constants):
    a, b, c, d, e, f, g, h = state
    mask = 0xffffffff
    for base in range(0, 64, 8):
        # Round base+0; register names rotate instead of copying eight values
        s1 = ((e >> 6) | (e << 26)) ^ ((e >> 11) | (e << 21)) ^ ((e >> 25) | (e << 7))
        t = (h + s1 + (g ^ (e & (f ^ g))) + constants[base+0] + words[base+0]) & mask
        d = (d + t) & mask
        s0 = ((a >> 2) | (a << 30)) ^ ((a >> 13) | (a << 19)) ^ ((a >> 22) | (a << 10))
        h = (t + s0 + ((a & b) | (c & (a | b)))) & mask
        # Round base+1; register names rotate instead of copying eight values
        s1 = ((d >> 6) | (d << 26)) ^ ((d >> 11) | (d << 21)) ^ ((d >> 25) | (d << 7))
        t = (g + s1 + (f ^ (d & (e ^ f))) + constants[base+1] + words[base+1]) & mask
        c = (c + t) & mask
        s0 = ((h >> 2) | (h << 30)) ^ ((h >> 13) | (h << 19)) ^ ((h >> 22) | (h << 10))
        g = (t + s0 + ((h & a) | (b & (h | a)))) & mask
        # Round base+2; register names rotate instead of copying eight values
        s1 = ((c >> 6) | (c << 26)) ^ ((c >> 11) | (c << 21)) ^ ((c >> 25) | (c << 7))
        t = (f + s1 + (e ^ (c & (d ^ e))) + constants[base+2] + words[base+2]) & mask
        b = (b + t) & mask
        s0 = ((g >> 2) | (g << 30)) ^ ((g >> 13) | (g << 19)) ^ ((g >> 22) | (g << 10))
        f = (t + s0 + ((g & h) | (a & (g | h)))) & mask
        # Round base+3; register names rotate instead of copying eight values
        s1 = ((b >> 6) | (b << 26)) ^ ((b >> 11) | (b << 21)) ^ ((b >> 25) | (b << 7))
        t = (e + s1 + (d ^ (b & (c ^ d))) + constants[base+3] + words[base+3]) & mask
        a = (a + t) & mask
        s0 = ((f >> 2) | (f << 30)) ^ ((f >> 13) | (f << 19)) ^ ((f >> 22) | (f << 10))
        e = (t + s0 + ((f & g) | (h & (f | g)))) & mask
        # Round base+4; register names rotate instead of copying eight values
        s1 = ((a >> 6) | (a << 26)) ^ ((a >> 11) | (a << 21)) ^ ((a >> 25) | (a << 7))
        t = (d + s1 + (c ^ (a & (b ^ c))) + constants[base+4] + words[base+4]) & mask
        h = (h + t) & mask
        s0 = ((e >> 2) | (e << 30)) ^ ((e >> 13) | (e << 19)) ^ ((e >> 22) | (e << 10))
        d = (t + s0 + ((e & f) | (g & (e | f)))) & mask
        # Round base+5; register names rotate instead of copying eight values
        s1 = ((h >> 6) | (h << 26)) ^ ((h >> 11) | (h << 21)) ^ ((h >> 25) | (h << 7))
        t = (c + s1 + (b ^ (h & (a ^ b))) + constants[base+5] + words[base+5]) & mask
        g = (g + t) & mask
        s0 = ((d >> 2) | (d << 30)) ^ ((d >> 13) | (d << 19)) ^ ((d >> 22) | (d << 10))
        c = (t + s0 + ((d & e) | (f & (d | e)))) & mask
        # Round base+6; register names rotate instead of copying eight values
        s1 = ((g >> 6) | (g << 26)) ^ ((g >> 11) | (g << 21)) ^ ((g >> 25) | (g << 7))
        t = (b + s1 + (a ^ (g & (h ^ a))) + constants[base+6] + words[base+6]) & mask
        f = (f + t) & mask
        s0 = ((c >> 2) | (c << 30)) ^ ((c >> 13) | (c << 19)) ^ ((c >> 22) | (c << 10))
        b = (t + s0 + ((c & d) | (e & (c | d)))) & mask
        # Round base+7; register names rotate instead of copying eight values
        s1 = ((f >> 6) | (f << 26)) ^ ((f >> 11) | (f << 21)) ^ ((f >> 25) | (f << 7))
        t = (a + s1 + (h ^ (f & (g ^ h))) + constants[base+7] + words[base+7]) & mask
        e = (e + t) & mask
        s0 = ((b >> 2) | (b << 30)) ^ ((b >> 13) | (b << 19)) ^ ((b >> 22) | (b << 10))
        a = (t + s0 + ((b & c) | (d & (b | c)))) & mask
    state[:] = [(x+y) & mask for x,y in zip(state, (a,b,c,d,e,f,g,h))]
