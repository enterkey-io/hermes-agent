"""A supervised standalone fleet must not replace an unidentified neighbour."""

from pathlib import Path

from gateway import host_attach


def test_foreign_unknown_owner_is_transient_not_replace(tmp_path, monkeypatch):
    ours = tmp_path / "root" / "profiles" / "second"
    owner = host_attach.HostGateway(987654, tmp_path / "root" / "profiles" / "first", (), served_known=False)
    monkeypatch.setattr(host_attach, "host_gateway", lambda **kwargs: owner)
    monkeypatch.setattr(host_attach, "launched_by_other_tenant", lambda *args: False)
    monkeypatch.setattr(host_attach, "ATTACH_CHANNEL_WAIT_S", 0)
    monkeypatch.setattr(host_attach, "request_serve_profile", lambda *args, **kwargs: None)
    monkeypatch.setattr(host_attach, "standalone_attach_decision", lambda *args: None)
    decision = host_attach.decide(ours, replace=True)
    assert decision.outcome == host_attach.REFUSE
    assert decision.transient


def test_foreign_owner_can_publish_standalone_during_bounded_wait(tmp_path, monkeypatch):
    ours = tmp_path / "root" / "profiles" / "second"
    home = tmp_path / "root" / "profiles" / "first"
    waiting = host_attach.HostGateway(987654, home, (), served_known=False)
    ready = host_attach.HostGateway(987654, home, ("first",), standalone=True)
    calls = []
    def probe(**kwargs):
        calls.append(kwargs)
        return ready if kwargs.get("wait_for_channel", 0) else waiting
    monkeypatch.setattr(host_attach, "host_gateway", probe)
    monkeypatch.setattr(host_attach, "launched_by_other_tenant", lambda *args: False)
    monkeypatch.setattr(host_attach, "standalone_attach_decision", lambda home, peer: None)
    monkeypatch.setattr(host_attach, "request_serve_profile", lambda *args, **kwargs: ready)
    decision = host_attach.decide(ours, replace=True)
    assert decision.outcome == host_attach.START
    assert any(c.get("wait_for_channel", 0) > 0 for c in calls)


def test_replacement_authority_survives_owner_publishing_our_profile(tmp_path, monkeypatch):
    ours = tmp_path / "root" / "profiles" / "second"
    home = tmp_path / "root"
    waiting = host_attach.HostGateway(987654, home, (), served_known=False)
    ready = host_attach.HostGateway(987654, home, ("default", "second"))
    monkeypatch.setattr(host_attach, "host_gateway", lambda **kwargs: ready if kwargs.get("wait_for_channel", 0) else waiting)
    monkeypatch.setattr(host_attach, "launched_by_other_tenant", lambda *args: False)
    monkeypatch.setattr(host_attach, "standalone_attach_decision", lambda *args: None)
    decision = host_attach.decide(ours, replace=True)
    assert decision.outcome == host_attach.REPLACE_HOST
    assert decision.owner == ready
