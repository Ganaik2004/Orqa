from orqa.git_utils.naming import scrub, slugify_prompt, slugify_prompt_with


def test_scrub_removes_fenced_code_block():
    assert "```" not in scrub("do ```print(1)``` please")


def test_scrub_removes_inline_code():
    assert "`foo`" not in scrub("use `foo` here")


def test_scrub_removes_urls():
    assert "https://example.com/x" not in scrub("see https://example.com/x now")


def test_scrub_removes_path_shaped_tokens():
    assert "src/foo" not in scrub("edit src/foo bar")


def test_scrub_removes_filename_shaped_tokens():
    assert "SPEC.md" not in scrub("read SPEC.md carefully")


def test_scrub_expands_nt_contraction():
    assert "did not" in scrub("didn't")


def test_scrub_strips_possessive_suffix():
    assert scrub("it's") == "it"



def test_slugify_prompt_basic():
    assert slugify_prompt("Implement auth flow") == "implement-auth-flow"


def test_slugify_prompt_drops_stopwords():
    assert slugify_prompt("Add a README") == "add-readme"


def test_slugify_prompt_all_stopwords_is_empty():
    assert slugify_prompt("a the of") == ""


def test_slugify_prompt_with_limits_words():
    assert slugify_prompt_with("one two three four", 2, 60) == "one-three"