"""Logregels zijn reguliere expressies die de syslog-ontvanger op elke binnenkomende regel loslaat, in de event loop
(security review 20/12, HP-17c). Een patroon met geneste herhalingen, zoals (a+)+ of (\\w*\\s?)*, kan op een regel
die iemand daarvoor maakt, exponentieel lang terugzoeken: dan staat de ontvanger stil en vallen er logs weg. Wie het
syslog-poort bereikt, kan zo'n regel sturen.

risky() herkent die vorm (een herhaling binnen een herhaling, of een herhaalde keuze tussen takken die iets
herhalen) op de geparste expressie. Zulke patronen weigert het opslaan, en de ontvanger slaat ze over.
"""

import re

try:  # Python 3.11+
    from re import _constants as C
    from re import _parser as P
except ImportError:  # pragma: no cover
    import sre_constants as C
    import sre_parse as P

_REPEATS = (C.MAX_REPEAT, C.MIN_REPEAT, getattr(C, "POSSESSIVE_REPEAT", None))


def _items(sub):
    for op, av in sub:
        yield op, av


def _has_repeat(sub) -> bool:
    for op, av in _items(sub):
        if op in _REPEATS and av[1] > 1:
            return True
        if _children(op, av) and any(_has_repeat(c) for c in _children(op, av)):
            return True
    return False


def _children(op, av) -> list:
    if op in _REPEATS:
        return [av[2]]
    if op == C.SUBPATTERN:
        return [av[-1]]
    if op == C.BRANCH:
        return list(av[1])
    if op in (C.ASSERT, C.ASSERT_NOT):
        return [av[1]]
    if op == getattr(C, "ATOMIC_GROUP", None):
        return [av]
    return []


def _nested(sub) -> bool:
    for op, av in _items(sub):
        # Een begrensde buitenste herhaling ((\d+\.){3}) blijft klein; alleen een onbegrensde kan ontploffen.
        if op in (C.MAX_REPEAT, C.MIN_REPEAT) and av[1] == C.MAXREPEAT and _has_repeat(av[2]):
            return True
        if any(_nested(c) for c in _children(op, av)):
            return True
    return False


def risky(pattern: str) -> bool:
    try:
        return _nested(P.parse(pattern, re.I))
    except (re.error, RecursionError, TypeError, ValueError, AttributeError):
        return True
