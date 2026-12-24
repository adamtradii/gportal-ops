"""Read selected members of a remote zip with HTTP range requests (no full download)."""
import io, sys, time, urllib.request, zipfile

class RangeFile(io.RawIOBase):
    def __init__(self, url, block=1 << 20):
        self.url = url; self.pos = 0; self.block = block; self.cache = {}
        # resolve redirect once and learn the size
        req = urllib.request.Request(url, headers={'Range': 'bytes=0-0', 'User-Agent': 'curl/8'})
        with urllib.request.urlopen(req, timeout=60) as r:
            self.final = r.geturl()
            cr = r.headers.get('Content-Range')
            self.size = int(cr.split('/')[1])
    def seekable(self): return True
    def readable(self): return True
    def tell(self): return self.pos
    def seek(self, off, whence=0):
        if whence == 0: self.pos = off
        elif whence == 1: self.pos += off
        else: self.pos = self.size + off
        return self.pos
    def _get(self, a, b):
        for i in range(5):
            try:
                req = urllib.request.Request(self.final, headers={'Range': 'bytes=%d-%d' % (a, b), 'User-Agent': 'curl/8'})
                with urllib.request.urlopen(req, timeout=120) as r:
                    d = r.read()
                if len(d) == b - a + 1: return d
            except Exception as e:
                err = e
                # the signed url may have expired: resolve again
                try:
                    req = urllib.request.Request(self.url, headers={'Range': 'bytes=0-0', 'User-Agent': 'curl/8'})
                    with urllib.request.urlopen(req, timeout=60) as r: self.final = r.geturl()
                except Exception: pass
            time.sleep(2 + 2 * i)
        raise IOError('range %d-%d failed' % (a, b))
    def read(self, n=-1):
        if n < 0: n = self.size - self.pos
        n = min(n, self.size - self.pos)
        if n <= 0: return b''
        out = bytearray()
        while n > 0:
            bi = self.pos // self.block
            if bi not in self.cache:
                a = bi * self.block; b = min(self.size, a + self.block * 8) - 1   # fetch 8 blocks at once
                d = self._get(a, b)
                for k in range(0, len(d), self.block): self.cache[(a + k) // self.block] = d[k:k + self.block]
                if len(self.cache) > 256:
                    for key in list(self.cache)[:64]: del self.cache[key]
            blk = self.cache[bi]; o = self.pos - bi * self.block
            take = blk[o:o + n]
            out += take; self.pos += len(take); n -= len(take)
            if not take: break
        return bytes(out)
    def readinto(self, b):
        d = self.read(len(b)); b[:len(d)] = d; return len(d)

if __name__ == '__main__':
    url, outdir = sys.argv[1], sys.argv[2]
    pats = [p.lower() for p in sys.argv[3:]]
    rf = RangeFile(url)
    print('size', rf.size)
    z = zipfile.ZipFile(io.BufferedReader(rf, 1 << 20))
    names = z.namelist()
    print(len(names), 'entries')
    open(outdir + '/_listing.txt', 'w').write('\n'.join('%d\t%s' % (i.file_size, i.filename) for i in z.infolist()))
    for i in z.infolist():
        low = i.filename.lower()
        if any(p in low for p in pats) and not i.is_dir():
            t0 = time.time()
            data = z.read(i)
            dest = outdir + '/' + i.filename.split('/')[-1]
            open(dest, 'wb').write(data)
            print('got %s %d bytes in %.1fs' % (i.filename, len(data), time.time() - t0))
