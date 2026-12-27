"""Couche 2b : sandbox Docker. Nécessite l'image mentor-sandbox."""
import pytest

from tools.sandbox import run_pytest

GOOD = "def f(n):\n    return n * 2\n"
TESTS = "from solution import f\n\ndef test_ok():\n    assert f(3) == 6\n"


@pytest.mark.docker
def test_tests_qui_passent():
    r = run_pytest(GOOD, TESTS)
    assert r["passed"] == 1 and r["failed"] == 0 and r["exit_code"] == 0


@pytest.mark.docker
def test_tests_qui_echouent():
    r = run_pytest("def f(n):\n    return n\n", TESTS)
    assert r["failed"] == 1 and r["exit_code"] != 0


@pytest.mark.docker
def test_boucle_infinie_est_coupee():
    r = run_pytest(GOOD, "def test_loop():\n    while True:\n        pass\n", timeout=5)
    assert r["exit_code"] == -1 and "Timeout" in r["log"]


@pytest.mark.docker
def test_pas_de_reseau():
    net = ("import urllib.request\n"
           "def test_net():\n"
           "    urllib.request.urlopen('http://example.com', timeout=3)\n")
    assert run_pytest(GOOD, net)["failed"] == 1


@pytest.mark.docker
def test_sha256_present():
    assert len(run_pytest(GOOD, TESTS)["sha256"]) == 64
