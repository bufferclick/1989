"""Recognize *standard TextMeshProUGUI labels* (not arbitrary scene strings).

For a scene without editor type trees, calibrate the serialized m_text position on
several distinct labels visible in independently collected screenshots. Reject an
ambiguous calibration. Only use the same offset, aligned UTF-8 value and following
RTL boolean for other identified TMP labels. No script/managed-code analysis.
"""
import collections
import re

# Titles and controls actually observed on Mobile 1.3.3, never marker strings put in a test pack.
ANCHORS = {
    'play', 'quit', 'shop', 'game tips', 'visuals', 'controls management',
    'custom chase music option', 'achievements', 'continue', 'back', 'options',
    'item preset chooser', 'seed spawn system option', 'reset', 'resume',
    'sensitivity', 'volume', 'game info', 'restart run', 'controls positioning',
}
SENSITIVE = re.compile(r'passwor|token|secret|api.?key|authentic|log.?in|leaderboard|https?://|game.?jolt|account|username', re.I)


def clean(s):
    return ' '.join(re.sub(r'<[^<>]{1,100}>', '', s).split()).strip('* ').strip()


def readable(s):
    return (isinstance(s, str) and 0 < len(s) <= 3072 and
            all(c.isprintable() or c in '\t\r\n' for c in s) and not SENSITIVE.search(s))


def tmp_field(data, offset):
    """The standard TMP_Text field sequence is m_text, m_isRightToLeft, font references."""
    if offset < 0 or offset % 4 or offset + 12 > len(data):
        return None
    n = int.from_bytes(data[offset:offset + 4], 'little')
    if not 0 < n <= 3072:
        return None
    end = offset + 4 + n
    aligned = (end + 3) & ~3
    if aligned + 4 + 12 > len(data) or any(data[end:aligned]):
        return None
    if data[aligned:aligned + 4] not in (b'\0\0\0\0', b'\1\0\0\0'):
        return None
    try:
        text = data[offset + 4:end].decode('utf-8', errors='strict')
    except UnicodeError:
        return None
    return clean(text) if readable(text) else None


def calibrate(objects):
    """No guesses for low coverage or a different component layout."""
    offsets = collections.defaultdict(set)
    for data in objects:
        for offset in range(0, min(512, len(data) - 16), 4):
            text = tmp_field(data, offset)
            if text and text.casefold() in ANCHORS:
                offsets[offset].add(text.casefold())
    candidates = [(off, sorted(labels)) for off, labels in offsets.items() if len(labels) >= 3]
    return candidates[0] if len(candidates) == 1 else (None, [])
