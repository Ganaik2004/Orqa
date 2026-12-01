import subprocess

import pytest

from orqa.git_utils.prefix import PrefixError, generate_project_prefix, make_unique_prefix
from orqa.git_utils.repo import (
    GitError,
    branch_exists,
    detect_default_branch,
    is_git_repo,
    rev_parse,
    worktree_add,
    worktree_remove,
)
from orqa.git_utils.slugify import is_safe_project_id, slugify


def _init_repo_with_commit(path, branch="main"):
    subprocess.run(["git", "init", "-q", "-b", branch], cwd=path, check=True)
    subprocess.run(
        ["git", "-c", "user.email=a@b.c", "-c", "user.name=t",
         "commit", "--allow-empty", "-q", "-m", "init"],
        cwd=path,
        check=True,
    )


def test_rev_parse_returns_sha(tmp_path):
    _init_repo_with_commit(tmp_path)
    assert len(rev_parse(str(tmp_path), "main")) == 40


def test_rev_parse_unknown_ref_raises(tmp_path):
    _init_repo_with_commit(tmp_path)
    with pytest.raises(GitError):
        rev_parse(str(tmp_path), "no-such-branch")


def test_branch_exists(tmp_path):
    _init_repo_with_commit(tmp_path)
    assert branch_exists(str(tmp_path), "main") is True
    assert branch_exists(str(tmp_path), "no-such-branch") is False


def test_worktree_add_creates_checkout_and_branch(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _init_repo_with_commit(repo)
    wt = tmp_path / "wt"
    worktree_add(str(repo), str(wt), "feature-x", "main")
    assert wt.exists()
    assert branch_exists(str(repo), "feature-x") is True


def test_worktree_remove_deletes_checkout(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _init_repo_with_commit(repo)
    wt = tmp_path / "wt"
    worktree_add(str(repo), str(wt), "feature-x", "main")
    worktree_remove(str(repo), str(wt))
    assert not wt.exists()

def test_slugify_basic():
    assert slugify("My App") == "my-app"


def test_slugify_collapses_runs_and_dots():
    assert slugify("  My   App... ") == "my-app"


def test_slugify_all_special_falls_back():
    assert slugify("...") == "project"


def test_slugify_preserves_internal_dots():
    assert slugify("my.app") == "my.app"


def test_slugify_truncates_at_64():
    assert len(slugify("a" * 100)) == 64


def test_is_safe_project_id():
    assert is_safe_project_id("my-app") is True
    assert is_safe_project_id(".") is False
    assert is_safe_project_id("..") is False
    assert is_safe_project_id("a/b") is False


def test_generate_prefix_single_word():
    assert generate_project_prefix("integrator") == "int"


def test_generate_prefix_kebab_initials():
    assert generate_project_prefix("agent-orchestrator") == "ao"


def test_generate_prefix_short_id():
    assert generate_project_prefix("app") == "app"


def test_generate_prefix_camelcase():
    assert generate_project_prefix("PyTorch") == "pt"


def test_make_unique_prefix_appends_suffix():
    assert make_unique_prefix("tes", lambda p: p in {"tes"}) == "tes2"


def test_make_unique_prefix_exhausts():
    taken = {"tes"} | {f"tes{n}" for n in range(2, 1000)}
    with pytest.raises(PrefixError):
        make_unique_prefix("tes", lambda p: p in taken)


def test_is_git_repo(tmp_path):
    assert is_git_repo(str(tmp_path)) is False
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    assert is_git_repo(str(tmp_path)) is True


def test_detect_default_branch(tmp_path):
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=tmp_path, check=True)
    subprocess.run(
        [
            "git",
            "-c",
            "user.email=a@b.c",
            "-c",
            "user.name=t",
            "commit",
            "--allow-empty",
            "-q",
            "-m",
            "init",
        ],
        cwd=tmp_path,
        check=True,
    )
    assert detect_default_branch(str(tmp_path)) == "main"
