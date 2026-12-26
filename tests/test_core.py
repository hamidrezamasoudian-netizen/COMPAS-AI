import tempfile
import unittest
from pathlib import Path

from app.analyzer import parse_message
from app.orders import (
    approve_order,
    get_order,
    handle_visitor_message,
    place_order,
    report,
)
from app.sites.base import SiteAdapter, SiteNotConfiguredError
from app.sites import get_adapter


class AnalyzerTests(unittest.TestCase):
    def test_persian_digits_and_qty_first(self):
        items = parse_message("سلام\n۲ تا شربت ویتامین سی\nاستامینوفن ۳ بسته")
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["qty"], 2)
        self.assertEqual(items[0]["name"], "شربت ویتامین سی")
        self.assertEqual(items[1]["qty"], 3)
        self.assertEqual(items[1]["name"], "استامینوفن")

    def test_noise_and_default_qty(self):
        items = parse_message("سلام وقت بخیر، قطره بینی")
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["name"], "قطره بینی")
        self.assertEqual(items[0]["qty"], 1)

    def test_unit_only_line_is_ignored(self):
        self.assertEqual(parse_message("2 عدد"), [])


class OrderFlowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "test.db"

    def tearDown(self):
        self.tmp.cleanup()

    def test_duplicate_items_are_rejected(self):
        first = handle_visitor_message("bale", "100", "شربت ویتامین 2 عدد", db=self.db)
        self.assertEqual(len(first["added"]), 1)
        second = handle_visitor_message("bale", "100", "شربت ویتامین 2 عدد\nقطره بینی 1", db=self.db)
        self.assertEqual(len(second["added"]), 1)
        self.assertEqual(len(second["duplicates"]), 1)
        self.assertEqual(second["order_id"], first["order_id"])

    def test_same_item_other_visitor_is_allowed(self):
        handle_visitor_message("bale", "100", "قطره بینی 1", db=self.db)
        other = handle_visitor_message("bale", "200", "قطره بینی 1", db=self.db)
        self.assertEqual(len(other["added"]), 1)

    def test_approve_and_report(self):
        res = handle_visitor_message("eitaa", "5", "استامینوفن 3", db=self.db)
        self.assertFalse(approve_order(9999, db=self.db))
        self.assertTrue(approve_order(res["order_id"], site="razi", db=self.db))
        data = report(db=self.db)
        self.assertEqual(data["counts"].get("approved"), 1)
        self.assertEqual(len(data["approved"]), 1)

    def test_place_order_with_fake_adapter(self):
        res = handle_visitor_message("bale", "100", "قطره بینی 1", db=self.db)
        approve_order(res["order_id"], site="razi", db=self.db)

        class FakeAdapter(SiteAdapter):
            name = "razi"

            def place_order(self, order):
                return {"status": "placed", "message": "ok", "ref": "R-1"}

        out = place_order(res["order_id"], "razi", adapter=FakeAdapter(), db=self.db)
        self.assertTrue(out["ok"])
        self.assertEqual(get_order(res["order_id"], db=self.db)["status"], "placed")

    def test_real_adapters_are_not_ready_yet(self):
        with self.assertRaises(SiteNotConfiguredError):
            get_adapter("razi").place_order({"items": []})
        with self.assertRaises(SiteNotConfiguredError):
            get_adapter("darupakhsh").place_order({"items": []})


if __name__ == "__main__":
    unittest.main()
