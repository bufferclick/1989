"""Acceptance for an observed hunt-clip trial; installed data alone must never pass."""
BLOCKS = 12
CASES = {'stock': True, 'customAlone': False, 'customOpponent': True, 'restored': True}


def verify_trials(trials):
    assert trials.keys() == CASES.keys(), 'All four play conditions are required'
    assert trials['customAlone']['apk'] == trials['customOpponent']['apk'], 'Opponent control used a different APK'
    assert len({t['signer'] for t in trials.values()}) == 1, 'The locally signed game changed identity'
    for name, opponent in CASES.items():
        t = trials[name]
        assert t['options'] == {'music': True, 'granny': opponent} and t['captionIoU'] >= .78
        assert t['customChase'] == name.startswith('custom'), 'Wrong installed clip state'
        samples = t['blocks']
        assert len(samples) == BLOCKS and all(b['windows'] >= 15 for b in samples), name + ': incomplete capture'
        gameplay = [b for b in samples if all(b[k] for k in ('beforeHUD', 'duringHUD', 'afterHUD'))]
        assert any(b['audible'] >= 5 for b in gameplay), name + ': no audible, matched gameplay control'
        if name == 'customOpponent':
            assert any(b['chase'] >= 10 for b in gameplay), 'No continuous second of the chosen hunt signature on the live HUD'
        else:
            assert all(b['chase'] < 5 for b in samples), name + ': hunt signature in a negative control'
