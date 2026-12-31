from unittest.mock import patch
from pathlib import Path
import runpy,sys,os,tempfile
kit=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(kit))
sys.argv=[str(kit/'setup_network.py'),'','']
def fake(args,**kwargs):
    if 'route' in args: return 'default via 13.25.33.1 dev eth1 src 13.25.33.60 metric 100\n'
    return '1: lo inet 127.0.0.1/8 scope host lo\n2: eth0 inet 10.45.22.1/16 scope global eth0\n3: eth1 inet 13.25.33.60/24 scope global eth1\n'
def test(inputs,expected):
    with patch('builtins.input',side_effect=inputs), patch('subprocess.check_output',side_effect=fake),patch('ports.available',side_effect=lambda h,p:p!=8765):
        try:
            runpy.run_path(sys.argv[0],run_name='__main__')
        except SystemExit as e:
            assert 'Cancelled' in str(e)
        assert Path('listener').read_text().splitlines()==expected
with tempfile.TemporaryDirectory() as d:
    os.chdir(d)
    first=['13.25.33.60','13.25.33.0/24','8766']
    test(['A'],first)
    test(['p','9123','q'],first)
    test(['i','2','a'],['10.45.22.1','10.45.0.0/16','8766'])
    test(['i','10.45.22.1','c','13.22.0.0/16,10.0.0.5','p','9123','a'],['10.45.22.1','13.22.0.0/16,10.0.0.5','9123'])
    test(['','p','8765','c','bad','i','13.0.0.45','a'],first)
print('All five setup checks passed')
