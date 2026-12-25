#!/usr/bin/env python3
"""Is a data pack that was written just now the one that was tested?   python3 scripts/groundpack/frozen.py <file.zip> [other.zip]   prints its two numbers, and what is different from the other one.

The first number is the sha256 of the file. The bytes of a zip depend on the version of the compressor, so there is a second one: the sha256 over the names and texts of all files in it. When the first is another one and the
second is right, the pack is the same for the game."""
import hashlib, sys, zipfile
sha = lambda b: hashlib.sha256(b).hexdigest()


def read(path):
    with open(path, 'rb') as f: return f.read()


def texts(path):
    with zipfile.ZipFile(path) as z: return {n: sha(z.read(n)) for n in z.namelist()}


def content(path): return sha('\n'.join('%s  %s' % (h, n) for n, h in sorted(texts(path).items())).encode())
def numbers(path): return sha(read(path)), content(path)


def compare(a, b, most=8):
    """names of files that differ between two packs"""
    p, q = texts(a), texts(b); return ['only in the first: ' + n for n in sorted(set(p) - set(q))][:most] + ['only in the second: ' + n for n in sorted(set(q) - set(p))][:most] + ['different: ' + n for n in sorted(set(p) & set(q)) if p[n] != q[n]][:most]


if __name__ == '__main__':
    for f in sys.argv[1:]: print('%s\n  file     %s\n  content  %s' % (f, *numbers(f)))
    if len(sys.argv) == 3: print('\n'.join(compare(*sys.argv[1:])) or 'the same files with the same texts')
