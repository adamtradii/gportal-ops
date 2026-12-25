"""swap.py (farm driver): what the lead does at a later stop: clean stop, the new power_pack.zip (it lies in up/) takes the place of the old one, start"""
import hashlib, os, shutil
here = os.path.dirname(os.path.abspath(__file__)); sha = lambda f: hashlib.sha256(open(f, 'rb').read()).hexdigest()
new, old = os.path.join(here, 'up', 'power_pack.zip'), os.path.join(farm.w, 'datapacks', 'power_pack.zip')                                              # noqa: F821
x = farm.srv.stop(); farm.check('clean stop before the new zip', x[1], 'on the server until now: power_pack.zip %s' % sha(old)[:12]); farm.keep_console()        # noqa: F821
shutil.copy(new, old); farm.check('ON THE SERVER, power_pack.zip', None, sha(old)); farm.start()                                                          # noqa: F821
