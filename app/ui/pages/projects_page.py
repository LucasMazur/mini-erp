from PySide6.QtCore import Qt, QDate
from PySide6.QtWidgets import (
    QComboBox, QDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox, QPushButton, QTableWidget, QTableWidgetItem, QTextEdit,
    QVBoxLayout, QWidget, QDateEdit, QTabWidget, QDoubleSpinBox, QCheckBox,
    QScrollArea,
)
from app.services.project_service import (
    create_project, update_project, list_projects, get_project,
    PROJECT_STATUSES, PROJECT_PRIORITIES,
)
from app.services.client_service import get_client, list_clients
from app.ui.pages.client_form import ClientForm
from app.ui.pages.clients_dialog import ClientsDialog
from app.ui.pages.project_workspace_dialog import ProjectWorkspaceDialog
from app.services.project_feasibility_service import (
    calculate_feasibility, get_project_feasibility, save_project_feasibility,
)
from app.services.project_composition_service import (
    list_project_components, save_project_components,
    calculate_project_manufacturing_cost, calculate_project_composition_costs,
)
from app.services.material_service import list_materials
from app.services.stock_service import get_stock_valuation
from app.services.project_launch_service import (
    APPROVAL_APPROVED, APPROVAL_NOT_APPROVED, get_project_launch_status,
    is_project_approval_current, launch_approved_project, set_project_approval,
)
from app.services.cost_settings_service import get_cost_settings

STATUS_LABELS = {
    "entrada": "Entrada", "briefing": "Briefing", "viabilidade": "Viabilidade",
    "planejamento": "Planejamento", "em_execucao": "Em execução",
    "testes": "Testes", "entrega": "Entrega", "concluido": "Concluído",
    "cancelado": "Cancelado",
}


class ProjectComponentForm(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Adicionar componente da peça")
        self.resize(560, 300)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.material = QComboBox()
        self.material.addItem("Selecione um material", None)
        self.materials = {}
        for item in list_materials():
            self.materials[item["id"]] = item
            self.material.addItem(
                f"{item['code']} • {item['name']}", item["id"]
            )
        self.quantity_label = QLabel("Quantidade por peça")
        self.quantity = QDoubleSpinBox()
        self.quantity.setRange(0.001, 999999)
        self.quantity.setDecimals(3)
        self.quantity.setValue(1)
        self.unit_info = QLabel("Unidade: —")
        self.cost_info = QLabel("Custo médio: selecione um material")
        self.cost_info.setWordWrap(True)
        form.addRow("Material / componente", self.material)
        form.addRow(self.quantity_label, self.quantity)
        form.addRow("Unidade cadastrada", self.unit_info)
        form.addRow("Custo vindo do estoque", self.cost_info)
        layout.addLayout(form)
        hint = QLabel(
            "A unidade e o custo são obtidos do cadastro de materiais e das compras. "
            "Não é necessário informar preço manual."
        )
        hint.setWordWrap(True)
        hint.setObjectName("page_subtitle")
        layout.addWidget(hint)
        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = QPushButton("Cancelar")
        cancel.clicked.connect(self.reject)
        self.save_button = QPushButton("Adicionar componente")
        self.save_button.setObjectName("primary_button")
        self.save_button.setEnabled(False)
        self.save_button.clicked.connect(self.accept)
        buttons.addWidget(cancel)
        buttons.addWidget(self.save_button)
        layout.addLayout(buttons)
        self.material.currentIndexChanged.connect(self._update_material_info)
        self._update_material_info()

    @staticmethod
    def _format_brl(cents):
        value = cents / 100
        return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

    def _update_material_info(self, *_):
        material_id = self.material.currentData()
        material = self.materials.get(material_id)
        if not material:
            self.quantity_label.setText("Quantidade por peça")
            self.unit_info.setText("Unidade: —")
            self.cost_info.setText("Custo médio: selecione um material")
            return
        symbol = material.get("unit_symbol") or "un"
        self.quantity_label.setText(f"Quantidade por peça ({symbol})")
        self.unit_info.setText(
            f"{material.get('unit_name') or 'Unidade'} ({symbol})"
        )
        valuation = get_stock_valuation("material", int(material_id))
        average = valuation["average_cost_cents_per_milli"]
        unit_cost_cents = round(float(average) * 1000)
        has_cost = valuation["quantity_milli"] > 0 and unit_cost_cents > 0
        self.save_button.setEnabled(has_cost)
        if not has_cost:
            self.cost_info.setText(
                "Sem custo médio válido no estoque. Registre uma compra desse material."
            )
        else:
            balance = valuation["quantity_milli"] / 1000
            self.cost_info.setText(
                f"Custo médio: {self._format_brl(unit_cost_cents)} / {symbol} "
                f"• Saldo atual: {balance:g} {symbol}"
            )


class ProjectForm(QDialog):
    def __init__(self, parent=None, project=None):
        super().__init__(parent)
        self.project = project
        self._legacy_client_name = None
        self.setWindowTitle("Editar projeto" if project else "Novo projeto")
        self.resize(760, 780)
        layout = QVBoxLayout(self)
        title = QLabel(self.windowTitle())
        title.setObjectName("page_title")
        layout.addWidget(title)
        subtitle = QLabel("Registre a demanda, alinhe expectativas e documente o briefing inicial.")
        subtitle.setObjectName("page_subtitle")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        tabs = QTabWidget()
        layout.addWidget(tabs, 1)
        basic = QWidget()
        form = QFormLayout(basic)
        self.code = QLineEdit()
        self.code.setReadOnly(True)
        self.code.setPlaceholderText("Gerado automaticamente")
        form.addRow("Código", self.code)
        self.name = QLineEdit()
        self.name.setPlaceholderText("Ex.: Desenvolvimento de suporte personalizado")
        form.addRow("Nome do projeto *", self.name)
        client_row = QHBoxLayout()
        self.client_link = QComboBox()
        self.client_link.addItem("— Sem cliente cadastrado —", None)
        self._load_clients()
        client_row.addWidget(self.client_link, 1)
        add_client = QPushButton("+ Cadastrar cliente")
        add_client.clicked.connect(self._new_client)
        client_row.addWidget(add_client)
        form.addRow("Cliente cadastrado", client_row)
        self.kind = QComboBox()
        self.kind.addItem("Projeto para cliente", "cliente")
        self.kind.addItem("Projeto interno", "interno")
        form.addRow("Tipo", self.kind)
        self.responsible = QLineEdit()
        form.addRow("Responsável", self.responsible)
        self.priority = QComboBox()
        for value in PROJECT_PRIORITIES:
            self.priority.addItem(value.capitalize(), value)
        form.addRow("Prioridade", self.priority)
        self.status = QComboBox()
        for value in PROJECT_STATUSES:
            self.status.addItem(STATUS_LABELS[value], value)
        form.addRow("Etapa atual", self.status)
        self.target_date_enabled = QCheckBox("Definir prazo")
        self.target_date = QDateEdit()
        self.target_date.setCalendarPopup(True)
        self.target_date.setDisplayFormat("dd/MM/yyyy")
        self.target_date.setDate(QDate.currentDate())
        self.target_date.setEnabled(False)
        target_row = QHBoxLayout()
        target_row.addWidget(self.target_date)
        target_row.addWidget(self.target_date_enabled)
        target_row.addStretch()
        self.target_date_enabled.toggled.connect(self.target_date.setEnabled)
        form.addRow("Prazo desejado", target_row)
        self.entry_date = QDateEdit()
        self.entry_date.setCalendarPopup(True)
        self.entry_date.setDisplayFormat("dd/MM/yyyy")
        self.entry_date.setDate(QDate.currentDate())
        form.addRow("Data de entrada *", self.entry_date)
        tabs.addTab(basic, "Dados do projeto")

        brief = QWidget()
        brief_form = QFormLayout(brief)
        self.objective = QTextEdit()
        self.objective.setPlaceholderText("O que o projeto pretende alcançar?")
        self.need = QTextEdit()
        self.need.setPlaceholderText("Qual problema ou necessidade do cliente?")
        self.scope = QTextEdit()
        self.scope.setPlaceholderText("O que está incluído e o que fica fora?")
        self.deliverables = QTextEdit()
        self.deliverables.setPlaceholderText("Quais arquivos, peças, relatórios ou produtos serão entregues?")
        self.constraints = QTextEdit()
        self.constraints.setPlaceholderText("Restrições técnicas, dimensões, materiais, orçamento, normas...")
        self.notes = QTextEdit()
        self.notes.setPlaceholderText("Referências, links, observações e detalhes adicionais")
        for widget in (self.objective, self.need, self.scope, self.deliverables, self.constraints, self.notes):
            widget.setMinimumHeight(75)
        brief_form.addRow("Objetivo", self.objective)
        brief_form.addRow("Necessidade / briefing", self.need)
        brief_form.addRow("Escopo", self.scope)
        brief_form.addRow("Entregáveis", self.deliverables)
        brief_form.addRow("Restrições", self.constraints)
        brief_form.addRow("Observações", self.notes)
        tabs.addTab(brief, "Briefing")

        feasibility_content = QWidget()
        feasibility_layout = QVBoxLayout(feasibility_content)
        feasibility_form = QFormLayout()
        self.filament_material = QComboBox()
        self.filament_material.addItem("Selecione o material principal", None)
        for material in list_materials():
            self.filament_material.addItem(
                f"{material['code']} • {material['name']} ({material['unit_symbol']})",
                material["id"],
            )
        self.piece_weight = QDoubleSpinBox()
        self.piece_weight.setRange(0, 999999)
        self.piece_weight.setDecimals(3)
        self.piece_weight.setSuffix(" g")
        self.piece_weight.setToolTip("Peso estimado de filamento utilizado em uma peça.")
        feasibility_form.addRow("Matéria-prima principal", self.filament_material)
        self.primary_material_info = QLabel("Custo médio: selecione uma matéria-prima")
        self.primary_material_info.setWordWrap(True)
        feasibility_form.addRow("Custo da matéria-prima", self.primary_material_info)
        feasibility_form.addRow("Peso da peça", self.piece_weight)

        self.components_table = QTableWidget(0, 5)
        self.components_table.setHorizontalHeaderLabels(
            ["Componente / ferragem", "Qtd. por peça", "Unidade", "Custo unitário", "Custo por peça"]
        )
        self.components_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.components_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.components_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.components_table.verticalHeader().setVisible(False)
        self.components_table.setMaximumHeight(145)
        component_actions = QHBoxLayout()
        add_component = QPushButton("+ Adicionar componente")
        add_component.clicked.connect(self._add_component)
        remove_component = QPushButton("Excluir componente")
        remove_component.clicked.connect(self._remove_component)
        component_actions.addWidget(add_component)
        component_actions.addWidget(remove_component)
        component_actions.addStretch()
        feasibility_layout.addLayout(feasibility_form)
        feasibility_layout.addWidget(QLabel("Estrutura da peça (argolas, ganchos, correntes, tags etc.)"))
        feasibility_layout.addWidget(self.components_table)
        feasibility_layout.addLayout(component_actions)

        self.labor_minutes = QDoubleSpinBox()
        self.labor_minutes.setRange(0, 999999)
        self.labor_minutes.setDecimals(2)
        self.labor_minutes.setSuffix(" min/peça")
        feasibility_form.addRow("Mão de obra direta por peça", self.labor_minutes)
        self.machine_minutes = QDoubleSpinBox()
        self.machine_minutes.setRange(0, 999999)
        self.machine_minutes.setDecimals(2)
        self.machine_minutes.setSuffix(" min/peça")
        feasibility_form.addRow("Tempo de máquina por peça", self.machine_minutes)
        self.estimate_hours = QDoubleSpinBox()
        self.estimate_hours.setRange(0, 999999)
        self.estimate_hours.setDecimals(2)
        self.estimate_hours.setSingleStep(0.5)
        feasibility_form.addRow("Modelagem / desenvolvimento (h)", self.estimate_hours)
        self.hourly_rate = self._money_spin()
        self.hourly_rate.setValue(get_cost_settings()["labor_rate_per_hour_cents"] / 100)
        self.hourly_rate.setReadOnly(True)
        self.hourly_rate.setToolTip("Valor configurado em ⚙ Custos no menu principal.")
        feasibility_form.addRow("Valor global da mão de obra", self.hourly_rate)
        self.global_costs_info = QLabel()
        self.global_costs_info.setWordWrap(True)
        self.global_costs_info.setObjectName("page_subtitle")
        feasibility_form.addRow("Custos globais do sistema", self.global_costs_info)
        self.planned_quantity = QDoubleSpinBox()
        self.planned_quantity.setRange(0.001, 999999)
        self.planned_quantity.setDecimals(3)
        self.planned_quantity.setValue(1)
        feasibility_form.addRow("Quantidade do orçamento", self.planned_quantity)
        self.feasibility_notes = QTextEdit()
        self.feasibility_notes.setPlaceholderText(
            "Premissas, acabamento, pintura, riscos, observações..."
        )
        self.feasibility_notes.setMinimumHeight(55)
        feasibility_form.addRow("Observações da viabilidade", self.feasibility_notes)
        self.feasibility_summary = QLabel()
        self.feasibility_summary.setObjectName("page_subtitle")
        self.feasibility_summary.setWordWrap(True)
        feasibility_form.addRow("Formação do preço", self.feasibility_summary)
        feasibility_scroll = QScrollArea()
        feasibility_scroll.setWidgetResizable(True)
        feasibility_scroll.setWidget(feasibility_content)
        tabs.addTab(feasibility_scroll, "Viabilidade")
        self.components = []
        self._legacy_feasibility_values = {
            "project_materials_cents": 0,
            "prototype_cost_cents": 0,
            "outsourced_cost_cents": 0,
            "other_project_cost_cents": 0,
        }
        for spin in (
            self.estimate_hours, self.labor_minutes, self.machine_minutes,
            self.piece_weight, self.planned_quantity,
        ):
            spin.valueChanged.connect(self._update_feasibility_summary)
        self.filament_material.currentIndexChanged.connect(self._refresh_primary_material_info)
        self.filament_material.currentIndexChanged.connect(self._update_feasibility_summary)
        self._refresh_primary_material_info()
        self._refresh_global_costs_info()
        self._update_feasibility_summary()

        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = QPushButton("Cancelar")
        cancel.clicked.connect(self.reject)
        buttons.addWidget(cancel)
        self.approval_label = QLabel("Aprovação: pendente")
        self.approval_label.setObjectName("page_subtitle")
        feasibility_layout.addWidget(self.approval_label)
        approval_actions = QHBoxLayout()
        self.approve_button = QPushButton("Aprovar projeto")
        self.approve_button.clicked.connect(lambda: self._set_approval(APPROVAL_APPROVED))
        self.not_approved_button = QPushButton("Não aprovado")
        self.not_approved_button.clicked.connect(lambda: self._set_approval(APPROVAL_NOT_APPROVED))
        self.launch_button = QPushButton("Lançar produto + receita")
        self.launch_button.setObjectName("primary_button")
        self.launch_button.clicked.connect(self._launch_product_recipe)
        approval_actions.addWidget(self.approve_button)
        approval_actions.addWidget(self.not_approved_button)
        approval_actions.addWidget(self.launch_button)
        feasibility_layout.addLayout(approval_actions)
        save = QPushButton("Salvar projeto")
        save.setObjectName("primary_button")
        save.clicked.connect(self._save)
        buttons.addWidget(save)
        layout.addLayout(buttons)
        if project:
            self._load(project)
        else:
            self._update_approval_ui()

    def _load_clients(self, selected_id=None):
        self.client_link.clear()
        self.client_link.addItem("— Sem cliente cadastrado —", None)
        clients = list_clients()
        if selected_id is not None and not any(c["id"] == selected_id for c in clients):
            inactive_client = get_client(selected_id)
            if inactive_client:
                clients.append(inactive_client)
        for client in clients:
            inactive = " [INATIVO]" if not client["active"] else ""
            self.client_link.addItem(
                f"{client['code']} • {client['name']}{inactive}", client["id"]
            )
        if selected_id is not None:
            index = self.client_link.findData(selected_id)
            if index >= 0:
                self.client_link.setCurrentIndex(index)

    def _new_client(self):
        dialog = ClientForm(self)
        if dialog.exec() and dialog.client_id:
            self._load_clients(dialog.client_id)

    @staticmethod
    def _money_spin():
        spin = QDoubleSpinBox()
        spin.setRange(0, 99999999.99)
        spin.setDecimals(2)
        spin.setPrefix("R$ ")
        spin.setGroupSeparatorShown(True)
        spin.setSingleStep(10)
        return spin

    @staticmethod
    def _format_brl(cents):
        value = cents / 100
        return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

    def _refresh_primary_material_info(self, *_):
        material_id = self.filament_material.currentData()
        material = next(
            (item for item in list_materials() if item["id"] == material_id),
            None,
        )
        if not material:
            self.primary_material_info.setText("Custo médio: selecione uma matéria-prima")
            return
        valuation = get_stock_valuation("material", int(material_id))
        unit_cost_cents = round(
            float(valuation["average_cost_cents_per_milli"]) * 1000
        )
        symbol = material.get("unit_symbol") or "un"
        if valuation["quantity_milli"] <= 0 or unit_cost_cents <= 0:
            self.primary_material_info.setText(
                "Sem custo médio válido no estoque. Registre uma compra desse material."
            )
        else:
            self.primary_material_info.setText(
                f"Custo médio: {self._format_brl(unit_cost_cents)} / {symbol}"
            )

    def _refresh_global_costs_info(self):
        settings = get_cost_settings()
        labor = self._format_brl(settings["labor_rate_per_hour_cents"])
        energy = self._format_brl(settings["electricity_rate_per_kwh_cents"])
        self.global_costs_info.setText(
            f"Mão de obra: {labor}/h • Energia: {energy}/kWh • "
            f"Potência: {settings['machine_power_watts']} W. "
            "Depreciação, manutenção e perdas também vêm de ⚙ Custos."
        )

    def _component_values(self):
        return [
            {
                "material_id": item["material_id"],
                "quantity_milli": item["quantity_milli"],
                "unit_cost_override_cents": None,
            }
            for item in self.components
        ]

    def _refresh_components_table(self):
        self.components_table.setRowCount(len(self.components))
        try:
            composition = calculate_project_composition_costs(
                self.filament_material.currentData(),
                round(self.piece_weight.value() * 1000),
                self._component_values(),
            )
            component_costs = composition["components"]
        except (ValueError, KeyError):
            component_costs = []
        materials = {item["id"]: item for item in list_materials(include_inactive=True)}
        for row, component in enumerate(self.components):
            material = materials.get(component["material_id"], {})
            quantity = component["quantity_milli"] / 1000
            cost_cents = (
                component_costs[row]["cost_cents"]
                if row < len(component_costs) else 0
            )
            valuation = get_stock_valuation("material", int(component["material_id"]))
            unit_cost_cents = round(
                float(valuation["average_cost_cents_per_milli"]) * 1000
            )
            values = [
                material.get("name", "Material"),
                f"{quantity:g}",
                material.get("unit_symbol") or "un",
                self._format_brl(unit_cost_cents),
                self._format_brl(cost_cents),
            ]
            for col, value in enumerate(values):
                self.components_table.setItem(row, col, QTableWidgetItem(str(value)))
        self._update_feasibility_summary()

    def _add_component(self):
        dialog = ProjectComponentForm(self)
        if not dialog.exec():
            return
        material_id = dialog.material.currentData()
        if not material_id:
            QMessageBox.warning(self, "Componente", "Selecione um material.")
            return
        item = {
            "material_id": int(material_id),
            "quantity_milli": round(dialog.quantity.value() * 1000),
            "unit_cost_override_cents": None,
        }
        self.components.append(item)
        self._refresh_components_table()

    def _remove_component(self):
        row = self.components_table.currentRow()
        if row < 0 or row >= len(self.components):
            return
        del self.components[row]
        self._refresh_components_table()

    def _feasibility_values(self):
        values = dict(self._legacy_feasibility_values)
        values.update({
            "labor_hours_milli": round(self.estimate_hours.value() * 1000),
            "hourly_rate_cents": round(self.hourly_rate.value() * 100),
            "contingency_basis_points": 0,
            "manufacturing_unit_cost_cents": 0,
            "planned_quantity_milli": round(self.planned_quantity.value() * 1000),
            "expected_sale_price_cents": 0,
            "filament_material_id": self.filament_material.currentData(),
            "piece_weight_grams_milli": round(self.piece_weight.value() * 1000),
            "labor_minutes_milli_per_unit": round(self.labor_minutes.value() * 1000),
            "machine_minutes_milli_per_unit": round(self.machine_minutes.value() * 1000),
            "notes": self.feasibility_notes.toPlainText().strip() or None,
        })
        return values

    def _has_feasibility_input(self):
        values = self._feasibility_values()
        return bool(
            self.components or values.get("filament_material_id")
            or values["piece_weight_grams_milli"]
            or values["labor_minutes_milli_per_unit"]
            or values["machine_minutes_milli_per_unit"]
            or values["labor_hours_milli"]
            or values["planned_quantity_milli"] != 1000
            or values["notes"]
        )

    def _update_feasibility_summary(self, *_):
        values = self._feasibility_values()
        try:
            manufacturing = calculate_project_manufacturing_cost(
                values,
                components=self._component_values(),
                filament_material_id=self.filament_material.currentData(),
                piece_weight_grams_milli=round(self.piece_weight.value() * 1000),
            )
            values["manufacturing_unit_cost_cents"] = manufacturing["total_unit_cost_cents"]
            result = calculate_feasibility(values)
        except ValueError as error:
            self.feasibility_summary.setText(f"Confira a composição: {error}")
            return
        fixed = self._format_brl(result["estimated_project_cost_cents"])
        material = self._format_brl(manufacturing["material_cost_per_unit_cents"])
        labor = self._format_brl(manufacturing["labor_cost_cents"])
        energy = self._format_brl(manufacturing["energy_cost_cents"])
        machine = self._format_brl(
            manufacturing["depreciation_cost_cents"]
            + manufacturing["maintenance_cost_cents"]
        )
        waste = self._format_brl(manufacturing["waste_cost_cents"])
        unit_cost = self._format_brl(result["fully_loaded_unit_cost_cents"])
        margin = 3500
        settings = get_cost_settings()
        fee_bps = (
            settings["payment_fee_basis_points"]
            + settings["marketplace_fee_basis_points"]
            + settings["sales_tax_basis_points"]
        )
        available_bps = 10000 - margin - fee_bps
        suggested = (
            (result["fully_loaded_unit_cost_cents"] * 10000 + available_bps // 2)
            // available_bps
            if available_bps > 0 else 0
        )
        warnings = []
        if available_bps <= 0:
            warnings.append("⚠ Margem e taxas globais somam 100% ou mais; ajuste os percentuais.")
        if self.filament_material.currentData() and self.piece_weight.value() > 0 and manufacturing["filament_cost_cents"] == 0:
            warnings.append("⚠ Matéria-prima sem custo médio. Registre uma compra.")
        if any(detail["cost_cents"] <= 0 for detail in manufacturing["components"]):
            warnings.append("⚠ Há componente sem custo médio válido. Registre uma compra.")
        warning_text = "\n" + "\n".join(warnings) if warnings else ""
        self.feasibility_summary.setText(
            f"Matéria-prima e componentes por peça: {material}\n"
            f"Mão de obra: {labor} • Energia: {energy}\n"
            f"Depreciação/manutenção: {machine} • Perdas: {waste}\n"
            f"Desenvolvimento rateado no lote: {fixed}\n"
            f"Custo completo calculado por peça: {unit_cost}\n"
            f"Preço sugerido pelo sistema (margem 35% + taxas): "
            f"{self._format_brl(suggested)}{warning_text}"
        )

    def _load(self, p):
        self.code.setText(p.get("code") or "")
        self.name.setText(p["name"] or "")
        self._legacy_client_name = p.get("client_name") if not p.get("client_id") else None
        self._load_clients(p.get("client_id"))
        self.kind.setCurrentIndex(self.kind.findData(p["project_type"]))
        self.responsible.setText(p.get("responsible") or "")
        self.priority.setCurrentIndex(self.priority.findData(p["priority"]))
        self.status.setCurrentIndex(self.status.findData(p["status"]))
        self.entry_date.setDate(QDate.fromString(p["entry_date"], "yyyy-MM-dd"))
        if p.get("target_date"):
            self.target_date.setDate(QDate.fromString(p["target_date"], "yyyy-MM-dd"))
            self.target_date_enabled.setChecked(True)
        else:
            self.target_date.setDate(QDate.currentDate())
            self.target_date_enabled.setChecked(False)
        for widget, key in ((self.objective,"objective"),(self.need,"client_need"),
            (self.scope,"scope"),(self.deliverables,"deliverables"),
            (self.constraints,"constraints"),(self.notes,"notes")):
            widget.setPlainText(p.get(key) or "")
        self._legacy_feasibility_values = {
            "project_materials_cents": 0,
            "prototype_cost_cents": 0,
            "outsourced_cost_cents": 0,
            "other_project_cost_cents": 0,
        }
        estimate = get_project_feasibility(p["id"])
        if estimate:
            self.estimate_hours.setValue(estimate["labor_hours_milli"] / 1000)
            self.hourly_rate.setValue(get_cost_settings()["labor_rate_per_hour_cents"] / 100)
            self.planned_quantity.setValue(estimate["planned_quantity_milli"] / 1000)
            self.piece_weight.setValue(estimate.get("piece_weight_grams_milli", 0) / 1000)
            self.labor_minutes.setValue(estimate.get("labor_minutes_milli_per_unit", 0) / 1000)
            self.machine_minutes.setValue(estimate.get("machine_minutes_milli_per_unit", 0) / 1000)
            if estimate.get("filament_material_id"):
                self.filament_material.setCurrentIndex(
                    self.filament_material.findData(estimate["filament_material_id"])
                )
            self.feasibility_notes.setPlainText(estimate.get("notes") or "")
        self.components = [
            {
                "material_id": item["material_id"],
                "quantity_milli": item["quantity_milli"],
                "unit_cost_override_cents": None,
            }
            for item in list_project_components(p["id"])
        ]
        self._refresh_components_table()
        self._update_feasibility_summary()
        self._refresh_primary_material_info()
        self._update_approval_ui()

    def _persist_project(self):
        if not self.name.text().strip():
            QMessageBox.warning(self, "Campo obrigatório", "Informe o nome do projeto.")
            self.name.setFocus()
            return None
        target = self.target_date.date()
        values = {
            "name": self.name.text().strip(),
            "client_name": self._legacy_client_name if not self.client_link.currentData() else None,
            "client_id": self.client_link.currentData(),
            "project_type": self.kind.currentData(),
            "responsible": self.responsible.text().strip() or None,
            "priority": self.priority.currentData(),
            "status": self.status.currentData(),
            "entry_date": self.entry_date.date().toString("yyyy-MM-dd"),
            "target_date": target.toString("yyyy-MM-dd") if self.target_date_enabled.isChecked() else None,
            "objective": self.objective.toPlainText().strip() or None,
            "client_need": self.need.toPlainText().strip() or None,
            "scope": self.scope.toPlainText().strip() or None,
            "deliverables": self.deliverables.toPlainText().strip() or None,
            "constraints": self.constraints.toPlainText().strip() or None,
            "notes": self.notes.toPlainText().strip() or None,
        }
        try:
            if self.project:
                project_id = self.project["id"]
                update_project(project_id, **values)
            else:
                project_id = create_project(**values)
            save_project_components(project_id, self._component_values())
            if self._has_feasibility_input():
                save_project_feasibility(project_id, **self._feasibility_values())
            self.project = get_project(project_id)
            self.code.setText(self.project.get("code") or "")
            return project_id
        except (ValueError, KeyError) as error:
            QMessageBox.warning(self, "Não foi possível salvar", str(error))
            return None

    def _update_approval_ui(self):
        if not self.project:
            self.approval_label.setText("Aprovação: salve a viabilidade para aprovar")
            self.launch_button.setEnabled(False)
            return
        state = get_project_launch_status(self.project["id"])
        if not state:
            return
        labels = {
            "pending": "Pendente",
            "approved": "Aprovado",
            "not_approved": "Não aprovado",
        }
        product_linked = bool(state.get("product_id"))
        label = f"Aprovação: {labels.get(state['approval_status'], 'Pendente')}"
        if product_linked:
            label += " • Produto e receita já lançados"
        approval_current = (
            is_project_approval_current(self.project["id"])
            if state["approval_status"] == APPROVAL_APPROVED and not product_linked
            else False
        )
        if state["approval_status"] == APPROVAL_APPROVED and not product_linked and not approval_current:
            label = "Aprovação desatualizada • aprove novamente"
        self.approval_label.setText(label)
        self.approve_button.setEnabled(not product_linked)
        self.not_approved_button.setEnabled(not product_linked)
        self.launch_button.setEnabled(
            state["approval_status"] == APPROVAL_APPROVED
            and not product_linked and approval_current
        )

    def _set_approval(self, status):
        project_id = self._persist_project()
        if not project_id:
            return
        try:
            set_project_approval(project_id, status)
            self.project = get_project(project_id)
            self._update_approval_ui()
            message = (
                "Projeto aprovado. Quando estiver pronto, clique em "
                "'Lançar produto + receita'."
                if status == APPROVAL_APPROVED
                else "Projeto marcado como não aprovado. Nenhum produto ou receita foi criado."
            )
            QMessageBox.information(self, "Aprovação do projeto", message)
        except (ValueError, KeyError) as error:
            QMessageBox.warning(self, "Não foi possível atualizar a aprovação", str(error))

    def _launch_product_recipe(self):
        project_id = self._persist_project()
        if not project_id:
            return
        try:
            result = launch_approved_project(project_id)
            self.project = get_project(project_id)
            self._update_approval_ui()
            QMessageBox.information(
                self,
                "Produto e receita lançados",
                f"Produto {result['product_code']} • {result['product_name']} "
                f"e receita foram criados no cadastro oficial.\n"
                f"Preço sugerido: {self._format_brl(result['sale_price_cents'])}",
            )
        except (ValueError, KeyError) as error:
            self._update_approval_ui()
            QMessageBox.warning(self, "Não foi possível lançar", str(error))

    def _save(self):
        if self._persist_project():
            self.accept()


class ProjectsPage(QWidget):
    def __init__(self):
        super().__init__()
        self.rows = []
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 26, 30, 26)
        layout.setSpacing(12)
        title = QLabel("Gestão de projetos")
        title.setObjectName("page_title")
        layout.addWidget(title)
        subtitle = QLabel("Acompanhe projetos de clientes e projetos internos, do briefing à entrega.")
        subtitle.setObjectName("page_subtitle")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)
        toolbar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Buscar código, projeto ou cliente...")
        self.search.textChanged.connect(self.refresh_data)
        toolbar.addWidget(self.search, 1)
        self.status_filter = QComboBox()
        self.status_filter.addItem("Todas as etapas", "")
        for value in PROJECT_STATUSES:
            self.status_filter.addItem(STATUS_LABELS[value], value)
        self.status_filter.currentIndexChanged.connect(self.refresh_data)
        toolbar.addWidget(self.status_filter)
        self.priority_filter = QComboBox()
        self.priority_filter.addItem("Todas prioridades", "")
        for value in PROJECT_PRIORITIES:
            self.priority_filter.addItem(value.capitalize(), value)
        self.priority_filter.currentIndexChanged.connect(self.refresh_data)
        toolbar.addWidget(self.priority_filter)
        new_btn = QPushButton("+ Novo projeto")
        new_btn.setObjectName("primary_button")
        new_btn.clicked.connect(self._new)
        toolbar.addWidget(new_btn)
        clients_btn = QPushButton("Clientes")
        clients_btn.clicked.connect(lambda: ClientsDialog(self).exec())
        toolbar.addWidget(clients_btn)
        layout.addLayout(toolbar)
        actions = QHBoxLayout()
        self.edit_btn = QPushButton("Abrir / editar selecionado")
        self.edit_btn.setEnabled(False)
        self.edit_btn.clicked.connect(self._edit)
        actions.addWidget(self.edit_btn)
        self.workspace_btn = QPushButton("Arquivos / custos / orçamento")
        self.workspace_btn.setEnabled(False)
        self.workspace_btn.clicked.connect(self._workspace)
        actions.addWidget(self.workspace_btn)
        actions.addStretch()
        layout.addLayout(actions)
        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(["Código", "Projeto", "Cliente", "Prioridade", "Etapa", "Entrada", "Prazo"])
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, header.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, header.ResizeMode.Stretch)
        for col in (2,3,4,5,6):
            header.setSectionResizeMode(col, header.ResizeMode.ResizeToContents)
        self.table.itemSelectionChanged.connect(self._update_actions)
        self.table.cellDoubleClicked.connect(lambda *_: self._edit())
        layout.addWidget(self.table, 1)
        self.refresh_data()

    def refresh_data(self, *_):
        self.rows = list_projects(self.search.text(), self.status_filter.currentData(), self.priority_filter.currentData())
        self.table.setRowCount(len(self.rows))
        for row, p in enumerate(self.rows):
            vals = [p["code"], p["name"], p.get("client_display_name") or p.get("client_name") or "—",
                p["priority"].capitalize(), STATUS_LABELS.get(p["status"],p["status"]),
                QDate.fromString(p["entry_date"],"yyyy-MM-dd").toString("dd/MM/yyyy"),
                QDate.fromString(p["target_date"],"yyyy-MM-dd").toString("dd/MM/yyyy") if p.get("target_date") else "—"]
            for col, value in enumerate(vals):
                item = QTableWidgetItem(str(value))
                if col == 1:
                    item.setData(Qt.ItemDataRole.UserRole, p["id"])
                self.table.setItem(row, col, item)
        self._update_actions()

    def _selected(self):
        row = self.table.currentRow()
        return self.rows[row] if 0 <= row < len(self.rows) else None

    def _update_actions(self):
        selected = self._selected() is not None
        self.edit_btn.setEnabled(selected)
        self.workspace_btn.setEnabled(selected)

    def open_new_project(self):
        self._new()

    def _new(self):
        if ProjectForm(self).exec():
            self.refresh_data()

    def _edit(self):
        p = self._selected()
        if p:
            full = get_project(p["id"])
            if full and ProjectForm(self, full).exec():
                self.refresh_data()

    def _workspace(self):
        p = self._selected()
        if not p:
            return
        full = get_project(p["id"])
        if full:
            ProjectWorkspaceDialog(full, self).exec()
            self.refresh_data()
