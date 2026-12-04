"""Verify startup failures and shutdown cannot leave sibling services running."""
import importlib.util
from pathlib import Path
import signal
import sys
import types
import unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('container_start',Path(__file__).with_name('start.py'))
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class Process:
    def __init__(self,code=None):
        self.code=code
        self.terminated=False
    def poll(self):
        return self.code
    def terminate(self):
        self.terminated=True
        self.code=-15
    def wait(self,timeout=None):
        return self.code


class StartupTests(unittest.TestCase):
    def test_missing_gpu_fails_before_starting_services(self):
        torch=types.SimpleNamespace(cuda=types.SimpleNamespace(is_available=lambda:False))
        with patch.dict(sys.modules,{'torch':torch}),patch.dict('os.environ',{'MUSIC_DEVICE':'cuda'}),patch.object(module.subprocess,'Popen') as spawn:
            self.assertEqual(module.main(),1)
            spawn.assert_not_called()

    def test_failed_service_terminates_all_siblings(self):
        children=[Process(2),Process(),Process()]
        torch=types.SimpleNamespace(cuda=types.SimpleNamespace(is_available=lambda:True))
        with patch.dict(sys.modules,{'torch':torch}),patch.dict('os.environ',{'MUSIC_DEVICE':'cuda'}),patch.object(module.signal,'signal'),patch.object(module.subprocess,'Popen',side_effect=children):
            self.assertEqual(module.main(),1)
        self.assertTrue(children[1].terminated and children[2].terminated)

    def test_sigterm_stops_all_services_cleanly(self):
        handlers={}
        children=[Process(),Process(),Process()]
        torch=types.SimpleNamespace(cuda=types.SimpleNamespace(is_available=lambda:True))
        with patch.dict(sys.modules,{'torch':torch}),patch.dict('os.environ',{'MUSIC_DEVICE':'cuda'}),patch.object(module.signal,'signal',side_effect=lambda key,value:handlers.update({key:value})),patch.object(module.subprocess,'Popen',side_effect=children),patch.object(module.time,'sleep',side_effect=lambda _:handlers[signal.SIGTERM](None,None)):
            self.assertEqual(module.main(),0)
        self.assertTrue(all(child.terminated for child in children))


if __name__=='__main__':
    unittest.main()
