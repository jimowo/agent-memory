"""Strict date matching for supported pilot formats; unsupported references defer to judge."""
import calendar
import re
from datetime import date, datetime, timedelta


def normalize(text):
    s = str(text).lower().strip().strip(".")
    m = re.fullmatch(r"(?:the )?(\w+) before (.+)",s)
    if m:
        unit,anchor = m.groups()
        d = normalize(anchor)
        if not isinstance(d,date):
            return None
        if unit=="week":
            return ("week",d-timedelta(days=d.weekday()+7))
        for i,name in enumerate(calendar.day_name):
            if unit==name.lower():
                return d-timedelta(days=(d.weekday()-i)%7 or 7)
        return None
    for fmt in ("%Y-%m-%d","%d %B %Y","%B %d, %Y","%B %Y","%Y-%m","%Y"):
        try:
            d = datetime.strptime(s,fmt).date()
        except ValueError:
            continue
        if fmt=="%Y":
            return ("year",d.year)
        if "%d" not in fmt:
            return ("month",d.year,d.month)
        return d
    return None


def date_grade(reference,prediction):
    target = normalize(reference)
    if target is None:
        return None
    s = prediction.lower().replace("*","").strip()
    value = normalize(s)
    if value is None:
        # Backward compatibility with verbose first-run answers.
        m = re.fullmatch(r"(last year|next month) \((?:relative to |before )(\d{4}-\d\d-\d\d)(?:, (?:meaning |which is )([^)]*))?\)\.?",s)
        if m:
            anchor = normalize(m[2])
            if not isinstance(anchor,date):
                return 0
            value = ("year",anchor.year-1) if m[1]=="last year" else (
                "month",anchor.year+int(anchor.month==12),anchor.month%12+1)
            if m[3] and normalize(m[3])!=value:
                return 0
        elif isinstance(target,date):
            dates = re.findall(r"\b\d{4}-\d\d-\d\d\b",s)
            if len(dates)==1 and re.fullmatch(r"[a-z ]+ on "+dates[0]+r"\.?",s):
                value = normalize(dates[0])
    return int(value==target)
