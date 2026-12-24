import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from relay_init_gateway.init_gateway import InitGateway  # noqa
from relay_init_gateway.cover_traffic import CoverScheduler
def test_scheduler_cap():
    s = CoverScheduler(lambda msg: None, rate_per_min=1, max_per_min=6)
    assert s is not None
if __name__ == "__main__":
    test_scheduler_cap(); print("ok")
