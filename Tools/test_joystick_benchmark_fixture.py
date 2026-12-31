import unittest,tempfile,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'Scenery'))
from joystick_fixture import neutral_input
class Restoration(unittest.TestCase):
 def test_exception_restores_original_bytes(self):
  with tempfile.TemporaryDirectory() as d:
   r=Path(d);p=r/'Flightline/Saved/Controls/Logitech046D-C215-center.txt';p.parent.mkdir(parents=True);p.write_bytes(b'v1 .49 .51 .48\r\n')
   with self.assertRaises(RuntimeError):
    with neutral_input(r,r/'evidence',lambda:[.75,.5,.55]):
     self.assertNotEqual(p.read_bytes(),b'v1 .49 .51 .48\r\n');raise RuntimeError('simulated failed flight')
   self.assertEqual(p.read_bytes(),b'v1 .49 .51 .48\r\n')
 def test_unsafe_position_never_writes(self):
  with tempfile.TemporaryDirectory() as d:
   r=Path(d)
   with self.assertRaises(AssertionError):
    with neutral_input(r,r/'evidence',lambda:[.99,.5,.5]):pass
   self.assertFalse((r/'Flightline').exists())
 def test_disconnected_does_not_create_calibration(self):
  with tempfile.TemporaryDirectory() as d:
   r=Path(d)
   with neutral_input(r,r/'evidence',lambda:None) as record:self.assertFalse(record['connected'])
   self.assertFalse((r/'Flightline').exists())
 def test_input_movement_rejects_route_and_restores_calibration(self):
  with tempfile.TemporaryDirectory() as d:
   r=Path(d);p=r/'Flightline/Saved/Controls/Logitech046D-C215-center.txt';p.parent.mkdir(parents=True);p.write_bytes(b'original calibration')
   readings=iter([[.75,.5,.55]]*3+[[.5,.5,.5]])
   with self.assertRaises(AssertionError):
    with neutral_input(r,r/'evidence',lambda:next(readings)):pass
   self.assertEqual(p.read_bytes(),b'original calibration')
if __name__=='__main__':unittest.main()
