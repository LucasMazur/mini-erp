from datetime import date, timedelta
from fractions import Fraction

from app.database.connection import get_connection


def _round_fraction(value: Fraction) -> int:
    """Arredonda uma fração para o inteiro mais próximo, meio para cima."""
    return (
        2 * value.numerator + value.denominator
    ) // (2 * value.denominator)


def get_stock_intelligence(reference_date: date | None = None) -> list[dict]:
    """
    Retorna indicadores de estoque para todos os materiais ativos.

    O consumo considera apenas movimentações de produção que não tenham
    sido estornadas. Entradas e ajustes não são tratados como consumo.
    """
    today = reference_date or date.today()
    periods = {
        days: (today - timedelta(days=days)).isoformat()
        for days in (30, 60, 90)
    }

    with get_connection() as connection:
        materials = connection.execute(
            """
            SELECT
                m.id,
                m.code,
                m.name,
                m.stock_unit_id,
                m.minimum_stock_quantity_milli,
                m.target_stock_quantity_milli,
                u.symbol AS unit_symbol,
                COALESCE(SUM(sm.quantity_milli), 0) AS current_quantity_milli,
                COALESCE(SUM(sm.value_cents), 0) AS current_value_cents,
                MAX(sm.occurred_at) AS last_movement_at
            FROM materials m
            JOIN units u ON u.id = m.stock_unit_id
            LEFT JOIN stock_movements sm
                ON sm.material_id = m.id
            WHERE m.active = 1
            GROUP BY m.id
            ORDER BY m.name
            """
        ).fetchall()

        result = []

        for row in materials:
            material = dict(row)
            current_quantity = material["current_quantity_milli"]
            current_value = material["current_value_cents"]
            target_quantity = material["target_stock_quantity_milli"]
            minimum_quantity = material["minimum_stock_quantity_milli"]

            consumption = {}
            for days, cutoff in periods.items():
                consumed = connection.execute(
                    """
                    SELECT COALESCE(SUM(-movement.quantity_milli), 0)
                        AS quantity
                    FROM stock_movements movement
                    WHERE movement.material_id = ?
                      AND movement.movement_type = 'production_consumption'
                      AND date(movement.occurred_at) >= date(?)
                      AND NOT EXISTS (
                          SELECT 1
                          FROM stock_movements reversal
                          WHERE reversal.reversal_of_id = movement.id
                      )
                    """,
                    (material["id"], cutoff),
                ).fetchone()["quantity"]
                consumption[f"consumption_{days}d_milli"] = consumed

            if current_quantity > 0:
                average_cost = Fraction(current_value, current_quantity)
            else:
                average_cost = Fraction(0)

            replenishment = (
                max(target_quantity - current_quantity, 0)
                if target_quantity > 0
                else None
            )
            estimated_replenishment_cost = (
                _round_fraction(average_cost * replenishment)
                if replenishment is not None
                else None
            )

            if current_quantity <= 0:
                status = "Sem estoque"
            elif minimum_quantity > 0 and current_quantity < minimum_quantity:
                status = "Abaixo do mínimo"
            elif replenishment is not None and replenishment > 0:
                status = "Reposição recomendada"
            else:
                status = "Normal"

            material.update(consumption)
            material.update({
                "average_cost_cents_per_milli": average_cost,
                "replenishment_quantity_milli": replenishment,
                "estimated_replenishment_cost_cents": estimated_replenishment_cost,
                "status": status,
            })
            result.append(material)

    # Exibe primeiro os materiais que exigem atenção imediata.
    # Dentro de cada grupo, mantém a ordenação alfabética.
    status_priority = {
        "Sem estoque": 0,
        "Abaixo do mínimo": 1,
        "Reposição recomendada": 2,
        "Normal": 3,
    }
    result.sort(
        key=lambda material: (
            status_priority.get(material["status"], 4),
            material["name"].casefold(),
        )
    )

    return result
