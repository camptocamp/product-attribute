# Copyright 2026 Camptocamp SA (https://www.camptocamp.com).
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import logging

from openupgradelib import openupgrade

from odoo.tools import split_every

_logger = logging.getLogger(__name__)


@openupgrade.migrate()
def migrate(env, version):
    # The packagings of a product were those of all its active variants. They
    # become the ones all its variants have, and each variant gets the others
    # as extra packagings. Odoo does not recompute the stored packagings of the
    # products by itself, and computed the new extra packagings of the
    # variants from them: recompute both. The packagings stay as they are.
    env = env(context=dict(env.context, active_test=False))
    Template = env["product.template"]
    # The products with packagings, on any variant, or with stored ones
    groups = env["product.packaging"]._read_group([], ["product_tmpl_id"])
    templates = Template.search([("uom_ids", "!=", False)]).union(
        *(template for (template,) in groups)
    )
    done = changed = 0
    for batch_ids in split_every(1000, templates.ids):
        batch = Template.browse(batch_ids)
        old_uoms = {template: template.uom_ids for template in batch}
        variants = batch.product_variant_ids
        env.add_to_compute(Template._fields["uom_ids"], batch)
        env.add_to_compute(variants._fields["extra_uom_ids"], variants)
        changed += sum(template.uom_ids != old_uoms[template] for template in batch)
        env.invalidate_all()
        done += len(batch_ids)
        _logger.info("Checked the packagings of %s/%s products", done, len(templates))
    _logger.info("Split the packagings of %s products", changed)
