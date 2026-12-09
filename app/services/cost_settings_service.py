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


def calculate_production_cost_components(
    product, material_cost_cents, quantity, force_usage_model=False
):
    """Calculate batch labor and variable costs from global rates and product usage."""
    labor_minutes = int(product.get("labor_minutes_milli_per_unit") or 0)
    machine_minutes = int(product.get("machine_minutes_milli_per_unit") or 0)
    other_cost_per_unit = int(product.get("other_variable_cost_per_unit_cents") or 0)

    # Compatibility: products created before the usage-based model keep their
    # saved per-unit costs until a new time/usage value is configured.
    if not force_usage_model and not (
        labor_minutes or machine_minutes or other_cost_per_unit
    ):
        labor = int(product.get("labor_cost_per_unit_cents") or 0) * quantity
        variable = int(product.get("variable_cost_per_unit_cents") or 0) * quantity
        return {
            "labor_cost_cents": labor,
            "energy_cost_cents": 0,
            "depreciation_cost_cents": 0,
            "maintenance_cost_cents": 0,
            "waste_cost_cents": 0,
            "other_variable_cost_cents": 0,
            "variable_cost_cents": variable,
        }

    settings = get_cost_settings()
    labor_total_minutes_milli = labor_minutes * quantity
    machine_total_minutes_milli = machine_minutes * quantity
    labor = round(
        settings["labor_rate_per_hour_cents"] * labor_total_minutes_milli
        / 60_000
    )
    energy = round(
        settings["electricity_rate_per_kwh_cents"]
        * settings["machine_power_watts"]
        * machine_total_minutes_milli
        / 60_000_000
    )
    lifetime_hours = settings["machine_lifetime_hours"]
    depreciation = (
        round(
            settings["machine_purchase_cost_cents"]
            * machine_total_minutes_milli
            / (lifetime_hours * 60_000)
        )
        if lifetime_hours > 0 else 0
    )
    maintenance = round(
        settings["maintenance_cost_per_machine_hour_cents"]
        * machine_total_minutes_milli
        / 60_000
    )
    waste = round(
        material_cost_cents * settings["material_waste_basis_points"] / 10_000
    )
    other = other_cost_per_unit * quantity
    variable = energy + depreciation + maintenance + waste + other
    return {
        "labor_cost_cents": labor,
        "energy_cost_cents": energy,
        "depreciation_cost_cents": depreciation,
        "maintenance_cost_cents": maintenance,
        "waste_cost_cents": waste,
        "other_variable_cost_cents": other,
        "variable_cost_cents": variable,
    }
