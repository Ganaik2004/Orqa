import subprocess

import pytest

from orqa.git_utils.prefix import PrefixError, generate_project_prefix, make_unique_prefix
from orqa.git_utils.repo import detect_default_branch, is_git_repo
from orqa.git_utils.slugify import is_safe_project_id, slugify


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
