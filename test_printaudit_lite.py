import struct, tempfile, unittest
from pathlib import Path
import printaudit_lite as pal


def _cube(s=10.0):
    v = [(0,0,0),(s,0,0),(s,s,0),(0,s,0),(0,0,s),(s,0,s),(s,s,s),(0,s,s)]
    f = [(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),(2,3,7),(2,7,6),(0,4,7),(0,7,3),(1,2,6),(1,6,5)]
    return [(v[a],v[b],v[c]) for a,b,c in f]


def _write_stl(p: Path, tris):
    buf = bytearray(b"test".ljust(80, b" ")) + struct.pack("<I", len(tris))
    for a, b, c in tris:
        buf += struct.pack("<12fH", 0,0,0, *a, *b, *c, 0)
    p.write_bytes(bytes(buf))


class TestLite(unittest.TestCase):
    def test_watertight_cube(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "c.stl"
            _write_stl(p, _cube(20.0))
            r = pal.inspect_stl(p)
            self.assertTrue(r["watertight"])
            self.assertAlmostEqual(r["volume_cm3"], 8.0, places=2)
            self.assertTrue(r["fits_bambu_a1_mini_180"])

    def test_hole_detected(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "open.stl"
            _write_stl(p, _cube(20.0)[:-1])
            r = pal.inspect_stl(p)
            self.assertFalse(r["watertight"])
            self.assertGreater(r["boundary_edges"], 0)


if __name__ == "__main__":
    unittest.main()
