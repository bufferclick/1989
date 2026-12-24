"""Instrument one disposable, signed-out preview to check offline setting coverage.
Only the runner checks the names of numeric preferences against pinned stock identifiers.
Never log values, copy private stores, or compile the instrumented host into a release.
"""
import os
import sys
from pathlib import Path

from portable_keys import stock_names

PREFIX = 'PortableCoverage/2'


def instrument(apk, source):
    assert os.environ.get('GITHUB_ACTIONS') == 'true'
    assert os.environ.get('RUNNER_ENVIRONMENT') == 'github-hosted'
    assert os.environ.get('SETTINGS_COVERAGE') == 'disposable-preview'
    # No need to ship or enumerate the entire literal table in the game. Only stock
    # identifiers from this clean test installation may appear in the final report.
    assert {'Coins', 'FOV'} <= stock_names(apk)
    anchor = 'Map<String,Object> settings=new TreeMap<>();'
    code = source.read_text()
    assert code.count(anchor) == 1
    audit = '''
        int mapped=0, omitted=0, engine=0, otherText=0;
        StringBuilder ids=new StringBuilder();
        for(Map.Entry<String,?> e : player.getAll().entrySet()) {
            String k=e.getKey();
            if(KEYS.contains(k) || TEXT.contains(k)) mapped++;
            else if(!k.equals(APPLIED)) {
                omitted++;
                if(k.startsWith("unity.") || k.startsWith("com.unity3d.") || k.startsWith("UnityGraphicsQuality") || k.startsWith("Screenmanager ")) engine++;
                else if(e.getValue() instanceof String) otherText++;
                if ((e.getValue() instanceof Number || e.getValue() instanceof Boolean) &&
                    k.matches("[a-zA-Z][a-zA-Z0-9_]{0,47}")) ids.append(' ').append(k);
            }
        }
        android.util.Log.i("RotoTestOptions", "PortableCoverage/2 " + mapped + " " + omitted + " " + engine + " " + otherText + ids);
    '''
    source.write_text(code.replace(anchor, anchor + audit))


def read_coverage(log, identifiers, document):
    # An empty log is *not* proof of an empty difference. Require a positive marker
    # and reconcile its recognized-key count to this actual Files export.
    rows = [s.split() for s in log.splitlines() if s.startswith(PREFIX+' ')]
    assert rows, 'No disposable settings audit was observed'
    _, mapped, omitted, engine, other_text, *ids = rows[-1]
    count = sum(len(document[group]) for group in ('integers','decimals','switches','text'))
    assert count > 0 and int(mapped) == count and int(omitted) >= len(ids)
    assert 0 <= int(engine)+int(other_text) <= int(omitted)
    return {'exportedCount':count, 'excludedCount':int(omitted), 'engineNamespaceCount':int(engine),
            'otherTextCount':int(other_text), 'otherNonTextCount':int(omitted)-int(engine)-int(other_text),
            'unmappedStockNumericNames':sorted(identifiers.intersection(ids))}


if __name__ == '__main__':
    instrument(Path(sys.argv[1]), Path(sys.argv[2]))
