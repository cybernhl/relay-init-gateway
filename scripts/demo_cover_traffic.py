#!/usr/bin/env python3
"""SPEC 18.16 demo: three cover shapes + receiver ignore + forged decoy."""
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey

from relay_init_gateway.common import Identity, b64e, canon
from relay_init_gateway.cover_traffic import (KINDS, CoverTrafficError,
                                     CoverTrafficGenerator, classify_cover)

plat = Identity("platform")
enc = X25519PrivateKey.generate()
pub = b64e(enc.public_key().public_bytes_raw())
gen = CoverTrafficGenerator(plat, rng=random.Random(7))
for kind in KINDS:
    cover = gen.make_cover("client-1", pub, kind=kind)
    verdict = classify_cover(cover, enc, "client-1", plat, pub)
    print(f"[{kind}] {len(canon(cover))}B verdict={verdict}")
    print(" ", str(cover)[:200], "...")
try:
    classify_cover({"type": "cover-traffic", "decoy": True},
                   enc, "client-1", plat, pub)
except CoverTrafficError as e:
    print(f"[forged] unsigned decoy claim -> tamper path: {e}")
print("OK: cover ignored, forged decoy rejected.")
