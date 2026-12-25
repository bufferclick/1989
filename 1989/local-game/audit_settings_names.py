"""Check local preference coverage only on a clean, instrumented, signed-out preview.
The game compares names to its own pinned asset. The runner receives counts and matching
stock literals only, never preference values, unmatched names or copies of private stores.
The playable APK contains neither the probe nor its result.
"""
import json
import os
import re
import sys
from pathlib import Path

from portable_keys import stock_zip

PREFIX = 'PortableCoverage/3 '


def instrument(apk, source):
    assert os.environ.get('GITHUB_ACTIONS') == 'true'
    assert os.environ.get('RUNNER_ENVIRONMENT') == 'github-hosted'
    assert os.environ.get('SETTINGS_COVERAGE') == 'disposable-fixture'
    with stock_zip(apk) as z:
        member, = [f for f in z.infolist() if f.filename.endswith('/global-metadata.dat')]
    assert 0 < member.file_size <= 32*1024**2 and re.fullmatch('assets/[A-Za-z0-9_./-]+',member.filename) and '..' not in member.filename
    # The instrumented game already has this unmodified asset. Do not compile the
    # literal table into a DEX or send unmatched names off the clean test device.
    probe=Path(__file__).with_name('fixtures').joinpath('ObservedOptions.java.in').read_text()
    source.with_name('ObservedOptions.java').write_text(probe.replace('@LENGTH@',str(member.file_size)).replace('@ASSET@',member.filename.removeprefix('assets/')))
    anchor='    static byte[] encode(SharedPreferences player,String layout)'
    code=source.read_text();assert code.count(anchor)==1
    source.write_text(code.replace(anchor,'    static void audit(Context c,SharedPreferences player)throws Exception { ObservedOptions.check(c,player,KEYS,TEXT,APPLIED); }\n'+anchor))
    activity=source.with_name('SettingsFileActivity.java');code=activity.read_text();anchor='byte[] json=GlobalSettings.encode(p,layout);'
    assert code.count(anchor)==1;activity.write_text(code.replace(anchor,'GlobalSettings.audit(this,p);'+anchor))


def read_coverage(log, document):
    rows=[json.loads(line[len(PREFIX):]) for line in log.splitlines() if line.startswith(PREFIX)]
    assert rows, 'No disposable settings audit was observed'
    row=rows[-1];count=sum(len(document[group]) for group in ('integers','decimals','switches','text'))
    omitted,engine,other_text=(row[k] for k in ('omitted','engine','otherText'))
    numbers,texts=(row[k] for k in ('numericLabels','textLabels'))
    assert count>0 and count==row['mapped'] and 0<=engine+other_text<=omitted
    assert len(numbers)<=omitted-engine-other_text and len(texts)<=other_text
    return {'exportedCount':count,'excludedCount':omitted,'engineNamespaceCount':engine,
            'otherTextCount':other_text,'otherNonTextCount':omitted-engine-other_text,
            'unmappedStockNumericNames':numbers,'unmappedStockTextNames':texts}


if __name__ == '__main__':
    instrument(Path(sys.argv[1]), Path(sys.argv[2]))
