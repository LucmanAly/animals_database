"""python3 -m unittest discover tests      (from the repository root)
cinematic/index_clips.py once dropped the 'web' field and check.py then died with KeyError. This works on a copy, never on the real catalog."""
import json, os, shutil, subprocess, sys, tempfile, unittest
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
class Catalog(unittest.TestCase):
    def setUp(s):
        s.t = tempfile.mkdtemp(); c = s.t + '/cinematic'; os.makedirs(c + '/clips')
        for n in os.listdir(R):
            if n not in ('.git', 'cinematic', 'catalog.json', 'check.py'): os.symlink(f'{R}/{n}', f'{s.t}/{n}')
        for n in os.listdir(R + '/cinematic'):
            if n not in ('clips', 'index_clips.py', '_tmp', '__pycache__'): os.symlink(f'{R}/cinematic/{n}', f'{c}/{n}')
        for n in os.listdir(R + '/cinematic/clips'):
            if os.path.isdir(f'{R}/cinematic/clips/{n}'): os.symlink(f'{R}/cinematic/clips/{n}', f'{c}/clips/{n}')
        for n in ('catalog.json', 'check.py', 'cinematic/index_clips.py'): shutil.copy(f'{R}/{n}', f'{s.t}/{n}')
    def tearDown(s): shutil.rmtree(s.t)
    def run_(s, *a): return subprocess.run([sys.executable, *a], cwd=s.t, capture_output=True, text=True)
    def make(s): r = s.run_('cinematic/index_clips.py'); s.assertEqual(r.returncode, 0, r.stderr); return open(s.t + '/catalog.json').read(), open(s.t + '/cinematic/clips/index.json').read()
    def test_same_every_time_and_no_faults(s):
        before = json.load(open(s.t + '/catalog.json')); one = s.make(); two = s.make(); s.assertEqual(one, two); s.assertEqual(before, json.loads(one[0]), 'catalog.json is not what index_clips.py makes: run it and commit'); r = s.run_('check.py'); s.assertEqual(r.returncode, 0, r.stdout[:600] + r.stderr[-600:]); s.assertIn('No faults.', r.stdout)
    def test_every_edition_is_listed(s):
        for a in json.loads(s.make()[0])['animals']:
            for k in ('model', 'web', 'lite', 'game', 'map') if 'cinematic' in a else (): s.assertTrue(os.path.isfile(os.path.join(R, a['cinematic'][k])), (a['id'], k))
if __name__ == '__main__': unittest.main()
