from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

from app.database.connection import get_connection
from app.services.project_service import get_project
from app.services.project_feasibility_service import get_project_feasibility
from app.services.project_cost_service import list_project_cost_items
from app.services.project_attachment_service import list_project_attachments
from app.services.cost_settings_service import get_cost_settings
from app.services.project_composition_service import (
    calculate_project_manufacturing_cost, calculate_project_composition_costs,
    list_project_components,
)


def _money(cents: int) -> str:
    value = int(cents or 0) / 100
    return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _date_br(value: str | None) -> str:
    if not value:
        return "—"
    try:
        return date.fromisoformat(value).strftime("%d/%m/%Y")
    except ValueError:
        return value


def _quote_settings(project_id: int) -> dict:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM project_quote_settings WHERE project_id=?",
            (project_id,),
        ).fetchone()
    return dict(row) if row else {}


def save_project_quote_settings(project_id: int, **values) -> None:
    if not get_project(project_id):
        raise ValueError("Projeto não encontrado.")
    valid_days = int(values.get("valid_days", 30))
    if valid_days <= 0:
        raise ValueError("A validade do orçamento deve ser maior que zero.")
    quote_number = values.get("quote_number") or f"{get_project(project_id)['code']}-ORC"
    with get_connection() as connection:
        connection.execute(
            """INSERT INTO project_quote_settings (
                project_id, quote_number, quote_date, valid_days, delivery_term,
                payment_terms, warranty_terms, exclusions, company_name,
                company_document, company_contact, company_address,
                target_margin_basis_points
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(project_id) DO UPDATE SET
                quote_number=excluded.quote_number, quote_date=excluded.quote_date,
                valid_days=excluded.valid_days, delivery_term=excluded.delivery_term,
                payment_terms=excluded.payment_terms, warranty_terms=excluded.warranty_terms,
                exclusions=excluded.exclusions, company_name=excluded.company_name,
                company_document=excluded.company_document, company_contact=excluded.company_contact,
                company_address=excluded.company_address,
                target_margin_basis_points=excluded.target_margin_basis_points,
                updated_at=CURRENT_TIMESTAMP""",
            (
                project_id, quote_number, values.get("quote_date") or date.today().isoformat(),
                valid_days, values.get("delivery_term") or None,
                values.get("payment_terms") or None, values.get("warranty_terms") or None,
                values.get("exclusions") or None, values.get("company_name") or None,
                values.get("company_document") or None, values.get("company_contact") or None,
                values.get("company_address") or None,
                max(0, min(9999, int(values.get("target_margin_basis_points", 3500)))),
            ),
        )


def add_project_quote_line(project_id: int, description: str, quantity_milli: int,
                           unit_label: str, unit_price_cents: int) -> int:
    description = (description or "").strip()
    quantity_milli = int(quantity_milli)
    unit_price_cents = int(unit_price_cents)
    if not description:
        raise ValueError("Informe a descrição do item do orçamento.")
    if quantity_milli <= 0 or unit_price_cents < 0:
        raise ValueError("Quantidade ou preço inválido.")
    total = (quantity_milli * unit_price_cents + 500) // 1000
    # Persist the automatic base line before adding optional commercial items.
    with get_connection() as connection:
        existing = connection.execute(
            "SELECT 1 FROM project_quote_lines WHERE project_id=? LIMIT 1",
            (project_id,),
        ).fetchone()
    if existing is None:
        preview = get_project_quote_preview(project_id)
        for base_line in preview["lines"]:
            with get_connection() as connection:
                connection.execute(
                    """INSERT INTO project_quote_lines
                    (project_id, description, quantity_milli, unit_label,
                     unit_price_cents, line_total_cents, is_auto)
                    VALUES (?, ?, ?, ?, ?, ?, 1)""",
                    (project_id, base_line["description"],
                     base_line["quantity_milli"], base_line.get("unit_label") or "un",
                     base_line["unit_price_cents"], base_line["line_total_cents"]),
                )
    with get_connection() as connection:
        cursor = connection.execute(
            """INSERT INTO project_quote_lines
            (project_id, description, quantity_milli, unit_label,
             unit_price_cents, line_total_cents)
            VALUES (?, ?, ?, ?, ?, ?)""",
            (project_id, description, quantity_milli, unit_label or "un",
             unit_price_cents, total),
        )
        return cursor.lastrowid


def delete_project_quote_line(line_id: int) -> None:
    with get_connection() as connection:
        cursor = connection.execute(
            "DELETE FROM project_quote_lines WHERE id=?", (line_id,)
        )
        if not cursor.rowcount:
            raise ValueError("Item do orçamento não encontrado.")


def _get_quote_lines(project_id: int, project: dict, feasibility: dict | None,
                      suggested_unit_price_cents: int) -> list[dict]:
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM project_quote_lines WHERE project_id=? ORDER BY id",
            (project_id,),
        ).fetchall()
    if rows:
        result = []
        for row in rows:
            item = dict(row)
            if item.get("is_auto"):
                quantity = int(item["quantity_milli"])
                item["unit_price_cents"] = suggested_unit_price_cents
                item["line_total_cents"] = (
                    quantity * suggested_unit_price_cents + 500
                ) // 1000
                with get_connection() as connection:
                    connection.execute(
                        """UPDATE project_quote_lines SET unit_price_cents=?,
                        line_total_cents=? WHERE id=? AND is_auto=1""",
                        (item["unit_price_cents"], item["line_total_cents"], item["id"]),
                    )
            result.append(item)
        return result
    if suggested_unit_price_cents <= 0:
        return []
    quantity = int((feasibility or {}).get("planned_quantity_milli") or 1000)
    total = (quantity * suggested_unit_price_cents + 500) // 1000
    return [{
        "description": f"Desenvolvimento e fabricação: {project['name']}",
        "quantity_milli": quantity,
        "unit_label": "un",
        "unit_price_cents": suggested_unit_price_cents,
        "line_total_cents": total,
    }]


def get_project_quote_preview(project_id: int) -> dict:
    project = get_project(project_id)
    if not project:
        raise ValueError("Projeto não encontrado.")
    feasibility = get_project_feasibility(project_id)
    if feasibility:
        feasibility["project_id"] = project_id
    settings = _quote_settings(project_id)
    cost_items = list_project_cost_items(project_id)
    itemized_cost = sum(item["total_cost_cents"] for item in cost_items)
    contingency_bps = int((feasibility or {}).get("contingency_basis_points") or 0)
    contingency_cost = (itemized_cost * contingency_bps + 5000) // 10000
    itemized_total = itemized_cost + contingency_cost
    planned_quantity = int((feasibility or {}).get("planned_quantity_milli") or 1000)
    components = list_project_components(project_id)
    composition = calculate_project_composition_costs(
        (feasibility or {}).get("filament_material_id"),
        (feasibility or {}).get("piece_weight_grams_milli", 0),
        components,
    )
    has_new_cost_model = bool(
        (feasibility or {}).get("filament_material_id")
        or (feasibility or {}).get("piece_weight_grams_milli")
        or components
        or (feasibility or {}).get("labor_minutes_milli_per_unit")
        or (feasibility or {}).get("machine_minutes_milli_per_unit")
    )
    if has_new_cost_model and feasibility:
        manufacturing = calculate_project_manufacturing_cost(
            feasibility, components=components
        )
        unit_manufacturing_cost = manufacturing["total_unit_cost_cents"]
    else:
        manufacturing = None
        unit_manufacturing_cost = int(
            (feasibility or {}).get("manufacturing_unit_cost_cents") or 0
        )
    fixed_project_cost = int(
        (feasibility or {}).get("estimated_project_cost_cents") or 0
    )
    cost_basis = (
        fixed_project_cost + itemized_total
        + (unit_manufacturing_cost * planned_quantity + 500) // 1000
    )
    unit_cost_basis = (cost_basis * 1000 + planned_quantity // 2) // planned_quantity
    target_margin_bps = max(0, min(9999, int(
        settings.get("target_margin_basis_points")
        if settings.get("target_margin_basis_points") is not None else 3500
    )))
    cost_settings = get_cost_settings()
    commercial_fee_bps = (
        cost_settings["payment_fee_basis_points"]
        + cost_settings["marketplace_fee_basis_points"]
        + cost_settings["sales_tax_basis_points"]
    )
    available_bps = 10000 - target_margin_bps - commercial_fee_bps
    pricing_warning = None
    if available_bps <= 0:
        suggested_price = 0
        pricing_warning = (
            "A margem alvo somada às taxas comerciais precisa ser inferior a 100%."
        )
    else:
        suggested_price = (
            (unit_cost_basis * 10000 + available_bps // 2) // available_bps
            if unit_cost_basis > 0 else 0
        )
    manual_price = int((feasibility or {}).get("expected_sale_price_cents") or 0)
    selected_unit_price = manual_price or suggested_price
    if manual_price > 0:
        pricing_warning = None
    commercial_fees_per_unit = (
        (selected_unit_price * commercial_fee_bps + 5000) // 10000
    )

    lines = _get_quote_lines(project_id, project, feasibility, selected_unit_price)
    total = sum(line["line_total_cents"] for line in lines)
    quote_date = settings.get("quote_date") or date.today().isoformat()
    valid_days = int(settings.get("valid_days") or 30)
    valid_until = date.fromisoformat(quote_date) + timedelta(days=valid_days)
    client = None
    if project.get("client_id"):
        with get_connection() as connection:
            row = connection.execute(
                "SELECT * FROM clients WHERE id=?", (project["client_id"],)
            ).fetchone()
        client = dict(row) if row else None
    itemized_unit_cost = unit_cost_basis
    itemized_unit_profit = (
        selected_unit_price - itemized_unit_cost - commercial_fees_per_unit
    )
    itemized_margin = (
        (itemized_unit_profit * 10000 + selected_unit_price // 2) // selected_unit_price
        if selected_unit_price > 0 else None
    )
    return {
        "project": project, "client": client, "feasibility": feasibility,
        "settings": settings, "lines": lines, "total_cents": total,
        "quote_date": quote_date, "valid_until": valid_until.isoformat(),
        "cost_items": cost_items, "itemized_cost_cents": itemized_cost,
        "itemized_contingency_cents": contingency_cost,
        "itemized_total_cost_cents": cost_basis,
        "itemized_unit_cost_cents": itemized_unit_cost,
        "composition": composition,
        "manufacturing_costs": manufacturing,
        "unit_manufacturing_cost_cents": unit_manufacturing_cost,
        "suggested_unit_price_cents": suggested_price,
        "selected_unit_price_cents": selected_unit_price,
        "target_margin_basis_points": target_margin_bps,
        "commercial_fee_basis_points": commercial_fee_bps,
        "commercial_fees_per_unit_cents": commercial_fees_per_unit,
        "pricing_warning": pricing_warning,
        "itemized_unit_profit_cents": itemized_unit_profit,
        "itemized_margin_basis_points": itemized_margin,
        "attachments": list_project_attachments(project_id),
    }


def generate_project_quote_pdf(project_id: int, output_path: str) -> Path:
    data = get_project_quote_preview(project_id)
    if data.get("pricing_warning") and data["selected_unit_price_cents"] <= 0:
        raise ValueError(data["pricing_warning"])
    project, client, settings = data["project"], data["client"], data["settings"]
    destination = Path(output_path).expanduser().resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="QuoteTitle", parent=styles["Title"], fontName="Helvetica-Bold",
        fontSize=20, leading=24, alignment=TA_LEFT, textColor=colors.HexColor("#25213a"),
        spaceAfter=3 * mm,
    ))
    styles.add(ParagraphStyle(
        name="SmallText", parent=styles["BodyText"], fontSize=8.5, leading=11,
    ))
    styles.add(ParagraphStyle(
        name="RightText", parent=styles["BodyText"], alignment=TA_RIGHT,
    ))
    styles.add(ParagraphStyle(
        name="SectionHeading", parent=styles["Heading2"], fontSize=11,
        leading=14, textColor=colors.HexColor("#4d3c87"), spaceBefore=4 * mm,
        spaceAfter=2 * mm,
    ))

    doc = SimpleDocTemplate(
        str(destination), pagesize=A4, rightMargin=17 * mm, leftMargin=17 * mm,
        topMargin=16 * mm, bottomMargin=16 * mm, title=f"Orçamento {project['code']}",
        author=settings.get("company_name") or "Proposta comercial",
    )
    story = []
    company = settings.get("company_name") or ""
    if company:
        story.append(Paragraph(escape(company), styles["Heading2"]))
    company_details = [
        settings.get("company_document"), settings.get("company_contact"),
        settings.get("company_address"),
    ]
    for detail in company_details:
        if detail:
            story.append(Paragraph(escape(detail), styles["SmallText"]))
    story.append(Spacer(1, 5 * mm))
    story.append(Paragraph("ORÇAMENTO / PROPOSTA COMERCIAL", styles["QuoteTitle"]))
    story.append(Paragraph(
        f"<b>Proposta:</b> {escape(settings.get('quote_number') or project['code'] + '-ORC')} "
        f"&nbsp;&nbsp; <b>Data:</b> {_date_br(data['quote_date'])} "
        f"&nbsp;&nbsp; <b>Validade:</b> até {_date_br(data['valid_until'])}",
        styles["SmallText"],
    ))
    story.append(Spacer(1, 4 * mm))

    client_name = client.get("name") if client else (
        project.get("client_display_name") or project.get("client_name") or "Cliente não informado"
    )
    customer_rows = [[
        Paragraph("<b>Cliente</b>", styles["SmallText"]),
        Paragraph(escape(client_name), styles["BodyText"]),
    ]]
    if client:
        for label, key in (("Documento", "document"), ("Contato", "phone"),
                            ("E-mail", "email"), ("Endereço", "address")):
            if client.get(key):
                customer_rows.append([
                    Paragraph(f"<b>{label}</b>", styles["SmallText"]),
                    Paragraph(escape(client[key]), styles["SmallText"]),
                ])
    customer = Table(customer_rows, colWidths=[25 * mm, 145 * mm])
    customer.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f4f3f8")),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#d7d3e3")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(customer)
    story.append(Paragraph("Projeto e escopo", styles["SectionHeading"]))
    story.append(Paragraph(f"<b>{escape(project['name'])}</b>", styles["BodyText"]))
    for label, key in (("Objetivo", "objective"), ("Escopo", "scope"),
                        ("Entregáveis", "deliverables"), ("Prazo", "target_date")):
        value = project.get(key)
        if value:
            story.append(Paragraph(f"<b>{label}:</b> {escape(_date_br(str(value)) if key == 'target_date' else str(value))}", styles["SmallText"]))
    story.append(Spacer(1, 3 * mm))

    composition = data.get("composition") or {}
    spec_lines = []
    if composition.get("filament_name"):
        spec_lines.append(
            f"Material principal: {composition['filament_name']} • "
            f"peso estimado: {composition.get('piece_weight_grams_milli', 0) / 1000:g} g"
        )
    for component in composition.get("components", []):
        spec_lines.append(
            f"{component['name']} — {component['quantity_milli'] / 1000:g} "
            f"{component.get('unit_symbol') or 'un'} por peça"
        )
    if spec_lines:
        story.append(Paragraph("Especificação da peça", styles["SectionHeading"]))
        for line in spec_lines:
            story.append(Paragraph(escape(line), styles["SmallText"]))
        story.append(Spacer(1, 2 * mm))

    story.append(Paragraph("Itens do orçamento", styles["SectionHeading"]))
    rows = [[
        Paragraph("<b>Descrição</b>", styles["SmallText"]),
        Paragraph("<b>Qtd.</b>", styles["SmallText"]),
        Paragraph("<b>Preço unit.</b>", styles["SmallText"]),
        Paragraph("<b>Total</b>", styles["SmallText"]),
    ]]
    for line in data["lines"]:
        qty = line["quantity_milli"] / 1000
        rows.append([
            Paragraph(escape(line["description"]), styles["SmallText"]),
            Paragraph(f"{qty:g} {escape(line.get('unit_label') or 'un')}", styles["SmallText"]),
            Paragraph(_money(line["unit_price_cents"]), styles["SmallText"]),
            Paragraph(_money(line["line_total_cents"]), styles["SmallText"]),
        ])
    rows.append([
        Paragraph("<b>VALOR TOTAL</b>", styles["SmallText"]), "",
        "", Paragraph(f"<b>{_money(data['total_cents'])}</b>", styles["RightText"]),
    ])
    quote_table = Table(rows, colWidths=[91 * mm, 24 * mm, 28 * mm, 27 * mm], repeatRows=1)
    quote_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e9e6f3")),
        ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#f4f3f8")),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#d6d2e0")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(quote_table)

    terms = [
        ("Prazo de entrega", settings.get("delivery_term") or (
            f"Data prevista: {project['target_date']}" if project.get("target_date") else "A combinar"
        )),
        ("Condições de pagamento", settings.get("payment_terms") or "A combinar"),
        ("Garantia", settings.get("warranty_terms")),
        ("Exclusões / observações", settings.get("exclusions")),
    ]
    if any(value for _, value in terms):
        story.append(Paragraph("Condições comerciais", styles["SectionHeading"]))
        for label, value in terms:
            if value:
                story.append(Paragraph(f"<b>{label}:</b> {escape(str(value))}", styles["SmallText"]))
    reference_files = [
        item for item in data["attachments"]
        if item["category"] in ("prototype", "reference", "deliverable")
    ]
    if reference_files:
        story.append(Paragraph("Arquivos de referência vinculados", styles["SectionHeading"]))
        for item in reference_files:
            category = {
                "prototype": "Protótipo",
                "reference": "Referência",
                "deliverable": "Entregável",
            }.get(item["category"], item["category"])
            details = f"{category}: {item['original_name']}"
            if item.get("version_label"):
                details += f" • {item['version_label']}"
            if item.get("description"):
                details += f" • {item['description']}"
            story.append(Paragraph(escape(details), styles["SmallText"]))
    story.append(Spacer(1, 8 * mm))
    story.append(Paragraph("Aprovação do cliente", styles["SectionHeading"]))
    signature = Table([
        ["Nome: __________________________________", "Data: ____/____/________"],
        ["Assinatura: _____________________________", " "],
    ], colWidths=[100 * mm, 70 * mm])
    signature.setStyle(TableStyle([
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(signature)

    def footer(canvas, document):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.grey)
        canvas.drawString(17 * mm, 9 * mm, f"Projeto {project['code']} • Proposta {settings.get('quote_number') or project['code'] + '-ORC'}")
        canvas.drawRightString(A4[0] - 17 * mm, 9 * mm, f"Página {document.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return destination
