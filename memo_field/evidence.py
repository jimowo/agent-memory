"""Local, label-free heuristics describing question, retrieval evidence and answer.

Only standard-library code and character-level rules. The function never reads
labels, question categories, identifiers, gold answers or reference replies:
it accepts a question string, an ordered list of retrieved sources and an
optional draft answer, and returns fixed numeric columns. No source or answer
text is returned.

Feature groups
--------------
``q_``
    Question-only cues. These depend on ``question`` alone and never on the
    retrieved sources or the draft answer.
``e_``
    Initial-retrieval evidence quality given the question and ``sources``.
    Passing an ``answer`` never changes these columns.
``a_``
    Answer-conditioned columns, present only when ``answer`` is not ``None``.

Definitions (heuristics, not learned)
------------------------------------
* Tokens are Unicode casefolded Latin/digit runs plus per-character and
  adjacent-bigram CJK units. Content terms drop a small English/Chinese
  stopword list; a term "covers" a text when it appears as a token.
* ``e_coverage*`` is the fraction of question content terms found in any
  source, only the top source, or the top three sources. ``e_rank_concentration``
  is the share of all question-term hits located in the rank-1 source.
  ``e_rank_entropy`` is the normalised entropy of hit counts across ranks.
  ``e_rank_weighted_coverage`` averages per-source coverage with 0.5**rank
  weights.
* ``e_session_*`` counts distinct non-empty session ids, their dispersion over
  sources, the largest session share and normalised session entropy.
* ``e_duplicate_rate`` is one minus the ratio of distinct normalised non-empty
  source texts to non-empty texts. ``e_similarity_mean`` is the mean pairwise
  Jaccard similarity of token sets among at most the first ten sources.
* Entities are heuristic: capitalised Latin words (excluding common question
  and function words), all-caps acronyms and quoted strings. Chinese or other
  unmarked proper nouns are not detected. ``e_entity_*`` is the fraction of
  question entities present in any source or the top source; it is zero when
  the question has no detected entity.
* Time cues are regex matches for years, dates, month/weekday names and
  relative expressions in English or Chinese. Numbers are digit runs with
  commas/decimal points normalised. ``q_time_*`` and ``q_number_*`` describe
  the question constraint; ``e_time_coverage`` and ``e_number_coverage``
  measure whether those literal cues appear in the sources. ``e_date_*``
  parses source session dates formatted as ``YYYY-MM-DD``; invalid or missing
  dates lower ``e_date_valid_rate``.
* Conflict cues are lexical only: both negated and non-negated sources
  (``e_conflict_negation``), at least two distinct numbers or dates among the
  top three sources (``e_conflict_number`` / ``e_conflict_date``), and counts
  of contrast markers (``e_conflict_*``). Natural differences between session
  dates are therefore reported as "conflict" cues; this is an ambiguity flag,
  not proof of contradiction.
* Answer support is the fraction of answer content terms found in the union of
  source tokens (``a_support``), in the top source (``a_support_top1``), or in
  the best single source (``a_support_max``). ``a_missing`` is its complement;
  ``a_unsupported_terms`` counts answer terms absent from all sources.
  ``a_entity_support`` and ``a_number_support`` mirror the question-side
  detectors. ``a_support_gain`` subtracts initial evidence coverage from answer
  support and may be negative. ``a_negation_mismatch`` flags disagreement between the answer's
  negation cue and the sources' overall negation cue.
* Refusal is phrase matching for common English and Chinese "cannot answer /
  no information" expressions. ``a_empty`` marks an empty draft;
  ``a_refusal_or_empty`` combines both. Hedging and refusal lists are small
  and literal, so paraphrases and sarcasm are missed.

Limitations
-----------
All columns are noisy lexical approximations without semantics, coreference,
or verified knowledge. They are intended as auxiliary features for offline
analysis of local, already-sanitised inputs. Scores are rounded to six
decimals and are always finite floats in ``[0, 1]`` for rates; count columns
are non-negative floats. Empty questions, empty source lists, non-dict
entries, missing fields, malformed dates and multilingual text are tolerated.
"""

import math
import re
from datetime import date
from itertools import pairwise

_CJK_RANGES = (
    (0x3040, 0x30FF),
    (0x3400, 0x4DBF),
    (0x4E00, 0x9FFF),
    (0xAC00, 0xD7AF),
)

_RUN = re.compile(r"[^\W_]+", re.UNICODE)
_NUMBER = re.compile(r"\d+(?:[.,]\d+)?")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

_WH = re.compile(
    r"\b(?:what|who|whom|whose|which|when|where|why|how)\b|什么|谁|哪|何时|为什么|怎么|多少|几",
    re.IGNORECASE,
)
_NEG = re.compile(
    r"\b(?:not|no|never|none|nobody|nothing|nowhere|neither|nor|cannot|can't|won't|"
    r"don't|doesn't|didn't|isn't|aren't|wasn't|weren't|hasn't|haven't|hadn't|"
    r"shouldn't|wouldn't|couldn't|without|unable)\b|"
    r"没有|不是|不会|不能|从未|并未|无法|并非|不确定|不知道|不在|不再|未曾|尚未|未|没|无",
    re.IGNORECASE,
)
_CONTRAST = re.compile(
    r"\b(?:however|but|although|though|yet|whereas|instead|actually|contradict\w*|"
    r"conflict\w*|contrary|on the other hand|in fact|despite|nonetheless|nevertheless)\b|"
    r"但是|但|可是|不过|然而|其实|相反|矛盾|事实上|尽管|虽然",
    re.IGNORECASE,
)
_HEDGE = re.compile(
    r"\b(?:maybe|perhaps|probably|possibly|likely|presumably|apparently|seems?|appears?|"
    r"might|may|i think|i believe|i guess|not sure)\b|可能|也许|大概|或许|似乎|好像|应该",
    re.IGNORECASE,
)

_REFUSAL_PHRASES = (
    "i don't know",
    "i do not know",
    "don't know",
    "do not know",
    "cannot determine",
    "can't determine",
    "cannot answer",
    "can't answer",
    "cannot tell",
    "can't tell",
    "unable to determine",
    "unable to answer",
    "not enough information",
    "insufficient information",
    "insufficient evidence",
    "no information",
    "no record",
    "no answer",
    "not mentioned",
    "doesn't mention",
    "does not mention",
    "not specified",
    "not provided",
    "unknown",
    "unclear",
    "unanswerable",
    "不知道",
    "不确定",
    "无法确定",
    "无法回答",
    "无法得知",
    "没有提到",
    "未提及",
    "没有相关信息",
    "信息不足",
    "没有足够",
    "不清楚",
    "查不到",
)

_TIME_PATTERNS = (
    re.compile(r"\b(?:1[89]|20)\d{2}\b"),
    re.compile(r"\b\d{4}-\d{1,2}-\d{1,2}\b"),
    re.compile(r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b"),
    re.compile(
        r"\b(?:january|february|march|april|may|june|july|august|september|"
        r"october|november|december)\b"
    ),
    re.compile(r"\b(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b"),
    re.compile(
        r"\b(?:yesterday|today|tomorrow|last\s+(?:week|month|year|night)|"
        r"next\s+(?:week|month|year)|before|after|earlier|later|since|ago)\b"
    ),
    re.compile(r"\b\d+\s*(?:days?|weeks?|months?|years?|hours?|minutes?)\b"),
    re.compile(
        r"昨天|今天|明天|前天|后天|上周|下周|上个月|下个月|去年|今年|明年|"
        r"之前|之后|以前|以后|多久|哪年|哪一天|什么时候|几号|几点|小时|分钟|天前|周前|月前|年前"
    ),
)

_STOP_WORDS = """a an and are as at be been being but by can could did do does doing for from
    had has have having he her here hers him his how i if in into is it its just
    me more most my no nor not of off on once only or other our ours out over own
    same she should so some such than that the their theirs them then there these
    they this those through to too under until up very was we were what when where
    which while who whom whose why will with would you your yours
    的 了 吗 呢 啊 吧 是 在 和 与 及 或 就 都 也 很 我 你 他 她 它 我们 你们 他们
    这 那 这个 那个 一个 什么 怎么 为什么 哪些 哪个 是否"""
_STOP = frozenset(_STOP_WORDS.split())

_ENTITY_STOP_WORDS = """a an and are as at be but by can could did do does for from had has have he
    her his how i if in into is it its me my no not of on or our she should so
    that the their them then there these they this those to was we were what when
    where which who whom whose why will with would you your the"""
_ENTITY_STOP = frozenset(_ENTITY_STOP_WORDS.split())


def _is_cjk(ch):
    code = ord(ch)
    return any(lo <= code <= hi for lo, hi in _CJK_RANGES)


def _tokens(text):
    """Casefolded Latin/digit tokens plus CJK unigrams and bigrams."""
    out = []
    for match in _RUN.finditer(text.casefold()):
        run = match.group(0)
        word = []
        cjk = []
        for ch in run + "\0":
            if ch != "\0" and _is_cjk(ch):
                if word:
                    out.append("".join(word))
                    word = []
                cjk.append(ch)
            else:
                if cjk:
                    out.extend(cjk)
                    out.extend("".join(cjk[i : i + 2]) for i in range(len(cjk) - 1))
                    cjk = []
                if ch != "\0":
                    word.append(ch)
        if word:
            out.append("".join(word))
    return out


def _content(tokens):
    kept = []
    for token in tokens:
        if token in _STOP:
            continue
        if len(token) == 1 and token.isascii() and token.isalpha():
            continue
        kept.append(token)
    return kept


def _ratio(num, den):
    return num / den if den else 0.0


def _round(value):
    value = float(value)
    if not math.isfinite(value):
        return 0.0
    return round(value, 6)


def _norm_numbers(text):
    out = set()
    for raw in _NUMBER.findall(text):
        value = raw.replace(",", "")
        if "." in value:
            value = value.rstrip("0").rstrip(".")
        value = value.lstrip("0") or "0"
        out.add(value)
    return out


def _times(cf):
    found = set()
    for pattern in _TIME_PATTERNS:
        for match in pattern.findall(cf):
            item = " ".join(str(match).split())
            if item:
                found.add(item)
    return found


def _contains(text_cf, phrase):
    phrase = phrase.casefold()
    if not phrase:
        return False
    if phrase.isascii() and phrase[0].isalnum() and phrase[-1].isalnum():
        pattern = r"(?<![0-9a-z])" + re.escape(phrase) + r"(?![0-9a-z])"
        return re.search(pattern, text_cf) is not None
    return phrase in text_cf


def _entities(text):
    found = set()
    for match in re.findall(r"(?<![\w'])[A-Z][A-Za-z0-9'-]+", text):
        low = match.casefold()
        if low not in _ENTITY_STOP and len(low) > 1:
            found.add(low)
    for match in re.findall(
        r'"([^"\n]{1,60})"|“([^”\n]{1,60})”|「([^」\n]{1,60})」', text
    ):
        for part in match:
            if part.strip():
                found.add(part.strip().casefold())
    return found


def _has_negation(cf):
    return _NEG.search(cf) is not None


def _is_refusal(cf):
    cf = cf.replace("’", "'").replace("‘", "'")
    return any(phrase in cf for phrase in _REFUSAL_PHRASES)


def _parse_date(value):
    value = value.strip() if isinstance(value, str) else ""
    if not _DATE.match(value):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _normalise_text(text):
    return " ".join(text.casefold().split())


def _jaccard(left, right):
    if not left and not right:
        return 0.0
    union = left | right
    return len(left & right) / len(union) if union else 0.0


def source_fields(item: dict) -> tuple:
    """Read a standalone evidence item or a Field.recall hit in retrieval order."""
    return (
        item.get("text", item.get("body")),
        item.get("session", ""),
        item.get("date", item.get("reference_date", item.get("reference") or "")),
    )


def evidence_features(
    question: str, sources: list[dict], answer: str | None = None
) -> dict[str, float]:
    """Measure ordered {text, session, date} items or Field.recall hits.

    Omit the draft to receive only question and evidence features. Provide
    an empty string to count an empty answer. No input object is mutated.
    """
    q_text = question if isinstance(question, str) else ""
    q_tokens = _tokens(q_text)
    q_content = _content(q_tokens)
    q_terms = set(q_content)
    q_cf = q_text.casefold()
    q_entities = _entities(q_text)
    q_times = _times(q_cf)
    q_numbers = _norm_numbers(q_text)

    out = {
        "q_empty": _round(1.0 if not q_tokens else 0.0),
        "q_token_count": _round(len(q_content)),
        "q_question_mark": _round(1.0 if ("?" in q_text or "？" in q_text) else 0.0),
        "q_wh_cue": _round(1.0 if _WH.search(q_cf) else 0.0),
        "q_entity_count": _round(len(q_entities)),
        "q_has_entity": _round(1.0 if q_entities else 0.0),
        "q_time_count": _round(len(q_times)),
        "q_has_time": _round(1.0 if q_times else 0.0),
        "q_number_count": _round(len(q_numbers)),
        "q_has_number": _round(1.0 if q_numbers else 0.0),
        "q_negation": _round(1.0 if _has_negation(q_cf) else 0.0),
    }

    parsed = []
    if isinstance(sources, list):
        for item in sources:
            if not isinstance(item, dict):
                continue
            text, session, stamp = source_fields(item)
            parsed.append(
                (
                    text if isinstance(text, str) else "",
                    session if isinstance(session, str) else "",
                    stamp if isinstance(stamp, str) else "",
                )
            )

    count = len(parsed)
    texts = [p[0] for p in parsed]
    cfs = [t.casefold() for t in texts]
    token_sets = [set(_tokens(t)) for t in texts]
    union_tokens = set()
    for tokens in token_sets:
        union_tokens.update(tokens)

    top1_tokens = token_sets[0] if token_sets else set()
    top3_tokens = set()
    for tokens in token_sets[:3]:
        top3_tokens.update(tokens)

    overlaps = [len(q_terms & tokens) for tokens in token_sets]
    total_overlap = sum(overlaps)
    q_den = len(q_terms)
    coverage_any = _ratio(len(q_terms & union_tokens), q_den)
    coverage_top1 = _ratio(len(q_terms & top1_tokens), q_den)
    coverage_top3 = _ratio(len(q_terms & top3_tokens), q_den)
    missing_terms = _ratio(len(q_terms - union_tokens), q_den)

    if total_overlap > 0:
        rank_concentration = overlaps[0] / total_overlap
    else:
        rank_concentration = 0.0

    if total_overlap > 0 and count > 1:
        entropy = 0.0
        for hits in overlaps:
            if hits:
                p = hits / total_overlap
                entropy -= p * math.log(p)
        rank_entropy = max(0.0, min(1.0, entropy / math.log(count)))
    else:
        rank_entropy = 0.0

    if count:
        weights = [0.5**i for i in range(count)]
        weighted = sum(
            w * _ratio(hits, q_den) for w, hits in zip(weights, overlaps, strict=True)
        )
        rank_weighted = weighted / sum(weights)
    else:
        rank_weighted = 0.0

    sessions = [p[1].strip() for p in parsed if p[1].strip()]
    session_count = len(set(sessions))
    if count:
        session_dispersion = session_count / count
        top_session_share = (
            max(sessions.count(s) for s in set(sessions)) / count if sessions else 0.0
        )
    else:
        session_dispersion = 0.0
        top_session_share = 0.0

    if session_count > 1 and sessions:
        entropy = 0.0
        for session in set(sessions):
            p = sessions.count(session) / len(sessions)
            entropy -= p * math.log(p)
        session_entropy = max(0.0, min(1.0, entropy / math.log(session_count)))
    else:
        session_entropy = 0.0

    normalised = [_normalise_text(t) for t in texts]
    nonempty = [t for t in normalised if t]
    duplicate_rate = 1.0 - len(set(nonempty)) / len(nonempty) if nonempty else 0.0

    sim_sets = [token_sets[i] for i in range(min(count, 10)) if token_sets[i]]
    pairs = 0
    sim_total = 0.0
    for i in range(len(sim_sets)):
        for j in range(i + 1, len(sim_sets)):
            sim_total += _jaccard(sim_sets[i], sim_sets[j])
            pairs += 1
    similarity_mean = sim_total / pairs if pairs else 0.0

    if q_entities:
        present = sum(1 for ent in q_entities if any(_contains(cf, ent) for cf in cfs))
        present_top1 = sum(1 for ent in q_entities if cfs and _contains(cfs[0], ent))
        entity_coverage = present / len(q_entities)
        entity_top1 = present_top1 / len(q_entities)
        entity_missing = 1.0 - entity_coverage
    else:
        entity_coverage = entity_top1 = entity_missing = 0.0

    if q_times:
        time_coverage = sum(
            1 for expr in q_times if any(_contains(cf, expr) for cf in cfs)
        ) / len(q_times)
    else:
        time_coverage = 0.0

    evidence_numbers = set()
    for text in texts:
        evidence_numbers.update(_norm_numbers(text))
    if q_numbers:
        number_coverage = len(q_numbers & evidence_numbers) / len(q_numbers)
    else:
        number_coverage = 0.0

    dates = [_parse_date(p[2]) for p in parsed]
    valid_dates = [d for d in dates if d is not None]
    date_valid_rate = _ratio(len(valid_dates), count)
    if len(valid_dates) >= 2:
        date_span_days = float(min((max(valid_dates) - min(valid_dates)).days, 36500))
    else:
        date_span_days = 0.0
    comparisons = [earlier >= later for earlier, later in pairwise(valid_dates)]
    date_monotonic = sum(comparisons) / len(comparisons) if comparisons else 0.0
    top3_dates = {d for d in dates[:3] if d is not None}
    conflict_date = 1.0 if len(top3_dates) >= 2 else 0.0

    polarities = [_has_negation(cf) for cf in cfs]
    conflict_negation = 1.0 if any(polarities) and not all(polarities) else 0.0
    top3_numbers = set()
    for text in texts[:3]:
        top3_numbers.update(_norm_numbers(text))
    conflict_number = 1.0 if len(top3_numbers) >= 2 else 0.0
    contrast_count = sum(len(_CONTRAST.findall(cf)) for cf in cfs)
    conflict_cue = 1.0 if contrast_count > 0 else 0.0
    conflict_any = (
        1.0
        if any((conflict_negation, conflict_number, conflict_date, conflict_cue))
        else 0.0
    )

    out.update(
        {
            "e_source_count": _round(count),
            "e_empty": _round(1.0 if not any(cf.strip() for cf in cfs) else 0.0),
            "e_coverage": _round(coverage_any),
            "e_coverage_top1": _round(coverage_top1),
            "e_coverage_top3": _round(coverage_top3),
            "e_missing_terms": _round(missing_terms),
            "e_rank_concentration": _round(rank_concentration),
            "e_rank_entropy": _round(rank_entropy),
            "e_rank_weighted_coverage": _round(rank_weighted),
            "e_session_count": _round(session_count),
            "e_session_dispersion": _round(max(0.0, min(1.0, session_dispersion))),
            "e_session_entropy": _round(session_entropy),
            "e_top_session_share": _round(max(0.0, min(1.0, top_session_share))),
            "e_duplicate_rate": _round(max(0.0, min(1.0, duplicate_rate))),
            "e_similarity_mean": _round(max(0.0, min(1.0, similarity_mean))),
            "e_entity_coverage": _round(entity_coverage),
            "e_entity_top1": _round(entity_top1),
            "e_entity_missing": _round(entity_missing),
            "e_time_coverage": _round(time_coverage),
            "e_number_coverage": _round(number_coverage),
            "e_date_valid_rate": _round(date_valid_rate),
            "e_date_span_days": _round(date_span_days),
            "e_date_monotonic": _round(date_monotonic),
            "e_conflict_negation": _round(conflict_negation),
            "e_conflict_number": _round(conflict_number),
            "e_conflict_date": _round(conflict_date),
            "e_conflict_cue_count": _round(contrast_count),
            "e_conflict_cue": _round(conflict_cue),
            "e_conflict_any": _round(conflict_any),
        }
    )

    if answer is None:
        return out

    a_text = answer if isinstance(answer, str) else ""
    a_tokens = _tokens(a_text)
    a_content = _content(a_tokens)
    a_terms = set(a_content)
    a_cf = a_text.casefold()
    a_entities = _entities(a_text)
    a_numbers = _norm_numbers(a_text)

    empty = not a_text.strip()
    refusal = _is_refusal(a_cf)

    a_den = len(a_terms)
    support = _ratio(len(a_terms & union_tokens), a_den)
    support_top1 = _ratio(len(a_terms & top1_tokens), a_den) if count else 0.0
    support_max = (
        max(_ratio(len(a_terms & tokens), a_den) for tokens in token_sets)
        if count and a_den
        else 0.0
    )

    if a_entities:
        entity_support = sum(
            1 for ent in a_entities if any(_contains(cf, ent) for cf in cfs)
        ) / len(a_entities)
    else:
        entity_support = 0.0

    if a_numbers:
        number_support = len(a_numbers & evidence_numbers) / len(a_numbers)
    else:
        number_support = 0.0

    answer_negation = _has_negation(a_cf)
    evidence_negation = any(polarities)
    negation_mismatch = 1.0 if count and answer_negation != evidence_negation else 0.0

    max_similarity = (
        max(_jaccard(set(a_tokens), tokens) for tokens in token_sets)
        if count and a_tokens
        else 0.0
    )

    out.update(
        {
            "a_empty": _round(1.0 if empty else 0.0),
            "a_nonempty": _round(0.0 if empty else 1.0),
            "a_token_count": _round(len(a_content)),
            "a_is_refusal": _round(1.0 if refusal else 0.0),
            "a_refusal_or_empty": _round(1.0 if (refusal or empty) else 0.0),
            "a_hedging": _round(1.0 if _HEDGE.search(a_cf) else 0.0),
            "a_question_overlap": _round(_ratio(len(a_terms & q_terms), len(q_terms))),
            "a_support": _round(support),
            "a_support_top1": _round(support_top1),
            "a_support_max": _round(support_max),
            "a_missing": _round(1.0 - support if a_den else 1.0),
            "a_unsupported_terms": _round(len(a_terms - union_tokens)),
            "a_entity_support": _round(entity_support),
            "a_number_support": _round(number_support),
            "a_negation_mismatch": _round(negation_mismatch),
            "a_max_similarity": _round(max(0.0, min(1.0, max_similarity))),
            "a_support_gain": _round(support - coverage_any),
        }
    )
    return out
