import copy
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from relay_init_gateway.config import broker_list, load_config, validate

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_gen1_config_valid():
    cfg = load_config(str(ROOT / "config/init-brokers.gen1.json"), env={})
    assert cfg["initial"]["host"] == "broker.emqx.io"
    assert [b["name"] for b in broker_list(cfg)][1] == "emqx-public-cn"


def test_env_override():
    cfg = load_config(str(ROOT / "config/init-brokers.gen1.json"),
                      env={"RELAY_INIT_HOST": "example.invalid",
                           "RELAY_INIT_PORT": "8883"})
    assert cfg["initial"]["host"] == "example.invalid"


def test_rejects_plaintext_and_secrets():
    cfg = load_config(str(ROOT / "config/init-brokers.gen1.json"), env={})
    bad = copy.deepcopy(cfg)
    bad["initial"]["transport"] = "tcp"
    try:
        validate(bad)
        raise AssertionError("plaintext accepted")
    except ValueError:
        pass
    bad = copy.deepcopy(cfg)
    bad["initial"]["password"] = "x"
    try:
        validate(bad)
        raise AssertionError("secret accepted")
    except ValueError:
        pass


if __name__ == "__main__":
    test_gen1_config_valid()
    test_env_override()
    test_rejects_plaintext_and_secrets()
    print("ok")
