import re
import calendar
from datetime import date, timedelta

pattern = re.compile(r"\b(?:yesterday|today|tomorrow|(?:last|next) (?:week|month|year|monday|tuesday|wednesday|thursday|friday|saturday|sunday))\b",re.I)


def candidates(evidence):
    out = {}
    for ref,doc in evidence.items():
        d = date.fromisoformat(doc["date"])
        for match in pattern.finditer(doc["text"]):
            phrase = match.group().lower()
            unit = phrase.split()[-1]
            n = -1 if phrase.startswith("last") else 1
            precision = "day"
            if unit=="week":
                precision = unit
                result = ("the week before " if n<0 else "the week after ")+str(d)
            elif unit=="month":
                precision = unit
                y,m = divmod(d.year*12+d.month-1+n,12)
                result = f"{y}-{m+1:02d}"
            elif unit=="year":
                precision = unit
                result = str(d.year+n)
            else:
                offset = {"today":0,"yesterday":-1,"tomorrow":1}.get(unit)
                if offset is None:
                    wd = [x.lower() for x in calendar.day_name].index(unit)
                    offset = n*((n*(wd-d.weekday()))%7 or 7)
                result = str(d+timedelta(days=offset))
            out[f"T{len(out)+1}"] = dict(ref=ref,phrase=phrase,anchor=str(d),
                                       precision=precision,value=result)
    return out
