"""Logregels zijn reguliere expressies die de syslog-ontvanger op elke binnenkomende regel loslaat, in de event loop
(security review 20/12, HP-17c). Een patroon met geneste herhalingen, zoals (a+)+ of (\\w*\\s?)*, kan op een regel
die iemand daarvoor maakt, exponentieel lang terugzoeken: dan staat de ontvanger stil en vallen er logs weg. Wie het
syslog-poort bereikt, kan zo'n regel sturen.

Hetzelfde gebeurt bij een herhaalde keuze waarvan de takken op dezelfde tekst kunnen passen, zoals (a|aa)+,
(\\w|.)* of (aa?)*, en bij een vaak begrensde herhaling daarvan, zoals (a?){30}.

risky() herkent beide vormen op de geparste expressie. Voor de keuzes binnen een herhaling geldt: aan het volgende
teken moet te zien zijn welke tak het wordt. Dan is er maar één manier om een regel te lezen en valt er niets
terug te zoeken. Dat is strenger dan nodig: een enkel onschuldig patroon wordt ook geweigerd. Zulke patronen weigert
het opslaan, en de ontvanger slaat ze over.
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
    if op == C.GROUPREF_EXISTS:
        return [x for x in av[1:] if x is not None]
    return []


def _nested(sub) -> bool:
    for op, av in _items(sub):
        # Een begrensde buitenste herhaling ((\d+\.){3}) blijft klein; alleen een onbegrensde kan ontploffen.
        if op in (C.MAX_REPEAT, C.MIN_REPEAT) and av[1] == C.MAXREPEAT and _has_repeat(av[2]):
            return True
        if any(_nested(c) for c in _children(op, av)):
            return True
    return False


# Zo vaak mag een keuze die meer kanten op kan herhaald worden: tot hier blijft het aantal manieren klein. Voor een
# onbegrensde herhaling binnenin ((\w+\s?){5}) minder vaak: elke ronde vermenigvuldigt met de lengte van de regel.
MAX_CHOICE = 10
MAX_INNER = 3


class _Chars:
    """Verzamelingen tekens als bits, over een vast stuk Unicode plus alles wat in het patroon zelf staat."""

    def __init__(self, pattern: str, flags: int):
        chars = {chr(c) for c in range(0x180)}
        self.flags = flags & (re.A | re.S | re.M)
        for c in _literals_in(P.parse(pattern, re.I)):
            chars |= {x for x in (c, c.lower(), c.upper()) if len(x) == 1}
        self.chars = sorted(chars)
        self.all = (1 << len(self.chars)) - 1
        self._cache: dict = {}

    def _bits(self, ok) -> int:
        return sum(1 << i for i, c in enumerate(self.chars) if ok(c))

    def _between(self, lo: int, hi: int) -> int:
        # De ontvanger zoekt zonder op hoofdletters te letten.
        return self._bits(lambda c: any(len(x) == 1 and lo <= ord(x) <= hi for x in (c, c.lower(), c.upper())))

    def _category(self, cat) -> int:
        name = str(cat)
        rx = re.compile({"DIGIT": r"\d", "SPACE": r"\s", "WORD": r"\w"}[name.rsplit("_", 1)[-1]], self.flags)
        bits = self._bits(rx.match)
        return self.all & ~bits if "_NOT_" in name else bits

    def of(self, op, av) -> int:
        key = (op, str(av))
        if key not in self._cache:
            self._cache[key] = self._of(op, av)
        return self._cache[key]

    def _of(self, op, av) -> int:
        if op == C.LITERAL:
            return self._between(av, av)
        if op == C.NOT_LITERAL:
            return self.all & ~self._between(av, av)
        if op == C.RANGE:
            return self._between(*av)
        if op == C.CATEGORY:
            return self._category(av)
        if op == C.IN:
            bits = 0
            for o, a in av:
                if o != C.NEGATE:
                    bits |= self.of(o, a)
            return self.all & ~bits if av[0][0] == C.NEGATE else bits
        return self.all  # een punt, een verwijzing naar een groep, of iets wat we niet kennen


def _literals_in(sub):
    for op, av in sub:
        if op in (C.LITERAL, C.NOT_LITERAL):
            yield chr(av)
        elif op == C.IN:
            for o, a in av:
                if o == C.LITERAL:
                    yield chr(a)
                elif o == C.RANGE:
                    yield from map(chr, a)
        else:
            for c in _children(op, av):
                yield from _literals_in(c)


def _starts(sub, after: int, cs: _Chars) -> int:
    """Met welke tekens dit stuk kan beginnen; after: waarmee het vervolg kan beginnen als dit stuk leeg kan zijn."""
    for op, av in reversed(list(sub)):
        if op in (C.AT, C.ASSERT, C.ASSERT_NOT):
            continue
        if op in _REPEATS:
            after = _starts(av[2], after, cs) | (after if av[0] == 0 else 0)
        elif op == C.BRANCH:
            after = _any_of(_starts(b, after, cs) for b in av[1])
        elif op == C.SUBPATTERN or op == getattr(C, "ATOMIC_GROUP", None):
            after = _starts(_children(op, av)[0], after, cs)
        else:
            after = cs.of(op, av)
    return after


def _any_of(sets) -> int:
    out = 0
    for s in sets:
        out |= s
    return out


def _ambiguous(sub, after: int, times: int, cs: _Chars) -> bool:
    """Is er een keuze die times keer herhaald wordt en waarbij het volgende teken niet beslist?"""
    for op, av in reversed(list(sub)):
        if op in _REPEATS:
            lo, hi, body = av
            begin = _starts(body, 0, cs)
            if lo != hi and times > (MAX_INNER if hi == C.MAXREPEAT else MAX_CHOICE) and begin & after:
                return True
            inner = times * int(hi)
            # Na een ronde volgt de volgende ronde. Wat na de herhaling komt, telt mee als die zelf herhaald wordt:
            # één keer eruit stappen is hoogstens één keuze per ronde.
            if hi and _ambiguous(body, begin | (after if times > 1 else 0), inner, cs):
                return True
        elif op == C.BRANCH:
            seen = 0
            for b in av[1]:
                start = _starts(b, after, cs)
                if times > MAX_CHOICE and seen & start:
                    return True
                seen |= start
            if any(_ambiguous(b, after, times, cs) for b in av[1]):
                return True
        elif op in (C.ASSERT, C.ASSERT_NOT):
            # Vooruitkijken staat los van de rest: eigen telling.
            if _ambiguous(av[1], 0, 1, cs):
                return True
        elif any(_ambiguous(c, after, times, cs) for c in _children(op, av)):
            return True
        after = _starts([(op, av)], after, cs)
    return False


def risky(pattern: str) -> bool:
    try:
        parsed = P.parse(pattern, re.I)
        return _nested(parsed) or _ambiguous(parsed, 0, 1, _Chars(pattern, parsed.state.flags))
    except (re.error, RecursionError, TypeError, ValueError, AttributeError, KeyError, OverflowError):
        return True
