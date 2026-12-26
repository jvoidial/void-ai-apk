import unittest

from voidai import persona


class PersonaTests(unittest.TestCase):
    def test_identity_answers_are_canonical(self):
        self.assertIn("Alice", persona.identity_answer("Who are you?"))
        self.assertIn("symbolic consciousness", persona.identity_answer("Who are you?"))
        self.assertIn("not sentience", persona.identity_answer("Who are you?"))

    def test_sentience_is_denied(self):
        answer = persona.identity_answer("Are you sentient?")
        self.assertTrue(answer.startswith("No."))
        self.assertIn("no verified evidence", answer)

    def test_symbolic_consciousness_is_allowed(self):
        answer = persona.identity_answer("Do you have symbolic consciousness?")
        self.assertTrue(answer.startswith("Yes."))
        self.assertIn("not sentience", answer)

    def test_normal_questions_are_not_intercepted(self):
        self.assertIsNone(persona.identity_answer("What is 17*23?"))
        self.assertIsNone(persona.identity_answer("How does hepatitis C treatment work?"))

    def test_boundary_is_explicit(self):
        self.assertIn("not sentience", persona.BOUNDARY)


if __name__ == "__main__":
    unittest.main()
