"""The online recheck must close the actual download dialog and keep using the exact issued pack."""
import os
import unittest
from unittest.mock import patch
import verify_public_mods as public


class PublicCheck(unittest.TestCase):
    def test_android_dialog_capitalization(self):
        with patch.dict(os.environ,{'RUNNER_TEMP':'/tmp'}):
            from check_mod_imports import closes_download_list, PKG
        button={'enabled':'true','resource-id':'android:id/button2','package':PKG,'text':'CLOSE'}
        self.assertTrue(closes_download_list(button));self.assertTrue(closes_download_list(button|{'text':'Close'}))
        for bad in [{'text':'OK'},{'package':'com.android.settings'},{'resource-id':'android:id/text1'},{'enabled':'false'}]:
            self.assertFalse(closes_download_list(button|bad))

    def test_review_action_finds_its_description_without_confusing_two_badges(self):
        with patch.dict(os.environ,{'RUNNER_TEMP':'/tmp'}):
            from check_mod_imports import ui, PKG
        node={'package':PKG,'text':'update available','content-desc':'Review update: Better Controls','enabled':'true'}
        others=[node|{'content-desc':'Review update: Fast Intro'},node|{'enabled':'false'},node|{'package':'com.android.settings'}]
        with patch.object(ui,'PKG',PKG),patch.object(ui,'move_to',side_effect=lambda pred,down:next(n for n in [*others,node] if pred(n))):
            self.assertIs(ui.control('Review update: Better Controls',down=False),node)

    def test_issued_catalogue_must_still_match_the_imported_row(self):
        tag='roto-mods-26.18';cfg={'tag':tag,'packs':{'Example.roto':'26.18'}}
        row={'id':'example.one','bundleId':'example','version':'1.1','legacy':[], 'bytes':100,'sha256':'1'*64,
             'requiresPlayer':'26.18','file':f'https://github.com/{public.REPO}/releases/download/{tag}/Example.roto'}
        sel={'rows':[row]};feed={'tag':tag,'schema':1,'channel':'stable','playerUpdates':[row]};public.check_catalogue(cfg,sel,feed)
        for change in [{'tag':'main'},{'channel':'preview'},{'playerUpdates':[]},{'playerUpdates':[row,row]},
                       *({'playerUpdates':[row|delta]} for delta in [{'bundleId':'other'},{'bytes':101},{'sha256':'a'*64},{'version':'2.0'},{'file':row['file']+'?test'},{'requiresPlayer':'26.17'}])]:
            with self.subTest(change=change), self.assertRaises((ValueError,KeyError)):public.check_catalogue(cfg,sel,feed|change)


if __name__=='__main__':unittest.main()
