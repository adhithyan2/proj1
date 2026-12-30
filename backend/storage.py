"""Object-storage abstraction (Increment 6).

Local filesystem by default; S3-compatible storage when
``STORAGE_BACKEND=s3`` (or ``S3_BUCKET`` is set). ``boto3`` is an
*optional* dependency imported lazily, so the app runs without it
when local storage is used. Credentials are read by boto3 from the
standard environment chain (``AWS_ACCESS_KEY_ID`` etc.) or an
instance role -- never hardcode them; ``S3_ENDPOINT_URL`` allows
S3-compatible providers (MinIO, R2, ...).

Keys are validated strictly: no absolute paths, no ``..`` segments,
no backslashes/NUL, only ``[A-Za-z0-9._-/]``. Local paths are joined
with a commonpath containment check as defence in depth.
"""
import io
import os
import re

_KEY_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._/-]*$')


class StorageError(RuntimeError):
    pass


def safe_key(key):
    """Validate/normalise a storage key or raise ValueError."""
    if not isinstance(key, str) or not key.strip():
        raise ValueError('storage key is required')
    key = key.strip()
    if ('\\' in key or '\x00' in key or key.startswith('/')
            or not _KEY_RE.match(key)):
        raise ValueError(f'unsafe storage key: {key!r}')
    parts = key.split('/')
    if any(part in ('', '.', '..') for part in parts):
        raise ValueError(f'unsafe storage key: {key!r}')
    return '/'.join(parts)


class LocalStorage:
    backend = 'local'

    def __init__(self, base_dir, prefix=''):
        self.base_dir = os.path.abspath(base_dir)
        self.prefix = safe_key(prefix) if prefix else ''

    def _full_key(self, key):
        key = safe_key(key)
        return f'{self.prefix}/{key}' if self.prefix else key

    def path_for(self, key):
        full = self._full_key(key)
        path = os.path.abspath(os.path.join(self.base_dir, *full.split('/')))
        if os.path.commonpath([self.base_dir, path]) != self.base_dir:
            raise ValueError('storage key escapes base directory')
        return path

    def put(self, key, data, content_type=None):
        if hasattr(data, 'read'):
            data = data.read()
        path = self.path_for(key)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as fh:
            fh.write(data)
        return self._full_key(key)

    def get(self, key):
        with open(self.path_for(key), 'rb') as fh:
            return fh.read()

    def open(self, key):
        return io.BytesIO(self.get(key))

    def exists(self, key):
        return os.path.isfile(self.path_for(key))

    def delete(self, key):
        try:
            os.remove(self.path_for(key))
            return True
        except OSError:
            return False

    def health(self):
        try:
            os.makedirs(self.base_dir, exist_ok=True)
            return {'backend': 'local', 'status': 'ok'
                    if os.access(self.base_dir, os.W_OK) else 'degraded'}
        except OSError:
            return {'backend': 'local', 'status': 'degraded'}


class S3Storage:
    backend = 's3'

    def __init__(self, bucket, client=None, prefix='', endpoint_url=None,
                 region=None):
        if not bucket:
            raise StorageError('S3_BUCKET is required for S3 storage')
        self.bucket = bucket
        self.prefix = safe_key(prefix) if prefix else ''
        if client is None:
            try:
                import boto3  # optional dependency
            except ImportError as exc:
                raise StorageError(
                    'boto3 is not installed; install it or use '
                    'STORAGE_BACKEND=local') from exc
            kwargs = {}
            if endpoint_url:
                kwargs['endpoint_url'] = endpoint_url
            if region:
                kwargs['region_name'] = region
            client = boto3.client('s3', **kwargs)
        self.client = client

    def _full_key(self, key):
        key = safe_key(key)
        return f'{self.prefix}/{key}' if self.prefix else key

    def put(self, key, data, content_type=None):
        if hasattr(data, 'read'):
            data = data.read()
        kwargs = {'Bucket': self.bucket, 'Key': self._full_key(key),
                  'Body': data}
        if content_type:
            kwargs['ContentType'] = content_type
        self.client.put_object(**kwargs)
        return kwargs['Key']

    def get(self, key):
        resp = self.client.get_object(Bucket=self.bucket,
                                      Key=self._full_key(key))
        body = resp['Body']
        return body.read() if hasattr(body, 'read') else body

    def open(self, key):
        return io.BytesIO(self.get(key))

    def exists(self, key):
        try:
            self.client.head_object(Bucket=self.bucket,
                                    Key=self._full_key(key))
            return True
        except Exception:
            return False

    def delete(self, key):
        self.client.delete_object(Bucket=self.bucket,
                                  Key=self._full_key(key))
        return True

    def health(self):
        try:
            self.client.head_bucket(Bucket=self.bucket)
            return {'backend': 's3', 'status': 'ok'}
        except Exception:
            return {'backend': 's3', 'status': 'degraded'}


def _cfg(config, name, default=None):
    if config is not None:
        try:
            value = config.get(name)
        except AttributeError:
            value = getattr(config, name, None)
        if value not in (None, ''):
            return value
    return os.environ.get(name) or default


def get_storage(config=None, local_base=None, prefix='', client=None):
    """Build storage from Flask config dict / env.

    ``local_base`` overrides the local directory (used by the tutor
    image path so existing files keep working). ``client`` injects a
    boto3-compatible client (tests).
    """
    backend = str(_cfg(config, 'STORAGE_BACKEND', '') or '').lower()
    bucket = _cfg(config, 'S3_BUCKET')
    if backend == 's3' or (not backend and bucket):
        return S3Storage(
            bucket, client=client, prefix=prefix,
            endpoint_url=_cfg(config, 'S3_ENDPOINT_URL'),
            region=_cfg(config, 'S3_REGION') or _cfg(config, 'AWS_REGION'))
    base = local_base or _cfg(config, 'LOCAL_STORAGE_DIR') or os.path.join(
        os.path.dirname(os.path.abspath(__file__)), 'uploads')
    return LocalStorage(base, prefix=prefix)


def storage_health(config=None, local_base=None):
    try:
        return get_storage(config, local_base=local_base).health()
    except Exception:
        return {'backend': str(_cfg(config, 'STORAGE_BACKEND', 'local')),
                'status': 'degraded'}
