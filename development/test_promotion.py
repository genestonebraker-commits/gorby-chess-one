import unittest

from promotion import PromotionChoices, promotion_choices


class PromotionTests(unittest.TestCase):
    def test_at_all_power_caps_must_promote_to_queen(self):
        self.assertEqual(
            promotion_choices({"Q": 1, "R": 2, "B": 2, "N": 2}),
            PromotionChoices(("Q",), ()),
        )

    def test_only_uncapped_power_types_remain_available(self):
        self.assertEqual(
            promotion_choices({"Q": 2, "R": 2, "B": 1, "N": 2}),
            PromotionChoices(("Q", "B"), ()),
        )

    def test_can_promote_to_a_fourth_queen(self):
        self.assertEqual(
            promotion_choices({"Q": 3, "R": 2, "B": 2, "N": 2}),
            PromotionChoices(("Q",), ()),
        )

    def test_a_fifth_queen_is_not_guessed(self):
        self.assertEqual(
            promotion_choices({"Q": 4, "R": 2, "B": 2, "N": 2}),
            PromotionChoices((), ("Q",)),
        )

    def test_over_cap_state_is_rejected(self):
        with self.assertRaises(ValueError):
            promotion_choices({"Q": 1, "R": 2, "B": 2, "N": 3})


if __name__ == "__main__":
    unittest.main()
