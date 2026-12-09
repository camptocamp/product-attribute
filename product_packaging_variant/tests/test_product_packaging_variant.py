# Copyright 2026 Camptocamp SA (https://www.camptocamp.com).
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command
from odoo.tools import mute_logger

from odoo.addons.product.tests.common import ProductVariantsCommon


class TestProductPackagingVariant(ProductVariantsCommon):
    """Tests for the variant-specific packagings."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.template = cls.product_template_sofa
        cls.red = cls.product_sofa_red
        cls.blue = cls.product_sofa_blue
        cls.green = cls.product_sofa_green
        cls.uom_gross = cls.env["uom.uom"].create(
            {
                "name": "Gross",
                "relative_factor": 144,
                "relative_uom_id": cls.uom_unit.id,
            }
        )

    def _create_chair(self, **vals):
        """Create a chair in sizes S and M."""
        sizes = self.size_attribute_s | self.size_attribute_m
        return self.env["product.template"].create(
            {
                "name": "Chair",
                "uom_id": self.uom_unit.id,
                "attribute_line_ids": [
                    Command.create(
                        {
                            "attribute_id": self.size_attribute.id,
                            "value_ids": [Command.set(sizes.ids)],
                        }
                    )
                ],
                **vals,
            }
        )

    def test_packaging_added_to_one_variant_only(self):
        """A packaging added on a variant is an extra packaging of that variant.

        Scenario:
            1. Add a dozen packaging to the red variant.
        Expected:
            - Only the red variant has the dozen, as an extra packaging.
            - The product does not share it with its variants.
        """
        self.red.packaging_ids = [Command.create({"uom_id": self.uom_dozen.id})]
        self.assertEqual(self.red.uom_ids, self.uom_dozen)
        self.assertEqual(self.red.extra_uom_ids, self.uom_dozen)
        self.assertFalse(self.blue.packaging_ids)
        self.assertFalse(self.green.packaging_ids)
        self.assertFalse(self.template.uom_ids)

    def test_packaging_changed_on_one_variant_only(self):
        """Changing a variant's packaging unit leaves the other variants alone.

        Scenario:
            1. Share a dozen packaging with every variant.
            2. Change the red variant's dozen to a pack of 6.
        Expected:
            - The red variant has the pack of 6, the others keep the dozen.
            - The dozen is no longer shared: it is an extra packaging of the
              blue and green variants.
        """
        self.template.uom_ids = self.uom_dozen
        self.red.packaging_ids.uom_id = self.uom_pack_6
        self.assertEqual(self.red.uom_ids, self.uom_pack_6)
        self.assertEqual(self.blue.uom_ids, self.uom_dozen)
        self.assertEqual(self.green.uom_ids, self.uom_dozen)
        self.assertFalse(self.template.uom_ids)
        self.assertEqual(self.blue.extra_uom_ids, self.uom_dozen)

    def test_packaging_removed_from_one_variant_only(self):
        """Removing a variant's packaging leaves the other variants alone.

        Scenario:
            1. Share a dozen packaging with every variant.
            2. Remove it from the red variant.
        Expected:
            - The red variant has no packaging, the others keep the dozen, as
              an extra packaging.
        """
        self.template.uom_ids = self.uom_dozen
        with mute_logger("odoo.models.unlink"):
            self.red.packaging_ids.unlink()
        self.assertFalse(self.red.uom_ids)
        self.assertEqual(self.blue.uom_ids, self.uom_dozen)
        self.assertEqual(self.green.uom_ids, self.uom_dozen)
        self.assertFalse(self.template.uom_ids)

    def test_variant_uom_ids(self):
        """Setting a variant's packaging units manages its packagings.

        Scenario:
            1. Set the dozen and the pack of 6 as the red variant's units.
            2. Replace them with the gross.
        Expected:
            - After each step, the red variant has a packaging for each unit,
              and the other variants have none.
        """
        self.red.uom_ids = self.uom_dozen | self.uom_pack_6
        self.assertEqual(
            self.red.packaging_ids.uom_id, self.uom_dozen | self.uom_pack_6
        )
        with mute_logger("odoo.models.unlink"):
            self.red.uom_ids = self.uom_gross
        self.assertEqual(self.red.packaging_ids.uom_id, self.uom_gross)
        self.assertFalse((self.blue | self.green).packaging_ids)

    def test_variant_extra_uom_ids(self):
        """Setting a variant's extra packagings manages its packagings.

        Scenario:
            1. Share the gross with every variant.
            2. Set the dozen as the red variant's extra packaging.
        Expected:
            - The red variant has the gross and the dozen.
            - The other variants only have the gross.
        """
        self.template.uom_ids = self.uom_gross
        self.red.extra_uom_ids = self.uom_dozen
        self.assertEqual(self.red.packaging_ids.uom_id, self.uom_gross | self.uom_dozen)
        self.assertEqual(self.blue.packaging_ids.uom_id, self.uom_gross)

    def test_template_uom_ids_shared(self):
        """The product's packagings are shared by all its variants.

        Scenario:
            1. Give a dozen packaging to the red variant and a pack of 6 to the
               blue one.
            2. On the product, add the gross.
            3. On the product, remove the gross.
        Expected:
            - After step 2, every variant has the gross, and the red and blue
              variants keep their extra packaging.
            - After step 3, no variant has the gross, and the red and blue
              variants still have their extra packaging.
        """
        self.red.uom_ids = self.uom_dozen
        self.blue.uom_ids = self.uom_pack_6
        self.template.uom_ids |= self.uom_gross
        self.assertEqual(self.red.uom_ids, self.uom_dozen | self.uom_gross)
        self.assertEqual(self.blue.uom_ids, self.uom_pack_6 | self.uom_gross)
        self.assertEqual(self.green.uom_ids, self.uom_gross)
        with mute_logger("odoo.models.unlink"):
            self.template.uom_ids -= self.uom_gross
        self.assertEqual(self.red.uom_ids, self.uom_dozen)
        self.assertEqual(self.blue.uom_ids, self.uom_pack_6)
        self.assertFalse(self.green.uom_ids)

    def test_template_uom_ids_replaced(self):
        """Replacing the product's packagings keeps the extra ones.

        Scenario:
            1. Share a dozen packaging with every variant, and give a pack of 6
               to the red one.
            2. On the product, replace the packagings with the gross.
        Expected:
            - Every variant has the gross instead of the dozen, and the red one
              keeps its pack of 6.
        """
        self.template.uom_ids = self.uom_dozen
        self.red.uom_ids |= self.uom_pack_6
        with mute_logger("odoo.models.unlink"):
            self.template.uom_ids = [Command.set(self.uom_gross.ids)]
        self.assertEqual(self.red.uom_ids, self.uom_pack_6 | self.uom_gross)
        for variant in self.blue | self.green:
            self.assertEqual(variant.uom_ids, self.uom_gross)

    def test_template_edit_keeps_existing_packagings(self):
        """Editing the product's packagings leaves the existing ones untouched.

        Scenario:
            1. Give a dozen packaging with a barcode to the red variant.
            2. On the product, add the gross.
        Expected:
            - The red variant keeps the same dozen packaging, with its barcode.
        """
        self.red.uom_ids = self.uom_dozen
        packaging = self.red.packaging_ids
        barcode = self.env["product.uom"].create(
            {
                "product_id": self.red.id,
                "uom_id": self.uom_dozen.id,
                "barcode": "4006381333931",
            }
        )
        self.template.uom_ids |= self.uom_gross
        self.assertIn(packaging, self.red.packaging_ids)
        self.assertEqual(packaging.barcode_ids, barcode)

    def test_template_edit_on_several_products(self):
        """Editing the packagings of several products applies to each one.

        Scenario:
            1. Give a dozen packaging to the red sofa only. The chair, with two
               sizes, has no packaging.
            2. On the sofa and the chair at once, add the gross.
        Expected:
            - Every variant of both products has the gross.
            - Only the red sofa has the dozen.
        """
        chair = self._create_chair()
        self.red.uom_ids = self.uom_dozen
        (self.template | chair).write({"uom_ids": [Command.link(self.uom_gross.id)]})
        self.assertEqual(self.red.uom_ids, self.uom_dozen | self.uom_gross)
        for variant in (self.blue | self.green) + chair.product_variant_ids:
            self.assertEqual(variant.uom_ids, self.uom_gross)

    def test_new_variants_keep_extra_packagings(self):
        """The variants replacing others keep their packagings.

        Scenario:
            1. Share the gross with every variant, and give a dozen packaging
               to the red variant and a pack of 6 to the blue one.
            2. Add the size attribute, which replaces the variants.
        Expected:
            - The new red variants have the gross and the dozen, the new blue
              ones the gross and the pack of 6, the new green ones the gross.
        """
        self.template.uom_ids = self.uom_gross
        self.red.uom_ids |= self.uom_dozen
        self.blue.uom_ids |= self.uom_pack_6
        with mute_logger("odoo.models.unlink"):
            self.template.attribute_line_ids = [
                Command.create(
                    {
                        "attribute_id": self.size_attribute.id,
                        "value_ids": [Command.set(self.size_attribute.value_ids.ids)],
                    }
                )
            ]
        extra_uoms = {"red": self.uom_dozen, "blue": self.uom_pack_6}
        for variant in self.template.product_variant_ids:
            color = variant.product_template_attribute_value_ids.filtered(
                lambda ptav: ptav.attribute_id == self.color_attribute
            )
            self.assertEqual(
                variant.uom_ids,
                self.uom_gross | extra_uoms.get(color.name, self.env["uom.uom"]),
            )

    def test_new_variant_gets_shared_packagings(self):
        """A new variant starts with the packagings shared by the product.

        Scenario:
            1. Share the gross with the chair's sizes, and give a dozen
               packaging to its size S.
            2. Add size L to the chair.
        Expected:
            - The new size L has the gross only.
        """
        chair = self._create_chair(uom_ids=[Command.set(self.uom_gross.ids)])
        size_s = chair.product_variant_ids.filtered(
            lambda v: v.product_template_attribute_value_ids.name == "S"
        )
        size_s.uom_ids |= self.uom_dozen
        chair.attribute_line_ids.value_ids |= self.size_attribute_l
        size_l = chair.product_variant_ids.filtered(
            lambda v: v.product_template_attribute_value_ids.name == "L"
        )
        self.assertEqual(size_l.uom_ids, self.uom_gross)
        self.assertEqual(size_l.packaging_ids.uom_id, self.uom_gross)

    def test_available_uoms(self):
        """The available units of a variant are its unit and its packagings.

        The product offers the packagings of all its variants.
        """
        self._enable_uom()
        self.red.uom_ids = self.uom_dozen
        self.assertEqual(self.red._get_available_uoms(), self.uom_unit | self.uom_dozen)
        self.assertTrue(self.red._has_multiple_uoms())
        self.assertEqual(self.blue._get_available_uoms(), self.uom_unit)
        self.assertFalse(self.blue._has_multiple_uoms())
        self.assertEqual(
            self.template._get_available_uoms(), self.uom_unit | self.uom_dozen
        )
        self.assertTrue(self.template._has_multiple_uoms())

    def test_single_variant_product(self):
        """On a single-variant product, all the packagings are the product's.

        Scenario:
            1. On a product without variants, set a dozen packaging from the
               product.
            2. Replace it with a pack of 6 from the variant.
        Expected:
            - After each step, the product and its variant show the same
              packagings, and the variant has no extra packaging.
        """
        template = self.product.product_tmpl_id
        template.uom_ids = self.uom_dozen
        self.assertEqual(self.product.uom_ids, self.uom_dozen)
        with mute_logger("odoo.models.unlink"):
            self.product.uom_ids = self.uom_pack_6
        self.assertEqual(template.uom_ids, self.uom_pack_6)
        self.assertFalse(self.product.extra_uom_ids)

    def test_create_template_with_variants_and_uom_ids(self):
        """A product created with variants and packagings shares them.

        Scenario:
            1. Create a product with two sizes and the dozen and pack of 6.
        Expected:
            - Both variants have the dozen and the pack of 6.
        """
        template = self._create_chair(
            uom_ids=[Command.set((self.uom_dozen | self.uom_pack_6).ids)]
        )
        self.assertEqual(len(template.product_variant_ids), 2)
        for variant in template.product_variant_ids:
            self.assertEqual(variant.uom_ids, self.uom_dozen | self.uom_pack_6)

    def test_create_variant_with_uom_ids(self):
        """A variant created with packagings gets them, and so does its product."""
        variant = self.env["product.product"].create(
            {
                "name": "Stool",
                "uom_id": self.uom_unit.id,
                "uom_ids": [Command.set(self.uom_dozen.ids)],
            }
        )
        self.assertEqual(variant.packaging_ids.uom_id, self.uom_dozen)
        self.assertEqual(variant.product_tmpl_id.uom_ids, self.uom_dozen)

    def test_variant_deleted(self):
        """Deleting the only variant with a packaging removes it from the product.

        Scenario:
            1. Share a pack of 6 with every variant, and give a dozen packaging
               to the red variant.
            2. Delete the red variant.
        Expected:
            - The product only offers the pack of 6.
        """
        self.template.uom_ids = self.uom_pack_6
        self.red.uom_ids |= self.uom_dozen
        with mute_logger("odoo.models.unlink"):
            self.red.unlink()
        self.assertEqual(self.template.uom_ids, self.uom_pack_6)
        self.assertEqual(
            self.template._get_available_uoms(), self.uom_unit | self.uom_pack_6
        )

    def test_archived_variant(self):
        """Archived variants keep their extra packagings, and follow the shared ones.

        Scenario:
            1. Share a pack of 6 with every variant, give a dozen packaging to
               the red variant, then archive it.
            2. On the product, replace the pack of 6 with the gross.
            3. Restore the red variant.
        Expected:
            - After step 1, the product no longer offers the dozen.
            - The red variant comes back with its dozen and the gross.
        """
        self.template.uom_ids = self.uom_pack_6
        self.red.uom_ids |= self.uom_dozen
        self.red.action_archive()
        self.assertEqual(
            self.template._get_available_uoms(), self.uom_unit | self.uom_pack_6
        )
        with mute_logger("odoo.models.unlink"):
            self.template.uom_ids = self.uom_gross
        self.red.action_unarchive()
        self.assertEqual(self.red.uom_ids, self.uom_dozen | self.uom_gross)
        self.assertEqual(self.red.packaging_ids.uom_id, self.uom_dozen | self.uom_gross)

    def test_search_variant_uom_ids(self):
        """Variants are found by their shared and extra packagings.

        Scenario:
            1. Give a dozen packaging to the red variant only.
            2. Search the sofa variants by packaging.
            3. Share the gross with every variant, and search again.
        Expected:
            - Searching for the dozen, or for any packaging, finds the red one.
            - Searching without the dozen, or without any packaging, finds the
              blue and green ones.
            - Once shared, searching for the gross finds every variant, and
              searching without any packaging finds none.
        """
        self.red.uom_ids = self.uom_dozen
        products = self.env["product.product"]
        sofa = [("product_tmpl_id", "=", self.template.id)]
        with_dozen = products.search([*sofa, ("uom_ids", "in", self.uom_dozen.ids)])
        without_dozen = products.search(
            [*sofa, ("uom_ids", "not in", self.uom_dozen.ids)]
        )
        with_any = products.search([*sofa, ("uom_ids", "!=", False)])
        without_any = products.search([*sofa, ("uom_ids", "=", False)])
        self.assertEqual(with_dozen, self.red)
        self.assertEqual(without_dozen, self.blue | self.green)
        self.assertEqual(with_any, self.red)
        self.assertEqual(without_any, self.blue | self.green)
        self.template.uom_ids = self.uom_gross
        with_gross = products.search([*sofa, ("uom_ids", "in", self.uom_gross.ids)])
        without_any = products.search([*sofa, ("uom_ids", "=", False)])
        self.assertEqual(with_gross, self.red | self.blue | self.green)
        self.assertFalse(without_any)
