"""Qt-independent, deferred UI messages (Codex-assisted language extension).

Only explicitly marked messages are translated. Input, paths, QR payloads and
stored records stay unchanged. The str value is always the original Chinese
message for backwards-compatible CLI output, CSV files and exception handling.
"""

import json
import re
from functools import lru_cache
from pathlib import Path
from string import Formatter

CATALOG = json.loads((Path(__file__).parent / 'locales' / 'en.json').read_text(encoding='utf-8'))


class Message(str):
    def __new__(cls, source, **values):
        obj = super().__new__(cls, source.format(**values) if values else source)
        obj.source, obj.values = source, values
        return obj

    def render(self, language='zh'):
        template = CATALOG.get(self.source, self.source) if language == 'en' else self.source
        values = {key: render(value, language) if isinstance(value, Message) else
                  render(exception_text(value), language) if isinstance(value, Exception) else value
                  for key, value in self.values.items()}
        return template.format(**values) if values else template

    def __add__(self, other):
        return Message('{left}{right}', left=self, right=other)

    def __radd__(self, other):
        return Message('{left}{right}', left=other, right=self)


message = Message


def render(value, language='zh'):
    return value.render(language) if isinstance(value, Message) else str(value)


def join_text(separator, values):
    values = tuple(values)
    return Message(separator.join('{v' + str(i) + '}' for i in range(len(values))),
                   **{f'v{i}': value for i, value in enumerate(values)})


def exception_text(error):
    """Retain translation metadata when a service catches an exception."""
    if len(error.args) == 1 and isinstance(error.args[0], Message):
        return error.args[0]
    return str(error)


@lru_cache(maxsize=1)
def _legacy_patterns():
    # Older CSV files only contain rendered text. Match complete known messages,
    # never replace substrings in input, paths, options or arbitrary user data.
    patterns = []
    for source, english in CATALOG.items():
        chunks, fields = [], []
        for literal, name, spec, conversion in Formatter().parse(source):
            chunks.append(re.escape(literal))
            if name is not None:
                chunks.append('(.*?)')
                fields.append((name, spec))
        if fields:
            patterns.append((re.compile(''.join(chunks), re.DOTALL), fields, english))
    return patterns


def history_error_text(value, language='zh'):
    if language != 'en' or not value:
        return str(value)
    if value in CATALOG:
        return CATALOG[value]
    for pattern, fields, english in _legacy_patterns():
        match = pattern.fullmatch(value)
        if match:
            # Captured parameters are already formatted; retain them exactly.
            values = dict(zip((name for name, _ in fields), match.groups()))
            return ''.join(literal + (values[name] if name else '')
                           for literal, name, _, _ in Formatter().parse(english))
    return str(value)
