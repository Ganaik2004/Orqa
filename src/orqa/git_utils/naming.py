import re

_CODE_BLOCK = re.compile(r"```[\s\S]*?```")
_INLINE_CODE = re.compile(r"`[^`]*`")
_URL = re.compile(r"https?://\S+")
_PATHISH = re.compile(r"\S*/\S+")
_FILENAMEISH = re.compile(r"[\w-]+\.[A-Za-z][A-Za-z0-9]{0,4}(?![\w.])")
_CONTRACTION_NOT = re.compile(r"(?i)n['’]t\b")
_CONTRACTION_OTHER = re.compile(r"(?i)['’](s|re|ve|ll|d|m)\b")


def scrub(prompt: str) -> str:
    s = prompt
    s = _CODE_BLOCK.sub(" ", s)
    s = _INLINE_CODE.sub(" ", s)
    s = _URL.sub(" ", s)
    s = _PATHISH.sub(" ", s)
    s = _FILENAMEISH.sub(" ", s)
    s = _CONTRACTION_NOT.sub(" not", s)
    s = _CONTRACTION_OTHER.sub("", s)
    return s.replace("'", "").replace("’", "")


STOPWORDS = {
    "a", "an", "the", "this", "that", "these", "those", "such", "some", "any",
    "all", "both", "each", "every", "other", "another", "same", "few", "several",
    "enough", "own", "none", "more", "most", "less", "least", "much", "many",
    "lot", "lots", "bunch", "couple",
    "i", "me", "my", "mine", "we", "us", "our", "ours", "you", "your", "yours",
    "he", "she", "him", "her", "his", "hers", "they", "them", "their", "theirs",
    "it", "its", "who", "whom", "whose", "which", "what", "whatever",
    "whichever", "whoever", "someone", "somebody", "something", "anyone",
    "anybody", "anything", "everyone", "everybody", "everything", "nothing",
    "nobody", "one", "ones", "itself", "myself", "yourself", "themselves",
    "am", "is", "are", "was", "were", "be", "been", "being", "have", "has",
    "had", "having", "do", "does", "did", "doing", "done", "will", "would",
    "shall", "should", "can", "could", "may", "might", "must", "cannot",
    "to", "of", "in", "on", "for", "with", "and", "or", "but", "as", "at", "by",
    "from", "into", "onto", "upon", "over", "under", "above", "below", "between",
    "across", "through", "throughout", "during", "before", "after", "while",
    "since", "until", "unless", "than", "then", "so", "if", "else", "because",
    "though", "although", "whether", "when", "where", "why", "how", "there",
    "here", "also", "too", "very", "just", "only", "not", "no", "nor", "yet",
    "still", "again", "back", "out", "off", "down", "around", "along", "per",
    "via", "about", "against", "toward", "towards", "within", "without",
    "among", "amongst", "up",
    "need", "needs", "needed", "want", "wants", "wanted", "make", "makes",
    "making", "made", "use", "uses", "using", "used", "get", "gets", "getting",
    "got", "gotten", "give", "gives", "given", "take", "takes", "taking",
    "taken", "put", "puts", "go", "goes", "going", "went", "come", "comes",
    "came", "see", "sees", "seeing", "seen", "look", "looks", "looking", "know",
    "knows", "knowing", "knew", "think", "thinks", "thinking", "thought", "say",
    "says", "said", "tell", "tells", "told", "ask", "asks", "asked", "asking",
    "try", "tries", "trying", "tried", "let", "lets", "letting", "feel", "feels",
    "free", "sure", "able", "please", "help", "helps", "helping", "work",
    "works", "working", "worked", "start", "starts", "started", "starting",
    "begin", "begins", "began", "run", "runs", "running", "ran", "keep", "keeps",
    "kept", "find", "finds", "finding", "found", "show", "shows", "showing",
    "shown", "ensure", "ensures", "seem", "seems", "seemed", "appear", "appears",
    "realize", "realized", "realise", "realised", "notice", "noticed", "mean",
    "means", "meant", "happen", "happens", "happening", "happened", "turn",
    "turns", "turned", "wonder", "wondering", "guess", "suppose", "consider",
    "considering", "touch", "touching", "touched", "follow", "follows",
    "following", "followed", "described", "describe", "describes", "introduce",
    "introduced", "introducing",
    "good", "bad", "better", "best", "great", "nice", "fine", "okay", "ok",
    "yes", "yeah", "nope", "right", "wrong", "quick", "quickly", "fast", "slow",
    "small", "big", "large", "little", "tiny", "huge", "new", "old", "current",
    "currently", "previous", "previously", "prior", "next", "last", "first",
    "second", "third", "final", "finally", "actual", "actually", "basically",
    "maybe", "probably", "possibly", "likely", "definitely", "certainly",
    "honestly", "obviously", "simply", "exactly", "especially", "specific",
    "specifically", "explicitly", "really", "quite", "rather", "instead",
    "however", "additionally", "furthermore", "moreover", "overall",
    "generally", "usually", "often", "sometimes", "always", "never", "already",
    "soon", "later", "now", "today", "tomorrow", "yesterday", "etc", "eg", "ie",
    "thanks", "thank", "hi", "hello", "hey", "well", "like", "liked", "likes",
    "similar", "similarly", "different", "difference", "directly",
    "thing", "things", "stuff", "way", "ways", "time", "times", "case", "cases",
    "point", "points", "part", "parts", "kind", "kinds", "sort", "sorts", "bit",
    "bits", "idea", "ideas", "note", "notes", "word", "words", "list", "lists",
    "item", "items", "number", "numbers", "side", "sides", "end", "ends", "top",
    "bottom",
    "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
    "dont", "doesnt", "didnt", "cant", "wont", "isnt", "arent", "wasnt",
    "werent", "havent", "hasnt", "wouldnt", "couldnt", "shouldnt", "whats",
    "thats",
    "correct", "correctly", "proper", "properly", "appropriate", "acceptable",
    "relevant", "useful", "important", "existing", "whole", "entire", "full",
    "clear", "clearly", "carefully", "careful", "blindly", "silently", "half",
    "pager", "deep", "dive", "figure", "figures", "figured", "invoke", "invokes",
    "invoking", "invoked",
    "user", "users",
}


NOISE = {
    "session", "sessions", "agent", "agents", "subagent", "subagents",
    "worktree", "worktrees", "task", "tasks", "code", "codebase", "codebases",
    "project", "projects", "repo", "repos", "repository", "prompt", "prompts",
    "branch", "branches", "commit", "commits", "claude", "opus", "sonnet", "llm",
    "vst", "vibe", "vibestation", "vibe-station",
}


CORE_FUNCTION_WORDS = {
    "a", "an", "the", "this", "that", "these", "those", "of", "to", "in", "on",
    "for", "and", "or", "but", "as", "at", "by", "from", "is", "are", "was",
    "were", "be", "been", "being",
}


""" If the user type very long prompt then fist 4000 char are only taken so that the prompt to branch name algo do not get slow."""

MAX_SCRUB_LEN = 4000


"""
The first three catch junk (ids, hashes, versions) that should not appear in a branch name. 
The fourth is a word finder, used to scan the text for words that might be emphasized.

"""
_ID_RE = re.compile(r"^[a-z]{1,5}-?\d+[a-z0-9-]*$")
_HEXISH_RE = re.compile(r"^(?=[0-9a-f]*\d)[0-9a-f]{6,}$")
_VERSIONISH_RE = re.compile(r"^v?\d[\d-]*$")
_WORDISH = re.compile(r"[A-Za-z][A-Za-z0-9-]*")

_SENTENCE_PUNCT = {".", "!", "?", ":", ";", "#", "*", "-", "[", "(", "{", "\"", "'"}


def _is_sentence_punct(ch: str) -> bool:
    return ch in _SENTENCE_PUNCT

"""
USER INPUT
    |
    v
slugify_prompt(prompt)
    |
    |-- Sets default limits:
    |      max_words = 3
    |      max_len = 60
    |
    v
slugify_prompt_with(prompt, 3, 60)
    |
    |-- Step 1: Limit input to 4000 characters
    |
    |-- Step 2: scrub(capped)
    |      Cleans the original prompt
    |
    |-- Step 3: collect_emphasized(scrubbed)
    |      |
    |      |-- Uses _WORDISH to identify words
    |      |-- Uses _is_sentence_punct() to check punctuation
    |      |-- Returns:
    |            emphasized = important words
    |            acronyms = acronyms
    |
    |-- Step 4: Clean and tokenize
    |      |
    |      |-- Convert text to lowercase
    |      |-- Remove special characters
    |      |-- Split text into individual words
    |
    |-- Step 5: Filter unnecessary words
    |      |
    |      |-- keep(word, strict)
    |      |       |
    |      |       |-- is_structural_junk()
    |      |       |      |
    |      |       |      |-- Checks short words
    |      |       |      |-- Checks long hyphen parts
    |      |       |      |-- Checks numbers
    |      |       |      |-- Checks IDs, hashes, versions
    |      |       |
    |      |       |-- Checks NOISE
    |      |       |-- Checks STOPWORDS / CORE_FUNCTION_WORDS
    |      |
    |      |-- Strict filtering
    |      |-- Loose filtering if strict result is empty
    |
    |-- Step 6: Count word occurrences
    |      |
    |      |-- first_at: First position of each word
    |      |-- counts: Number of occurrences
    |
    |-- Step 7: Calculate score for each unique word
    |
    |-- Step 8: Sort words by score
    |
    |-- Step 9: Select the top 3 words
    |      |
    |      |-- Avoid duplicate hyphen parts
    |
    |-- Step 10: Restore original word order
    |
    |-- Step 11: Join words using hyphens
    |      |
    |      |-- Apply 60-character limit
    |
    v
FINAL OUTPUT
    |
    v
Git Branch Name
"""


def collect_emphasized(scrubbed: str) -> tuple[set[str], set[str]]:

    """

    collect_emphasized() takes a string (scrubbed) received from another function and identifies important words and acronyms from it. 
    It returns two sets (emphasized and acronyms) containing those words in lowercase.
    The goal is to identify important terms so that the branch-naming function can give them higher priority while generating 
    a meaningful Git branch name.

    """
    emphasized: set[str] = set()
    acronyms: set[str] = set()
    for m in _WORDISH.finditer(scrubbed):
        word = m.group(0)
        if len(word) < 2:
            continue
        if word == word.upper() and sum(c.isascii() and c.isupper() for c in word) >= 2:
            lower = word.lower()
            emphasized.add(lower)
            acronyms.add(lower)
            continue
        if not (word[0].isascii() and word[0].isupper()):
            continue
        i = m.start()
        while i > 0 and scrubbed[i - 1].isspace():
            i -= 1
        if i == 0:
            continue
        if _is_sentence_punct(scrubbed[i - 1]):
            continue
        emphasized.add(word.lower())
    return emphasized, acronyms


def is_structural_junk(word: str, acronyms: set[str]) -> bool:
    """
    is_structural_junk() takes a word (word) and a set of acronyms (acronyms) as input and checks whether the word is
    unnecessary or meaningless for branch naming.
    It identifies short words (unless they are known acronyms), very long hyphen-separated parts, 
    numbers, IDs, hexadecimal hashes, and version strings.
    It returns True if the word is structural junk and False if the word is valid. 
    The goal is to remove irrelevant tokens so that only meaningful words are considered when generating a Git branch name.
    """
    if len(word) <= 2 and word not in acronyms:
        return True
    if any(len(part) > 14 for part in word.split("-")):
        return True
    if word.isascii() and word.isdigit():
        return True
    return bool(
        _ID_RE.fullmatch(word)
        or _HEXISH_RE.fullmatch(word)
        or _VERSIONISH_RE.fullmatch(word)
    )


def slugify_prompt(prompt: str) -> str:
    return slugify_prompt_with(prompt, 3, 60)


def slugify_prompt_with(prompt: str, max_words: int, max_len: int) -> str:
    capped = prompt[:MAX_SCRUB_LEN] if len(prompt) > MAX_SCRUB_LEN else prompt
    scrubbed = scrub(capped)
    emphasized, acronyms = collect_emphasized(scrubbed)

    cleaned = "".join(
        ch if (ch.isascii() and (ch.islower() or ch.isdigit())) or ch.isspace() or ch == "-"
        else " "
        for ch in scrubbed.lower()
    )
    words: list[str] = []
    for token in cleaned.split():
        stripped = token.strip("-")
        if stripped:
            words.append(stripped)

    def keep(word: str, strict: bool) -> bool:
        return (
            not is_structural_junk(word, acronyms)
            and word not in NOISE
            and ((strict and word not in STOPWORDS) or (not strict and word not in CORE_FUNCTION_WORDS))
        )

    content = [w for w in words if keep(w, True)]
    if not content:
        content = [w for w in words if keep(w, False)]
    if not content:
        return ""

    first_at: dict[str, int] = {}
    counts: dict[str, int] = {}
    for i, w in enumerate(content):
        first_at.setdefault(w, i)
        counts[w] = counts.get(w, 0) + 1

    total = len(content)
    scored: list[tuple[str, int, float]] = []
    for word in first_at:
        at = first_at[word]
        length = len(word)
        score = (
            1.0
            + min(length, 10) / 8.0
            + (0.8 if word in emphasized else 0.0)
            + min(counts[word] - 1, 4) * 0.7
            - (0.8 if word.endswith("ly") and length >= 6 else 0.0)
            - (at / total) * 0.6
        )
        scored.append((word, at, score))

    scored.sort(key=lambda item: (-item[2], item[1]))

    picked: list[tuple[str, int]] = []
    for word, at, _score in scored:
        if len(picked) >= max_words:
            break
        parts = word.split("-")
        overlaps = False
        for p_word, _ in picked:
            if any(x in p_word.split("-") for x in parts):
                overlaps = True
                break
        if overlaps:
            continue
        picked.append((word, at))
    picked.sort(key=lambda item: item[1])

    parts = [w for w, _ in picked]
    while len(parts) > 1 and len("-".join(parts)) > max_len:
        parts.pop()
    slug = "-".join(parts)
    if len(slug) > max_len:
        return slug[:max_len].rstrip("-")
    return slug