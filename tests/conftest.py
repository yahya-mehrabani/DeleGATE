import subprocess

import pytest

from delegate.core.events import Journal


@pytest.fixture()
def state_root(tmp_path):
    root = tmp_path / "state"
    root.mkdir()
    return root


@pytest.fixture()
def journal(state_root):
    return Journal(state_root / "events")


@pytest.fixture()
def source_repo(tmp_path):
    """Small real git repo for worktree provisioning."""
    repo = tmp_path / "fixture-repo"
    repo.mkdir()
    def git(*args):
        subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)
    git("init", "-q", "-b", "main")
    (repo / "README.md").write_text("fixture repo\n")
    (repo / "src").mkdir()
    (repo / "src" / "app.py").write_text("print('fixture')\n")
    git("add", ".")
    git("-c", "user.email=t@fixture", "-c", "user.name=fixture", "commit", "-q", "-m", "init")
    return repo


@pytest.fixture()
def userns_provider(state_root):
    from delegate.isolation import UserNsIsolation

    return UserNsIsolation(state_root / "tmp")
