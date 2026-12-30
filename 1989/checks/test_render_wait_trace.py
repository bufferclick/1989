import unittest
from render_wait_trace import summarize


class ScopedTrace(unittest.TestCase):
    def test_nesting_and_off_cpu_only_for_our_thread(self):
        def line(t,ev,msg,tid=567):return f' UnityMain-{tid}   (  123) [002] d..3 {t}: {ev}: {msg}'.encode()
        trace=[line('20.000','tracing_mark_write','B|123|eglSwapBuffers'),
               line('20.100','tracing_mark_write','B|123|Surface::queueBuffer'),
               line('20.200','tracing_mark_write','E|123'),
               line('21.000','tracing_mark_write','B|123|dequeueBuffer /not-to-be-shared'),
               line('21.100','sched_switch','prev_pid=567 prev_prio=120 prev_state=S ==> next_comm=other next_pid=42 next_prio=120'),
               line('21.600','sched_blocked_reason','pid=567 iowait=0 caller=futex_wait_queue+0x1'),
               line('23.100','tracing_mark_write','B|777|private',tid=42)]
        r=summarize(trace,{567:'Unity main'},123);s=r['threads']['Unity main']
        self.assertEqual(s['openAtEnd'],[{'scope':'eglSwapBuffers','ms':3100},{'scope':'dequeueBuffer','ms':2100}])
        self.assertEqual((s['lastState'],s['lastOffCpuMs'],s['lastReportedWait']),('S',2000,'futex'))
        self.assertEqual(s['completed'],{'queueBuffer':1});self.assertNotIn('private',str(r))

    def test_missing_trace_does_not_locate_a_wait(self):
        with self.assertRaises(ValueError):summarize([b'Permission denied'],{33:'Unity main'},1)


if __name__=='__main__':unittest.main()
