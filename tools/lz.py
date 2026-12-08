"""lz.py: the game's LZSS (decoder at $5796/$57AC in the main program, bank $68).

Stream: flag bytes, bits MSB first: 1 = literal byte, 0 = match. A match is one byte (absolute position in a
256-byte ring) plus a 4-bit length (value + 2, so 2..17). Length nibbles are packed two per byte, high nibble
first; the byte holding a pair is read when its first nibble is needed. The ring starts zeroed, write position
0xEF, and every output byte goes into it.

    decode(data, start, stop=None, n=None) -> (bytes, end offset)
stop: a byte value that ends the output (the game stops a message at 00); n: an output length instead."""


def tokens(data, newest=False):
    """Greedy parse: a list of literal ints and (ring position, length) matches.

    newest=False (oldest ring position wins a tie) reproduces 33 of 51 original blocks of slots 03-04 byte for
    byte; both orders give the same size."""
    ring = bytearray(256)
    w = 0xEF
    out, i, n = [], 0, len(data)
    while i < n:
        best_len, best_pos = 0, 0
        # candidates: every ring start position; a match may run into bytes it is itself writing
        order = range(1, 257) if newest else range(256, 0, -1)
        for back in order:
            pos = (w - back) & 0xFF
            length = 0
            while length < 17 and i + length < n:
                src = (pos + length) & 0xFF
                dist = (src - w) & 0xFF
                b = data[i + dist] if dist < length else ring[src]
                if b != data[i + length]:
                    break
                length += 1
            if length > best_len:
                best_len, best_pos = length, pos
                if length == 17:
                    break
        if best_len >= 2:
            out.append((best_pos, best_len))
            step = best_len
        else:
            out.append(data[i])
            step = 1
        for k in range(step):
            ring[w] = data[i + k]
            w = (w + 1) & 0xFF
        i += step
    return out


def pack(toks):
    """Serialize tokens: flag bytes (MSB first, 1 = literal), match = position byte, lengths as shared nibbles."""
    out = bytearray()
    lens = [t[1] - 2 for t in toks if isinstance(t, tuple)]
    m = 0  # index of the next match
    for g in range(0, len(toks), 8):
        group = toks[g:g + 8]
        flags = 0
        for k, t in enumerate(group):
            if not isinstance(t, tuple):
                flags |= 0x80 >> k
        out.append(flags)
        for t in group:
            if isinstance(t, tuple):
                out.append(t[0])
                if m % 2 == 0:
                    out.append(lens[m] << 4 | (lens[m + 1] if m + 1 < len(lens) else 0))
                m += 1
            else:
                out.append(t)
    return bytes(out)


def encode(data, newest=False):
    return pack(tokens(data, newest))


def encode_best(data):
    """Smallest stream for the same decoder: shortest-path parse (literal = 9 bits, match = 13) instead of the
    greedy one. Used for rebuilt text; `encode` stays the one that reproduces the original blocks."""
    n = len(data)
    ring = bytearray(256)
    best = [(0, 0)] * n                      # longest match at i: (length, ring position)
    pairs = {}
    for i in range(n):
        w = (0xEF + i) & 0xFF
        top, pos = 0, 0
        if i < 256:                          # the ring still holds its starting zeros: try every position
            for p in range(256):
                k = 0
                while k < 17 and i + k < n:
                    src = (p + k) & 0xFF
                    dist = (src - w) & 0xFF
                    if (data[i + dist] if dist < k else ring[src]) != data[i + k]:
                        break
                    k += 1
                if k > top:
                    top, pos = k, p
        else:
            for j in reversed(pairs.get(data[i:i + 2], ())):
                if j < i - 256:
                    break
                k = 2
                while k < 17 and i + k < n and data[j + k] == data[i + k]:
                    k += 1
                if k > top:
                    top, pos = k, (0xEF + j) & 0xFF
                    if k == 17:
                        break
        best[i] = (top, pos)
        ring[w] = data[i]
        pairs.setdefault(data[i:i + 2], []).append(i)
    cost = [0] * (n + 18)
    take = [1] * n
    for i in range(n - 1, -1, -1):
        cost[i] = cost[i + 1] + 9
        for k in range(2, best[i][0] + 1):
            if cost[i + k] + 13 < cost[i]:
                cost[i], take[i] = cost[i + k] + 13, k
    toks, i = [], 0
    while i < n:
        toks.append(data[i] if take[i] == 1 else (best[i][1], take[i]))
        i += take[i]
    return pack(toks)


def decode(d, p, stop=None, n=None, end=None):
    """end: a source offset; decoding stops once the source pointer reaches it (a block's next neighbour)."""
    ring = bytearray(256)
    w = 0xEF
    out = bytearray()
    flags = bits = 0
    nib = None  # pending low nibble
    while n is None or len(out) < n:
        if end is not None and p >= end:
            break
        if not bits:
            flags = d[p]
            p += 1
            bits = 8
        bit = flags & 0x80
        flags = (flags << 1) & 0xFF
        bits -= 1
        if bit:
            b = d[p]
            p += 1
            out.append(b)
            ring[w] = b
            w = (w + 1) & 0xFF
            if stop is not None and b == stop:
                break
            continue
        pos = d[p]
        p += 1
        if nib is None:
            v = d[p]
            p += 1
            length = (v >> 4) + 2
            nib = v & 0x0F
        else:
            length = nib + 2
            nib = None
        done = False
        for _ in range(length):
            b = ring[pos]
            pos = (pos + 1) & 0xFF
            out.append(b)
            ring[w] = b
            w = (w + 1) & 0xFF
            if (stop is not None and b == stop) or (n is not None and len(out) >= n):
                done = True
                break
        if done:
            break
    return bytes(out), p
