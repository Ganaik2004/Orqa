import subprocess

from orqa.git_utils.branch_validator import branch_exists_in_repo, validate_branch


def test_accepts_valid_names():
    assert validate_branch("feature-auth").ok is True
    assert validate_branch("feature/auth_v2.1-x").ok is True
    assert validate_branch("a").ok is True
    assert validate_branch("feature-auth").reason is None


def test_rejects_empty_and_whitespace():
    assert validate_branch("").ok is False
    assert validate_branch("   ").ok is False
    assert validate_branch("").reason == "Branch name cannot be empty"


def test_rejects_too_long():
    result = validate_branch("a" * 201)
    assert result.ok is False
    assert "200" in result.reason


def test_rejects_double_dot():
    assert validate_branch("foo..bar").ok is False


def test_rejects_invalid_first_char_and_space():
    assert validate_branch("-bad").ok is False
    assert validate_branch(".hidden").ok is False
    assert validate_branch("bad branch").ok is False


def test_branch_exists_in_repo(tmp_path):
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
    assert branch_exists_in_repo(str(tmp_path), "main") is True
    assert branch_exists_in_repo(str(tmp_path), "nope") is False