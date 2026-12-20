[![](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
![](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/zalana28/rle-encoder/rank.svg)
![](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/zalana28/rle-encoder/reward.svg)

# Fastest Run-Length Encoder

Entry for the make.fun bounty
[Fastest Run-Length Encoder](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58).

`main.py` (Python 3.13, standard library only) reads the single test file
from `/input/<id>.in` — one line of 1 to 900,000 lowercase ASCII letters —
and writes its run-length encoding to `/output/<id>.out`, turning
`aaabbc` into `a3b2c1`. Every maximal run becomes the letter followed by
its decimal length, with no separators.

The encoder picks between two strategies from the run density of an
8 KiB sample. When almost every run has length 1, a big-integer XOR
(`X ^ (X >> 8)`) builds a run-boundary mask in C, `itertools.compress`
picks the run-start letters, splitting the mask gives the run lengths,
and slice assignment interleaves letters with digit bytes; counts of
10 or more are expanded from placeholder bytes with `bytes.replace`,
and very long runs are spliced in directly. When runs are longer, a
tight loop over the bytes appends to a `bytearray` with precomputed
digit bytes. A single run of 900,000 letters is caught by a
`bytes.count` check and encoded in one C scan. No regular expressions:
importing `re` costs more than it saves at these sizes.
