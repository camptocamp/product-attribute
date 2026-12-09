# Copyright 2026 Camptocamp SA (https://www.camptocamp.com).
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    """Split the packaging units of the products into shared and extra ones.

    The units of a product were those of the packagings of all its active
    variants. They become the ones all its variants have, and each variant
    gets the others as extra units. Only the units are recomputed: the
    packagings are left as they are.
    """
    env = api.Environment(cr, SUPERUSER_ID, {"active_test": False})
    templates = env["product.template"].search([])
    env.add_to_compute(templates._fields["uom_ids"], templates)
    env.flush_all()
    _logger.info("Recomputed the shared packagings of %s products", len(templates))
    products = env["product.product"].search([])
    env.add_to_compute(products._fields["extra_uom_ids"], products)
    env.flush_all()
    _logger.info("Recomputed the extra packagings of %s variants", len(products))
