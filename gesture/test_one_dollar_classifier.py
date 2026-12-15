"""Phase IV: the Maestro-mode classifier on the $1 Unistroke Recognizer.

Runs Mazen's own classifier tests (accuracy, swipe direction, random motion
rejection) against GestureClassifier(recognizer="one_dollar"), plus checks
that $1 is now the default and DollarPy is still selectable.

Run:  python test_one_dollar_classifier.py
"""
import unittest

import test_recognizer as base
from gesture_recognizer import GestureClassifier


class OneDollarClassifierTest(base.ClassifierTest):
    @classmethod
    def setUpClass(cls):
        cls.clf = GestureClassifier(recognizer="one_dollar")


class RecognizerChoiceTest(unittest.TestCase):
    def test_default_is_one_dollar(self):
        self.assertEqual(GestureClassifier().recognizer, "one_dollar")

    def test_dollarpy_still_available(self):
        self.assertEqual(GestureClassifier(recognizer="dollarpy").recognizer, "dollarpy")

    def test_unknown_recognizer_rejected(self):
        with self.assertRaises(ValueError):
            GestureClassifier(recognizer="nope")


class DollarPyClassifierTest(base.ClassifierTest):
    """Mazen's original DollarPy path keeps passing its own tests."""

    @classmethod
    def setUpClass(cls):
        cls.clf = GestureClassifier(recognizer="dollarpy")


if __name__ == "__main__":
    unittest.main(verbosity=2)
