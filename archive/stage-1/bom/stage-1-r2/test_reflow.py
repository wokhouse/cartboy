"""Synthetic boundary tests for the parser; generated vectors are NOT factory data."""
import unittest, subprocess,sys,tempfile,csv
from pathlib import Path
from reflow_check import trace_checks

def curve(peak=240,hold=20,span=20):
    steps=[(0,25),(80,150),(160,200),(170,217),(170+span,peak),(170+span+hold,peak),(170+span*2+hold,217),(240+span*2+hold,25)]
    return [(i,x+(y-x)*(i-a)/(b-a)) for (a,x),(b,y)in zip(steps,steps[1:]) for i in range(a,b)]+[steps[-1]]

def ok(p,k='sdp36',tl=217):return all(v for _,v in trace_checks(p,k,tl).values())
class TestProfile(unittest.TestCase):
    def test_control(self):
        self.assertTrue(ok(curve()));self.assertTrue(ok(curve(),'ytl'))
        self.assertAlmostEqual(trace_checks(curve(),'ytl',217)['time above TL s'][0],60)
    def test_bad(self):
        for p in [[],curve()[:-100],[(0,0),(1,float('nan')),(2,10)],curve()[::2],curve()+curve()]:
            with self.assertRaises(ValueError):ok(p)
    def test_temp(self):
        self.assertTrue(ok(curve(260)));self.assertFalse(ok(curve(260.01)));self.assertFalse(ok(curve(),tl=220));self.assertFalse(ok(curve(span=6)));self.assertFalse(ok(curve(hold=95)));self.assertFalse(ok(curve(hold=5),'ytl'))
        points=curve();points[205]=(205,216);self.assertFalse(ok(points));self.assertFalse(ok(points,'ytl'))
    def test_cli(self):
        with tempfile.TemporaryDirectory()as td:
            dest=Path(td)/'test_vector.csv'
            with dest.open('w',newline='') as f:
                w=csv.writer(f);w.writerow(['time_s','temp_c']);w.writerows(curve())
            cmd=[sys.executable,'-B',str(Path(__file__).with_name('reflow_check.py')),'sdp36',str(dest),'--liquidus','217','--last','--dry','--no-wash','--passes','1']
            for trial,allowed in ((cmd,True),(cmd[:-1]+['2'],False),([x for x in cmd if x!='--dry'],False),([x for x in cmd if x!='--no-wash'],False),([x for x in cmd if x!='--last'],False)):
                r=subprocess.run(trial,capture_output=True,text=True);self.assertEqual(r.returncode==0,allowed,r.stderr)
                if allowed:self.assertIn('NOT RELEASED',r.stdout)
if __name__=='__main__':unittest.main()
