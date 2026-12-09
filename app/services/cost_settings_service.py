from app.database.connection import get_connection


DEFAULT_SETTINGS = {
    "labor_rate_per_hour_cents": 4000,
    "electricity_rate_per_kwh_cents": 100,
    "machine_power_watts": 0,
    "machine_purchase_cost_cents": 0,
    "machine_lifetime_hours": 0,
    "maintenance_cost_per_machine_hour_cents": 0,
    "material_waste_basis_points": 0,
    "payment_fee_basis_points": 0,
    "marketplace_fee_basis_points": 0,
    "sales_tax_basis_points": 0,
}


def get_cost_settings():
    """Return global cost settings, using safe defaults for missing values."""
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT setting_key, setting_value FROM app_settings"
        ).fetchall()
    values = dict(DEFAULT_SETTINGS)
    for row in rows:
        if row["setting_key"] in values:
            try:
                values[row["setting_key"]] = int(row["setting_value"])
            except (TypeError, ValueError):
                continue
    return values


def save_cost_settings(values):
    """Persist known global cost settings atomically."""
    unknown = set(values) - set(DEFAULT_SETTINGS)
    if unknown:
        raise ValueError("Configuração de custo desconhecida.")
    normalized = {}
    for key, value in values.items():
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"Valor inválido para {key}.")
        if key.endswith("basis_points") and value > 10000:
            raise ValueError("Percentuais não podem ultrapassar 100%.")
        normalized[key] = value

    with get_connection() as connection:
        connection.execute("BEGIN IMMEDIATE")
        for key, value in normalized.items():
            connection.execute(
                """
                INSERT INTO app_settings (setting_key, setting_value)
                VALUES (?, ?)
                ON CONFLICT(setting_key) DO UPDATE
                SET setting_value = excluded.setting_value
                """,
                (key, str(value)),
            )
        connection.commit()
