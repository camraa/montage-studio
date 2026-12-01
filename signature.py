"""Signature Ed25519 des mises à jour (RFC 8032), en Python pur : aucune bibliothèque à installer.

- publish.py signe latest.json avec la clé PRIVÉE, qui reste sur ton PC (jamais sur GitHub).
- updater.py vérifie la signature avec la clé PUBLIQUE (update_key.py, intégrée à l'exe).
  Même avec ton compte GitHub piraté, une mise à jour non signée par ta clé est refusée.

Fait partie du LANCEUR (comme updater.py) : n'est jamais mis à jour lui-même.
"""
import hashlib
import json
import os

_p = 2 ** 255 - 19
_L = 2 ** 252 + 27742317777372353535851937790883648493
_d = -121665 * pow(121666, _p - 2, _p) % _p
_I = pow(2, (_p - 1) // 4, _p)


def _H(m):
    return hashlib.sha512(m).digest()


def _xrecover(y):
    xx = (y * y - 1) * pow(_d * y * y + 1, _p - 2, _p)
    x = pow(xx, (_p + 3) // 8, _p)
    if (x * x - xx) % _p != 0:
        x = x * _I % _p
    if x % 2 != 0:
        x = _p - x
    return x


_By = 4 * pow(5, _p - 2, _p) % _p
_B = (_xrecover(_By), _By, 1, _xrecover(_By) * _By % _p)   # coordonnées étendues (X, Y, Z, T)
_ZERO = (0, 1, 1, 0)


def _add(P, Q):
    x1, y1, z1, t1 = P
    x2, y2, z2, t2 = Q
    a = (y1 - x1) * (y2 - x2) % _p
    b = (y1 + x1) * (y2 + x2) % _p
    c = t1 * 2 * _d * t2 % _p
    dd = z1 * 2 * z2 % _p
    e, f, g, h = b - a, dd - c, dd + c, b + a
    return (e * f % _p, g * h % _p, f * g % _p, e * h % _p)


def _mul(s, P):
    Q = _ZERO
    while s > 0:
        if s & 1:
            Q = _add(Q, P)
        P = _add(P, P)
        s >>= 1
    return Q


def _encode(P):
    x, y, z, _ = P
    zi = pow(z, _p - 2, _p)
    x, y = x * zi % _p, y * zi % _p
    return int.to_bytes(y | ((x & 1) << 255), 32, "little")


def _decode(b):
    if len(b) != 32:
        raise ValueError("point invalide")
    y = int.from_bytes(b, "little")
    sign = y >> 255
    y &= (1 << 255) - 1
    if y >= _p:
        raise ValueError("point invalide")
    x = _xrecover(y)
    if (x & 1) != sign:
        x = _p - x
    P = (x, y, 1, x * y % _p)
    if (-x * x + y * y - 1 - _d * x * x * y * y) % _p != 0:
        raise ValueError("point hors de la courbe")
    return P


def _equal(P, Q):
    x1, y1, z1, _ = P
    x2, y2, z2, _ = Q
    return (x1 * z2 - x2 * z1) % _p == 0 and (y1 * z2 - y2 * z1) % _p == 0


def _secret_scalar(seed):
    h = _H(seed)
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    return a, h[32:]


def public_key(seed: bytes) -> bytes:
    a, _ = _secret_scalar(seed)
    return _encode(_mul(a, _B))


def sign(seed: bytes, msg: bytes) -> bytes:
    a, prefix = _secret_scalar(seed)
    A = _encode(_mul(a, _B))
    r = int.from_bytes(_H(prefix + msg), "little") % _L
    R = _encode(_mul(r, _B))
    k = int.from_bytes(_H(R + A + msg), "little") % _L
    return R + int.to_bytes((r + k * a) % _L, 32, "little")


def verify(pub: bytes, msg: bytes, sig: bytes) -> bool:
    try:
        if len(sig) != 64:
            return False
        A = _decode(pub)
        R = _decode(sig[:32])
        s = int.from_bytes(sig[32:], "little")
        if s >= _L:
            return False
        k = int.from_bytes(_H(sig[:32] + pub + msg), "little") % _L
        return _equal(_mul(s, _B), _add(R, _mul(k, A)))
    except (ValueError, TypeError):
        return False


def new_seed() -> bytes:
    return os.urandom(32)


# ------------------------------------------------------------------ manifeste latest.json
def manifest_bytes(m: dict) -> bytes:
    """Contenu signé : le manifeste sans son champ « signature », sous une forme unique."""
    body = {k: v for k, v in m.items() if k != "signature"}
    return json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def sign_manifest(m: dict, seed: bytes) -> dict:
    m = dict(m)
    m["signature"] = sign(seed, manifest_bytes(m)).hex()
    return m


def manifest_ok(m: dict, pub_hex: str) -> bool:
    try:
        return verify(bytes.fromhex(pub_hex), manifest_bytes(m), bytes.fromhex(m.get("signature", "")))
    except ValueError:
        return False
