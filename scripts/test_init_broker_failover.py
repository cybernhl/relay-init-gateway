#!/usr/bin/env python3
"""SPEC 18.14: backup init template import + real failover switch test.

Loads templates/init-brokers.public-test.json, connects to the initial
public broker, receives a platform-signed sealed backup offer over it
(marketplace dispatch simulated in-process), verifies signature/TLS
fingerprint, probes the backup, switches to it, then simulates backup
failure and falls back to the initial broker. All bodies sealed, no
real credentials. Public brokers: TEST ONLY (anonymous, no ACL/SLA).

Usage: .venv/bin/python scripts/test_init_broker_failover.py
"""
import json, os, secrets, sys, time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey

from relay_init_gateway.common import Identity, b64e
from relay_init_gateway.init_brokers import (InitBrokerManager, backup_offer_payload,
                                    export_backup_templates, open_backup_offer,
                                    seal_backup_offer, validate_backup_template,
                                    verify_tls_fingerprint)
from test_public_init_brokers import Probe, sealed_body

TEMPLATE = os.path.join(os.path.dirname(__file__), "..", "templates",
                        "init-brokers.public-test.json")


def roundtrip(probe, topic):
    probe.subscribe(topic, qos=1)
    body = sealed_body()
    t0 = time.time()
    probe.client.publish(topic, body, qos=1).wait_for_publish(timeout=12)
    got = probe.wait_msg(topic)
    assert got and got[0] == body, "roundtrip body mismatch"
    return round((got[2] - t0) * 1000, 1)


def main():
    with open(TEMPLATE) as f:
        doc = json.load(f)
    entries = sorted(doc["templates"], key=lambda e: e["priority"])
    for e in entries:
        ok, code = validate_backup_template(e)
        assert ok, f"template {e['name']} invalid: {code}"
        assert e["source"] == "public-test"
    exported = export_backup_templates(entries)
    assert "passphrase" not in json.dumps(exported)
    print(f"template import/export OK: {len(entries)} entries, "
          f"initial={entries[0]['host']}, backups="
          f"{[e['host'] for e in entries[1:]]}")
    initial, backup = entries[0], entries[1]

    platform = Identity("platform")
    enc_priv = X25519PrivateKey.generate()
    enc_pub = b64e(enc_priv.public_key().public_bytes_raw())
    manager = InitBrokerManager(
        {"host": initial["host"], "port": initial["port"], "tls": True},
        failure_threshold=2, cooldown_s=0)

    # 1) connect initial init broker
    sdk = Probe(initial["host"], initial["port"], True)
    print(f"initial {initial['host']}:{initial['port']} TLS "
          f"connect={sdk.connect():.1f}ms")
    topic = f"relay-init-test-{secrets.token_hex(8)}/backup-offer"
    sdk.subscribe(topic, qos=1)

    # 2) marketplace dispatches sealed backup list offer over initial
    payload = backup_offer_payload(
        {"host": backup["host"], "port": backup["port"], "tls": True},
        attempt=2, expires_at=int(time.time() * 1000) + 600_000,
        source="public-test", account_id="client-1", role="client",
        topic=f"relay/topic1/{secrets.token_hex(8)}",
        passphrase=secrets.token_urlsafe(24),
        tls_fingerprint=backup["tls_fingerprint"])
    sealed = seal_backup_offer(platform, enc_pub, "client-1", payload)
    market = Probe(initial["host"], initial["port"], True)
    market.connect()
    market.client.publish(topic, json.dumps(sealed).encode(), qos=1
                          ).wait_for_publish(timeout=12)
    got = sdk.wait_msg(topic)
    assert got, "backup offer not received on initial broker"
    assert backup["host"].encode() not in got[0], "offer leaked plaintext"
    opened = open_backup_offer(enc_priv, "client-1", json.loads(got[0]),
                               Identity.from_pub("platform", platform.pub_b64),
                               min_attempt=2, expect_role="client")
    print(f"backup offer received sealed, signature/binding/expiry OK, "
          f"attempt={opened['attempt']}")
    market.close(); sdk.close()

    # 3) TLS fingerprint pin + probe backup, then switch
    assert verify_tls_fingerprint(backup["host"], backup["port"],
                                  backup["tls_fingerprint"], timeout=15), \
        "backup TLS fingerprint mismatch"
    print("backup TLS fingerprint pin OK")
    sdk2 = Probe(backup["host"], backup["port"], True)
    cms = sdk2.connect()
    rt = roundtrip(sdk2, f"relay-init-test-{secrets.token_hex(8)}/probe")
    switched = manager.offer_backup(
        {"host": backup["host"], "port": backup["port"], "tls": True,
         "source": "public-test"}, probe_ok=True)
    assert switched and manager.on_backup
    print(f"switched to backup {backup['host']} connect={cms:.1f}ms "
          f"roundtrip={rt}ms attempt={manager.attempt}")

    # 4) backup failure -> fall back to initial
    sdk2.close()
    assert manager.record_failure() is None      # below threshold
    back = manager.record_failure()              # threshold reached
    assert back and not manager.on_backup
    sdk3 = Probe(initial["host"], initial["port"], True)
    cms = sdk3.connect()
    rt = roundtrip(sdk3, f"relay-init-test-{secrets.token_hex(8)}/probe")
    print(f"backup failed -> restored initial {initial['host']} "
          f"connect={cms:.1f}ms roundtrip={rt}ms attempt={manager.attempt}")
    sdk3.close()
    print("FAILOVER TEST OK: initial -> sealed backup dispatch -> backup "
          "primary -> failure -> initial restored")
    return 0


if __name__ == "__main__":
    sys.exit(main())
