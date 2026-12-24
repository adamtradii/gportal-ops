#!/usr/bin/env python3
"""Test double: a tiny FTP server on 127.0.0.1 that serves one folder, so the tests can see what the real lftp says and does
over FTP. Used by test_ftp_exact.py and test_datapack_ftp.py only.
  * It answers a path that does not exist in the words of G-Portal's server ("550 path does not exists") and knows no NLST
    ("502 'nlst' not implemented", workflow run 51536430271). What else that server does is not known and not imitated.
  * rules = [(command, regex of its argument, answer)]: that answer is given instead of the real one. 'DROP' closes the
    connection, 'HANG' never answers. login = the answer to PASS.
  * log = every (command, argument) that arrived."""
import os
import re
import socket
import threading
import time


class MiniFTP:
    def __init__(self, root, rules=(), login='230 logged in'):
        self.root, self.rules, self.login, self.log = os.path.abspath(root), list(rules), login, []
        self.server = socket.socket()
        self.server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server.bind(('127.0.0.1', 0))
        self.server.listen(16)
        self.port = self.server.getsockname()[1]
        threading.Thread(target=self.accept, daemon=True).start()

    def close(self):
        self.server.close()

    def accept(self):
        while True:
            try:
                c, _ = self.server.accept()
            except OSError:
                return
            threading.Thread(target=self.client, args=(c,), daemon=True).start()

    def client(self, c):
        cwd, data = '/', None

        def say(text):
            c.sendall((text + '\r\n').encode())

        say('220 mini')
        for raw in c.makefile('rb'):
            cmd, _, arg = raw.decode('utf-8', 'replace').rstrip('\r\n').partition(' ')
            cmd = cmd.upper()
            self.log.append((cmd, arg))
            rule = next((a for k, r, a in self.rules if k == cmd and re.search(r, arg)), None)
            path = os.path.normpath(arg if arg.startswith('/') else cwd.rstrip('/') + '/' + arg)
            real = self.root + path
            if rule == 'HANG':
                time.sleep(3600)
            elif rule == 'DROP' or cmd == 'QUIT':
                break
            elif rule:
                say(rule)
            elif cmd == 'USER':
                say('331 password please')
            elif cmd == 'PASS':
                say(self.login)
            elif cmd == 'PWD':
                say('257 "%s"' % cwd)
            elif cmd == 'TYPE':
                say('200 ok')
            elif cmd == 'NLST':
                say("502 'nlst' not implemented")
            elif cmd in ('CWD', 'DELE', 'RETR') and not (os.path.isdir(real) if cmd == 'CWD' else os.path.isfile(real)):
                say('550 path does not exists')
            elif cmd == 'CWD':
                cwd = path
                say('250 ok')
            elif cmd == 'DELE':
                os.remove(real)
                say('250 deleted')
            elif cmd in ('PASV', 'EPSV'):
                if data:
                    data.close()
                data = socket.socket()
                data.bind(('127.0.0.1', 0))
                data.listen(1)
                p = data.getsockname()[1]
                say('229 ok (|||%d|)' % p if cmd == 'EPSV' else '227 ok (127,0,0,1,%d,%d)' % (p // 256, p % 256))
            elif cmd in ('RETR', 'STOR', 'LIST'):
                say('150 go')
                d, _ = data.accept()
                if cmd == 'STOR':
                    with open(real, 'wb') as f:
                        for b in iter(lambda: d.recv(65536), b''):
                            f.write(b)
                elif cmd == 'RETR':
                    with open(real, 'rb') as f:
                        d.sendall(f.read())
                else:
                    top = self.root + (cwd if arg.startswith('-') else path)
                    for n in sorted(os.listdir(top)):
                        p = os.path.join(top, n)
                        d.sendall(('%srw-rw-rw- 1 none none %d Dec 23 22:35 %s\r\n'
                                   % ('d' if os.path.isdir(p) else '-', os.path.getsize(p), n)).encode())
                d.close()
                say('226 done')
            else:
                say("502 '%s' not implemented" % cmd.lower())
        if data:
            data.close()
        c.close()
