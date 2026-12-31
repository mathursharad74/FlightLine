"""Asset-level courtyard regression tests; runs without Unreal."""
import unittest, math, json, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from generate_scene_geometry import triangulate_building, inside_building, cross, Mesh, xyz, ROOT

def area(r):
    return abs(sum(r[i][0]*r[(i+1)%len(r)][1]-r[(i+1)%len(r)][0]*r[i][1] for i in range(len(r)))/2)

class CourtyardTests(unittest.TestCase):
    def check_polygon(self,outer,holes):
        p,ts,rings=triangulate_building(outer,holes)
        self.assertTrue(ts)
        actual=sum(cross(p[a],p[b],p[c])/2 for a,b,c in ts)
        expected=area(outer)-sum(area(h) for h in holes)
        self.assertAlmostEqual(actual,expected,delta=max(.001,expected*1e-7))
        for a,b,c in ts:
            # Multiple barycentric interior samples catch crossing/filling holes.
            for weights in [(1/3,1/3,1/3),(.8,.1,.1),(.1,.8,.1),(.1,.1,.8)]:
                e=sum(p[v][0]*w for v,w in zip((a,b,c),weights))
                n=sum(p[v][1]*w for v,w in zip((a,b,c),weights))
                self.assertTrue(inside_building(e,n,outer,holes))
        return rings

    def test_square_courtyard_winding_and_hvac(self):
        outer=[(0,0),(20,0),(20,20),(0,20)]
        hole=[(5,5),(15,5),(15,15),(5,15)]
        for o,h in [(outer,hole),(outer[::-1],hole[::-1])]:
            rings=self.check_polygon(o,[h])
            self.assertFalse(inside_building(10,10,o,[h]))
            self.assertTrue(inside_building(2,10,o,[h]))
            self.assertGreater(sum(cross((0,0),rings[0][i],rings[0][(i+1)%4]) for i in range(4)),0)
            self.assertLess(sum(cross((0,0),rings[1][i],rings[1][(i+1)%4]) for i in range(4)),0)
            wall=Mesh()
            for r in rings:
                for i,a in enumerate(r):
                    z=r[(i+1)%len(r)]
                    wall.quad([xyz(*a,0),xyz(*z,0),xyz(*z,12),xyz(*a,12)])
            self.assertEqual(len(wall.f),16) # Eight exterior + eight courtyard triangles.

    def test_concave_multiple_holes(self):
        self.check_polygon([(0,0),(30,0),(30,10),(20,10),(20,30),(0,30)],
            [[(2,2),(8,2),(8,8),(2,8)],[(3,15),(10,15),(10,23),(3,23)]])

    def test_repeated_closing_vertices(self):
        self.check_polygon([(0,0),(10,0),(10,0),(10,10),(0,10),(0,0)],
            [[(2,2),(4,2),(4,4),(2,4),(2,2)]])

    def test_all_corrected_municipal_courtyards(self):
        source=ROOT/'SourceAssets/buildings-corrected.json'
        if not source.exists():self.skipTest('Corrected municipal source absent')
        buildings=json.loads(source.read_text())
        tested=0
        for b in buildings:
            if b.get('holes'):
                with self.subTest(building=b['id']):self.check_polygon(b['points'],b['holes'])
                tested+=1
        self.assertGreater(tested,0)
        print('Validated courtyard buildings:',tested)

if __name__=='__main__':unittest.main()
