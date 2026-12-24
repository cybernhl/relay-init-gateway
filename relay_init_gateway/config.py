"""Gen1 init-broker config loader (public-free demo profile).

Loads config/init-brokers.gen1.json, applies env overrides, validates
the safety invariants that make a public broker acceptable for demo:
sealed-only, platform signature, random topic, TLS, no plaintext
secrets in config.
"""
import json
import os

_FORBIDDEN_KEYS = {"password", "passphrase", "secret", "token"}


def _check_no_secrets(obj, path="$"):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k.lower() in _FORBIDDEN_KEYS and v:
                raise ValueError(f"plaintext secret in config at {path}.{k}")
            _check_no_secrets(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            _check_no_secrets(v, f"{path}[{i}]")


def validate(cfg):
    _check_no_secrets(cfg)
    init = cfg.get("initial") or {}
    if not init.get("host") or not init.get("port"):
        raise ValueError("initial broker host/port required")
    if init.get("transport") != "tls":
        raise ValueError("gen1 requires TLS transport (no plaintext)")
    pol = cfg.get("policy") or {}
    for key in ("sealed_only", "platform_signature_required",
                "random_topic_required"):
        if pol.get(key) is not True:
            raise ValueError(f"policy.{key} must be true for public init")
    if pol.get("retain_reliance"):
        raise ValueError("public broker retained is unreliable; "
                         "policy.retain_reliance must be false")
    for b in cfg.get("backups", []):
        if b.get("transport") != "tls":
            raise ValueError(f"backup {b.get('name')} must use TLS")
    return cfg


def load_config(path=None, env=None):
    env = os.environ if env is None else env
    path = path or env.get("RELAY_INIT_CONFIG",
                           "config/init-brokers.gen1.json")
    with open(path, encoding="utf-8") as f:
        cfg = json.load(f)
    if env.get("RELAY_INIT_HOST"):
        cfg["initial"]["host"] = env["RELAY_INIT_HOST"]
    if env.get("RELAY_INIT_PORT"):
        cfg["initial"]["port"] = int(env["RELAY_INIT_PORT"])
    return validate(cfg)


def broker_list(cfg):
    """Initial first, then backups by priority."""
    return [cfg["initial"]] + sorted(cfg.get("backups", []),
                                      key=lambda b: b.get("priority", 99))
