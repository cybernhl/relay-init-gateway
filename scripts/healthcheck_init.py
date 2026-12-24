#!/usr/bin/env python3
"""Health-check gen1 public init brokers: TLS MQTT5 connect + QoS1
pub/sub roundtrip on a random topic. JSON output, exit 0 iff the
initial broker passes. No credentials (anonymous public brokers)."""
import json
import os
import secrets
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from relay_init_gateway.config import broker_list, load_config  # noqa: E402
import paho.mqtt.client as mqtt  # noqa: E402


def check(broker, timeout=15):
    topic = f"relay/health/{secrets.token_urlsafe(16)}"
    result = {"name": broker["name"], "host": broker["host"],
              "port": broker["port"], "ok": False}
    got = {}
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                         client_id=f"health-{secrets.token_hex(6)}",
                         protocol=mqtt.MQTTv5)
    if broker.get("transport") == "tls":
        client.tls_set()
    client.on_message = lambda c, u, m: got.update(
        payload=m.payload.decode(errors="replace"))
    t0 = time.time()
    try:
        client.connect(broker["host"], broker["port"], keepalive=30)
        client.loop_start()
        deadline = t0 + timeout
        while not client.is_connected() and time.time() < deadline:
            time.sleep(0.05)
        if not client.is_connected():
            result["error"] = "connect timeout"
            return result
        result["connect_ms"] = round((time.time() - t0) * 1000)
        client.subscribe(topic, qos=1)
        time.sleep(0.3)
        t1 = time.time()
        client.publish(topic, "healthcheck", qos=1)
        while "payload" not in got and time.time() < deadline:
            time.sleep(0.05)
        if got.get("payload") == "healthcheck":
            result["ok"] = True
            result["roundtrip_ms"] = round((time.time() - t1) * 1000)
        else:
            result["error"] = "roundtrip timeout"
    except Exception as e:  # noqa: BLE001
        result["error"] = f"{type(e).__name__}: {e}"
    finally:
        try:
            client.disconnect()
            client.loop_stop()
        except Exception:
            pass
    return result


def main():
    cfg = load_config(sys.argv[1] if len(sys.argv) > 1 else None)
    results = [check(b) for b in broker_list(cfg)]
    print(json.dumps({"profile": cfg.get("profile"),
                      "generation": cfg.get("generation"),
                      "results": results}, ensure_ascii=False, indent=2))
    return 0 if results and results[0]["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
