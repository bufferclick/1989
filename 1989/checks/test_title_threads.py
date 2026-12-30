import unittest
from title_threads import backtrace, threads


class ThreadSummary(unittest.TestCase):
    def test_thread_name_is_not_the_process_name(self):
        rows=threads('PID TID STAT TIME+ WCHAN CMD\n23 23 S< 00:01.15 0 app.name\n23 31 S 00:03.12 futex_wait UnityMain\n23 45 S 00:00.00 0 unrelated\n42 51 R 00:00.46 0 UnityMain','23')
        self.assertEqual(set(rows),{'23','31'})
        self.assertEqual(rows['31'],dict(role='Unity main',state='S',cpu='00:03.12',wait='futex_wait'))

    def test_stacks_only_contain_known_libraries_and_wait_sites(self):
        raw='''"main" sysTid=123
        #00 pc abcd /apex/whatever/libc.so (epoll_pwait+36)
        "UnityMain" sysTid=129
        #00 pc 1234 /system/lib64/libc.so (pthread_cond_wait+32)
        #01 pc 6578 /private/app/libunity.so
        #02 pc abcd /private/app/libunity.so
        #03 pc 0012 /unknown/module.so (a_private_symbol)
        "something private" sysTid=428
        #00 pc 4321 /system/libc.so (futex_wait+44)
        '''
        self.assertEqual(backtrace(raw,'123'),{'Android main':['libc:epoll'],'Unity main':['libc:pthread_cond','libunity','other']})
        self.assertEqual(backtrace('Permission denied','123'),{})


if __name__=='__main__':unittest.main()
