#!/usr/bin/env python3
"""Tests of deploy/ci_run.py: key round trip, comment matching, command allow-list, encrypted backup."""
import os
import subprocess
import sys
import tarfile
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import ci_run  # noqa: E402


def main():
    with tempfile.TemporaryDirectory() as t:
        os.environ['RUNNER_TEMP'] = t
        ci_run.keygen(os.path.join(t, 'pub'))
        payload = {'host': 'ftp.example', 'user': 'u_' + 'x' * 20, 'password': 'p&!' * 10,
                   'commands': ['check', 'deploy --dry-run', 'rollback --db --from=2026-12-02'], 'backup_key': 'k' * 43}
        b64 = ci_run.encrypt(payload, os.path.join(t, 'pub', 'pubkey.pem'))
        assert payload['password'] not in b64
        assert ci_run.decrypt(b64, os.path.join(t, 'barbax-key', 'key.pem')) == payload
        assert ci_run.validate(payload)[2] == ['rollback', '--db', '--from=2026-12-02']
        # comments: wrong author and wrong run are ignored, the newest matching one wins
        comments = [{'user': {'login': 'glsfull'}, 'body': 'barbax-creds run=7 AAAA'},
                    {'user': {'login': 'mallory'}, 'body': 'barbax-creds run=7 BBBB'},
                    {'user': {'login': 'konard'}, 'body': 'barbax-creds run=8 CCCC'}]
        assert ci_run.find_payload(comments, 7, {'konard', 'glsfull'}) == 'AAAA'
        assert ci_run.find_payload(comments, 8, {'glsfull'}) is None
        for bad in (['rm -rf /'], ['deploy; ls'], ['deploy --yes'], []):
            try:
                ci_run.validate(dict(payload, commands=bad))
            except ValueError:
                continue
            raise AssertionError('accepted %r' % bad)
        try:
            ci_run.encrypt(dict(payload, password='x' * 400), os.path.join(t, 'pub', 'pubkey.pem'))
            raise AssertionError('oversized payload accepted')
        except ValueError:
            pass
        # encrypted backup round trip
        b = os.path.join(t, 'backup', '2026-12-02')
        os.makedirs(b)
        open(os.path.join(b, 'db.sql'), 'w').write('-- secret customer data\n')
        enc = os.path.join(t, 'backup.tar.gz.enc')
        assert ci_run.pack_backup(os.path.join(t, 'backup'), 'secret-key', enc) > 0
        assert b'customer' not in open(enc, 'rb').read()
        subprocess.run(['openssl', 'enc', '-d', '-aes-256-cbc', '-pbkdf2', '-iter', '200000', '-in', enc,
                        '-out', enc + '.tgz', '-pass', 'pass:secret-key'], check=True)
        with tarfile.open(enc + '.tgz') as tf:
            assert 'backup/2026-12-02/db.sql' in tf.getnames()
        assert ci_run.pack_backup(os.path.join(t, 'nothing'), 'k', enc + '2') == 0
    print('ci_run tests: ok')


if __name__ == '__main__':
    main()
