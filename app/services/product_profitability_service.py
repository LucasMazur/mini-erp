from fractions import Fraction

from app.database.connection import get_connection


def _round_fraction(value: Fraction) -> int:
    """Round a fraction to the nearest integer, half up."""
    if value < 0:
        return -_round_fraction(-value)
    return (2 * value.numerator + value.denominator) // (
        2 * value.denominator
    )


def get_product_profitability(target_margin_percent=40):
    """
    Estimates product cost and gross contribution from the default finalized
    recipe and weighted average of non-reversed material purchase movements.

    The estimate includes recipe materials only; labor, packaging, fees,
    overhead and taxes are not included unless they are represented as recipe
    materials.
    """
    if (
        isinstance(target_margin_percent, bool)
        or not isinstance(target_margin_percent, (int, float))
        or not 0 <= target_margin_percent < 100
    ):
        raise ValueError("A margem desejada deve estar entre 0 e 100%.")

    target_margin = Fraction(str(target_margin_percent)) / 100
    price_factor = 1 - target_margin

    with get_connection() as connection:
        products = connection.execute(
            """
            SELECT
                p.id AS product_id,
                p.code AS product_code,
                p.name AS product_name,
                COALESCE(p.sale_price_cents, 0) AS sale_price_cents,
                r.id AS recipe_id,
                r.name AS recipe_name,
                rv.id AS recipe_version_id,
                rv.version_number
            FROM products p
            LEFT JOIN product_recipes r
                ON r.product_id = p.id
               AND r.active = 1
               AND r.is_default = 1
            LEFT JOIN recipe_versions rv
                ON rv.id = (
                    SELECT v.id
                    FROM recipe_versions v
                    WHERE v.recipe_id = r.id
                      AND v.finalized_at IS NOT NULL
                    ORDER BY v.version_number DESC
                    LIMIT 1
                )
            WHERE p.active = 1
            ORDER BY p.name COLLATE NOCASE
            """
        ).fetchall()

        results = []
        for product_row in products:
            product = dict(product_row)
            material_cost = Fraction(0)
            missing_costs = []
            recipe_items = []

            if product["recipe_version_id"] is not None:
                recipe_items = connection.execute(
                    """
                    SELECT
                        ri.material_id,
                        ri.quantity_milli,
                        ri.material_name_snapshot
                    FROM recipe_items ri
                    WHERE ri.recipe_version_id = ?
                    ORDER BY ri.material_name_snapshot
                    """,
                    (product["recipe_version_id"],),
                ).fetchall()

            if product["recipe_version_id"] is None:
                status = "Sem receita padrão finalizada"
            elif not recipe_items:
                status = "Receita sem materiais"
            else:
                status = "Calculado"

            for item in recipe_items:
                purchase_cost = connection.execute(
                    """
                    SELECT
                        COALESCE(SUM(original.quantity_milli), 0) AS quantity_milli,
                        COALESCE(SUM(original.value_cents), 0) AS value_cents
                    FROM stock_movements original
                    WHERE original.material_id = ?
                      AND original.movement_type = 'purchase'
                      AND NOT EXISTS (
                          SELECT 1
                          FROM stock_movements reversal
                          WHERE reversal.reversal_of_id = original.id
                      )
                    """,
                    (item["material_id"],),
                ).fetchone()

                purchased_quantity = purchase_cost["quantity_milli"]
                purchased_value = purchase_cost["value_cents"]
                if purchased_quantity <= 0 or purchased_value < 0:
                    missing_costs.append(item["material_name_snapshot"])
                    continue

                average_cost_per_milli = Fraction(
                    purchased_value, purchased_quantity
                )
                material_cost += (
                    average_cost_per_milli * item["quantity_milli"]
                )

            cost_cents = _round_fraction(material_cost)
            sale_price_cents = product["sale_price_cents"]
            gross_profit_cents = sale_price_cents - cost_cents
            margin_percent = (
                Fraction(gross_profit_cents * 100, sale_price_cents)
                if sale_price_cents > 0
                else None
            )
            recommended_price_cents = (
                _round_fraction(Fraction(cost_cents, 1) / price_factor)
                if cost_cents > 0
                else 0
            )

            if missing_costs:
                status = "Custo não disponível para: " + ", ".join(missing_costs)
            elif status == "Calculado" and sale_price_cents <= 0:
                status = "Defina o preço de venda"
            elif status == "Calculado" and gross_profit_cents < 0:
                status = "Preço abaixo do custo"

            results.append({
                **product,
                "material_cost_cents": cost_cents,
                "gross_profit_cents": gross_profit_cents,
                "margin_percent": (
                    float(margin_percent) if margin_percent is not None else None
                ),
                "target_margin_percent": float(target_margin_percent),
                "recommended_price_cents": recommended_price_cents,
                "missing_cost_materials": missing_costs,
                "status": status,
            })

    return results
