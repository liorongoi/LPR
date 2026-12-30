import io,json,unittest
from pathlib import Path
from unittest.mock import patch
from deploy.linux.ports import choose
from deploy.active_directory import configure

class PortSelection(unittest.TestCase):
    def test_prompt_rejects_busy_and_invalid(self):
        with patch('deploy.linux.ports.available',side_effect=lambda h,p:p!=8765),patch('sys.stdin',io.StringIO('8765\n0\n9123\n')):
            self.assertEqual(choose('127.0.0.1','',True),9123)
            self.assertEqual(choose('127.0.0.1','auto'),8766)
            with self.assertRaises(SystemExit):choose('127.0.0.1','')
    def test_valid_range(self):
        with patch('deploy.linux.ports.available',return_value=True):
            for value in ('443','65536','-1','1:80','0','foo'):
                with self.assertRaises(SystemExit):choose('127.0.0.1',value)
            self.assertEqual(choose('127.0.0.1','443',shared=True),443)
    def test_shared(self):
        site=json.loads(Path('deploy/directory.example.json').read_text())
        site.update(mode='ldaps',https_port=8443)
        env,dex=configure(site,'c'*40,'bind')
        self.assertIn("PLATEWISE_PORT_SUFFIX=':8443'",env)
        self.assertTrue(dex['issuer'].endswith(':8443/dex'))
        self.assertTrue(dex['staticClients'][0]['redirectURIs'][0].endswith(':8443/oauth2/callback'))

    def test_restart_and_live_listener(self):
        import socket
        from deploy.linux.ports import available
        with socket.socket() as listener:
            listener.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
            listener.bind(('127.0.0.1',0))
            listener.listen(1)
            addr=listener.getsockname()
            self.assertFalse(available(*addr))
            with socket.create_connection(addr) as client:
                listener.accept()[0].close()
                client.recv(1)
        self.assertTrue(available(*addr))
