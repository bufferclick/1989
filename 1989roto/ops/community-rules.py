"""Build database.rules.json. Keep identity, revision and publication checks in one place.
Run with --check in CI. No credentials, network requests or database operations.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GITHUB = "auth.token.firebase.identities['github.com'][0]"
MEMBER = ("auth != null && auth.token.firebase.sign_in_provider === 'github.com' && "
          f"{GITHUB}.matches(/^[0-9]{{1,40}}$/) && !root.child('bans').child(auth.uid).exists() && "
          f"root.child('profiles').child(auth.uid).child('githubId').val() === {GITHUB}")
OWNER = f"{MEMBER} && {GITHUB} === '266074872'"
SELF = MEMBER + ' && auth.uid === $uid'
AUTHOR = SELF + " && !root.child('submissionRestrictions').child($uid).exists()"
ID = '/^[-_A-Za-z0-9]{20}$/'
YES = 'newData.exists()'
NEW = 'newData.parent().parent().parent()'  # final root from submissions/$uid/$id
PUBLIC = f"{NEW}.child('catalog').child($id)"
BUDGET = f"{NEW}.child('submissionBudget').child($uid).child(newData.child('limitSlot').val())"
REQUEST = "root.child('submissions').child(newData.child('ownerUid').val()).child($id)"


def has(names):
    return f"newData.hasChildren({names.split()!r})"


def validate(expr):
    return {'.validate': expr}


def bound_text(lo, hi):
    return validate(f'newData.isString() && newData.val().length >= {lo} && newData.val().length <= {hi} && '
                    r'!newData.val().matches(/^ *$/)')


def build():
    # Preserve the reviewed immutable-profile bootstrap and isolation of legacy/orphaned drafts.
    rules = json.loads((ROOT/'ops/rule-history/pr11.snapshot.json').read_text())['rules']
    rules['profiles']['.read'] = OWNER
    rules['submissions']['.read'] = OWNER
    row = rules['submissions']['$uid']['$id'] = {}
    # Author updates individual leaves, never the review, prior live copy, or the parent.
    # A submission and one server-timed hourly budget slot must advance in the SAME update.
    submit = ' && '.join([AUTHOR, has('ownerUid githubId draft status revision updatedAt limitSlot'),
        "newData.child('ownerUid').val() === $uid", f"newData.child('githubId').val() === {GITHUB}",
        "newData.child('status').val() === 'pending'", "newData.child('updatedAt').val() === now",
        f"((!data.exists() && !root.child('catalog').child($id).exists() && newData.child('revision').val() === 1 && newData.child('limitSlot').val().matches(/^n[0-7]$/)) || "
        "(data.child('ownerUid').val() === $uid && newData.child('revision').val() === data.child('revision').val() + 1 && newData.child('limitSlot').val().matches(/^e([0-9]|[1-4][0-9])$/)))",
        f"{BUDGET}.child('id').val() === $id", f"{BUDGET}.child('revision').val() === newData.child('revision').val()", f"{BUDGET}.child('at').val() === now"])
    review = ' && '.join([OWNER, "data.child('status').val() === 'pending'",
        "newData.child('revision').val() === data.child('revision').val()",
        "newData.child('reviewRevision').val() === data.child('revision').val()", "newData.child('reviewedAt').val() === now",
        f"((newData.child('status').val() === 'approved' && newData.child('reason').val() === '' && {PUBLIC}.child('ownerUid').val() === $uid && {PUBLIC}.child('revision').val() === data.child('revision').val() && {PUBLIC}.child('publishedAt').val() === now) || "
        "(newData.child('status').val() === 'rejected' && newData.child('reason').isString() && newData.child('reason').val().length > 0 && newData.child('reason').val().length <= 240))"])
    row['.validate'] = f'$id.matches({ID}) && (({submit}) || ({review}))'
    for field in 'ownerUid githubId revision updatedAt limitSlot draft'.split():
        row[field] = {'.write': AUTHOR + ' && ' + YES}
    row['status'] = {'.write': f'(({AUTHOR}) || ({OWNER})) && {YES}'}
    for field in ['reviewRevision','reviewedAt','reason']:
        row[field] = {'.write': OWNER + ' && ' + YES}
    row['draft'].update({'.validate': has('title description category icon download usesAI'),
        'title':bound_text(2,72), 'description':bound_text(4,900), 'usesAI':validate('newData.isBoolean()'),
        'category': validate('newData.isString() && newData.val().matches(/^(Gameplay|Visuals|Utilities|Other)$/)'),
        'download': validate(r"newData.isString() && newData.val().length <= 2048 && !newData.val().contains('\\') && newData.val().matches(/^https:\/\/karnlinks\.pages\.dev\/[!-~]*$/)"),
        'icon': validate(r"newData.isString() && newData.val().length <= 2048 && !newData.val().contains('\\') && newData.val().matches(/^https:\/\/[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z][A-Za-z0-9-]*(\/[!-~]*)?$/) && !newData.val().matches(/^https:\/\/[A-Za-z0-9.-]+\.[lL][oO][cC][aA][lL](\/.*)?$/)"),
        '$other':validate(False)})
    rules['submissionBudget'] = {'$uid': {'.read':SELF, '$slot':{
        '.write': AUTHOR + " && newData.exists() && $slot.matches(/^(n[0-7]|e([0-9]|[1-4][0-9]))$/) && (!data.exists() || data.child('at').val() <= now - 3600000)",
        '.validate':has('id revision at'), 'id':validate(f'newData.isString() && newData.val().matches({ID})'),
        'revision':validate('newData.isNumber() && newData.val() >= 1'), 'at':validate('newData.val() === now'), '$other':validate(False)}}}
    rules['submissionRestrictions'] = {'.read':OWNER,'$uid':{'.read':SELF,
        '.write': OWNER + " && auth.uid !== $uid && $uid.matches(/^[-_a-zA-Z0-9]{1,128}$/) && root.child('profiles').child($uid).child('githubId').val() !== '266074872'",
        '.validate':'newData.val() === true'}}
    final_request = "newData.parent().parent().child('submissions').child(newData.child('ownerUid').val()).child($id)"
    pub = rules['catalog']['$id'] = {'.write': OWNER + f" && $id.matches({ID}) && newData.exists() && (!data.exists() || (data.child('ownerUid').val() === newData.child('ownerUid').val() && data.child('revision').val() < newData.child('revision').val()))",
        '.validate': ' && '.join([has('ownerUid githubId revision publishedAt github creator title description category download icon usesAI'),
            "newData.child('githubId').isString()", "newData.child('githubId').val() === root.child('profiles').child(newData.child('ownerUid').val()).child('githubId').val()",
            "newData.child('github').isString()", "newData.child('github').val().matches(/^[A-Za-z0-9]([A-Za-z0-9_-]{0,37}[A-Za-z0-9])?$/)",
            "newData.child('github').val() === newData.child('creator').val()", "newData.child('publishedAt').val() === now",
            "!root.child('bans').child(newData.child('ownerUid').val()).exists()", "!root.child('submissionRestrictions').child(newData.child('ownerUid').val()).exists()",
            f"{REQUEST}.child('status').val() === 'pending'", f"{REQUEST}.child('revision').val() === newData.child('revision').val()", f"{final_request}.child('status').val() === 'approved'"])}
    for field in ['title','description','category','download','icon','usesAI']:
        pub['.validate'] += f" && newData.child('{field}').val() === {REQUEST}.child('draft/{field}').val()"
        pub[field] = validate(True)
    for field in ['ownerUid','githubId','revision','publishedAt','github','creator']:
        pub[field] = validate(True)
    pub['$other'] = validate(False)
    slugs = ['fast-intro', 'performance-stats', 'granny-optimized', 'better-controls', 'textures', 'no-start-credits', 'granny-spawn-selector', 'double-saturation', 'legacy-granny', 'low-gravity', 'classic-wake', 'practice-menu', 'soft-fall', 'field-clock', 'lantern-shift', 'left-middle', 'low-middle']
    visible = "(" + " || ".join(f"$mod === '{slug}'" for slug in slugs) + f" || ($mod.matches({ID}) && root.child('catalog').child($mod).exists()))"
    # No UID, IP address, private profile or client-selected name in public likes.
    rules['likes'] = {'$mod':{'.read':visible, '$github':{
        '.write': f'{MEMBER} && {visible} && $github === {GITHUB} && (!newData.exists() || !data.exists())', '.validate':'newData.isNumber() && newData.val() === now'}}}
    rules['private'] = {'registrationBlocks':{'.indexOn':['key']}}  # trusted Auth hook only
    return json.dumps({'rules':rules},indent=2) + '\n'


if __name__ == '__main__':
    file = ROOT/'database.rules.json'
    if sys.argv[1:] == ['--check']:
        if file.read_text() != build(): sys.exit('database.rules.json differs from the reviewed source')
    elif not sys.argv[1:]: file.write_text(build())
    else: sys.exit('Usage: community-rules.py [--check]')
