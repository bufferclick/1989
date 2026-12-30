import copy
import unittest
from entry_fade import clear_entry_curtain


class EntryFadeTest(unittest.TestCase):
    def setUp(self):
        self.bound = dict(m_FileID=0, m_PathID=4817)
        self.original = dict(m_Sprite=dict(m_FileID=0, m_PathID=0), m_Enabled=1, m_RaycastTarget=0,
                             m_Color=dict(r=0., g=0., b=0., a=1.), m_GameObject=dict(m_FileID=0, m_PathID=887))

    def test_only_initial_alpha_changes(self):
        image = copy.deepcopy(self.original)
        clear_entry_curtain(image, 4817, self.bound)
        self.assertEqual(image, self.original | {'m_Color':self.original['m_Color'] | {'a':0.}})

    def test_unknown_or_interactive_images_are_untouched(self):
        for binding, patch in ((self.bound | {'m_FileID':1}, {}), (self.bound | {'m_PathID':4816}, {}),
                               (self.bound, {'m_Sprite':self.bound}), (self.bound, {'m_Enabled':0}),
                               (self.bound, {'m_RaycastTarget':1}), (self.bound, {'m_Color':dict(r=1.,g=0.,b=0.,a=1.)})):
            with self.subTest(binding=binding, patch=patch):
                image = copy.deepcopy(self.original | patch); before = copy.deepcopy(image)
                with self.assertRaises(ValueError):clear_entry_curtain(image,4817,binding)
                self.assertEqual(image,before)
