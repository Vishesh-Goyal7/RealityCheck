"""Durable at-most-once request ledger for a single grounded-verification run.

An interrupted request may have reached the provider. It consumes budget and is
never retried automatically. Advisory locking prevents concurrent run writers.
"""
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import sqlite3
import time


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     allow_nan=False).encode()).hexdigest()


@contextmanager
def run_lock(path):
    import fcntl  # POSIX: supported on the project's macOS and Linux environments.
    with Path(path).open('a') as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError('Another process owns this verification run') from exc
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


class RequestCheckpoint:
    def __init__(self, path, identity, *, resume=False):
        path = Path(path)
        existed = path.exists()
        if existed != resume:
            raise ValueError('Existing checkpoint requires --resume; resume requires an existing checkpoint')
        self.db = sqlite3.connect(path)
        self.db.execute('PRAGMA synchronous=FULL')
        self.db.execute('CREATE TABLE IF NOT EXISTS metadata (identity TEXT NOT NULL)')
        self.db.execute('CREATE TABLE IF NOT EXISTS requests '
                        '(key TEXT PRIMARY KEY, state TEXT NOT NULL, started REAL NOT NULL, result TEXT)')
        self.db.execute('CREATE TABLE IF NOT EXISTS records (key TEXT PRIMARY KEY, result TEXT NOT NULL)')
        stored = self.db.execute('SELECT identity FROM metadata').fetchall()
        canonical = json.dumps(identity, sort_keys=True, ensure_ascii=False, allow_nan=False)
        if existed:
            if stored != [(canonical,)]:
                self.db.close()
                raise ValueError('Resume refused: inputs, source, model, runtime or configuration changed')
        else:
            self.db.execute('INSERT INTO metadata VALUES (?)', (canonical,))
            self.db.commit()

    @property
    def attempts(self):
        return self.db.execute('SELECT COUNT(*) FROM requests').fetchone()[0]

    def lookup(self, key):
        row = self.db.execute('SELECT state, result FROM requests WHERE key=?', (key,)).fetchone()
        if row is None:
            return None
        return {'state': row[0], 'result': json.loads(row[1]) if row[1] else None}

    def reserve(self, key, budget):
        # Commit the reservation before any network side effect.
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            if self.lookup(key) is not None:
                raise ValueError('Request key already reserved')
            if self.attempts >= budget:
                return False
            self.db.execute('INSERT INTO requests VALUES (?, ?, ?, NULL)', (key, 'pending', time.time()))
        return True

    def complete(self, key, result):
        with self.db:
            cursor = self.db.execute('UPDATE requests SET state=?, result=? WHERE key=? AND state=?',
                                     ('complete', json.dumps(result, ensure_ascii=False), key, 'pending'))
            if cursor.rowcount != 1:
                raise ValueError('Missing or already completed request reservation')

    def record(self, key):
        row = self.db.execute('SELECT result FROM records WHERE key=?', (key,)).fetchone()
        return json.loads(row[0]) if row else None

    def save_record(self, key, result):
        with self.db:
            self.db.execute('INSERT INTO records VALUES (?, ?)', (key, json.dumps(result, ensure_ascii=False)))

    def summary(self):
        results = [json.loads(r[0]) for r in self.db.execute('SELECT result FROM requests WHERE result IS NOT NULL')]
        usage = {}
        for field in ['prompt_tokens','completion_tokens','total_tokens']:
            values = [r.get('raw_api_response',{}).get('usage',{}).get(field) for r in results]
            available = [v for v in values if isinstance(v,(int,float)) and v >= 0]
            usage[field] = {'reported_requests':len(available),'sum_where_reported':sum(available)}
        return {'reserved_request_attempts': self.attempts,
                'request_states': dict(self.db.execute('SELECT state, COUNT(*) FROM requests GROUP BY state')),
                'checkpointed_records': self.db.execute('SELECT COUNT(*) FROM records').fetchone()[0],
                'responses_received':sum('raw_api_response' in r for r in results),
                'review_after_request_count':sum(r.get('needs_manual_review',False) for r in results),
                'reported_usage':usage,
                'completed_request_latency_seconds':sum(r.get('verifier_latency_seconds',0) for r in results),
                'usage_scope':'Observed verifier requests only; not total pipeline cost or billed-dollar accounting. Interrupted usage may be unknown.',
                'interruption_policy': 'Never resend a pending or completed request automatically; pending requires review.'}

    def close(self):
        self.db.close()
