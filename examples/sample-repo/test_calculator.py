import unittest

import calculator


class CalculatorTests(unittest.TestCase):
    def test_add(self) -> None:
        self.assertEqual(calculator.add(2, 3), 5)

    def test_safe_divide(self) -> None:
        self.assertAlmostEqual(calculator.safe_divide(10, 4), 2.5)
        with self.assertRaises(ValueError):
            calculator.safe_divide(10, 0)


if __name__ == "__main__":
    unittest.main()
