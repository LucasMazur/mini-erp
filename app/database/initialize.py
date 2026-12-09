
from app.database.connection import get_connection


def initialize_database() -> None:
    """Aplica as migrações pendentes do banco de dados."""

    migrations = {
        1: [
            """
            CREATE TABLE categories (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                kind TEXT NOT NULL
                    CHECK (kind IN ('material', 'product')),
                active INTEGER NOT NULL DEFAULT 1
                    CHECK (active IN (0, 1)),
                UNIQUE (name, kind)
            )
            """,
            """
            CREATE TABLE units (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                symbol TEXT NOT NULL UNIQUE,
                dimension TEXT NOT NULL,
                factor_num INTEGER NOT NULL CHECK (factor_num > 0),
                factor_den INTEGER NOT NULL CHECK (factor_den > 0),
                is_base INTEGER NOT NULL DEFAULT 0
                    CHECK (is_base IN (0, 1)),
                active INTEGER NOT NULL DEFAULT 1
                    CHECK (active IN (0, 1))
            )
            """,
            """
            CREATE TABLE materials (
                id INTEGER PRIMARY KEY,
                code TEXT UNIQUE,
                name TEXT NOT NULL,
                category_id INTEGER,
                stock_unit_id INTEGER NOT NULL,
                active INTEGER NOT NULL DEFAULT 1
                    CHECK (active IN (0, 1)),
                notes TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (category_id)
                    REFERENCES categories(id) ON DELETE RESTRICT,
                FOREIGN KEY (stock_unit_id)
                    REFERENCES units(id) ON DELETE RESTRICT
            )
            """,
            """
            CREATE TABLE products (
                id INTEGER PRIMARY KEY,
                code TEXT UNIQUE,
                name TEXT NOT NULL,
                category_id INTEGER,
                stock_unit_id INTEGER NOT NULL,
                sale_price_cents INTEGER
                    CHECK (sale_price_cents IS NULL
                           OR sale_price_cents >= 0),
                active INTEGER NOT NULL DEFAULT 1
                    CHECK (active IN (0, 1)),
                notes TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (category_id)
                    REFERENCES categories(id) ON DELETE RESTRICT,
                FOREIGN KEY (stock_unit_id)
                    REFERENCES units(id) ON DELETE RESTRICT
            )
            """,
        ],
        2: [
            """
            CREATE TABLE suppliers (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                document TEXT,
                phone TEXT,
                email TEXT,
                address TEXT,
                notes TEXT,
                active INTEGER NOT NULL DEFAULT 1
                    CHECK (active IN (0, 1)),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """,
            """
            CREATE TABLE purchases (
                id INTEGER PRIMARY KEY,
                supplier_id INTEGER,
                purchase_date TEXT NOT NULL,
                invoice_number TEXT,
                freight_cents INTEGER NOT NULL DEFAULT 0
                    CHECK (freight_cents >= 0),
                discount_cents INTEGER NOT NULL DEFAULT 0
                    CHECK (discount_cents >= 0),
                notes TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (supplier_id)
                    REFERENCES suppliers(id) ON DELETE RESTRICT
            )
            """,
            """
            CREATE TABLE purchase_items (
                id INTEGER PRIMARY KEY,
                purchase_id INTEGER NOT NULL,
                material_id INTEGER NOT NULL,
                unit_id INTEGER NOT NULL,
                quantity_milli INTEGER NOT NULL
                    CHECK (quantity_milli > 0),
                unit_cost_cents INTEGER NOT NULL
                    CHECK (unit_cost_cents >= 0),
                line_total_cents INTEGER NOT NULL
                    CHECK (line_total_cents >= 0),
                material_name_snapshot TEXT NOT NULL,
                unit_symbol_snapshot TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (purchase_id)
                    REFERENCES purchases(id) ON DELETE RESTRICT,
                FOREIGN KEY (material_id)
                    REFERENCES materials(id) ON DELETE RESTRICT,
                FOREIGN KEY (unit_id)
                    REFERENCES units(id) ON DELETE RESTRICT
            )
            """,
        ],
        3: [
            """
            ALTER TABLE materials
            ADD COLUMN minimum_stock_quantity_milli INTEGER
            NOT NULL DEFAULT 0
            CHECK (minimum_stock_quantity_milli >= 0)
            """,
        ],
        4: [
            """
            CREATE TABLE stock_movements (
                id INTEGER PRIMARY KEY,

                material_id INTEGER,
                product_id INTEGER,

                movement_type TEXT NOT NULL CHECK (
                    movement_type IN (
                        'purchase',
                        'production_consumption',
                        'production_output',
                        'sale',
                        'adjustment_in',
                        'adjustment_out',
                        'reversal'
                    )
                ),

                quantity_milli INTEGER NOT NULL
                    CHECK (quantity_milli != 0),

                occurred_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                reference_type TEXT,
                reference_id INTEGER,
                notes TEXT,

                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

                CHECK (
                    (material_id IS NOT NULL AND product_id IS NULL)
                    OR
                    (material_id IS NULL AND product_id IS NOT NULL)
                ),

                CHECK (
                    movement_type = 'reversal'
                    OR
                    movement_type = 'adjustment_in'
                    OR
                    movement_type = 'adjustment_out'
                    OR
                    (movement_type IN ('purchase', 'production_output')
                     AND quantity_milli > 0)
                    OR
                    (movement_type IN ('production_consumption', 'sale')
                     AND quantity_milli < 0)
                ),

                CHECK (
                    movement_type NOT IN (
                        'purchase',
                        'production_consumption'
                    )
                    OR material_id IS NOT NULL
                ),

                CHECK (
                    movement_type NOT IN (
                        'production_output',
                        'sale'
                    )
                    OR product_id IS NOT NULL
                ),

                FOREIGN KEY (material_id)
                    REFERENCES materials(id) ON DELETE RESTRICT,

                FOREIGN KEY (product_id)
                    REFERENCES products(id) ON DELETE RESTRICT
            )
            """,
            """
            CREATE INDEX idx_stock_movements_material
            ON stock_movements(material_id, occurred_at)
            """,
            """
            CREATE INDEX idx_stock_movements_product
            ON stock_movements(product_id, occurred_at)
            """,
            """
            CREATE INDEX idx_stock_movements_reference
            ON stock_movements(reference_type, reference_id)
            """,
        ],
        5: [
            """
            ALTER TABLE stock_movements
            ADD COLUMN reversal_of_id INTEGER
            REFERENCES stock_movements(id) ON DELETE RESTRICT
            """,
            """
            CREATE UNIQUE INDEX idx_stock_movements_reversal
            ON stock_movements(reversal_of_id)
            WHERE reversal_of_id IS NOT NULL
            """,
        ],
        6: [
            """
            ALTER TABLE purchase_items
            ADD COLUMN landed_cost_cents INTEGER NOT NULL DEFAULT 0
            CHECK (landed_cost_cents >= 0)
            """,
            """
            ALTER TABLE stock_movements
            ADD COLUMN value_cents INTEGER NOT NULL DEFAULT 0
            """,
        ],
        7: [
            """
            CREATE TABLE product_recipes (
                id INTEGER PRIMARY KEY,
                product_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                is_default INTEGER NOT NULL DEFAULT 0
                    CHECK (is_default IN (0, 1)),
                active INTEGER NOT NULL DEFAULT 1
                    CHECK (active IN (0, 1)),
                notes TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (product_id)
                    REFERENCES products(id) ON DELETE RESTRICT
            )
            """,
            """
            CREATE UNIQUE INDEX idx_product_recipes_default
            ON product_recipes(product_id)
            WHERE is_default = 1 AND active = 1
            """,
            """
            CREATE TABLE recipe_versions (
                id INTEGER PRIMARY KEY,
                recipe_id INTEGER NOT NULL,
                version_number INTEGER NOT NULL
                    CHECK (version_number > 0),
                notes TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE (recipe_id, version_number),
                FOREIGN KEY (recipe_id)
                    REFERENCES product_recipes(id) ON DELETE RESTRICT
            )
            """,
            """
            CREATE TABLE recipe_items (
                id INTEGER PRIMARY KEY,
                recipe_version_id INTEGER NOT NULL,
                material_id INTEGER NOT NULL,
                quantity_milli INTEGER NOT NULL
                    CHECK (quantity_milli > 0),
                material_name_snapshot TEXT NOT NULL,
                unit_symbol_snapshot TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE (recipe_version_id, material_id),
                FOREIGN KEY (recipe_version_id)
                    REFERENCES recipe_versions(id) ON DELETE RESTRICT,
                FOREIGN KEY (material_id)
                    REFERENCES materials(id) ON DELETE RESTRICT
            )
            """,
            """
            CREATE INDEX idx_product_recipes_product
            ON product_recipes(product_id)
            """,
            """
            CREATE INDEX idx_recipe_versions_recipe
            ON recipe_versions(recipe_id, version_number)
            """,
            """
            CREATE INDEX idx_recipe_items_version
            ON recipe_items(recipe_version_id)
            """,
        ],
        8: [
            """
            ALTER TABLE recipe_versions
            ADD COLUMN finalized_at TEXT
            """,
            """
            CREATE TRIGGER prevent_insert_into_finalized_recipe
            BEFORE INSERT ON recipe_items
            WHEN EXISTS (
                SELECT 1
                FROM recipe_versions
                WHERE id = NEW.recipe_version_id
                  AND finalized_at IS NOT NULL
            )
            BEGIN
                SELECT RAISE(ABORT, 'Versão da receita já finalizada.');
            END
            """,
            """
            CREATE TRIGGER prevent_update_finalized_recipe_item
            BEFORE UPDATE ON recipe_items
            WHEN EXISTS (
                SELECT 1
                FROM recipe_versions
                WHERE id = OLD.recipe_version_id
                  AND finalized_at IS NOT NULL
            )
            OR EXISTS (
                SELECT 1
                FROM recipe_versions
                WHERE id = NEW.recipe_version_id
                  AND finalized_at IS NOT NULL
            )
            BEGIN
                SELECT RAISE(ABORT, 'Versão da receita já finalizada.');
            END
            """,
            """
            CREATE TRIGGER prevent_delete_from_finalized_recipe
            BEFORE DELETE ON recipe_items
            WHEN EXISTS (
                SELECT 1
                FROM recipe_versions
                WHERE id = OLD.recipe_version_id
                  AND finalized_at IS NOT NULL
            )
            BEGIN
                SELECT RAISE(ABORT, 'Versão da receita já finalizada.');
            END
            """,
            """
            CREATE TRIGGER prevent_update_finalized_recipe_version
            BEFORE UPDATE ON recipe_versions
            WHEN OLD.finalized_at IS NOT NULL
            BEGIN
                SELECT RAISE(ABORT, 'Versão da receita já finalizada.');
            END
            """,
            """
            CREATE TRIGGER prevent_delete_finalized_recipe_version
            BEFORE DELETE ON recipe_versions
            WHEN OLD.finalized_at IS NOT NULL
            BEGIN
                SELECT RAISE(ABORT, 'Versão da receita já finalizada.');
            END
            """,
        ],
        
        9: [
            """
            CREATE TABLE productions (
                id INTEGER PRIMARY KEY,
                product_id INTEGER NOT NULL,
                recipe_id INTEGER NOT NULL,
                recipe_version_id INTEGER NOT NULL,

                product_name_snapshot TEXT NOT NULL,
                recipe_name_snapshot TEXT NOT NULL,
                recipe_version_number INTEGER NOT NULL
                    CHECK (recipe_version_number > 0),

                quantity_milli INTEGER NOT NULL
                    CHECK (quantity_milli > 0),

                total_cost_cents INTEGER NOT NULL
                    CHECK (total_cost_cents >= 0),

                occurred_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                notes TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (product_id)
                    REFERENCES products(id) ON DELETE RESTRICT,

                FOREIGN KEY (recipe_id)
                    REFERENCES product_recipes(id) ON DELETE RESTRICT,

                FOREIGN KEY (recipe_version_id)
                    REFERENCES recipe_versions(id) ON DELETE RESTRICT
            )
            """,
            """
            CREATE TABLE production_items (
                id INTEGER PRIMARY KEY,
                production_id INTEGER NOT NULL,
                material_id INTEGER NOT NULL,

                quantity_milli INTEGER NOT NULL
                    CHECK (quantity_milli > 0),

                total_cost_cents INTEGER NOT NULL
                    CHECK (total_cost_cents >= 0),

                material_name_snapshot TEXT NOT NULL,
                unit_symbol_snapshot TEXT NOT NULL,

                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (production_id)
                    REFERENCES productions(id) ON DELETE RESTRICT,

                FOREIGN KEY (material_id)
                    REFERENCES materials(id) ON DELETE RESTRICT
            )
            """,
            """
            CREATE INDEX idx_productions_product
            ON productions(product_id, occurred_at)
            """,
            """
            CREATE INDEX idx_productions_recipe
            ON productions(recipe_id, recipe_version_id)
            """,
            """
            CREATE INDEX idx_production_items_production
            ON production_items(production_id)
            """,
            """
            CREATE INDEX idx_production_items_material
            ON production_items(material_id)
            """,
        ],
        10: [
            """
            CREATE TABLE sales (
                id INTEGER PRIMARY KEY,
                sale_date TEXT NOT NULL,
                subtotal_cents INTEGER NOT NULL CHECK (subtotal_cents >= 0),
                discount_cents INTEGER NOT NULL DEFAULT 0 CHECK (discount_cents >= 0),
                total_cents INTEGER NOT NULL CHECK (total_cents >= 0),
                payment_method TEXT NOT NULL,
                notes TEXT,
                reversed_at TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """,
            """
            CREATE TABLE sale_items (
                id INTEGER PRIMARY KEY,
                sale_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                quantity_milli INTEGER NOT NULL CHECK (quantity_milli > 0),
                unit_price_cents INTEGER NOT NULL CHECK (unit_price_cents >= 0),
                line_total_cents INTEGER NOT NULL CHECK (line_total_cents >= 0),
                product_name_snapshot TEXT NOT NULL,
                unit_symbol_snapshot TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (sale_id) REFERENCES sales(id) ON DELETE RESTRICT,
                FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE RESTRICT
            )
            """,
            """
            CREATE INDEX idx_sales_date ON sales(sale_date, id)
            """,
            """
            CREATE INDEX idx_sale_items_sale ON sale_items(sale_id)
            """,
            """
            CREATE INDEX idx_sale_items_product ON sale_items(product_id)
            """,
        ],
        11: [
            """
            ALTER TABLE products
            ADD COLUMN image_path TEXT
            """,
        ],
        12: [
            """
            CREATE TABLE financial_transactions (
                id INTEGER PRIMARY KEY,
                transaction_date TEXT NOT NULL,
                direction TEXT NOT NULL
                    CHECK (direction IN ('income', 'expense')),
                description TEXT NOT NULL,
                amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
                payment_method TEXT,
                category TEXT,
                origin TEXT NOT NULL
                    CHECK (origin IN (
                        'manual', 'purchase', 'sale',
                        'purchase_reversal', 'sale_reversal'
                    )),
                reference_id INTEGER,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """,
            """
            CREATE UNIQUE INDEX idx_financial_origin_reference
            ON financial_transactions(origin, reference_id)
            WHERE reference_id IS NOT NULL
            """,
            """
            CREATE INDEX idx_financial_transaction_date
            ON financial_transactions(transaction_date, direction)
            """,
        ],
        13: [
            """
            CREATE TABLE sellers (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                contact_name TEXT,
                phone TEXT,
                address TEXT,
                commission_type TEXT NOT NULL
                    CHECK (commission_type IN ('percentage', 'fixed')),
                commission_value INTEGER NOT NULL
                    CHECK (commission_value >= 0),
                active INTEGER NOT NULL DEFAULT 1
                    CHECK (active IN (0, 1)),
                notes TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """,
            """
            CREATE TABLE consignments (
                id INTEGER PRIMARY KEY,
                seller_id INTEGER NOT NULL,
                dispatch_date TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'open'
                    CHECK (status IN ('open', 'closed')),
                notes TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (seller_id) REFERENCES sellers(id) ON DELETE RESTRICT
            )
            """,
            """
            CREATE TABLE consignment_items (
                id INTEGER PRIMARY KEY,
                consignment_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                product_name_snapshot TEXT NOT NULL,
                unit_symbol_snapshot TEXT NOT NULL,
                delivered_quantity_milli INTEGER NOT NULL
                    CHECK (delivered_quantity_milli > 0),
                sold_quantity_milli INTEGER NOT NULL DEFAULT 0
                    CHECK (sold_quantity_milli >= 0),
                returned_quantity_milli INTEGER NOT NULL DEFAULT 0
                    CHECK (returned_quantity_milli >= 0),
                unit_price_cents INTEGER NOT NULL CHECK (unit_price_cents >= 0),
                unit_cost_cents_per_unit INTEGER NOT NULL
                    CHECK (unit_cost_cents_per_unit >= 0),
                FOREIGN KEY (consignment_id)
                    REFERENCES consignments(id) ON DELETE RESTRICT,
                FOREIGN KEY (product_id)
                    REFERENCES products(id) ON DELETE RESTRICT,
                CHECK (sold_quantity_milli + returned_quantity_milli
                       <= delivered_quantity_milli)
            )
            """,
            """
            CREATE TABLE consignment_settlements (
                id INTEGER PRIMARY KEY,
                consignment_id INTEGER NOT NULL,
                settlement_date TEXT NOT NULL,
                gross_cents INTEGER NOT NULL CHECK (gross_cents >= 0),
                commission_cents INTEGER NOT NULL CHECK (commission_cents >= 0),
                net_cents INTEGER NOT NULL CHECK (net_cents >= 0),
                commission_type_snapshot TEXT NOT NULL,
                commission_value_snapshot INTEGER NOT NULL,
                notes TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (consignment_id)
                    REFERENCES consignments(id) ON DELETE RESTRICT
            )
            """,
            """
            CREATE TABLE consignment_settlement_items (
                id INTEGER PRIMARY KEY,
                settlement_id INTEGER NOT NULL,
                consignment_item_id INTEGER NOT NULL,
                quantity_milli INTEGER NOT NULL CHECK (quantity_milli > 0),
                unit_price_cents INTEGER NOT NULL CHECK (unit_price_cents >= 0),
                line_total_cents INTEGER NOT NULL CHECK (line_total_cents >= 0),
                FOREIGN KEY (settlement_id)
                    REFERENCES consignment_settlements(id) ON DELETE RESTRICT,
                FOREIGN KEY (consignment_item_id)
                    REFERENCES consignment_items(id) ON DELETE RESTRICT
            )
            """,
            """
            CREATE TABLE consignment_returns (
                id INTEGER PRIMARY KEY,
                consignment_id INTEGER NOT NULL,
                consignment_item_id INTEGER NOT NULL,
                return_date TEXT NOT NULL,
                quantity_milli INTEGER NOT NULL CHECK (quantity_milli > 0),
                notes TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (consignment_id)
                    REFERENCES consignments(id) ON DELETE RESTRICT,
                FOREIGN KEY (consignment_item_id)
                    REFERENCES consignment_items(id) ON DELETE RESTRICT
            )
            """,
            """
            CREATE TABLE consignment_payments (
                id INTEGER PRIMARY KEY,
                consignment_id INTEGER NOT NULL,
                payment_date TEXT NOT NULL,
                amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
                payment_method TEXT,
                notes TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (consignment_id)
                    REFERENCES consignments(id) ON DELETE RESTRICT
            )
            """,
            "CREATE INDEX idx_consignments_seller ON consignments(seller_id, dispatch_date)",
            "CREATE INDEX idx_consignment_items_product ON consignment_items(product_id)",
            "CREATE INDEX idx_consignment_settlements_consignment ON consignment_settlements(consignment_id)",
            "CREATE INDEX idx_consignment_payments_consignment ON consignment_payments(consignment_id, payment_date)",
        ],

        14: [
            """
            ALTER TABLE sales
            ADD COLUMN consignment_settlement_id INTEGER
            REFERENCES consignment_settlements(id) ON DELETE RESTRICT
            """,
            """
            CREATE UNIQUE INDEX idx_sales_consignment_settlement
            ON sales(consignment_settlement_id)
            WHERE consignment_settlement_id IS NOT NULL
            """,
        ],
        15: [
            """
            UPDATE materials
            SET minimum_stock_quantity_milli = minimum_stock_quantity_milli * 1000
            """,
            """
            UPDATE purchase_items
            SET quantity_milli = quantity_milli * 1000
            """,
            """
            UPDATE stock_movements
            SET quantity_milli = quantity_milli * 1000
            """,
            """
            DROP TRIGGER IF EXISTS prevent_update_finalized_recipe_item
            """,
            """
            UPDATE recipe_items
            SET quantity_milli = quantity_milli * 1000
            """,
            """
            CREATE TRIGGER prevent_update_finalized_recipe_item
            BEFORE UPDATE ON recipe_items
            WHEN EXISTS (
                SELECT 1
                FROM recipe_versions
                WHERE id = OLD.recipe_version_id
                  AND finalized_at IS NOT NULL
            )
            OR EXISTS (
                SELECT 1
                FROM recipe_versions
                WHERE id = NEW.recipe_version_id
                  AND finalized_at IS NOT NULL
            )
            BEGIN
                SELECT RAISE(ABORT, 'Versão da receita já finalizada.');
            END
            """,
            """
            UPDATE productions
            SET quantity_milli = quantity_milli * 1000
            """,
            """
            UPDATE production_items
            SET quantity_milli = quantity_milli * 1000
            """,
            """
            UPDATE sale_items
            SET quantity_milli = quantity_milli * 1000
            """,
            """
            UPDATE consignment_items
            SET delivered_quantity_milli = delivered_quantity_milli * 1000,
                sold_quantity_milli = sold_quantity_milli * 1000,
                returned_quantity_milli = returned_quantity_milli * 1000
            """,
            """
            UPDATE consignment_settlement_items
            SET quantity_milli = quantity_milli * 1000
            """,
            """
            UPDATE consignment_returns
            SET quantity_milli = quantity_milli * 1000
            """,
        ],
        16: [
            """
            ALTER TABLE materials
            ADD COLUMN target_stock_quantity_milli INTEGER NOT NULL DEFAULT 0
                CHECK (target_stock_quantity_milli >= 0)
            """,
        ],
        17: [
            "CREATE TABLE code_sequences (entity TEXT PRIMARY KEY, prefix TEXT NOT NULL, last_value INTEGER NOT NULL CHECK (last_value >= 0))",
            "ALTER TABLE suppliers ADD COLUMN code TEXT",
            "ALTER TABLE categories ADD COLUMN code TEXT",
            "ALTER TABLE units ADD COLUMN code TEXT",
            "ALTER TABLE sellers ADD COLUMN code TEXT",
            "UPDATE materials SET code = NULL",
            "UPDATE materials SET code = 'MAT-' || printf('%06d', (SELECT COUNT(*) FROM materials m2 WHERE m2.id <= materials.id))",
            "UPDATE suppliers SET code = 'FOR-' || printf('%06d', (SELECT COUNT(*) FROM suppliers s2 WHERE s2.id <= suppliers.id))",
            "UPDATE categories SET code = 'CAT-' || printf('%06d', (SELECT COUNT(*) FROM categories c2 WHERE c2.id <= categories.id))",
            "UPDATE units SET code = 'UNI-' || printf('%06d', (SELECT COUNT(*) FROM units u2 WHERE u2.id <= units.id))",
            "UPDATE sellers SET code = 'LOJ-' || printf('%06d', (SELECT COUNT(*) FROM sellers s2 WHERE s2.id <= sellers.id))",
            "CREATE UNIQUE INDEX idx_materials_code ON materials(code)",
            "CREATE UNIQUE INDEX idx_suppliers_code ON suppliers(code)",
            "CREATE UNIQUE INDEX idx_categories_code ON categories(code)",
            "CREATE UNIQUE INDEX idx_units_code ON units(code)",
            "CREATE UNIQUE INDEX idx_sellers_code ON sellers(code)",
            "INSERT INTO code_sequences (entity, prefix, last_value) SELECT 'materials', 'MAT', COUNT(*) FROM materials",
            "INSERT INTO code_sequences (entity, prefix, last_value) SELECT 'suppliers', 'FOR', COUNT(*) FROM suppliers",
            "INSERT INTO code_sequences (entity, prefix, last_value) SELECT 'categories', 'CAT', COUNT(*) FROM categories",
            "INSERT INTO code_sequences (entity, prefix, last_value) SELECT 'units', 'UNI', COUNT(*) FROM units",
            "INSERT INTO code_sequences (entity, prefix, last_value) SELECT 'sellers', 'LOJ', COUNT(*) FROM sellers",
        ],
        18: [
            """
            CREATE TABLE financial_entries (
                id INTEGER PRIMARY KEY,
                entry_type TEXT NOT NULL
                    CHECK (entry_type IN ('receivable', 'payable')),
                description TEXT NOT NULL,
                category TEXT,
                amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
                due_date TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'settled', 'canceled')),
                settled_date TEXT,
                payment_method TEXT,
                transaction_id INTEGER UNIQUE
                    REFERENCES financial_transactions(id) ON DELETE RESTRICT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """,
            "CREATE INDEX idx_financial_entries_status_due ON financial_entries(status, due_date)",
        ],
        19: [
            """
            CREATE TABLE projects (
                id INTEGER PRIMARY KEY,
                code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                client_name TEXT,
                project_type TEXT NOT NULL DEFAULT 'cliente'
                    CHECK (project_type IN ('cliente', 'interno')),
                responsible TEXT,
                priority TEXT NOT NULL DEFAULT 'normal'
                    CHECK (priority IN ('baixa', 'normal', 'alta', 'urgente')),
                status TEXT NOT NULL DEFAULT 'entrada'
                    CHECK (status IN ('entrada', 'briefing', 'viabilidade', 'planejamento', 'em_execucao', 'testes', 'entrega', 'concluido', 'cancelado')),
                entry_date TEXT NOT NULL,
                target_date TEXT,
                objective TEXT,
                client_need TEXT,
                scope TEXT,
                deliverables TEXT,
                constraints TEXT,
                notes TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """,
            "CREATE INDEX idx_projects_status_priority_date ON projects(status, priority, target_date)",
            "CREATE INDEX idx_projects_client ON projects(client_name)",
        ],
        20: [
            """
            CREATE TABLE project_feasibility (
                id INTEGER PRIMARY KEY,
                project_id INTEGER NOT NULL UNIQUE,
                labor_hours_milli INTEGER NOT NULL DEFAULT 0 CHECK (labor_hours_milli >= 0),
                hourly_rate_cents INTEGER NOT NULL DEFAULT 0 CHECK (hourly_rate_cents >= 0),
                project_materials_cents INTEGER NOT NULL DEFAULT 0 CHECK (project_materials_cents >= 0),
                prototype_cost_cents INTEGER NOT NULL DEFAULT 0 CHECK (prototype_cost_cents >= 0),
                outsourced_cost_cents INTEGER NOT NULL DEFAULT 0 CHECK (outsourced_cost_cents >= 0),
                other_project_cost_cents INTEGER NOT NULL DEFAULT 0 CHECK (other_project_cost_cents >= 0),
                contingency_basis_points INTEGER NOT NULL DEFAULT 0 CHECK (contingency_basis_points >= 0),
                manufacturing_unit_cost_cents INTEGER NOT NULL DEFAULT 0 CHECK (manufacturing_unit_cost_cents >= 0),
                planned_quantity_milli INTEGER NOT NULL DEFAULT 1000 CHECK (planned_quantity_milli > 0),
                expected_sale_price_cents INTEGER NOT NULL DEFAULT 0 CHECK (expected_sale_price_cents >= 0),
                estimated_project_cost_cents INTEGER NOT NULL DEFAULT 0 CHECK (estimated_project_cost_cents >= 0),
                fully_loaded_unit_cost_cents INTEGER NOT NULL DEFAULT 0 CHECK (fully_loaded_unit_cost_cents >= 0),
                estimated_unit_profit_cents INTEGER NOT NULL DEFAULT 0,
                gross_margin_basis_points INTEGER,
                notes TEXT,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE RESTRICT
            )
            """,
        ],
        21: [
            """
            CREATE TABLE clients (
                id INTEGER PRIMARY KEY,
                code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                document TEXT,
                phone TEXT,
                email TEXT,
                address TEXT,
                notes TEXT,
                active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """,
            "CREATE INDEX idx_clients_name ON clients(name)",
            "CREATE INDEX idx_clients_document ON clients(document)",
            "ALTER TABLE projects ADD COLUMN client_id INTEGER REFERENCES clients(id) ON DELETE RESTRICT",
            """
            CREATE TABLE project_attachments (
                id INTEGER PRIMARY KEY,
                project_id INTEGER NOT NULL,
                category TEXT NOT NULL CHECK (category IN ('prototype', 'reference', 'deliverable', 'other')),
                original_name TEXT NOT NULL,
                stored_path TEXT NOT NULL,
                description TEXT,
                version_label TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE RESTRICT
            )
            """,
            "CREATE INDEX idx_project_attachments_project ON project_attachments(project_id, category, id)",
            """
            CREATE TABLE project_cost_items (
                id INTEGER PRIMARY KEY,
                project_id INTEGER NOT NULL,
                category TEXT NOT NULL CHECK (category IN ('material', 'labor', 'printing', 'equipment', 'energy', 'finishing', 'prototype', 'outsourced', 'other')),
                description TEXT NOT NULL,
                quantity_milli INTEGER NOT NULL DEFAULT 1000 CHECK (quantity_milli > 0),
                unit_label TEXT NOT NULL DEFAULT 'un',
                unit_cost_cents INTEGER NOT NULL DEFAULT 0 CHECK (unit_cost_cents >= 0),
                total_cost_cents INTEGER NOT NULL DEFAULT 0 CHECK (total_cost_cents >= 0),
                notes TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE RESTRICT
            )
            """,
            "CREATE INDEX idx_project_cost_items_project ON project_cost_items(project_id, category, id)",
            """
            CREATE TABLE project_quote_settings (
                id INTEGER PRIMARY KEY,
                project_id INTEGER NOT NULL UNIQUE,
                quote_number TEXT,
                quote_date TEXT,
                valid_days INTEGER NOT NULL DEFAULT 30 CHECK (valid_days > 0),
                delivery_term TEXT,
                payment_terms TEXT,
                warranty_terms TEXT,
                exclusions TEXT,
                approved_at TEXT,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE RESTRICT
            )
            """,
        ],
        22: [
            """
            CREATE TABLE project_quote_lines (
                id INTEGER PRIMARY KEY,
                project_id INTEGER NOT NULL,
                description TEXT NOT NULL,
                quantity_milli INTEGER NOT NULL DEFAULT 1000 CHECK (quantity_milli > 0),
                unit_label TEXT NOT NULL DEFAULT 'un',
                unit_price_cents INTEGER NOT NULL DEFAULT 0 CHECK (unit_price_cents >= 0),
                line_total_cents INTEGER NOT NULL DEFAULT 0 CHECK (line_total_cents >= 0),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE RESTRICT
            )
            """,
            "CREATE INDEX idx_project_quote_lines_project ON project_quote_lines(project_id, id)",
            """
            ALTER TABLE project_quote_settings
            ADD COLUMN company_name TEXT
            """,
            """
            ALTER TABLE project_quote_settings
            ADD COLUMN company_document TEXT
            """,
            """
            ALTER TABLE project_quote_settings
            ADD COLUMN company_contact TEXT
            """,
            """
            ALTER TABLE project_quote_settings
            ADD COLUMN company_address TEXT
            """,
        ],
        23: [
            """
            ALTER TABLE project_quote_settings
            ADD COLUMN target_margin_basis_points INTEGER NOT NULL DEFAULT 3500
            CHECK (target_margin_basis_points >= 0 AND target_margin_basis_points < 10000)
            """,
        ],
        24: [
            """
            ALTER TABLE project_quote_lines
            ADD COLUMN is_auto INTEGER NOT NULL DEFAULT 0
            CHECK (is_auto IN (0, 1))
            """,
        ],
        25: [
            """
            ALTER TABLE products
            ADD COLUMN labor_cost_per_unit_cents INTEGER NOT NULL DEFAULT 0
            CHECK (labor_cost_per_unit_cents >= 0)
            """,
            """
            ALTER TABLE products
            ADD COLUMN variable_cost_per_unit_cents INTEGER NOT NULL DEFAULT 0
            CHECK (variable_cost_per_unit_cents >= 0)
            """,
            """
            ALTER TABLE productions
            ADD COLUMN labor_cost_cents INTEGER NOT NULL DEFAULT 0
            CHECK (labor_cost_cents >= 0)
            """,
            """
            ALTER TABLE productions
            ADD COLUMN variable_cost_cents INTEGER NOT NULL DEFAULT 0
            CHECK (variable_cost_cents >= 0)
            """,
            "DROP INDEX IF EXISTS idx_project_cost_items_project",
            "ALTER TABLE project_cost_items RENAME TO project_cost_items_old",
            """
            CREATE TABLE project_cost_items (
                id INTEGER PRIMARY KEY,
                project_id INTEGER NOT NULL,
                category TEXT NOT NULL CHECK (category IN (
                    'material', 'labor', 'printing', 'equipment', 'energy',
                    'variable', 'finishing', 'prototype', 'outsourced', 'other'
                )),
                description TEXT NOT NULL,
                quantity_milli INTEGER NOT NULL DEFAULT 1000 CHECK (quantity_milli > 0),
                unit_label TEXT NOT NULL DEFAULT 'un',
                unit_cost_cents INTEGER NOT NULL DEFAULT 0 CHECK (unit_cost_cents >= 0),
                total_cost_cents INTEGER NOT NULL DEFAULT 0 CHECK (total_cost_cents >= 0),
                notes TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE RESTRICT
            )
            """,
            """
            INSERT INTO project_cost_items (
                id, project_id, category, description, quantity_milli,
                unit_label, unit_cost_cents, total_cost_cents, notes, created_at
            )
            SELECT id, project_id, category, description, quantity_milli,
                   unit_label, unit_cost_cents, total_cost_cents, notes, created_at
            FROM project_cost_items_old
            """,
            "DROP TABLE project_cost_items_old",
            "CREATE INDEX idx_project_cost_items_project ON project_cost_items(project_id, category, id)",
        ],
        26: [
            """
            CREATE TABLE IF NOT EXISTS app_settings (
                setting_key TEXT PRIMARY KEY,
                setting_value TEXT NOT NULL
            )
            """,
            """
            ALTER TABLE products
            ADD COLUMN labor_minutes_milli_per_unit INTEGER NOT NULL DEFAULT 0
            CHECK (labor_minutes_milli_per_unit >= 0)
            """,
            """
            ALTER TABLE products
            ADD COLUMN machine_minutes_milli_per_unit INTEGER NOT NULL DEFAULT 0
            CHECK (machine_minutes_milli_per_unit >= 0)
            """,
            """
            ALTER TABLE products
            ADD COLUMN other_variable_cost_per_unit_cents INTEGER NOT NULL DEFAULT 0
            CHECK (other_variable_cost_per_unit_cents >= 0)
            """,
        ],
        27: [
            """
            ALTER TABLE productions
            ADD COLUMN energy_cost_cents INTEGER NOT NULL DEFAULT 0
            CHECK (energy_cost_cents >= 0)
            """,
            """
            ALTER TABLE productions
            ADD COLUMN depreciation_cost_cents INTEGER NOT NULL DEFAULT 0
            CHECK (depreciation_cost_cents >= 0)
            """,
            """
            ALTER TABLE productions
            ADD COLUMN maintenance_cost_cents INTEGER NOT NULL DEFAULT 0
            CHECK (maintenance_cost_cents >= 0)
            """,
            """
            ALTER TABLE productions
            ADD COLUMN waste_cost_cents INTEGER NOT NULL DEFAULT 0
            CHECK (waste_cost_cents >= 0)
            """,
            """
            ALTER TABLE productions
            ADD COLUMN other_variable_cost_cents INTEGER NOT NULL DEFAULT 0
            CHECK (other_variable_cost_cents >= 0)
            """,
        ],
        28: [
            """
            ALTER TABLE project_feasibility
            ADD COLUMN filament_material_id INTEGER REFERENCES materials(id) ON DELETE RESTRICT
            """,
            """
            ALTER TABLE project_feasibility
            ADD COLUMN piece_weight_grams_milli INTEGER NOT NULL DEFAULT 0
            CHECK (piece_weight_grams_milli >= 0)
            """,
            """
            ALTER TABLE project_feasibility
            ADD COLUMN labor_minutes_milli_per_unit INTEGER NOT NULL DEFAULT 0
            CHECK (labor_minutes_milli_per_unit >= 0)
            """,
            """
            ALTER TABLE project_feasibility
            ADD COLUMN machine_minutes_milli_per_unit INTEGER NOT NULL DEFAULT 0
            CHECK (machine_minutes_milli_per_unit >= 0)
            """,
            """
            CREATE TABLE project_material_components (
                id INTEGER PRIMARY KEY,
                project_id INTEGER NOT NULL,
                material_id INTEGER NOT NULL,
                quantity_milli INTEGER NOT NULL CHECK (quantity_milli > 0),
                unit_cost_override_cents INTEGER
                    CHECK (unit_cost_override_cents IS NULL OR unit_cost_override_cents >= 0),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE RESTRICT,
                FOREIGN KEY (material_id) REFERENCES materials(id) ON DELETE RESTRICT
            )
            """,
            "CREATE INDEX idx_project_material_components_project ON project_material_components(project_id, id)",
        ],
            29: [
            """
            ALTER TABLE projects
            ADD COLUMN approval_status TEXT NOT NULL DEFAULT 'pending'
            CHECK (approval_status IN ('pending', 'approved', 'not_approved'))
            """,
            """
            ALTER TABLE projects
            ADD COLUMN approval_snapshot TEXT
            """,
            """
            ALTER TABLE projects
            ADD COLUMN product_id INTEGER REFERENCES products(id) ON DELETE RESTRICT
            """,
            """
            ALTER TABLE projects
            ADD COLUMN recipe_id INTEGER REFERENCES product_recipes(id) ON DELETE RESTRICT
            """,
            "UPDATE project_material_components SET unit_cost_override_cents=NULL",
        ],
    }
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version INTEGER PRIMARY KEY,
                applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        applied = {
            row["version"]
            for row in connection.execute(
                "SELECT version FROM schema_migrations"
            ).fetchall()
        }

        for version, statements in migrations.items():
            if version in applied:
                continue

            for statement in statements:
                connection.execute(statement)

            connection.execute(
                """
                INSERT INTO schema_migrations (version)
                VALUES (?)
                """,
                (version,),
            )


def get_database_version() -> int:
    """Retorna a última versão aplicada."""

    with get_connection() as connection:
        result = connection.execute(
            """
            SELECT MAX(version) AS version
            FROM schema_migrations
            """
        ).fetchone()

        return result["version"] or 0
