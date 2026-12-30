"""Keeps the parsed YAML of the export's scenes and prefabs. Every step of a build reads the same files again (a room's scene
some ten times in all), and turning a big scene's text into Python objects takes 5 to 20 seconds each time.
With HK_CACHE set to a folder, the first read leaves the result there (pickle, compressed) and the later ones, in any tool,
load it in well under a second. A file is known by its path, size and date. Each load gives new objects, so what a tool changes
in them stays in that tool. Without HK_CACHE nothing is kept."""
import os, pickle, hashlib, zlib
try: from compression import zstd
except ImportError: zstd = None
DIR = os.environ.get('HK_CACHE')
_MEM = {}; _MAX = 200 << 20          # this process's own copies, still packed


def _pack(b): return b'Z' + zstd.compress(b, 1) if zstd else b'z' + zlib.compress(b, 1)
def _unpack(b): return zstd.decompress(b[1:]) if b[:1] == b'Z' else zlib.decompress(b[1:])


def load(path, kind, read):
    """read(path), or what it gave the last time"""
    if not DIR: return read(path)
    st = os.stat(path); p = os.path.abspath(path).replace('\\', '/')
    key = hashlib.sha1(f'{kind}|{os.path.normcase(p)}|{st.st_size}|{st.st_mtime_ns}'.encode()).hexdigest()
    b = _MEM.get(key); f = f'{DIR}/{key[:2]}/{key}'
    if b is None:
        try:
            with open(f, 'rb') as h: b = h.read()
        except OSError: b = None
    if b:
        try: r = pickle.loads(_unpack(b)); _keep(key, b); return r
        except Exception: pass                    # a file cut short: read the export again
    r = read(path); b = _pack(pickle.dumps(r, 5))
    try:
        os.makedirs(os.path.dirname(f), exist_ok=True); t = f'{f}.{os.getpid()}'
        with open(t, 'wb') as h: h.write(b)
        os.replace(t, f)
    except OSError: pass
    _keep(key, b)
    return r


def _keep(key, b):
    if len(b) > _MAX // 4: return
    _MEM.pop(key, None); _MEM[key] = b
    while sum(map(len, _MEM.values())) > _MAX: _MEM.pop(next(iter(_MEM)))
