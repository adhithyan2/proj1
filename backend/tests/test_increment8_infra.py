"""Increment 8 infra: Redis rate limiting + S3 storage, fake-first.

No real Redis/S3 is required: the always-on tests inject in-memory
fakes through the same seams production uses
(``ratelimit.set_redis_client`` / ``S3Storage(client=...)`` /
``get_storage(..., client=...)``). When ``fakeredis`` / ``moto`` +
``boto3`` happen to be installed, additional tests exercise the real
client libraries against those fakes; they skip gracefully otherwise
(neither package is a runtime dependency -- see requirements.txt,
where redis/boto3 are optional and lazily imported).
"""
import io
import os

import pytest

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))


@pytest.fixture(autouse=True)
def _reset_limits(app):
    from ratelimit import reset_rate_limits, set_redis_client
    reset_rate_limits()
    yield
    reset_rate_limits()
    set_redis_client(None)
    app.config.pop('RATE_LIMIT_REDIS_CLIENT', None)


# --- Redis rate limiter ----------------------------------------------------

class FakeRedis:
    """Minimal redis-py stand-in for the sorted-set limiter."""

    def __init__(self, fail=False):
        self.sets = {}
        self.expiries = {}
        self.fail = fail

    def ping(self):
        if self.fail:
            raise ConnectionError('fake redis down')
        return True

    def zremrangebyscore(self, key, lo, hi):
        if self.fail:
            raise ConnectionError('fake redis down')
        members = self.sets.get(key, {})
        self.sets[key] = {m: s for m, s in members.items()
                          if not (lo <= s <= hi)}

    def zcard(self, key):
        return len(self.sets.get(key, {}))

    def zadd(self, key, mapping):
        self.sets.setdefault(key, {}).update(mapping)

    def expire(self, key, seconds):
        self.expiries[key] = seconds

    def zrange(self, key, start, stop, withscores=False):
        items = sorted(self.sets.get(key, {}).items(),
                       key=lambda kv: kv[1])
        sliced = items[start:stop + 1 if stop >= 0 else None]
        return sliced if withscores else [m for m, _ in sliced]


def test_redis_limiter_namespaces_keys_and_sets_expiry(app):
    from ratelimit import allow, set_redis_client
    fake = FakeRedis()
    set_redis_client(fake)
    with app.app_context():
        # Same identity, different scopes/endpoints: independent buckets.
        assert allow(('auth', 'login', 'ip:1.2.3.4'), 1, now=1000.0)[0]
        assert allow(('ai', 'chat', 'ip:1.2.3.4'), 1, now=1000.0)[0]
        assert allow(('auth', 'login', 'ip:5.6.7.8'), 1, now=1000.0)[0]
        allowed, retry = allow(('auth', 'login', 'ip:1.2.3.4'), 1,
                               now=1001.0)
        assert allowed is False
        assert 1 <= retry <= 61
    assert 'ratelimit:auth:login:ip:1.2.3.4' in fake.sets
    # Every bucket gets a TTL just past the 60s window so keys cannot
    # accumulate forever in a shared Redis.
    assert fake.expiries
    assert all(60 < ttl <= 62 for ttl in fake.expiries.values())


def test_redis_limiter_window_slides(app):
    from ratelimit import allow, set_redis_client
    set_redis_client(FakeRedis())
    with app.app_context():
        key = ('auth', 'login', 'user:student:9')
        assert allow(key, 2, now=2000.0)[0] is True
        assert allow(key, 2, now=2030.0)[0] is True
        assert allow(key, 2, now=2059.0)[0] is False
        # First hit ages out of the 60s sliding window.
        assert allow(key, 2, now=2061.0)[0] is True


def test_redis_failure_degrades_to_memory_and_health(app):
    from ratelimit import allow, redis_health, set_redis_client
    set_redis_client(FakeRedis(fail=True))
    with app.app_context():
        assert redis_health() == {'configured': True,
                                  'status': 'degraded'}
        # Request path never hard-fails: in-memory limiter takes over
        # and still enforces the limit.
        key = ('auth', 'login', 'ip:9.9.9.9')
        assert allow(key, 1, now=3000.0)[0] is True
        assert allow(key, 1, now=3001.0)[0] is False


def test_redis_health_not_configured(app, monkeypatch):
    from ratelimit import redis_health, set_redis_client
    set_redis_client(None)
    monkeypatch.delenv('REDIS_URL', raising=False)
    with app.app_context():
        app.config.pop('REDIS_URL', None)
        assert redis_health() == {'configured': False,
                                  'status': 'not_configured'}


def test_redis_limiter_with_fakeredis(app):
    fakeredis = pytest.importorskip('fakeredis')
    from ratelimit import allow, redis_health, set_redis_client
    set_redis_client(fakeredis.FakeRedis())
    with app.app_context():
        assert redis_health()['status'] == 'ok'
        key = ('ai', 'chat', 'user:student:42')
        assert allow(key, 2, now=4000.0)[0] is True
        assert allow(key, 2, now=4001.0)[0] is True
        allowed, retry = allow(key, 2, now=4002.0)
        assert allowed is False and retry > 0
        assert allow(key, 2, now=4065.0)[0] is True


# --- S3 storage --------------------------------------------------------------

class FakeS3:
    """Minimal boto3 S3 client stand-in recording every call."""

    def __init__(self, fail_health=False):
        self.objects = {}
        self.content_types = {}
        self.fail_health = fail_health

    def put_object(self, Bucket, Key, Body, ContentType=None):
        self.objects[(Bucket, Key)] = Body
        self.content_types[(Bucket, Key)] = ContentType
        return {'ETag': '"fake"'}

    def get_object(self, Bucket, Key):
        if (Bucket, Key) not in self.objects:
            raise KeyError(Key)
        return {'Body': io.BytesIO(self.objects[(Bucket, Key)])}

    def head_object(self, Bucket, Key):
        if (Bucket, Key) not in self.objects:
            raise KeyError(Key)
        return {}

    def head_bucket(self, Bucket):
        if self.fail_health:
            raise ConnectionError('fake s3 down')
        return {}

    def delete_object(self, Bucket, Key):
        self.objects.pop((Bucket, Key), None)
        return {}


def test_s3_roundtrip_prefix_content_type_and_file_like():
    from storage import S3Storage
    fake = FakeS3()
    store = S3Storage('bucket-x', client=fake, prefix='uploads')
    assert store.exists('notes/a.txt') is False
    key = store.put('notes/a.txt', io.BytesIO(b'hello'),
                    content_type='text/plain')
    assert key == 'uploads/notes/a.txt'
    assert fake.content_types[('bucket-x', key)] == 'text/plain'
    assert store.exists('notes/a.txt') is True
    assert store.get('notes/a.txt') == b'hello'
    assert store.open('notes/a.txt').read() == b'hello'
    assert store.health() == {'backend': 's3', 'status': 'ok'}
    assert store.delete('notes/a.txt') is True
    assert store.exists('notes/a.txt') is False


def test_s3_health_degraded_and_bucket_required():
    from storage import S3Storage, StorageError
    store = S3Storage('bucket-x', client=FakeS3(fail_health=True))
    assert store.health() == {'backend': 's3', 'status': 'degraded'}
    with pytest.raises(StorageError):
        S3Storage('', client=FakeS3())
    with pytest.raises(StorageError):
        S3Storage(None, client=FakeS3())


def test_s3_rejects_unsafe_keys_before_any_client_call():
    from storage import S3Storage
    fake = FakeS3()
    store = S3Storage('bucket-x', client=fake, prefix='uploads')
    for bad in ('../escape.txt', '/abs.txt', 'a\\b.txt', 'a//b.txt',
                'a/./b.txt', '', 'a b.txt'):
        with pytest.raises(ValueError):
            store.put(bad, b'x')
        with pytest.raises(ValueError):
            store.get(bad)
    assert fake.objects == {}


def test_get_storage_backend_selection():
    from storage import get_storage, storage_health
    fake = FakeS3()
    # Explicit s3, and implicit s3 via bucket alone.
    assert get_storage({'STORAGE_BACKEND': 's3', 'S3_BUCKET': 'b1'},
                       client=fake).backend == 's3'
    assert get_storage({'S3_BUCKET': 'b1'}, client=fake).backend == 's3'
    # Explicit local wins even if a bucket is configured.
    local = get_storage({'STORAGE_BACKEND': 'local', 'S3_BUCKET': 'b1'},
                        local_base='/tmp')
    assert local.backend == 'local'
    assert storage_health({'STORAGE_BACKEND': 'local'},
                          local_base='/tmp')['status'] == 'ok'


def test_s3_storage_with_moto():
    moto = pytest.importorskip('moto')
    boto3 = pytest.importorskip('boto3')
    from storage import S3Storage
    with moto.mock_aws():
        client = boto3.client('s3', region_name='us-east-1')
        client.create_bucket(Bucket='lasak-test-bucket')
        store = S3Storage('lasak-test-bucket', client=client,
                          prefix='tutor-images')
        key = store.put('img_1.jpg', b'jpeg-bytes',
                        content_type='image/jpeg')
        assert key == 'tutor-images/img_1.jpg'
        assert store.get('img_1.jpg') == b'jpeg-bytes'
        assert store.exists('img_1.jpg') is True
        assert store.health()['status'] == 'ok'
        assert store.delete('img_1.jpg') is True
        assert store.exists('img_1.jpg') is False


# --- CI / compose shape (guards the infra contract, no Docker needed) -------

def test_ci_and_compose_yaml_shape():
    yaml = pytest.importorskip('yaml')
    with open(os.path.join(_REPO_ROOT, '.github', 'workflows',
                           'ci.yml')) as fh:
        ci = yaml.safe_load(fh)
    backend = ci['jobs']['backend']
    assert 'postgres' in backend['services']
    assert 'redis' in backend['services']
    steps = ' '.join(str(s.get('run', '')) for s in backend['steps'])
    assert 'upgrade' in steps and 'pytest' in steps
    frontend_steps = ' '.join(
        str(s.get('run', '')) for s in ci['jobs']['frontend']['steps'])
    assert 'npm run build' in frontend_steps

    with open(os.path.join(_REPO_ROOT, 'docker-compose.yml')) as fh:
        compose = yaml.safe_load(fh)
    for name in ('postgres', 'redis', 'backend'):
        service = compose['services'][name]
        assert 'healthcheck' in service, name
        for port in service.get('ports', []):
            # Local-only publishing: never expose dev services on LAN.
            assert str(port).startswith('127.0.0.1:'), (name, port)
