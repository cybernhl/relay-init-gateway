#!/usr/bin/env python3
"""Test public free MQTT brokers as candidate *init broker* (signaling only).

WARNING: public brokers are anonymous and shared - no ACL, no SLA, anyone
can subscribe. Suitable for testing only. Every body sent here is sealed
(ChaCha20-Poly1305, random one-off key) and contains no real credentials,
mirroring the production rule that init-broker payloads must be sealed.

For each broker: try TLS 8883 first, fall back to plain 1883 (labelled).
MQTT5, unguessable random topic, QoS1 publish/subscribe roundtrip of a
sealed body, connect + roundtrip latency, retained-message behaviour,
and whether a wildcard subscription under our own random prefix is accepted.

Usage: .venv/bin/python scripts/test_public_init_brokers.py [host ...]
Exit code: 0 if at least one broker roundtrips, 1 otherwise.
"""
import base64, json, os, secrets, sys, threading, time

import paho.mqtt.client as mqtt
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305

BROKERS = [
    "broker.hivemq.com",
    "broker.emqx.io",
    "broker-cn.emqx.io",
    "test.mosquitto.org",
    "mqtt.eclipseprojects.io",
    "broker.connectmq.com",
]
TIMEOUT = 12


def sealed_body():
    key = ChaCha20Poly1305.generate_key()
    nonce = os.urandom(12)
    plain = json.dumps({"kind": "init-test", "nonce": secrets.token_hex(8),
                        "note": "sealed test body, no credentials"}).encode()
    ct = ChaCha20Poly1305(key).encrypt(nonce, plain, b"init-test")
    return json.dumps({"sealed": base64.b64encode(nonce + ct).decode()}).encode()


class Probe:
    def __init__(self, host, port, tls):
        self.host, self.port, self.tls = host, port, tls
        self.msgs = []          # (topic, payload, retain, t)
        self.subacks = {}       # mid -> reason codes
        self.connected = threading.Event()
        self.connack_rc = None
        cid = "relay-init-test-" + secrets.token_hex(6)
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                                  client_id=cid, protocol=mqtt.MQTTv5)
        if tls:
            self.client.tls_set()  # system CA
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message
        self.client.on_subscribe = self._on_subscribe

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        self.connack_rc = getattr(reason_code, "value", reason_code)
        self.connected.set()

    def _on_message(self, client, userdata, msg):
        self.msgs.append((msg.topic, msg.payload, bool(msg.retain), time.time()))

    def _on_subscribe(self, client, userdata, mid, reason_code_list, properties):
        self.subacks[mid] = [getattr(r, "value", r) for r in reason_code_list]

    def connect(self):
        t0 = time.time()
        self.client.connect_async(self.host, self.port, keepalive=30)
        self.client.loop_start()
        if not self.connected.wait(TIMEOUT):
            raise TimeoutError("connect timeout")
        if self.connack_rc != 0:
            raise ConnectionError(f"CONNACK rc={self.connack_rc}")
        return (time.time() - t0) * 1000

    def subscribe(self, topic, qos=1):
        rc, mid = self.client.subscribe(topic, qos=qos)
        if rc != mqtt.MQTT_ERR_SUCCESS:
            return None
        deadline = time.time() + TIMEOUT
        while mid not in self.subacks and time.time() < deadline:
            time.sleep(0.05)
        return self.subacks.get(mid)

    def wait_msg(self, topic, timeout=TIMEOUT):
        deadline = time.time() + timeout
        while time.time() < deadline:
            for t, p, r, ts in self.msgs:
                if t == topic:
                    return p, r, ts
            time.sleep(0.02)
        return None

    def close(self):
        try:
            self.client.disconnect()
            self.client.loop_stop()
        except Exception:
            pass


def test_broker(host):
    result = {"host": host}
    prefix = "relay-init-test-" + secrets.token_hex(8)
    topic = f"{prefix}/rendezvous"
    probe = None
    for port, tls in [(8883, True), (1883, False)]:
        probe = Probe(host, port, tls)
        try:
            result["connect_ms"] = round(probe.connect(), 1)
            result["port"], result["tls"] = port, tls
            break
        except Exception as e:
            result.setdefault("errors", []).append(
                f"{port}{' TLS' if tls else ''}: {type(e).__name__}: {e}")
            probe.close()
            probe = None
    if probe is None:
        result["ok"] = False
        return result
    try:
        # QoS1 roundtrip of sealed body on unguessable topic
        sub_rc = probe.subscribe(topic, qos=1)
        result["subscribe_rc"] = sub_rc
        body = sealed_body()
        t0 = time.time()
        info = probe.client.publish(topic, body, qos=1)
        info.wait_for_publish(timeout=TIMEOUT)
        got = probe.wait_msg(topic)
        if got and got[0] == body:
            result["roundtrip_ms"] = round((got[2] - t0) * 1000, 1)
            result["roundtrip"] = True
        else:
            result["roundtrip"] = False

        # Retained behaviour: publish retained, fresh subscriber should get it
        rtopic = f"{prefix}/retained"
        probe.client.publish(rtopic, sealed_body(), qos=1, retain=True
                             ).wait_for_publish(timeout=TIMEOUT)
        probe2 = Probe(host, result["port"], result["tls"])
        try:
            probe2.connect()
            probe2.subscribe(rtopic, qos=1)
            got_r = probe2.wait_msg(rtopic, timeout=6)
            result["retained_delivered"] = bool(got_r)
            result["retained_flag"] = bool(got_r and got_r[1])
        except Exception as e:
            result["retained_delivered"] = f"error: {e}"
        finally:
            probe2.close()
            # clear retained so we leave nothing behind
            probe.client.publish(rtopic, b"", qos=1, retain=True
                                 ).wait_for_publish(timeout=TIMEOUT)

        # Wildcard subscribe under our own random prefix: accepted or rejected?
        w_rc = probe.subscribe(f"{prefix}/#", qos=1)
        result["wildcard_subscribe_rc"] = w_rc
        result["wildcard_accepted"] = bool(
            w_rc and all(rc < 0x80 for rc in w_rc))
        result["ok"] = bool(result.get("roundtrip"))
    except Exception as e:
        result["ok"] = False
        result.setdefault("errors", []).append(f"{type(e).__name__}: {e}")
    finally:
        probe.close()
    return result


def main():
    hosts = sys.argv[1:] or BROKERS
    print("Public free MQTT brokers as init-broker candidates (TEST ONLY: "
          "anonymous, shared, no ACL/SLA; bodies sealed, no credentials)")
    results = []
    for host in hosts:
        r = test_broker(host)
        results.append(r)
        if r["ok"]:
            print(f"OK   {host}:{r['port']} {'TLS' if r['tls'] else 'PLAIN'} "
                  f"connect={r['connect_ms']}ms roundtrip={r['roundtrip_ms']}ms "
                  f"retained={r.get('retained_delivered')} "
                  f"(flag={r.get('retained_flag')}) "
                  f"wildcard_accepted={r.get('wildcard_accepted')}")
        else:
            print(f"FAIL {host}: {'; '.join(r.get('errors', ['roundtrip failed']))}")
    print(json.dumps(results, indent=2))
    return 0 if any(r["ok"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
