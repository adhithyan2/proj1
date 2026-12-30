"""Backup / restore for LASAK pilot (SQLite + uploads, Postgres path).

SQLite (default, local/pilot):
    cd backend
    python scripts/backup_restore.py backup \
        --db instance/cognitive_analyzer.db --uploads uploads \
        --out-dir backups
    # -> backups/lasak-backup-YYYYmmdd-HHMMSS.tar.gz
    #    containing db.sqlite3, uploads/... and manifest.json
    #    (per-file sha256 + sizes + created_at + format version)

    python scripts/backup_restore.py restore \
        --archive backups/lasak-backup-....tar.gz \
        --db instance/cognitive_analyzer.db --uploads uploads \
        --i-understand-restore [--force]

Restore verifies every sha256 in the manifest BEFORE writing, refuses
to overwrite existing db/uploads without --force, and requires
--i-understand-restore (it replaces live data). Stop the app first;
restore into a scratch path and sanity-check before swapping live.

Postgres (production target):
    DATABASE_URL=postgresql://... python scripts/backup_restore.py \
        backup --postgres [--dry-run] --out-dir backups
    DATABASE_URL=postgresql://... python scripts/backup_restore.py \
        restore --postgres --archive backups/lasak-pg-....dump \
        --i-understand-restore [--dry-run]

Uses pg_dump -Fc / pg_restore --clean --if-exists. If the binaries are
absent (or --dry-run), the exact command is printed and nothing runs.
The DATABASE_URL password is passed via PGPASSWORD env, never argv.
Uploads on S3: rely on bucket versioning/lifecycle instead (see
docs/PILOT_CHECKLIST.md); this script covers local uploads only.
"""
import argparse
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
from datetime import datetime, timezone
from urllib.parse import unquote, urlparse

FORMAT_VERSION = 1
MANIFEST_NAME = 'manifest.json'


class BackupError(Exception):
    pass


def _sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def backup_sqlite(db_path, uploads_dir, out_dir, now=None):
    """Create timestamped tar.gz + manifest. Returns archive path."""
    if not os.path.isfile(db_path):
        raise BackupError(f'database file not found: {db_path}')
    os.makedirs(out_dir, exist_ok=True)
    stamp = (now or datetime.now(timezone.utc)).strftime('%Y%m%d-%H%M%S')
    archive_path = os.path.join(out_dir, f'lasak-backup-{stamp}.tar.gz')
    if os.path.exists(archive_path):
        raise BackupError(f'archive already exists: {archive_path}')

    files = []  # (arcname, source path)
    files.append(('db.sqlite3', db_path))
    if uploads_dir and os.path.isdir(uploads_dir):
        for root, _dirs, names in os.walk(uploads_dir):
            for name in sorted(names):
                source = os.path.join(root, name)
                rel = os.path.relpath(source, uploads_dir)
                files.append((f'uploads/{rel}', source))
    manifest = {
        'format_version': FORMAT_VERSION,
        'kind': 'sqlite+uploads',
        'created_at': datetime.now(timezone.utc).isoformat(),
        'files': [{'path': arc, 'sha256': _sha256_file(src),
                   'size': os.path.getsize(src)} for arc, src in files],
    }
    manifest_bytes = json.dumps(manifest, indent=2).encode()
    with tarfile.open(archive_path, 'w:gz') as tar:
        for arc, src in files:
            tar.add(src, arcname=arc)
        info = tarfile.TarInfo(MANIFEST_NAME)
        info.size = len(manifest_bytes)
        info.mtime = int(datetime.now(timezone.utc).timestamp())
        tar.addfile(info, io.BytesIO(manifest_bytes))
    return archive_path


def _read_manifest(tar):
    try:
        member = tar.getmember(MANIFEST_NAME)
    except KeyError:
        raise BackupError('archive has no manifest.json; refusing')
    manifest = json.loads(tar.extractfile(member).read().decode())
    if manifest.get('format_version') != FORMAT_VERSION:
        raise BackupError(
            f"unsupported backup format {manifest.get('format_version')}")
    return manifest


def verify_archive(archive_path):
    """Verify manifest checksums; return manifest. Raises BackupError."""
    with tarfile.open(archive_path, 'r:gz') as tar:
        manifest = _read_manifest(tar)
        for entry in manifest['files']:
            try:
                member = tar.getmember(entry['path'])
            except KeyError:
                raise BackupError(f"missing in archive: {entry['path']}")
            data = tar.extractfile(member).read()
            if len(data) != entry['size'] or \
                    _sha256_bytes(data) != entry['sha256']:
                raise BackupError(
                    f"checksum mismatch (tampered/corrupt): "
                    f"{entry['path']}")
    return manifest


def restore_sqlite(archive_path, db_path, uploads_dir, force=False):
    """Verify then restore db + uploads. Refuses overwrite w/o force."""
    manifest = verify_archive(archive_path)  # before touching anything
    db_exists = os.path.exists(db_path)
    uploads_nonempty = bool(uploads_dir and os.path.isdir(uploads_dir)
                            and os.listdir(uploads_dir))
    if (db_exists or uploads_nonempty) and not force:
        raise BackupError(
            'target db/uploads already exist; refusing to overwrite '
            'without --force (stop the app first)')
    with tarfile.open(archive_path, 'r:gz') as tar:
        for entry in manifest['files']:
            arc = entry['path']
            data = tar.extractfile(tar.getmember(arc)).read()
            if arc == 'db.sqlite3':
                target = db_path
            elif arc.startswith('uploads/'):
                if not uploads_dir:
                    continue
                rel = arc[len('uploads/'):]
                # Path-traversal guard on archive member names.
                target = os.path.normpath(os.path.join(uploads_dir, rel))
                if not target.startswith(
                        os.path.normpath(os.path.abspath(uploads_dir))
                        + os.sep):
                    raise BackupError(f'unsafe path in archive: {arc}')
            else:
                raise BackupError(f'unexpected file in archive: {arc}')
            os.makedirs(os.path.dirname(os.path.abspath(target)),
                        exist_ok=True)
            with open(target, 'wb') as handle:
                handle.write(data)
    return manifest


# --- Postgres -----------------------------------------------------------

def _pg_parts(database_url):
    parsed = urlparse(database_url.replace(
        'postgresql+psycopg2://', 'postgresql://').replace(
        'postgres://', 'postgresql://'))
    if parsed.scheme != 'postgresql' or not parsed.path.strip('/'):
        raise BackupError('DATABASE_URL is not a Postgres URL')
    env = dict(os.environ)
    if parsed.password:
        env['PGPASSWORD'] = unquote(parsed.password)
    conn = ['-h', parsed.hostname or 'localhost',
            '-p', str(parsed.port or 5432)]
    if parsed.username:
        conn += ['-U', unquote(parsed.username)]
    return conn, parsed.path.strip('/'), env


def postgres_commands(database_url, archive_path, action):
    """Return (argv, env) for pg_dump/pg_restore. Password via env."""
    conn, dbname, env = _pg_parts(database_url)
    if action == 'backup':
        argv = ['pg_dump', *conn, '-Fc', '-f', archive_path, dbname]
    else:
        argv = ['pg_restore', *conn, '--clean', '--if-exists',
                '-d', dbname, archive_path]
    return argv, env


def run_postgres(database_url, archive_path, action, dry_run=False,
                 out=print):
    argv, env = postgres_commands(database_url, archive_path, action)
    printable = ' '.join(argv)
    if dry_run or shutil.which(argv[0]) is None:
        reason = 'dry-run' if dry_run else f'{argv[0]} not installed'
        out(f'[{reason}] would run: {printable}  '
            '(password via PGPASSWORD env, not shown)')
        return None
    out(f'Running: {printable}')
    result = subprocess.run(argv, env=env)
    if result.returncode != 0:
        raise BackupError(f'{argv[0]} failed ({result.returncode})')
    return archive_path


def main(argv=None):
    backend = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('backup', 'restore', 'verify'))
    parser.add_argument('--db', default=os.path.join(
        backend, 'instance', 'cognitive_analyzer.db'))
    parser.add_argument('--uploads', default=os.path.join(
        backend, 'uploads'))
    parser.add_argument('--out-dir', default=os.path.join(
        backend, 'backups'))
    parser.add_argument('--archive')
    parser.add_argument('--postgres', action='store_true')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--force', action='store_true',
                        help='allow overwriting existing db/uploads')
    parser.add_argument('--i-understand-restore', action='store_true',
                        help='confirm restore replaces live data')
    args = parser.parse_args(argv)
    try:
        if args.action == 'verify':
            if not args.archive:
                raise BackupError('--archive is required for verify')
            manifest = verify_archive(args.archive)
            print(f"OK: {len(manifest['files'])} files, created "
                  f"{manifest['created_at']}")
            return 0
        if args.action == 'restore' and not args.i_understand_restore:
            raise BackupError(
                'restore replaces live data; pass '
                '--i-understand-restore (and stop the app first)')
        if args.postgres:
            database_url = os.environ.get('DATABASE_URL') or ''
            if not database_url:
                raise BackupError('DATABASE_URL is required with '
                                  '--postgres')
            archive = args.archive
            if args.action == 'backup':
                os.makedirs(args.out_dir, exist_ok=True)
                stamp = datetime.now(timezone.utc).strftime(
                    '%Y%m%d-%H%M%S')
                archive = archive or os.path.join(
                    args.out_dir, f'lasak-pg-{stamp}.dump')
            elif not archive:
                raise BackupError('--archive is required for restore')
            run_postgres(database_url, archive, args.action,
                         dry_run=args.dry_run)
            return 0
        if args.action == 'backup':
            print(backup_sqlite(args.db, args.uploads, args.out_dir))
        else:
            if not args.archive:
                raise BackupError('--archive is required for restore')
            restore_sqlite(args.archive, args.db, args.uploads,
                           force=args.force)
            print(f'Restored from {args.archive}')
        return 0
    except BackupError as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
