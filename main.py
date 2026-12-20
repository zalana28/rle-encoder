"""Fastest run-length encoder for the make.fun program/v1 harness.

Reads the one test file in /input (<id>.in: one line of 1 to 900,000
lowercase letters, then a line feed) and writes the run-length encoding
to /output/<id>.out, turning aaabbc into a3b2c1.

Two encoders, chosen from the run density of an 8 KiB sample:

* Dense (almost every run has length 1): a big-integer XOR builds a
  run-boundary mask in C -- byte i of X ^ (X >> 8) is zero exactly when
  letter i repeats letter i-1. itertools.compress picks the run-start
  letters, splitting the mask on its boundary bytes gives the run
  lengths, and slice assignment interleaves letters with digit bytes.
  Counts of 10 or more first become placeholder bytes and are then
  expanded with bytes.replace (one C scan per distinct count), while
  the rare counts over 41 are spliced in directly.

* Sparse (longer runs): a tight loop over the bytes appending to a
  bytearray, with precomputed digit bytes for counts under 64.

A sample that is a single run triggers a whole-file check with
bytes.count, so one run of 900,000 letters encodes in one C scan.
No regular expressions: importing re costs more than it saves here.
"""

import os
from itertools import compress, repeat

# Digit bytes for counts 0..63, used by the sparse loop.
DIG = [str(i).encode() for i in range(64)]
# Mask byte -> 1 at a run boundary, 0 inside a run.
MASK01 = b"\x00" + b"\x01" * 255
# (count - 1) -> digit byte for counts 1..41, '~' placeholder above.
TRANS2 = bytes(range(49, 90)) + b"~" * 215
# count -> digit byte for counts 0..41, '~' placeholder above.
TRANS = bytes(range(48, 90)) + b"~" * 214


def encode_sparse(data):
    out = bytearray()
    append = out.append
    extend = out.extend
    prev = -1
    cnt = 0
    # The trailing NUL sentinel flushes the final run inside the loop.
    for c in data + b"\x00":
        if c == prev:
            cnt += 1
        else:
            if cnt:
                append(prev)
                if cnt < 10:
                    append(48 + cnt)
                elif cnt < 64:
                    extend(DIG[cnt])
                else:
                    extend(str(cnt).encode())
            prev = c
            cnt = 1
    return bytes(out)


def encode_dense(data):
    n = len(data)
    x = int.from_bytes(data)
    mask = (x ^ (x >> 8)).to_bytes(n)
    keys = bytes(compress(data, mask))
    # Splitting the 0/1 mask on boundary bytes leaves one piece of
    # zeros per run, of length count - 1 (after a leading empty piece).
    pieces = mask.translate(MASK01).split(b"\x01")[1:]
    counts = None
    try:
        raw = bytes(map(len, pieces))
    except ValueError:
        # Some count exceeds 256; fall back to a counts list.
        counts = [len(p) + 1 for p in pieces]
        mx = max(counts)
        digits = bytes(map(min, counts, repeat(42))).translate(TRANS)
    else:
        mx = max(raw) + 1
        digits = raw.translate(TRANS2)
    out = bytearray(2 * len(keys))
    out[0::2] = keys
    out[1::2] = digits
    out = bytes(out)
    if mx >= 10:
        if mx > 41:
            # Splice in the few very long runs. Their placeholder is
            # '~' at an odd index, so the run index is index // 2.
            if counts is None:
                counts = [len(p) + 1 for p in pieces]
            parts = []
            pos = 0
            start = 0
            while True:
                p = out.find(b"~", start)
                if p < 0:
                    break
                parts.append(out[pos:p - 1])
                parts.append(out[p - 1:p] + str(counts[p // 2]).encode())
                pos = p + 1
                start = p + 1
            parts.append(out[pos:])
            out = b"".join(parts)
        # Expand placeholder bytes for counts 10..41. Each such byte
        # (':' to 'Y') occurs only as a placeholder: keys are a-z and
        # single-digit counts are '1'..'9'.
        for v in range(10, min(mx, 41) + 1):
            b = bytes((48 + v,))
            if b in out:
                out = out.replace(b, str(v).encode())
    return out


def encode(data):
    n = len(data)
    if n < 4096:
        return encode_sparse(data)
    sample = data[:8192]
    x = int.from_bytes(sample)
    mask = (x ^ (x >> 8)).to_bytes(len(sample))
    runs = len(sample) - mask.count(b"\x00")
    if runs == 1:
        if data.count(data[:1]) == n:
            return data[:1] + str(n).encode()
        return encode_sparse(data)
    if runs > 0.85 * len(sample):
        return encode_dense(data)
    return encode_sparse(data)


name = os.listdir("/input")[0]
with open("/input/" + name, "rb") as f:
    data = f.read().rstrip(b"\r\n")

result = encode(data) if data else b""

with open("/output/" + name.rsplit(".", 1)[0] + ".out", "wb") as f:
    f.write(result + b"\n")
