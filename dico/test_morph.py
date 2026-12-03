"""Tests des règles d'orthographe espagnole (python3 -m unittest dico/test_morph.py)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from morph import attach, gerund_accent, es_nominal_forms, fr_nominal_forms

class TestMorph(unittest.TestCase):
    def test_imperatif_avec_pronoms(self):
        for base, cl, exp in [('da', 'melo', 'dámelo'), ('di', 'melo', 'dímelo'), ('calla', 'te', 'cállate'), ('ayuda', 'me', 'ayúdame'),
                              ('deja', 'lo', 'déjalo'), ('haz', 'lo', 'hazlo'), ('pon', 'lo', 'ponlo'), ('compra', 'lo', 'cómpralo'),
                              ('di', 'me', 'dime'), ('da', 'le', 'dale'), ('ve', 'te', 'vete'), ('lee', 'lo', 'léelo'), ('trae', 'me', 'tráeme')]:
            self.assertEqual(attach(base, cl), exp)
    def test_gerondif(self):
        self.assertEqual(gerund_accent('diciendo') + 'le', 'diciéndole')
        self.assertEqual(gerund_accent('hablando') + 'me', 'hablándome')
        self.assertEqual(gerund_accent('yendo') + 'se', 'yéndose')
    def test_pluriels_espagnols(self):
        self.assertIn('canciones', es_nominal_forms('canción', 'nom'))
        self.assertIn('jóvenes', es_nominal_forms('joven', 'adjectif'))
        self.assertIn('países', es_nominal_forms('país', 'nom'))
        self.assertIn('luces', es_nominal_forms('luz', 'nom'))
        self.assertIn('franceses', es_nominal_forms('francés', 'adjectif'))
        self.assertEqual(es_nominal_forms('lunes', 'nom'), set())
    def test_francais(self):
        self.assertTrue({'générale', 'généraux'} <= fr_nominal_forms('général', 'adjectif'))
        self.assertTrue({'belle', 'belles', 'beaux'} <= fr_nominal_forms('beau', 'adjectif'))
        self.assertIn('actrices', fr_nominal_forms('acteur', 'nom'))
if __name__ == '__main__': unittest.main()
