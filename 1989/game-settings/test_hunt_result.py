import copy
import unittest

from hunt_result import BLOCKS, CASES, verify_trials


class HuntTrialTest(unittest.TestCase):
    def setUp(self):
        self.trials = {}
        for name, granny in CASES.items():
            custom = name.startswith('custom')
            self.trials[name] = dict(apk='second' if custom else name, signer='local', customChase=custom,
                options={'music': True, 'granny': granny}, captionIoU=.99,
                blocks=[dict(beforeHUD=True, duringHUD=True, afterHUD=True, windows=50, audible=45,
                             chase=0) for _ in range(BLOCKS)])
        self.trials['customOpponent']['blocks'][2]['chase'] = 12

    def test_exclusive_signature_during_matched_gameplay(self):
        verify_trials(self.trials)

    def test_gss_requires_observed_bedroom_not_a_historical_caption(self):
        t=self.trials['customOpponent'];t['rooms']=['Granny: Bedroom','Grandpa: Garage'];verify_trials(self.trials)
        t['rooms'][0]='Granny: Basement'
        with self.assertRaises(AssertionError):verify_trials(self.trials)

    def test_requires_an_observed_playing_cue_not_installed_metadata_or_menu_output(self):
        for change in ({'chase': 4}, {'duringHUD': False}, {'beforeHUD': False}, {'afterHUD': False}):
            with self.subTest(change=change), self.assertRaises(AssertionError):
                trials = copy.deepcopy(self.trials)
                trials['customOpponent']['blocks'][2].update(change)
                verify_trials(trials)

    def test_rejects_leakage_silence_and_incomplete_or_unmatched_controls(self):
        for name in ('stock', 'customAlone', 'restored'):
            for mode in ('cue', 'silent', 'missing', 'opponent'):
                with self.subTest(name=name, mode=mode), self.assertRaises(AssertionError):
                    trials = copy.deepcopy(self.trials)
                    t = trials[name]
                    if mode == 'cue': t['blocks'][0]['chase'] = 5
                    if mode == 'silent':
                        for block in t['blocks']: block['audible'] = 0
                    if mode == 'missing': t['blocks'].pop()
                    if mode == 'opponent': t['options']['granny'] = not CASES[name]
                    verify_trials(trials)
        for change in ({'apk': 'different build'}, {'signer': 'different key'}, {'customChase': False}):
            with self.subTest(change=change), self.assertRaises(AssertionError):
                trials = copy.deepcopy(self.trials)
                trials['customAlone'].update(change)
                verify_trials(trials)
