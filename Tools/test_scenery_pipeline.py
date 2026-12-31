"""Fast failure-path checks; does not replace generated-data or rendered acceptance."""
import unittest,tempfile,json,importlib.util
from pathlib import Path
spec=importlib.util.spec_from_file_location('pipeline',Path(__file__).with_name('scenery.py'));p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
class Checkpoints(unittest.TestCase):
 def test_changed_or_missing_airport_output_invalidates_resume(self):
  with tempfile.TemporaryDirectory() as d:
   w=Path(d);f=w/'SourceAssets/Airports/base-index.json';f.parent.mkdir(parents=True);f.write_text('first');j={'index_sha256':p.sha(f)}
   self.assertTrue(p.checkpoint_outputs('airports',w,j));f.write_text('changed');self.assertFalse(p.checkpoint_outputs('airports',w,j));f.unlink();self.assertFalse(p.checkpoint_outputs('airports',w,j))
 def test_missing_shard_invalidates_bake(self):
  with tempfile.TemporaryDirectory() as d:self.assertFalse(p.checkpoint_outputs('bake',Path(d),{'shard_identities':{'tile':'abc'}}))
 def test_project_escape_rejected(self):
  with self.assertRaises(ValueError):p.contained(p.ROOT/'../../outside')
 def test_required_stage_order(self):
  self.assertLess(p.STAGES.index('airport_heights'),p.STAGES.index('audit'));self.assertLess(p.STAGES.index('audit'),p.STAGES.index('build'));self.assertEqual(p.STAGES[-1],'validate')
if __name__=='__main__':unittest.main()
