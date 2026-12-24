"""Reading of a tool call whose whole input is one JavaScript script, for the
hooks that look for an act in one.

The script is read, never run: which calls it makes on the tool's object, and
what each argument says as far as the script's own text tells it. A string, a
template, a sum of them, a constant one of them initialises and the variable
of a loop over a written-out array are resolved; whatever else stands in a
value becomes HOLE, whose `$` is what the shell readers already take for words
they cannot read. A call named inside a string, a comment or a regular
expression is text, not a call.

Known limits, each read as no call or as a HOLE: the tool's object under
another name, a call by a computed name, a call whose arguments a function
around it takes, a constant declared twice or assigned again, or whose name a
parameter shares, and a loop over anything but a written-out array.
"""
import re
from collections import Counter, namedtuple

HOLE = "$_"
FILL = "'"
LONGEST = 20000
MOST = 32
OPEN, CLOSED = "([{", ")]}"
IDENT = re.compile(r"[A-Za-z_$][\w$]*")
REFERENCE = re.compile(r"(?<![\w$.])(?<!\.\s)[A-Za-z_$][\w$]*(?!\s*:)(?![\w$])")
BEFORE_REGEX = re.compile(r"(?:^|[(,=:\[!&|?{};+\-*%<>~^\n]|\b(?:return|typeof|case|in|of|await))\s*$")
ESCAPE = re.compile(r"\\(?:u\{([0-9a-fA-F]+)\}|u([0-9a-fA-F]{4})|x([0-9a-fA-F]{2})|(\r\n|[\s\S]))")
PLAIN = {"n": "\n", "r": "\r", "t": "\t", "b": "\b", "f": "\f", "v": "\v", "0": "\0", "\n": "", "\r\n": ""}
DECLARED = re.compile(r"\b(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=(?![=>])")
ALSO = re.compile(r",\s*([A-Za-z_$][\w$]*)\s*=(?![=>])")
LOOP = re.compile(r"\bfor\s*(?:await\s*)?\(\s*(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s+of\b")
PARAMETER = re.compile(r"(?<![\w$])([A-Za-z_$][\w$]*)\s*=>")
BLOCK = re.compile(r"\s*\{")
KEYWORD = re.compile(r"(?<![\w$.])(?:if|while|for|switch|with)\s*$")
BINDS = re.compile(r"\bfor\s*(?:await\s*)?\(\s*(?:(?:const|let|var)\s+)?([^;()\s][^;()]{0,200}?)\s+(?:of|in)\b")
ASSIGNS = re.compile(r"\s*=(?!=)")
USED = re.compile(r"(?<![\w$.])[A-Za-z_$][\w$]*")
ASSIGNED = re.compile(r"(?<![\w$.])([A-Za-z_$][\w$]*)\s*(?:[+\-*/%&|^?]{0,3}=(?![=>])|\+\+|--)")
ADDED = re.compile(r"(?<![\w$.])([A-Za-z_$][\w$]*)"
                   r"(?=\s*(?:\.\s*(?:push|unshift|splice|length\s*=(?!=))|\[[^\[\]]*\]\s*=(?!=)))")
MEMBER = re.compile(r"\s*\.\s*([A-Za-z_$][\w$]*)(?!\s*\()")
NOTHING = ("undefined", "null")
GOES_ON = re.compile(r"[=+\-*/%&|^?:,.<>(\[{!~]\s*$|\b(?:await|new|typeof|in|of)\s*$")
CARRIED = re.compile(r"\s*[=+\-*/%&|^?:,.<>)\]}]")

Call = namedtuple("Call", "verb at end fields open")


class Unreadable(Exception):
    """The script's strings or brackets do not pair: it is not read at all."""


def unescaped(text):
    def one(m):
        code = m.group(1) or m.group(2) or m.group(3)
        if code:
            return chr(min(int(code, 16), 0x10FFFF))
        return PLAIN.get(m.group(4), m.group(4))
    return ESCAPE.sub(one, text)


class Script:
    def __init__(self, text):
        self.text = text
        self.literals = {}  # start -> (end, parts): a str, or the (start, end) of a template's code
        mask = list(text)
        self._scan(0, len(text), mask, None)
        self.mask = "".join(mask)
        self.code = "\n".join([self.mask] + [part[2] for _, parts in self.literals.values() for part in parts
                                             if not isinstance(part, str)])
        self.uses, self.assigned = Counter(USED.findall(self.code)), Counter(ASSIGNED.findall(self.code))
        self.added = set(ADDED.findall(self.code))
        self.pairs = self._paired()
        self.known, self.fixed = {}, {}
        self.taken = self._taken()
        self.declared = {}
        for m in DECLARED.finditer(self.mask):
            while m:
                end = self._statement_end(m.end())
                self.declared.setdefault(m.group(1), []).append((m.end(), end))
                m = ALSO.match(self.mask, end)
        self.loops = [loop for loop in map(self._loop, LOOP.finditer(self.mask)) if loop]

    def _scan(self, i, end, mask, closer):
        """Blank the comments from `i`, and overwrite each string and regular
        expression with FILL, keeping the strings' text; a template's code is
        scanned in its turn, up to the brace that closes it."""
        text, depth = self.text, 0
        while i < end:
            c, fill = text[i], FILL
            if closer and c == "}" and not depth:
                return i
            depth += (c == "{") - (c == "}")
            if c in "'\"":
                stop = self._string_end(i, c)
                self.literals[i] = (stop, [unescaped(text[i + 1:stop - 1])])
            elif c == "`":
                stop = self._template(i, end, mask)
            elif text.startswith("//", i):
                stop, fill = text.find("\n", i), " "
                stop = end if stop < 0 else stop
            elif text.startswith("/*", i):
                stop, fill = text.find("*/", i + 2) + 2, " "
                if stop < 2:
                    raise Unreadable
            elif c == "/" and BEFORE_REGEX.search("".join(mask[max(0, i - 40):i])):
                stop = self._regex_end(i)
            else:
                i += 1
                continue
            mask[i:stop] = fill * (stop - i)
            i = stop
        return i

    def _string_end(self, i, quote):
        j = i + 1
        while j < len(self.text) and self.text[j] != "\n":
            if self.text[j] == quote:
                return j + 1
            j += 2 if self.text[j] == "\\" else 1
        raise Unreadable

    def _regex_end(self, i):
        j, inside = i + 1, False
        while j < len(self.text) and self.text[j] != "\n":
            c = self.text[j]
            if c == "/" and not inside:
                return j + 1
            inside = c == "[" or inside and c != "]"
            j += 2 if c == "\\" else 1
        raise Unreadable

    def _template(self, start, end, mask):
        text, parts, i = self.text, [], start + 1
        since = i
        while i < end:
            if text[i] == "`":
                parts.append(unescaped(text[since:i]))
                self.literals[start] = (i + 1, parts)
                return i + 1
            if text.startswith("${", i):
                parts.append(unescaped(text[since:i]))
                stop = self._scan(i + 2, end, mask, "}")
                parts.append((i + 2, stop, "".join(mask[i + 2:stop])))
                i = since = stop + 1
            else:
                i += 2 if text[i] == "\\" else 1
        raise Unreadable

    def _paired(self):
        pairs, held = {}, []
        for i, c in enumerate(self.mask):
            if c in OPEN:
                held.append((c, i))
            elif c in CLOSED:
                if not held or OPEN.index(held[-1][0]) != CLOSED.index(c):
                    raise Unreadable
                pairs[held.pop()[1]] = i
        if held:
            raise Unreadable
        return pairs

    def _taken(self):
        """The names a function's parameters, a loop or a destructuring bind: a
        constant that shares one is read nowhere, since which of the two a use
        means would take the scopes to tell."""
        spans = [m.span(1) for pattern in (PARAMETER, BINDS) for m in pattern.finditer(self.mask)]
        for opened, closed in self.pairs.items():
            before = self.mask[max(0, opened - 40):opened]
            after = ASSIGNS.match(self.mask, closed + 1)
            if self.mask[opened] == "(":
                binds = after and self.mask.startswith(">", after.end()) \
                    or BLOCK.match(self.mask, closed + 1) and not KEYWORD.search(before)
            else:
                binds = after and not self.mask.startswith(">", after.end()) and not re.search(r"[\w$)\]]$", before)
            if binds:
                spans.append((opened, closed))
        return {name for span in spans for name in IDENT.findall(self.mask, *span)}

    def _statement_end(self, i):
        """The end of the expression that begins at `i`: a comma, a semicolon or
        a closing bracket of its own level, or a line's end neither side of
        which carries it on."""
        while i < len(self.mask):
            c = self.mask[i]
            if c in OPEN:
                i = self.pairs[i]
            elif c in ",;" or c in CLOSED:
                return i
            elif c == "\n" and not GOES_ON.search(self.mask, max(0, i - 200), i) and not CARRIED.match(self.mask, i):
                return i
            i += 1
        return i

    def _loop(self, m):
        opened = self.mask.find("(", m.start())
        closed = self.pairs[opened]
        values = self._array(m.end(), closed)
        if values is None:
            return None
        body = re.compile(r"\s*").match(self.mask, closed + 1).end()
        end = self.pairs[body] if self.mask[body:body + 1] == "{" else self._statement_end(body)
        return m.group(1), values, closed, end

    def _span(self, start, end):
        """`start` to `end` with the blanks and comments around the expression
        dropped."""
        while start < end and self.mask[start].isspace():
            start += 1
        while end > start and self.mask[end - 1].isspace():
            end -= 1
        return start, end

    def _array(self, start, end):
        start, end = self._span(start, end)
        name = IDENT.fullmatch(self.mask, start, end)
        if name:
            held = self.constant(name.group())
            if held is None or name.group() in self.added:
                return None
            start, end = self._span(*held)
        if self.mask[start:start + 1] != "[" or self.pairs.get(start) != end - 1:
            return None
        return [self.value(a, b, {}) for a, b in self._split(start + 1, end - 1, ",")]

    def _split(self, start, end, mark):
        parts, since, i = [], start, start
        while i < end:
            if self.mask[i] in OPEN:
                i = self.pairs[i]
            elif self.mask[i] == mark:
                parts.append((since, i))
                since = i + 1
            i += 1
        parts.append((since, end))
        return [(a, b) for a, b in (self._span(*p) for p in parts) if a < b]

    def constant(self, name):
        """Where the one expression a name stands for is, None where it is
        declared nowhere or more than once, or assigned again."""
        if name not in self.fixed:
            self.fixed[name] = self._constant(name)
        return self.fixed[name]

    def _constant(self, name):
        held = self.declared.get(name, ())
        if len(held) != 1 or name in self.taken:
            return None
        return held[0] if self.assigned[name] == 1 else None

    def value(self, start, end, bound, depth=0):
        """The text the expression at `start`..`end` gives, HOLE for what the
        script does not say."""
        start, end = self._span(start, end)
        if start >= end or depth > 20:
            return HOLE
        terms = self._split(start, end, "+")
        if len(terms) > 1:
            return self._joined((self.value(a, b, bound, depth + 1) for a, b in terms))
        held = self.literals.get(start)
        if held and held[0] == end:
            return self._joined(part if isinstance(part, str) else self._code(part, bound, depth + 1)
                                for part in held[1])
        if self.mask[start] == "(" and self.pairs[start] == end - 1:
            return self.value(start + 1, end - 1, bound, depth + 1)
        name = self.mask[start:end]
        if name in bound:
            return bound[name]
        if name in NOTHING:
            return ""
        at = self.constant(name)
        return self._constant_value(at, bound, depth + 1)

    def _code(self, part, bound, depth):
        """The value of a template's `${…}`: a name alone, or a HOLE. Its code
        is blanked with the template, so it is read from the scan's own copy."""
        name = part[2].strip()
        if name in bound:
            return bound[name]
        at = self.constant(name)
        return self._constant_value(at, bound, depth)

    def _constant_value(self, at, bound, depth):
        """The value of a constant's expression, worked out once: names that
        each name another twice would double the work at every step."""
        if at is None:
            return HOLE
        key = (at, tuple(bound.items()))
        if key not in self.known:
            self.known[key] = self.value(*at, bound, depth)
        return self.known[key]

    @staticmethod
    def _joined(texts):
        whole = ""
        for text in texts:
            whole += text
            if len(whole) > LONGEST:
                return HOLE
        return whole

    def bindings(self, at):
        """What the loops around `at` bind, one dict for each time round."""
        found = [{}]
        for name, values, start, end in self.loops:
            if start < at < end:
                found = [dict(one, **{name: value}) for one in found for value in values][:MOST]
        return found

    def calls(self, name):
        """The calls the script makes on the object `name`, in the order written."""
        pattern = re.compile(r"(?<![\w$.])%s\s*(?:\?\s*\.|\.)\s*([A-Za-z_]\w*)\s*(?:\?\s*\.\s*)?\(" % re.escape(name))
        for m in pattern.finditer(self.mask):
            opened = m.end() - 1
            yield Call(m.group(1), m.start(), self.pairs[opened], *self._fields(opened + 1, self.pairs[opened]))

    def _fields(self, start, end):
        """An argument's fields by name, and whether it may hold others: an
        object that stands in a constant can be changed wherever else the
        script names it."""
        start, end = self._span(start, end)
        opened = False
        if IDENT.fullmatch(self.mask, start, end):
            name = self.mask[start:end]
            held, opened = self.constant(name), self.uses[name] > 2
            if held:
                start, end = self._span(*held)
        if self.mask[start:start + 1] != "{" or self.pairs.get(start) != end - 1:
            return {}, start < end
        fields = {}
        for a, b in self._split(start + 1, end - 1, ","):
            pieces = self._split(a, b, ":")
            key = self.literals.get(a)
            name = IDENT.match(self.mask, a, b)
            if len(pieces) > 1 and key and len(key[1]) == 1:
                fields[key[1][0]] = (pieces[1][0], b)
            elif len(pieces) > 1 and name:
                fields[name.group()] = (pieces[1][0], b)
            elif name and name.end() == b:
                fields[name.group()] = (a, b)
            else:
                opened = True
        return fields, opened

    def texts(self, call, field):
        """What a call's field says, once for each time its loops go round."""
        at = call.fields.get(field)
        return [self.value(*at, bound) if at else None for bound in self.bindings(call.at)]

    def items(self, call, field):
        """The texts of a field that is an array written out in the script,
        None for any other."""
        at = call.fields.get(field)
        return self._array(*at) if at else None

    def traced(self, start, end, seen=None):
        """What an expression rests on, through the names in it: the texts
        written there, and where the calls made there stand."""
        seen = set() if seen is None else seen
        texts = {"".join(p for p in parts if isinstance(p, str))
                 for at, (_, parts) in self.literals.items() if start <= at < end}
        sites = {m.start() for m in re.compile(r"(?<![\w$.])[A-Za-z_$][\w$]*\s*\.\s*\w+\s*\(").finditer(self.mask, start, end)}
        for m in REFERENCE.finditer(self.mask, start, end):
            at = self.declared.get(m.group(), ())
            if len(at) == 1 and at[0] not in seen:
                seen.add(at[0])
                member = MEMBER.match(self.mask, m.end())
                fields = self._fields(*at[0])[0] if member else {}
                more, further = self.traced(*fields.get(member and member.group(1), at[0]), seen)
                texts |= more
                sites |= further
        return texts, sites


def read(text):
    """The script, or None where it cannot be read."""
    try:
        return Script(text)
    except (Unreadable, RecursionError):
        return None
