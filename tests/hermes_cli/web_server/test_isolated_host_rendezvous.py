"""An ``--isolated`` backend is a dedicated server, never the host owner.

A plugin's private loopback ``serve --isolated`` backend that won the start race used to claim
the host record, so the supervised ``hermes dashboard --port N`` refused behind it (exit 78) on
every restart and the pod never turned Ready.
"""

from gateway import host_rendezvous as hr
from hermes_cli import web_server
from hermes_cli.main_dashboard import _host_backend_attachment


def test_isolated_backend_never_claims_the_host(monkeypatch, tmp_path):
    monkeypatch.setenv("HERMES_GATEWAY_LOCK_DIR", str(tmp_path / "locks"))
    monkeypatch.delenv("HERMES_DESKTOP", raising=False)
    monkeypatch.setattr(hr, "cleanup_on_exit", lambda role: None)

    web_server._publish_host_rendezvous("127.0.0.1", 36647, isolated=True)

    assert hr.read_record(hr.ROLE_SERVE) is None
    assert _host_backend_attachment() is None
    outcome, _error = hr.claim_host_lock(hr.ROLE_SERVE)
    try:
        assert outcome is hr.HostLockOutcome.ACQUIRED
    finally:
        hr.release_host_lock(hr.ROLE_SERVE)
