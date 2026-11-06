from __future__ import annotations

import json
import unittest
from decimal import Decimal
from pathlib import Path


FIXTURE_PATH = Path(__file__).parent / "fixtures" / "cp001_control_cases.v1.json"
D = Decimal


def evaluate(case: dict[str, object]) -> tuple[Decimal, Decimal, Decimal]:
    quantity = D(str(case["quantity"]))
    purchase_kzt = quantity * D(str(case["unit_price"])) * D(str(case["fx_to_kzt"]))
    costs = case["cost_components"]
    assert isinstance(costs, list)
    fixed_costs = sum((D(str(item["amount_kzt"])) for item in costs), D("0"))
    percentage = case.get("synthetic_percentage_component")
    percentage_amount = D("0")
    if percentage is not None:
        assert isinstance(percentage, dict)
        percentage_base = purchase_kzt + sum(
            (
                D(str(item["amount_kzt"]))
                for item in costs
                if item["included_in_synthetic_percentage_base"]
            ),
            D("0"),
        )
        if not percentage["is_real_tax_or_customs_rule"]:
            percentage_amount = percentage_base * D(str(percentage["rate_percent"])) / D("100")
        if percentage_amount != D(str(percentage["amount_kzt"])):
            raise AssertionError("synthetic percentage amount does not match its stated base")
        if percentage_base != D(str(percentage["base_kzt"])):
            raise AssertionError("synthetic percentage base does not match its declared components")
    landed_kzt = purchase_kzt + fixed_costs + percentage_amount
    unit_kzt = landed_kzt / quantity
    return purchase_kzt, landed_kzt, unit_kzt


class CP001SyntheticControlCaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))

    def test_fixture_is_versioned_arithmetic_only(self) -> None:
        self.assertEqual(self.fixture["case_set_id"], "SIMA-CP-001-SYNTHETIC-CONTROLS")
        self.assertEqual(self.fixture["version"], "1.0.0")
        self.assertEqual(self.fixture["status"], "arithmetic_only_pending_professional_review")
        ids = [case["case_id"] for case in self.fixture["cases"]]
        self.assertEqual(ids, ["KZ-01", "EA-01", "IM-01"])
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(case["tax_conclusion"] is False for case in self.fixture["cases"]))

    def test_kz_01_synthetic_arithmetic(self) -> None:
        self.assertEqual(evaluate(self.fixture["cases"][0]), (D("250000"), D("275000"), D("2750")))

    def test_ea_01_synthetic_arithmetic(self) -> None:
        self.assertEqual(evaluate(self.fixture["cases"][1]), (D("40000"), D("60000"), D("300")))

    def test_im_01_fictional_percentage_is_not_a_tax_rule(self) -> None:
        case = self.fixture["cases"][2]
        self.assertFalse(case["synthetic_percentage_component"]["is_real_tax_or_customs_rule"])
        self.assertEqual(evaluate(case), (D("1000000"), D("1250000"), D("12500")))


if __name__ == "__main__":
    unittest.main()
