# drv2.py: the server is stopped or cut off in the middle of the work, with and without a save in between: the Great Hall pack must go on by itself. It gets `farm`; args: seconds after typing, how (stop | crash), save (yes | no)
import time

s = farm.srv  # noqa: F821
after, how, save = float(args[0]), args[1], args[2] == 'yes'  # noqa: F821
s.cmd('lab as Tester function greathall:start')
time.sleep(after)
if save:
    s.cmd('save-all flush')
    time.sleep(4)
late = s.wait(r'\[Great Hall\] (Done|PROBLEM|STOPPED)', 0, 0)
farm.check('the work was still going on', not late, (late or 'no Done yet').strip()[-120:])  # noqa: F821
farm.again(how)  # noqa: F821
l = s.wait(r'\[Great Hall\] (Done|PROBLEM|STOPPED)', 240, 0)
w = s.wait(r'\[Great Hall\] The server was started again', 0, 0)
farm.check('%s %d s after typing, save in between: %s: it goes on by itself' % (how, after, save), bool(l and 'Done' in l), '%s / %s' % ((w or 'no wake line').strip()[-120:], (l or 'no end line').strip()[-200:]))  # noqa: F821
time.sleep(3)
