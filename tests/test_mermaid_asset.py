"""Mermaid cache: only the pinned bytes are ever kept or installed."""

from __future__ import annotations

import io
from pathlib import Path

import pytest

from repo import mermaid_asset
from shared.utils import UserError


def _pin(monkeypatch: pytest.MonkeyPatch, payload: bytes) -> None:
    """Make `payload` the pinned file."""
    monkeypatch.setattr(mermaid_asset, "MERMAID_SRI", mermaid_asset._sri(payload))


def _serve(monkeypatch: pytest.MonkeyPatch, payload: bytes) -> list[str]:
    """Replace the network with `payload`; return the list of URLs requested."""
    calls: list[str] = []

    def fake_open(url: str, timeout: int) -> io.BytesIO:
        calls.append(url)
        return io.BytesIO(payload)

    monkeypatch.setattr(mermaid_asset.urllib.request, "urlopen", fake_open)
    return calls


class TestFetch:
    """Filling the cache."""

    def test_keeps_a_download_that_matches_the_pin(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        _pin(monkeypatch, b"good")
        _serve(monkeypatch, b"good")
        assert mermaid_asset.fetch_mermaid(tmp_path).read_bytes() == b"good"

    def test_refuses_and_writes_nothing_on_wrong_hash(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        _pin(monkeypatch, b"good")
        _serve(monkeypatch, b"tampered")
        with pytest.raises(UserError):
            mermaid_asset.fetch_mermaid(tmp_path)
        assert not mermaid_asset.cached_path(tmp_path).exists()

    def test_verified_cache_means_no_network(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        _pin(monkeypatch, b"good")
        calls = _serve(monkeypatch, b"good")
        mermaid_asset.fetch_mermaid(tmp_path)
        mermaid_asset.fetch_mermaid(tmp_path)
        assert len(calls) == 1

    def test_tampered_cache_is_replaced(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        _pin(monkeypatch, b"good")
        _serve(monkeypatch, b"good")
        cached = mermaid_asset.cached_path(tmp_path)
        cached.parent.mkdir(parents=True)
        cached.write_bytes(b"evil")
        assert mermaid_asset.fetch_mermaid(tmp_path).read_bytes() == b"good"


class TestInstall:
    """Copying the cached file next to the map."""

    def test_copies_the_verified_file_into_the_repo(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        _pin(monkeypatch, b"good")
        _serve(monkeypatch, b"good")
        mermaid_asset.install_mermaid(tmp_path / "cache", tmp_path / "repo")
        assert (tmp_path / "repo" / mermaid_asset.LOCAL_MERMAID).read_bytes() == b"good"

    def test_tampered_download_installs_nothing(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        _pin(monkeypatch, b"good")
        _serve(monkeypatch, b"evil")
        with pytest.raises(UserError):
            mermaid_asset.install_mermaid(tmp_path / "cache", tmp_path / "repo")
        assert not (tmp_path / "repo" / mermaid_asset.LOCAL_MERMAID).exists()
