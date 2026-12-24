"""Offline regressions for field geometry and clues across screens."""
import unittest

from context_model import classify, contextual
from exposure import links


class FieldTests(unittest.TestCase):
    def test_field_labels_and_lookalikes(self):
        for label, kind in (
            ("FULL NAME:", "person"), ("Employer", "organization"),
            ("Employee ID", "identifier"), ("Home address", "address"),
            ("API Key", "secret"), ("Device name", None),
            ("Change password", None), ("API key settings", None),
        ):
            with self.subTest(label=label):
                self.assertEqual(classify(label), kind)

    def test_inline_beside_and_below_return_only_indices_and_categories(self):
        items = [
            (5, 10, 110, 30, "Full name", .96),
            (135, 10, 260, 30, "Maya Patel", .98),
            (5, 120, 110, 140, "Employer", .96),
            (8, 150, 160, 170, "Paper Trail", .98),
            (5, 230, 260, 250, "Employee ID: ABC98765", .98),
        ]
        self.assertEqual(contextual(items), {1: "person", 3: "organization", 4: "identifier"})

    def test_skip_distant_uncertain_and_placeholder_text(self):
        label = (10, 10, 110, 30, "Full name", .99)
        for item in (
            (10, 250, 150, 270, "Maya Patel", .98),
            (120, 10, 240, 30, "Maya Patel", .20),
            (120, 10, 240, 30, "Enter a name", .99),
            (120, 10, 240, 30, "Save", .99),
        ):
            with self.subTest(item=item):
                self.assertEqual(contextual([label, item]), {})


class LinkTests(unittest.TestCase):
    def test_both_links_use_only_rule_and_opaque_group_ids(self):
        groups = {("person", "Maya Patel"): "g1",
                  ("organization", "Paper Trail"): "g2",
                  ("email", "MAYA.Patel+demo@mail.papertrail.test"): "g3"}
        masks = [{"group": g, "first": t} for g, t in (("g1", 0), ("g2", 60), ("g3", 24))]
        self.assertCountEqual(links(groups, masks), [
            {"rule": "name-email", "groups": ["g1", "g3"]},
            {"rule": "work-email", "groups": ["g2", "g3"]},
        ])

    def test_requires_two_observed_groups_half_a_second_apart(self):
        groups = {("person", "Maya Patel"): "g1", ("email", "maya@example.test"): "g2"}
        masks = [{"group": "g1", "first": 24}]
        self.assertEqual(links(groups, masks), [])
        masks.append({"group": "g2", "first": 35})
        self.assertEqual(links(groups, masks), [])
        masks.append({"group": "g2", "first": 36})
        self.assertEqual(links(groups, masks), [{"rule": "name-email", "groups": ["g1", "g2"]}])

    def test_short_shared_and_unrelated_handles_do_not_link(self):
        masks = [{"group": "g1", "first": 0}, {"group": "g2", "first": 30}]
        for name, handle in (("May Lee", "may"), ("Admin Staff", "admin"), ("Maya Patel", "liam")):
            with self.subTest(handle=handle):
                groups = {("person", name): "g1", ("email", handle + "@example.test"): "g2"}
                self.assertEqual(links(groups, masks), [])
