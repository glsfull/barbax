#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Operator side of deploy/ci_run.py: hands FTP credentials to one waiting `beget-deploy` workflow run.

    export BARBAX_FTP_HOST=... BARBAX_FTP_USER=... BARBAX_FTP_PASS=...
    python3 -I deploy/ci_send_creds.py RUN_ID check deploy        # commands for deploy.py, in order
    python3 -I deploy/ci_send_creds.py RUN_ID --restore OLD_RUN_ID "rollback --db --from=2026-12-02"

Downloads the run's one-time public key (artifact `barbax-pubkey`, via `gh`), encrypts the payload and posts it as a
comment on the PR (`gh pr comment`). A fresh random backup key is stored in backup/keys/<RUN_ID>.key (git-ignored);
`ci_send_creds.py decrypt-backup RUN_ID FILE` turns the downloaded `barbax-backup-encrypted` artifact back into
backup/YYYY-MM-DD/. `--restore OLD_RUN_ID` hands the runner the backup key of an older run (from
backup/keys/OLD_RUN_ID.key): the runner downloads that run's encrypted backup into its backup/ before the commands, so
`rollback` works on GitHub Actions too. Credentials are read from the environment only and are never printed.
"""
import os
import secrets
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import ci_run  # noqa: E402


def gh(*args, **kw):
    return subprocess.run(['gh'] + list(args), check=True, **kw)


def key_path(run_id):
    d = os.path.join(REPO, 'backup', 'keys')
    os.makedirs(d, mode=0o700, exist_ok=True)
    return os.path.join(d, '%s.key' % run_id)


def send(run_id, commands, repo, pr, restore=None):
    with tempfile.TemporaryDirectory() as t:
        gh('run', 'download', run_id, '--repo', repo, '--name', 'barbax-pubkey', '--dir', t)
        backup_key = secrets.token_urlsafe(32)
        payload = {'host': os.environ['BARBAX_FTP_HOST'], 'user': os.environ['BARBAX_FTP_USER'],
                   'password': os.environ['BARBAX_FTP_PASS'], 'commands': commands, 'backup_key': backup_key}
        if restore:
            with open(key_path(restore)) as f:
                payload['restore'] = '%s:%s' % (restore, f.read().strip())
        for k, name in (('root', 'BARBAX_FTP_ROOT'), ('tls', 'BARBAX_FTP_TLS'), ('port', 'BARBAX_FTP_PORT')):
            if os.environ.get(name):
                payload[k] = os.environ[name]
        ci_run.validate(payload)
        b64 = ci_run.encrypt(payload, os.path.join(t, 'pubkey.pem'))
    with open(key_path(run_id), 'w') as f:
        f.write(backup_key)
    os.chmod(key_path(run_id), 0o600)
    body = ('%s run=%s %s\n\n<sub>One-time ciphertext for workflow run %s (RSA-OAEP, key exists only on that runner). '
            'Commands are inside the ciphertext.</sub>' % (ci_run.TAG, run_id, b64, run_id))
    gh('pr', 'comment', str(pr), '--repo', repo, '--body', body, stdout=subprocess.DEVNULL)
    print('posted encrypted credentials for run %s on PR #%s; backup key: %s' % (run_id, pr, key_path(run_id)))


def decrypt_backup(run_id, enc_file):
    with open(key_path(run_id)) as f:
        key = f.read().strip()
    names = ci_run.unpack_backup(enc_file, key, os.path.join(REPO, 'backup'), suffix='-run%s' % run_id)
    print('backup restored into %s' % ', '.join(os.path.join(REPO, 'backup', n) for n in names) if names
          else 'nothing restored: the folders already exist')


def main():
    a = sys.argv[1:]
    repo = os.environ.get('BARBAX_REPO', 'glsfull/barbax')
    if len(a) == 3 and a[0] == 'decrypt-backup':
        decrypt_backup(a[1], a[2])
    elif len(a) >= 2 and a[0].isdigit():
        pr = os.environ.get('BARBAX_PR', '6')
        restore = None
        if len(a) >= 4 and a[1] == '--restore' and a[2].isdigit():
            restore, a = a[2], a[:1] + a[3:]
        send(a[0], a[1:], repo, pr, restore)
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
