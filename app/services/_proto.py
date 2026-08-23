"""Proto-mapping helpers shared by the wallet services.

Ported from pm-wallet-info app/rpc/server.py:18-33. `ts` converts a
datetime (or None) to a protobuf Timestamp, `s` and `i` normalise values
to the string/int fields used by wallet.proto.
"""

from datetime import datetime, timezone

from google.protobuf.timestamp_pb2 import Timestamp


def ts(dt: datetime | None) -> Timestamp:
    """datetime → Timestamp. None → epoch 0; naive datetimes assumed UTC."""
    t = Timestamp()
    if dt is None:
        return t
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    t.FromDatetime(dt)
    return t


def s(v: object) -> str:
    """Value → str; None → empty string."""
    return str(v) if v is not None else ""


def i(v: object) -> int:
    """Value → int; None → 0."""
    return int(v) if v is not None else 0
