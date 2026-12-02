#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Runs deploy.py on a GitHub Actions runner without storing any credential in the repository.

Why: the agent's own server cannot reach the Beget hosting network (TCP time-outs), while GitHub-hosted runners can
(.github/workflows/beget-connectivity.yml). The repository has no secrets, so credentials are handed over per run:

  1. `ci_run.py keygen`   on the runner: creates a one-time RSA-3072 key pair; the public key is uploaded as the run
                          artifact `barbax-pubkey`, the private key stays in $RUNNER_TEMP of this run only.
  2. `ci_send_creds.py`   on the operator's machine: downloads that public key, encrypts
                          {host, user, password, commands, backup_key} with RSA-OAEP-SHA256 and posts the ciphertext
                          as a PR comment `barbax-creds run=<RUN_ID> <base64>`.
  3. `ci_run.py run`      on the runner: waits for that comment from an allowed author, decrypts it, masks every
                          secret in the log (::add-mask::), runs `deploy.py <command>` for each requested command, then
                          packs backup/ into a tarball encrypted with backup_key (AES-256-CBC, PBKDF2) for the
                          `barbax-backup-encrypted` artifact. Without backup_key the backup is not uploaded at all.
                          With `restore` = "<OLD_RUN_ID>:<backup_key of that run>" the runner first downloads the
                          `barbax-backup-encrypted` artifact of that older run and decrypts it into backup/, so that
                          `rollback [--db] --from=DATE` works on a fresh runner (it reads backup/DATE/).

The ciphertext in the comment is useless after the run: the private key is deleted with the runner.
Nothing secret is ever printed: deploy.py itself never prints credentials.
"""
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
ALLOWED_COMMANDS = ('check', 'backup', 'deploy', 'verify', 'rollback', 'plan')
ALLOWED_FLAGS = ('--dry-run', '--include-cache', '--skip-backup', '--db', '--essential', '--all')
TAG = 'barbax-creds'
ARTIFACT = 'barbax-backup-encrypted'
RESTORE_RX = r'(\d+):([A-Za-z0-9_-]{20,})'


def log(msg):
    print(time.strftime('%H:%M:%S ') + msg, flush=True)


def keydir():
    d = os.path.join(os.environ.get('RUNNER_TEMP') or '/tmp', 'barbax-key')
    os.makedirs(d, mode=0o700, exist_ok=True)
    return d


def keygen(out_dir):
    priv = os.path.join(keydir(), 'key.pem')
    subprocess.run(['openssl', 'genpkey', '-algorithm', 'RSA', '-pkeyopt', 'rsa_keygen_bits:3072', '-out', priv],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    os.chmod(priv, 0o600)
    os.makedirs(out_dir, exist_ok=True)
    pub = os.path.join(out_dir, 'pubkey.pem')
    subprocess.run(['openssl', 'pkey', '-in', priv, '-pubout', '-out', pub], check=True)
    with open(os.path.join(out_dir, 'run.json'), 'w') as f:
        json.dump({'run_id': os.environ.get('GITHUB_RUN_ID', 'local'), 'sha': os.environ.get('GITHUB_SHA', '')}, f)
    log('one-time public key written to %s (private key kept on this runner only)' % pub)


def encrypt(payload, pubkey_pem_path):
    """RSA-OAEP-SHA256 of a small JSON payload (<= 318 bytes for RSA-3072) -> base64 text."""
    data = json.dumps(payload, separators=(',', ':')).encode()
    if len(data) > 318:
        raise ValueError('payload too large for RSA-3072 OAEP-SHA256: %d bytes' % len(data))
    r = subprocess.run(['openssl', 'pkeyutl', '-encrypt', '-pubin', '-inkey', pubkey_pem_path,
                        '-pkeyopt', 'rsa_padding_mode:oaep', '-pkeyopt', 'rsa_oaep_md:sha256'],
                       input=data, stdout=subprocess.PIPE, check=True)
    return base64.b64encode(r.stdout).decode()


def decrypt(b64, privkey_pem_path):
    r = subprocess.run(['openssl', 'pkeyutl', '-decrypt', '-inkey', privkey_pem_path,
                        '-pkeyopt', 'rsa_padding_mode:oaep', '-pkeyopt', 'rsa_oaep_md:sha256'],
                       input=base64.b64decode(b64), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True)
    return json.loads(r.stdout.decode())


def find_payload(comments, run_id, allowed):
    """Ciphertext of the newest comment `barbax-creds run=<run_id> <base64>` by an allowed author, or None."""
    rx = re.compile(r'%s\s+run=(\d+)\s+([A-Za-z0-9+/=\s]+)' % TAG)
    for c in reversed(comments):
        if (c.get('user') or {}).get('login') not in allowed:
            continue
        m = rx.search(c.get('body') or '')
        if m and m.group(1) == str(run_id):
            return re.sub(r'\s+', '', m.group(2))
    return None


def gh_get(url):
    req = urllib.request.Request(url, headers={'Accept': 'application/vnd.github+json', 'User-Agent': 'barbax-ci',
                                               'Authorization': 'Bearer ' + os.environ['GITHUB_TOKEN']})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def pr_numbers(repo, branch):
    owner = repo.split('/')[0]
    prs = gh_get('https://api.github.com/repos/%s/pulls?state=open&head=%s:%s' % (repo, owner, branch))
    return [p['number'] for p in prs]


def wait_payload(repo, prs, run_id, allowed, timeout):
    # only comments created after this run started (the comment can only be written after keygen anyway)
    since = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(time.time() - 3600))
    t_end = time.time() + timeout
    while time.time() < t_end:
        for n in prs:
            comments = gh_get('https://api.github.com/repos/%s/issues/%d/comments?per_page=100&since=%s'
                              % (repo, n, since))
            comments.sort(key=lambda c: c['created_at'])
            b64 = find_payload(comments, run_id, allowed)
            if b64:
                log('encrypted credentials found in a comment on PR #%d' % n)
                return b64
        time.sleep(10)
    return None


def validate(payload):
    cmds = payload.get('commands') or []
    if not cmds:
        raise ValueError('no commands in the payload')
    for c in cmds:
        parts = c.split()
        if not parts or parts[0] not in ALLOWED_COMMANDS or any(
                p not in ALLOWED_FLAGS and not re.fullmatch(r'--from=\d{4}-\d{2}-\d{2}', p) for p in parts[1:]):
            raise ValueError('command not allowed: %r' % c)
    for k in ('host', 'user', 'password'):
        if not payload.get(k):
            raise ValueError('missing %s' % k)
    if payload.get('restore') and not re.fullmatch(RESTORE_RX, payload['restore']):
        raise ValueError('restore must be "<RUN_ID>:<backup key>"')
    return [c.split() for c in cmds]


def pack_backup(backup_root, key, out_path):
    """backup/ -> tar.gz encrypted with AES-256-CBC (PBKDF2, 200k iterations). Returns the size or 0."""
    if not os.path.isdir(backup_root) or not os.listdir(backup_root):
        return 0
    tmp = out_path + '.tar.gz'
    with tarfile.open(tmp, 'w:gz') as t:
        t.add(backup_root, arcname='backup')
    subprocess.run(['openssl', 'enc', '-aes-256-cbc', '-pbkdf2', '-iter', '200000', '-salt', '-in', tmp,
                    '-out', out_path, '-pass', 'env:BARBAX_BACKUP_KEY'],
                   check=True, env=dict(os.environ, BARBAX_BACKUP_KEY=key))
    os.remove(tmp)
    return os.path.getsize(out_path)


def unpack_backup(enc_path, key, backup_root, suffix=None):
    """Reverse of pack_backup: decrypts the tarball and adds its backup/<DATE>/ folders to backup_root.
    Returns the restored folder names. An existing folder is never overwritten: the restored copy is skipped,
    or stored as <DATE><suffix> when a suffix is given."""
    with tempfile.TemporaryDirectory() as t:
        tgz = os.path.join(t, 'b.tar.gz')
        subprocess.run(['openssl', 'enc', '-d', '-aes-256-cbc', '-pbkdf2', '-iter', '200000', '-in', enc_path,
                        '-out', tgz, '-pass', 'env:BARBAX_BACKUP_KEY'],
                       check=True, stderr=subprocess.DEVNULL, env=dict(os.environ, BARBAX_BACKUP_KEY=key))
        with tarfile.open(tgz) as tf:
            tf.extractall(os.path.join(t, 'x'), **({'filter': 'data'} if hasattr(tarfile, 'data_filter') else {}))
        src = os.path.join(t, 'x', 'backup')
        os.makedirs(backup_root, exist_ok=True)
        done = []
        for name in sorted(os.listdir(src)):
            dst = name
            if os.path.exists(os.path.join(backup_root, dst)) and suffix:
                dst = name + suffix
            if name == 'keys' or os.path.exists(os.path.join(backup_root, dst)):
                continue
            shutil.move(os.path.join(src, name), os.path.join(backup_root, dst))
            done.append(dst)
        return done


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kw):
        return None


def download_artifact(repo, run_id, name, dest):
    """Downloads the zip of a run artifact. The API answers 302 to a signed storage URL, which must be fetched
    without the GitHub token (the storage rejects a foreign Authorization header)."""
    arts = gh_get('https://api.github.com/repos/%s/actions/runs/%s/artifacts?per_page=100' % (repo, run_id))
    art = [a for a in arts.get('artifacts', []) if a['name'] == name and not a.get('expired')]
    if not art:
        raise RuntimeError('run %s has no (unexpired) artifact %s' % (run_id, name))
    req = urllib.request.Request(art[0]['archive_download_url'], headers={
        'Accept': 'application/vnd.github+json', 'User-Agent': 'barbax-ci',
        'Authorization': 'Bearer ' + os.environ['GITHUB_TOKEN']})
    try:
        r = urllib.request.build_opener(_NoRedirect).open(req, timeout=60)
    except urllib.error.HTTPError as e:
        if e.code not in (301, 302, 303, 307, 308):
            raise
        r = urllib.request.urlopen(urllib.request.Request(e.headers['Location'], headers={'User-Agent': 'barbax-ci'}),
                                   timeout=300)
    with r, open(dest, 'wb') as f:
        shutil.copyfileobj(r, f)


def restore_backup(repo, spec, backup_root):
    """spec "<RUN_ID>:<key>": the encrypted backup of that run -> backup_root/<DATE>/."""
    run_id, key = re.fullmatch(RESTORE_RX, spec).groups()
    with tempfile.TemporaryDirectory() as t:
        z = os.path.join(t, 'a.zip')
        download_artifact(repo, run_id, ARTIFACT, z)
        with zipfile.ZipFile(z) as zf:
            zf.extract('backup.tar.gz.enc', t)
        names = unpack_backup(os.path.join(t, 'backup.tar.gz.enc'), key, backup_root)
    for n in names:
        db = os.path.join(backup_root, n, 'db.sql')
        log('restored backup/%s from run %s (db.sql: %s)' % (
            n, run_id, '%.1f MB' % (os.path.getsize(db) / 1e6) if os.path.exists(db) else 'none'))
    if not names:
        log('run %s: nothing new to restore' % run_id)


def run(out_dir):
    repo = os.environ['GITHUB_REPOSITORY']
    run_id = os.environ['GITHUB_RUN_ID']
    branch = os.environ.get('GITHUB_HEAD_REF') or os.environ['GITHUB_REF_NAME']
    allowed = set(filter(None, os.environ.get('BARBAX_ALLOWED_AUTHORS', '').split(',')))
    timeout = int(os.environ.get('BARBAX_WAIT_SECONDS', '900'))
    prs = [int(x) for x in os.environ.get('BARBAX_PR', '').split(',') if x] or pr_numbers(repo, branch)
    log('waiting up to %ds for `%s run=%s` on PR %s from %s' % (timeout, TAG, run_id, prs, sorted(allowed)))
    b64 = wait_payload(repo, prs, run_id, allowed, timeout)
    if not b64:
        sys.exit('no credentials arrived; nothing was done')
    priv = os.path.join(keydir(), 'key.pem')
    payload = decrypt(b64, priv)
    os.remove(priv)  # one-time key: the comment can never be decrypted again
    for k in ('password', 'user', 'backup_key'):
        if payload.get(k):
            print('::add-mask::%s' % payload[k], flush=True)
    if payload.get('restore'):
        print('::add-mask::%s' % payload['restore'].split(':', 1)[-1], flush=True)
    cmds = validate(payload)
    env = dict(os.environ, BARBAX_FTP_HOST=payload['host'], BARBAX_FTP_USER=payload['user'],
               BARBAX_FTP_PASS=payload['password'])
    for k, name in (('root', 'BARBAX_FTP_ROOT'), ('tls', 'BARBAX_FTP_TLS'), ('port', 'BARBAX_FTP_PORT')):
        if payload.get(k):
            env[name] = str(payload[k])
    backup_root = env.get('BARBAX_BACKUP_DIR') or os.path.join(REPO, 'backup')
    if payload.get('restore'):
        restore_backup(repo, payload['restore'], backup_root)
    env.pop('GITHUB_TOKEN', None)
    rc = 0
    for c in cmds:
        log('=== deploy.py %s' % ' '.join(c))
        rc = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'deploy.py')] + c, env=env).returncode
        log('=== deploy.py %s -> exit %d' % (c[0], rc))
        if rc:
            break
    os.makedirs(out_dir, exist_ok=True)
    if payload.get('backup_key'):
        size = pack_backup(backup_root, payload['backup_key'], os.path.join(out_dir, 'backup.tar.gz.enc'))
        log('encrypted backup: %.1f MB' % (size / 1e6) if size else 'no backup made in this run')
    else:
        log('no backup_key: the backup (if any) is NOT uploaded')
    sys.exit(rc)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'keygen':
        keygen(sys.argv[2] if len(sys.argv) > 2 else 'ci-pubkey')
    elif cmd == 'run':
        run(sys.argv[2] if len(sys.argv) > 2 else 'ci-out')
    else:
        sys.exit('usage: ci_run.py keygen [OUT_DIR] | run [OUT_DIR]')


if __name__ == '__main__':
    main()
