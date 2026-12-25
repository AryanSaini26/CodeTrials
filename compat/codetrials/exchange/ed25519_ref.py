"""Vendored pure-Python Ed25519 (RFC 8032 reference).

This is the public-domain RFC 8032 / Bernstein reference implementation of Ed25519, adapted to
modern Python. It exists so v4.3 can perform *cross-organization* public-key signing — a vendor
signs with a private key, an enterprise verifies with only the public key, with no shared secret —
without a compiled dependency, keeping the repository's local-first, dependency-light ethos.

**Security note.** This reference implementation is correct and deterministic but is **not
constant-time** and performs no side-channel hardening. It is intended for development and pilot
signing only (the v4.3 spec requires development key generation to be clearly non-production). It is
not for production private-key custody. Public artifacts never carry private keys.

Public surface: :func:`publickey` (32-byte seed -> 32-byte public key), :func:`sign` (message, seed,
public key -> 64-byte signature), and :func:`verify` (signature, message, public key -> bool).
"""

from __future__ import annotations

import hashlib

_B_BITS = 256
_Q = 2**255 - 19
_L = 2**252 + 27742317777372353535851937790883648493
_D = (-121665 * pow(121666, _Q - 2, _Q)) % _Q
_I = pow(2, (_Q - 1) // 4, _Q)


def _sha512(data: bytes) -> bytes:
    return hashlib.sha512(data).digest()


def _inv(x: int) -> int:
    return pow(x, _Q - 2, _Q)


def _xrecover(y: int) -> int:
    xx = (y * y - 1) * _inv(_D * y * y + 1)
    x = pow(xx, (_Q + 3) // 8, _Q)
    if (x * x - xx) % _Q != 0:
        x = (x * _I) % _Q
    if x % 2 != 0:
        x = _Q - x
    return x


_BY = (4 * _inv(5)) % _Q
_BX = _xrecover(_BY) % _Q
_B = (_BX % _Q, _BY % _Q)

Point = tuple[int, int]


def _edwards(p: Point, q: Point) -> Point:
    x1, y1 = p
    x2, y2 = q
    denom = _D * x1 * x2 * y1 * y2
    x3 = (x1 * y2 + x2 * y1) * _inv(1 + denom)
    y3 = (y1 * y2 + x1 * x2) * _inv(1 - denom)
    return (x3 % _Q, y3 % _Q)


def _scalarmult(p: Point, e: int) -> Point:
    if e == 0:
        return (0, 1)
    q = _scalarmult(p, e // 2)
    q = _edwards(q, q)
    if e & 1:
        q = _edwards(q, p)
    return q


def _encodeint(y: int) -> bytes:
    return y.to_bytes(_B_BITS // 8, "little")


def _encodepoint(p: Point) -> bytes:
    x, y = p
    bits = y | ((x & 1) << (_B_BITS - 1))
    return bits.to_bytes(_B_BITS // 8, "little")


def _bit(h: bytes, i: int) -> int:
    return (h[i // 8] >> (i % 8)) & 1


def publickey(seed: bytes) -> bytes:
    """Derive the 32-byte public key from a 32-byte private seed."""
    if len(seed) != 32:
        raise ValueError("Ed25519 seed must be 32 bytes")
    h = _sha512(seed)
    a = 2 ** (_B_BITS - 2) + sum(2**i * _bit(h, i) for i in range(3, _B_BITS - 2))
    big_a = _scalarmult(_B, a)
    return _encodepoint(big_a)


def _hint(data: bytes) -> int:
    return int.from_bytes(_sha512(data), "little")


def sign(message: bytes, seed: bytes, public_key: bytes) -> bytes:
    """Return the 64-byte Ed25519 signature of ``message`` under ``seed``/``public_key``."""
    if len(seed) != 32:
        raise ValueError("Ed25519 seed must be 32 bytes")
    h = _sha512(seed)
    a = 2 ** (_B_BITS - 2) + sum(2**i * _bit(h, i) for i in range(3, _B_BITS - 2))
    prefix = h[_B_BITS // 8:_B_BITS // 4]
    r = _hint(prefix + message)
    big_r = _scalarmult(_B, r)
    s = (r + _hint(_encodepoint(big_r) + public_key + message) * a) % _L
    return _encodepoint(big_r) + _encodeint(s)


def _isoncurve(p: Point) -> bool:
    x, y = p
    return (-x * x + y * y - 1 - _D * x * x * y * y) % _Q == 0


def _decodeint(s: bytes) -> int:
    return int.from_bytes(s, "little")


def _decodepoint(s: bytes) -> Point:
    y = int.from_bytes(s, "little") & ((1 << (_B_BITS - 1)) - 1)
    x = _xrecover(y)
    if x & 1 != _bit(s, _B_BITS - 1):
        x = _Q - x
    point = (x, y)
    if not _isoncurve(point):
        raise ValueError("decoded point is not on the Ed25519 curve")
    return point


def verify(signature: bytes, message: bytes, public_key: bytes) -> bool:
    """Verify a 64-byte Ed25519 signature. Returns ``False`` on any malformed input."""
    try:
        if len(signature) != 64 or len(public_key) != 32:
            return False
        big_r = _decodepoint(signature[: _B_BITS // 8])
        big_a = _decodepoint(public_key)
        s = _decodeint(signature[_B_BITS // 8: _B_BITS // 4])
        h = _hint(_encodepoint(big_r) + public_key + message)
        left = _scalarmult(_B, s)
        right = _edwards(big_r, _scalarmult(big_a, h))
        return left == right
    except (ValueError, IndexError):
        return False
