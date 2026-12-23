"""Local extractive baseline. Input is restricted to the question and retrieved hits."""
import re
from collections import Counter
from datetime import date
from .retrieval import STOP


def words(text):
    return re.findall(r"\w+",str(text).casefold())


def answer(question, hits):
    keywords = set(words(question)) - STOP
    best = (-1,"")
    for rank,h in enumerate(hits[:5],1):
        body = h["body"].split(": ",1)[-1]
        for sentence in re.split(r"(?<=[.!?])\s+",body):
            if not sentence or sentence.endswith("?"):
                continue
            overlap = len(keywords.intersection(words(sentence)))
            score = (1+overlap)/(2+rank)
            prediction = sentence
            if question.lower().startswith("when") and h.get("event_date"):
                d = date.fromisoformat(h["event_date"])
                prediction = f"{d.day} {d:%B %Y}"
                score *= 2
            if score>best[0]:
                best = (score,prediction)
    return best[1]


def token_f1(prediction, target):
    a,b = Counter(words(prediction)),Counter(words(target))
    return 2*sum((a & b).values())/max(1,sum(a.values())+sum(b.values()))
