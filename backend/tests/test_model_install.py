"""Model archive and its installation in the Mac application (ADR 0024).
Small fake model folders: the real 1.1 GB archive is checked by hand."""

import io
import json
import multiprocessing
import tarfile
import time
from pathlib import Path

import pytest

import fake_model_fetch
from datacool.ner import archive, catalog, installer
from datacool.ner.catalog import ArchiveSpec
from datacool.ner.download import is_installed

NAME = "gliner_multi-v2.1"


def _fake_model(root: Path) -> Path:
    folder = root / NAME
    (folder / "encoder").mkdir(parents=True)
    (folder / "model.safetensors").write_bytes(b"\x00" * 1000)
    (folder / "gliner_config.json").write_text(json.dumps({"model_name": "/somewhere/else/encoder", "max_len": 384}))
    (folder / "datacool_model.json").write_text(json.dumps({"name": NAME}))
    for f in archive.ENCODER_FILES:
        (folder / "encoder" / f).write_text(f)
    return folder


def _spec(path: Path, url: str = "https://github.com/x") -> ArchiveSpec:
    return ArchiveSpec(url, path.stat().st_size, archive.sha256_file(path))


@pytest.fixture
def built(tmp_path) -> Path:
    out = tmp_path / "out" / "model.tar"
    archive.build(_fake_model(tmp_path / "src"), NAME, out)
    return out


def test_archive_is_reproducible(tmp_path) -> None:
    folder = _fake_model(tmp_path / "src")
    a = archive.build(folder, NAME, tmp_path / "a.tar")
    time.sleep(1.1)
    (folder / "model.safetensors").touch()  # new mtime, same content
    b = archive.build(folder, NAME, tmp_path / "b.tar")
    assert a == b
    with tarfile.open(tmp_path / "a.tar") as tar:
        names = tar.getnames()
        config = json.load(tar.extractfile(f"{NAME}/gliner_config.json"))
    assert f"{NAME}/licences/README.txt" in names
    assert config["model_name"] == "encoder"  # the builder's path does not leak


def test_install_then_encoder_points_to_target(tmp_path, built) -> None:
    models = tmp_path / "models"
    spec = _spec(built)
    target = archive.install(models, NAME, built, spec.size, spec.sha256)
    assert is_installed(models, NAME)
    config = json.loads((target / "gliner_config.json").read_text())
    assert config["model_name"] == str((target / "encoder").resolve())
    assert not built.exists()  # the archive is never kept


@pytest.mark.parametrize("change,code", [("size", "archive_size_mismatch"), ("hash", "archive_hash_mismatch")])
def test_install_refuses_unexpected_archive(tmp_path, built, change, code) -> None:
    spec = _spec(built)
    size = spec.size + 1 if change == "size" else spec.size
    digest = "0" * 64 if change == "hash" else spec.sha256
    with pytest.raises(archive.ArchiveRejected) as err:
        archive.install(tmp_path / "models", NAME, built, size, digest)
    assert err.value.code == code
    assert not (tmp_path / "models" / NAME).exists()
    assert not built.exists()


def _tar(path: Path, members: list[tuple[tarfile.TarInfo, bytes]]) -> Path:
    with tarfile.open(path, "w") as tar:
        for info, data in members:
            tar.addfile(info, io.BytesIO(data) if data else None)
    return path


def _file(name: str, data: bytes = b"x") -> tuple[tarfile.TarInfo, bytes]:
    info = tarfile.TarInfo(name)
    info.size = len(data)
    return info, data


def _link(name: str, target: str) -> tuple[tarfile.TarInfo, bytes]:
    info = tarfile.TarInfo(name)
    info.type, info.linkname = tarfile.SYMTYPE, target
    return info, b""


@pytest.mark.parametrize("members", [
    [_file(f"{NAME}/../evil.txt")],
    [_file("/tmp/evil.txt")],
    [_file("other/model.safetensors")],
    [_link(f"{NAME}/model.safetensors", "/etc/passwd")],
])
def test_hostile_archive_is_refused_even_with_right_digest(tmp_path, members) -> None:
    path = _tar(tmp_path / "evil.tar", members)
    spec = _spec(path)  # pinned digest matches: extraction still checks every member
    with pytest.raises(archive.ArchiveRejected) as err:
        archive.install(tmp_path / "models", NAME, path, spec.size, spec.sha256)
    assert err.value.code == "archive_invalid"
    assert not (tmp_path / "evil.txt").exists()
    assert not (tmp_path / "models" / NAME).exists()


def test_archive_without_model_files_is_refused(tmp_path) -> None:
    path = _tar(tmp_path / "empty.tar", [_file(f"{NAME}/readme.txt")])
    spec = _spec(path)
    with pytest.raises(archive.ArchiveRejected):
        archive.install(tmp_path / "models", NAME, path, spec.size, spec.sha256)


@pytest.mark.parametrize("url", ["http://github.com/x", "https://example.com/x", "file:///etc/passwd",
                                 "https://github.com.evil.example/x"])
def test_only_https_github_hosts(url) -> None:
    with pytest.raises(installer.FetchRefused):
        installer.check_url(url)


def test_real_fetch_refuses_other_host_without_connecting(tmp_path) -> None:
    parent, child = multiprocessing.Pipe()
    installer.fetch(child, "https://example.com/model.tar", str(tmp_path / "x.tar"), 10)
    assert parent.recv() == ("error", "download_host_refused")
    assert not (tmp_path / "x.tar").exists()


def _wait(inst: installer.Installer, states: tuple[str, ...], timeout: float = 30) -> installer.InstallState:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        st = inst.status()
        if st.state in states:
            return st
        time.sleep(0.05)
    raise AssertionError(inst.status())


def test_download_in_isolated_child(tmp_path, built, monkeypatch) -> None:
    monkeypatch.setenv("DATACOOL_MASTER_KEY_HEX", "aa" * 32)
    monkeypatch.setenv("FAKE_FETCH_PROBE", str(tmp_path / "probe.json"))
    inst = installer.Installer(tmp_path / "models", NAME, _spec(built, url=str(built)))
    inst.target = fake_model_fetch.fetch
    assert inst.status().state == "absent"
    inst.start_download()
    st = _wait(inst, ("installed", "failed"))
    assert st.state == "installed", st
    assert is_installed(tmp_path / "models", NAME)
    assert json.loads((tmp_path / "probe.json").read_text()) == []  # no DATACOOL_* in the child


def test_download_failure_is_a_code(tmp_path, built) -> None:
    inst = installer.Installer(tmp_path / "models", NAME, _spec(built, url=str(tmp_path / "missing.tar")))
    inst.target = fake_model_fetch.fetch
    inst.start_download()
    st = _wait(inst, ("installed", "failed"))
    assert (st.state, st.error) == ("failed", "download_failed")
    assert not inst.incoming.exists()


def test_download_can_be_cancelled(tmp_path, built, monkeypatch) -> None:
    monkeypatch.setenv("FAKE_FETCH_HANG", "1")
    inst = installer.Installer(tmp_path / "models", NAME, _spec(built, url=str(built)))
    inst.target = fake_model_fetch.fetch
    inst.start_download()
    deadline = time.monotonic() + 20
    while inst._proc is None and time.monotonic() < deadline:
        time.sleep(0.05)
    inst.cancel()
    assert _wait(inst, ("absent", "failed")).state == "absent"
    assert not is_installed(tmp_path / "models", NAME)


# -- API --


@pytest.fixture
def small_archive(built, monkeypatch) -> Path:
    monkeypatch.setitem(catalog.ARCHIVES, NAME, _spec(built))
    monkeypatch.setattr(installer, "ARCHIVES", catalog.ARCHIVES)
    return built


def test_api_status_and_import(client, settings, small_archive) -> None:
    r = client.get(f"/api/v1/models/{NAME}")
    assert r.status_code == 200, r.text
    assert r.json()["state"] == "absent" and r.json()["source_host"] == "github.com"
    r = client.post(f"/api/v1/models/{NAME}/import", content=small_archive.read_bytes(),
                    headers={"Content-Type": "application/octet-stream"})
    assert r.status_code == 202, r.text
    deadline = time.monotonic() + 20
    while client.get(f"/api/v1/models/{NAME}").json()["state"] != "installed" and time.monotonic() < deadline:
        time.sleep(0.05)
    assert client.get(f"/api/v1/models/{NAME}").json()["state"] == "installed"
    assert is_installed(settings.model_root, NAME)
    ner = client.get("/api/v1/health").json()["ner"]
    assert ner["reason"] != "model_not_installed"


def test_api_import_wrong_file(client, small_archive) -> None:
    r = client.post(f"/api/v1/models/{NAME}/import", content=b"not the archive",
                    headers={"Content-Type": "application/octet-stream"})
    assert r.status_code == 422 and r.json()["error"]["code"] == "archive_size_mismatch"
    assert client.get(f"/api/v1/models/{NAME}").json()["state"] == "absent"  # refused before writing anything


def test_api_unknown_model(client) -> None:
    r = client.get("/api/v1/models/nope")
    assert r.status_code == 404 and r.json()["error"]["code"] == "model_not_found"


def test_api_refused_in_server_mode(tmp_path) -> None:
    import hashlib

    from fastapi.testclient import TestClient

    from datacool.config import KeySource, Mode, Settings
    from datacool.main import create_app
    from datacool.security import crypto

    token = "t" * 32
    s = Settings(mode=Mode.SERVER, data_dir=tmp_path / "data", key_source=KeySource.ENV, allow_env_key=True,
                 master_key_hex=crypto.new_key().hex(), api_token_sha256=hashlib.sha256(token.encode()).hexdigest())
    with TestClient(create_app(s), base_url="http://127.0.0.1:8765",
                    headers={"X-Datacool-Request": "1", "Authorization": f"Bearer {token}"}) as c:
        r = c.post(f"/api/v1/models/{NAME}/download")
    assert r.status_code == 422 and r.json()["error"]["code"] == "model_install_mac_only"
