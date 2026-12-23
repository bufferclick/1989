"""Look for stated content interfaces, not code to patch. Only public identifiers
and short, player-facing captions can leave these two standard literal tables.
No method bodies, native libraries, app-private files, or nonstandard formats.
"""
import re
import struct

ACTIONS = {
    'android.intent.action.' + name for name in
    ('OPEN_DOCUMENT', 'OPEN_DOCUMENT_TREE', 'GET_CONTENT', 'PICK', 'CREATE_DOCUMENT')
} | {'android.provider.action.PICK_IMAGES', 'android.intent.category.OPENABLE'}
READER = {
    'overlay/menu/subtitle.txt', 'app.buffer.n1989.overlays', 'content://app.buffer.n1989.overlays',
    'app.buffer.n1989.ROTO_API', 'app.buffer.n1989.MENU_SUBTITLE', 'custom_chase.wav',
}
# Not evidence of import by themselves. Keep them separate from picker actions.
SUPPORT = {'audio/*', 'audio/wav', 'audio/ogg', 'text/plain', 'application/json',
           'takePersistableUriPermission', 'Landroid/provider/DocumentsContract;',
           'android.provider.DocumentsContract', 'Landroid/provider/MediaStore$Audio$Media;'}
WITNESSES = {'Landroid/app/Activity;', 'Landroid/content/Intent;',
             'Lcom/unity3d/player/UnityPlayerActivity;', 'Chase Music (default)', 'OPTIONS', 'Granny'}
KNOWN = {s.encode('ascii'): s for s in ACTIONS | READER | SUPPORT | WITNESSES}
MAX_KNOWN = max(map(len, KNOWN))
SENSITIVE = re.compile(r'passwor|token|secret|authentic|account|login|user.?name|game.?jolt|leaderboard|purchase|unlock|cheat|debug|/data/|android[/\\](?:data|obb)|https?[:/]|api.?key|[a-zA-Z0-9+/=_-]{40,}|(?:[A-Za-z]:\\)|[\x00-\x08\x0e-\x1f]', re.I)
MEDIA = re.compile(r'\b(?:chase (?:music|theme|track)|custom (?:chase )?(?:music|audio|song))\b', re.I)
SEED = re.compile(r'\b(?:enter|type|input|paste|choose)\b.{0,55}\bseed\b|\bseed\b.{0,25}\b(?:digits?|characters?|number|code)\b', re.I)
INSTRUCTION = re.compile(r'\b(?:select|open|choose|drop|pick|place|import|copy|put|load|install|save|export|browse|paste|create)\b', re.I)
CONTENT = re.compile(r'\.(?:roto|wav|ogg|mp3|csv|json|txt|zip)\b|\b(?:file|files|folder|directory|document|subtitle|translation|language pack|mod pack|soundtrack|music track)\b', re.I)
# Diagnostics can contain ordinary verbs and the word "file". They are not instructions to players.
LOG = re.compile(r'\b(?:stack|exception|error|internal|failed|assembly|build pipeline|editor only|shader|parameter|argument|serialized|scriptableobject|cannot|could not|unable|streamingassets|persistentdatapath)\b|::|[{};]|\$\(', re.I)
TAG = re.compile(r'</?(?:b|i|u|color|size|align|alpha)(?:=[#\w% .-]{1,24})?>', re.I)


class Unsupported(ValueError):
    """Do not treat an unreadable table as a table with zero findings."""


def check(condition, message):
    if not condition:
        raise Unsupported(message)


def classify(raw):
    """Human-facing candidates only. They are leads, never a verified game action."""
    if not 2 <= len(raw) <= 512:
        return None
    try:
        s = raw.decode('utf-8')
    except UnicodeDecodeError:
        return None
    if not all(c.isprintable() or c in '\t\r\n' for c in s) or SENSITIVE.search(s):
        return None
    s = ' '.join(TAG.sub('', s).split()).strip('* ').strip()
    if LOG.search(s) or not 2 <= len(s) <= 280 or '<' in s or '>' in s:
        return None
    if INSTRUCTION.search(s) and CONTENT.search(s) and len(s.split()) >= 2:
        return 'fileWording', s
    if MEDIA.search(s) and len(s) <= 105:
        return 'chaseLabels', s
    if SEED.search(s) and len(s) <= 140:
        return 'seedPrompts', s
    return None


def categories(matches):
    return {'picker': sorted(matches & ACTIONS), 'specificContract': sorted(matches & READER),
            'genericOnly': sorted(matches & SUPPORT), 'controlMatches': sorted(matches & WITNESSES)}


def dex(data):
    """Only the standard string ID index and exact ASCII allowlist; no instruction parsing."""
    check(len(data) >= 112 and re.fullmatch(rb'dex\n0(?:3[5-9]|40)\x00', data[:8]), 'Unsupported DEX header')
    size, hdr, endian = struct.unpack_from('<III', data, 32)
    check((size, hdr, endian) == (len(data), 112, 0x12345678), 'Unsupported DEX layout')
    count, ids = struct.unpack_from('<II', data, 56)
    check(0 < count <= 1_000_000 and hdr <= ids <= size - 4*count, 'Invalid string index bounds')
    hits = set()
    for (p,) in struct.iter_unpack('<I', memoryview(data)[ids:ids+4*count]):
        check(hdr <= p < size, 'Invalid string offset')
        length = 0
        for k in range(5):
            check(p < size, 'Truncated string length'); octet = data[p]; p += 1
            length |= (octet & 127) << (7*k)
            if octet < 128: break
        else: raise Unsupported('Invalid string length')
        if length > MAX_KNOWN or p+length >= size or data[p+length] != 0: continue
        match = KNOWN.get(data[p:p+length])
        if match: hits.add(match)
    return {'stringIds': count, **categories(hits)}


def literal_table(data):
    """The standard IL2CPP v29/v31 plain string-literal index only. No other tables."""
    check(len(data) >= 32, 'Short metadata header')
    magic, version, ids, span, pool, pool_size = struct.unpack_from('<6I', data)
    check(magic == 0xFAB11BAF and version in (29, 31), 'Not a supported plain metadata header')
    check(32 <= ids <= 4096 and 0 < span <= 8*500_000 and not span % 8 and
          ids+span <= pool <= len(data)-pool_size and pool_size > 0, 'Unsupported literal table bounds')
    hits = set(); rows = {k:set() for k in ('fileWording','chaseLabels','seedPrompts')}
    for n, offset in struct.iter_unpack('<II', memoryview(data)[ids:ids+span]):
        check(offset+n <= pool_size, 'Invalid literal bounds')
        if not 1 <= n <= 512: continue
        raw = data[pool+offset:pool+offset+n]; match = KNOWN.get(raw)
        if match: hits.add(match)
        if (row := classify(raw)): rows[row[0]].add(row[1])
    limits = {'fileWording':24,'chaseLabels':24,'seedPrompts':12}
    return {'version':version, 'literalsIndexed':span//8, **categories(hits),
            'candidateCounts':{k:len(v) for k,v in rows.items()},
            **{k:sorted(v)[:limits[k]] for k,v in rows.items()}}
