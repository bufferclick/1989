import unittest
from renderer_readback import evidence, diagnostics


class DeviceTest(unittest.TestCase):
    threads='1452 1455 UnityMain\n1452 1458 RenderThread'
    def test_accepts_engine_or_game_thread(self):
        for tid,tag,text in [(1455,'RotoGraphics','Current draw: client=3 surface=1440x720 GL_VERSION=OpenGL ES 3.0 SwiftShader'),(1455,'Unity','Version: OpenGL ES 3.2 SwiftShader'),(1455,'EGL_emulation','eglMakeCurrent: 0xabcd: ver 3 0 (tinfo 0x42)')]:
            self.assertIn(text,evidence(f'12-08 01:23:45.000 1452 {tid} D {tag}: {text}','1452',self.threads))

    def test_dialog_supported_apis_flags_and_other_pids_do_not_prove_game_renderer(self):
        for pid,tid,tag,msg in [(1452,1458,'EGL_emulation','eglMakeCurrent: 0xab: ver 3 0'),(901,1455,'Unity','Version: OpenGL ES 3.2'),
                                (1452,1458,'RotoGraphics','Current draw: client=3 surface=1440x720 GL_VERSION=OpenGL ES 3.2'),
                                (1452,1455,'RotoGraphics','Current draw: client=3 surface=1x1 GL_VERSION=OpenGL ES 3.0'),
                                (1452,1455,'Unity','Supported devices: OpenGL ES 3.2'),(1452,1455,'RotoGraphics','Requesting -force-gles30 on Unity startup')]:
            with self.assertRaises(ValueError):evidence(f'12-08 01:23:45.000 {pid} {tid} D {tag}: {msg}','1452',self.threads)

    def test_failed_version_probes_and_extension_strings_are_not_a_device(self):
        msgs=('eglCreateContext: EGL_BAD_CONFIG: no ES 3.2 support','eglCreateContext: EGL_BAD_CONFIG: no ES 3.1 support',
              'GL_EXT_debug_marker GL_EXT_robustness GL_OES_EGL_sync GL_OES_EGL_image GL_OES_EGL_image_external GL_OES_depth24',
              'eglMakeCurrent: 0x0: ver 3 0','[EGL] Request: OpenGL ES 3.0')
        log='\n'.join('12-27 14:27:59.054 1452 1455 D '+('Unity' if msg.startswith(('GL_', '[')) else 'EGL_emulation')+': '+msg for msg in msgs)
        with self.assertRaises(ValueError):evidence(log,'1452',self.threads)
        report=list(diagnostics(log,'1452'));self.assertEqual(len(report),4)
        self.assertIn('EGL_BAD_CONFIG',report[0]);self.assertNotIn('GL_EXT_',str(report))
