"""lz.py: the game's LZSS (decoder at $5796/$57AC in the main program, bank $68).

Stream: flag bytes, bits MSB first: 1 = literal byte, 0 = match. A match is one byte (absolute position in a
256-byte ring) plus a 4-bit length (value + 2, so 2..17). Length nibbles are packed two per byte, high nibble
first; the byte holding a pair is read when its first nibble is needed. The ring starts zeroed, write position
0xEF, and every output byte goes into it.

    decode(data, start, stop=None, n=None) -> (bytes, end offset)
stop: a byte value that ends the output (the game stops a message at 00); n: an output length instead."""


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
