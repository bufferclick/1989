import unittest
from renderer_readback import evidence


class DeviceTest(unittest.TestCase):
    threads='1452 1455 UnityMain\n1452 1458 RenderThread'
    def test_accepts_engine_or_game_thread(self):
        for tid,tag,text in [(1455,'Unity','Version: OpenGL ES 3.2 SwiftShader'),(1455,'EGL_emulation','eglMakeCurrent: 0xabcd: ver 3 0 (tinfo 0x42)')]:
            self.assertIn(text,evidence(f'12-08 01:23:45.000 1452 {tid} D {tag}: {text}','1452',self.threads))

    def test_dialog_supported_apis_flags_and_other_pids_do_not_prove_game_renderer(self):
        for pid,tid,tag,msg in [(1452,1458,'EGL_emulation','eglMakeCurrent: 0xab: ver 3 0'),(901,1455,'Unity','Version: OpenGL ES 3.2'),
                                (1452,1455,'Unity','Supported devices: OpenGL ES 3.2'),(1452,1455,'RotoGraphics','Requesting -force-gles30 on Unity startup')]:
            with self.assertRaises(ValueError):evidence(f'12-08 01:23:45.000 {pid} {tid} D {tag}: {msg}','1452',self.threads)
