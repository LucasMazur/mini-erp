from PySide6.QtCore import QDate, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QPixmap
from PySide6.QtWidgets import (
    QComboBox, QDateEdit, QDialog, QDoubleSpinBox, QFileDialog,
    QFormLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox,
    QPushButton, QTableWidget, QTableWidgetItem, QTabWidget,
    QTextEdit, QVBoxLayout, QWidget,
)

from app.services.project_attachment_service import (
    ATTACHMENT_CATEGORIES, add_project_attachment,
    delete_project_attachment, list_project_attachments,
)
from app.services.project_cost_service import (
    COST_CATEGORIES, add_project_cost_item,
    delete_project_cost_item, list_project_cost_items,
    seed_project_cost_template, update_project_cost_item,
)
from app.services.project_quote_service import (
    add_project_quote_line, delete_project_quote_line,
    generate_project_quote_pdf, get_project_quote_preview,
    save_project_quote_settings,
)


def _money(cents):
    value = int(cents or 0) / 100
    return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


class ProjectCostItemForm(QDialog):
    def __init__(self, parent=None, item=None):
        super().__init__(parent)
        self.item = item
        self.setWindowTitle("Editar custo da viabilidade" if item else "Adicionar custo da viabilidade")
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.category = QComboBox()
        for key, label in COST_CATEGORIES.items():
            self.category.addItem(label, key)
        self.description = QLineEdit()
        self.quantity = QDoubleSpinBox()
        self.quantity.setRange(0.001, 999999)
        self.quantity.setDecimals(3)
        self.quantity.setValue(1)
        self.unit = QLineEdit("un")
        self.unit_cost = QDoubleSpinBox()
        self.unit_cost.setRange(0, 99999999.99)
        self.unit_cost.setDecimals(2)
        self.unit_cost.setPrefix("R$ ")
        self.unit_cost.setGroupSeparatorShown(True)
        form.addRow("Categoria", self.category)
        form.addRow("Descrição", self.description)
        form.addRow("Quantidade", self.quantity)
        form.addRow("Unidade", self.unit)
        form.addRow("Custo unitário", self.unit_cost)
        layout.addLayout(form)
        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = QPushButton("Cancelar")
        cancel.clicked.connect(self.reject)
        save = QPushButton("Adicionar")
        save.setObjectName("primary_button")
        save.clicked.connect(self.accept)
        buttons.addWidget(cancel)
        buttons.addWidget(save)
        layout.addLayout(buttons)
        if item:
            self.category.setCurrentIndex(self.category.findData(item["category"]))
            self.description.setText(item["description"])
            self.quantity.setValue(item["quantity_milli"] / 1000)
            self.unit.setText(item["unit_label"])
            self.unit_cost.setValue(item["unit_cost_cents"] / 100)


class ProjectQuoteLineForm(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Adicionar item comercial")
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.description = QLineEdit()
        self.quantity = QDoubleSpinBox()
        self.quantity.setRange(0.001, 999999)
        self.quantity.setDecimals(3)
        self.quantity.setValue(1)
        self.unit = QLineEdit("un")
        self.price = QDoubleSpinBox()
        self.price.setRange(0, 99999999.99)
        self.price.setDecimals(2)
        self.price.setPrefix("R$ ")
        self.price.setGroupSeparatorShown(True)
        form.addRow("Descrição do item", self.description)
        form.addRow("Quantidade", self.quantity)
        form.addRow("Unidade", self.unit)
        form.addRow("Preço de venda unitário", self.price)
        layout.addLayout(form)
        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = QPushButton("Cancelar")
        cancel.clicked.connect(self.reject)
        save = QPushButton("Adicionar")
        save.setObjectName("primary_button")
        save.clicked.connect(self.accept)
        buttons.addWidget(cancel)
        buttons.addWidget(save)
        layout.addLayout(buttons)


class ProjectWorkspaceDialog(QDialog):
    def __init__(self, project, parent=None):
        super().__init__(parent)
        self.project = project
        self.setWindowTitle(f"Projeto {project['code']} • Arquivos, custos e orçamento")
        self.resize(980, 720)
        layout = QVBoxLayout(self)
        title = QLabel(f"{project['code']} — {project['name']}")
        title.setObjectName("page_title")
        layout.addWidget(title)
        tabs = QTabWidget()
        layout.addWidget(tabs, 1)

        files_tab = QWidget()
        files_layout = QVBoxLayout(files_tab)
        file_toolbar = QHBoxLayout()
        self.file_category = QComboBox()
        for key, label in ATTACHMENT_CATEGORIES.items():
            self.file_category.addItem(label, key)
        self.file_description = QLineEdit()
        self.file_description.setPlaceholderText("Descrição (opcional)")
        self.file_version = QLineEdit()
        self.file_version.setPlaceholderText("Versão / protótipo (ex.: V2)")
        add_file = QPushButton("+ Anexar arquivo")
        add_file.setObjectName("primary_button")
        add_file.clicked.connect(self._add_file)
        file_toolbar.addWidget(self.file_category)
        file_toolbar.addWidget(self.file_description, 1)
        file_toolbar.addWidget(self.file_version)
        file_toolbar.addWidget(add_file)
        files_layout.addLayout(file_toolbar)
        self.files_table = QTableWidget(0, 5)
        self.files_table.setHorizontalHeaderLabels(["Tipo", "Arquivo", "Versão", "Descrição", "Adicionado"])
        self._configure_table(self.files_table)
        self.files_table.cellDoubleClicked.connect(lambda *_: self._open_file())
        self.files_table.itemSelectionChanged.connect(self._preview_file)
        files_content = QHBoxLayout()
        files_content.addWidget(self.files_table, 1)
        self.file_preview = QLabel("Selecione uma foto para pré-visualizar.\nDuplo clique abre arquivos de outros tipos.")
        self.file_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.file_preview.setWordWrap(True)
        self.file_preview.setMinimumWidth(230)
        self.file_preview.setMinimumHeight(280)
        self.file_preview.setObjectName("project_file_preview")
        files_content.addWidget(self.file_preview)
        files_layout.addLayout(files_content, 1)
        file_actions = QHBoxLayout()
        open_file = QPushButton("Abrir arquivo selecionado")
        open_file.clicked.connect(self._open_file)
        delete_file = QPushButton("Remover anexo")
        delete_file.clicked.connect(self._delete_file)
        file_actions.addWidget(open_file)
        file_actions.addWidget(delete_file)
        file_actions.addStretch()
        files_layout.addLayout(file_actions)
        tabs.addTab(files_tab, "Protótipos e referências")

        costs_tab = QWidget()
        costs_layout = QVBoxLayout(costs_tab)
        costs_toolbar = QHBoxLayout()
        add_cost = QPushButton("+ Incluir custo")
        add_cost.setObjectName("primary_button")
        add_cost.clicked.connect(self._add_cost)
        edit_cost = QPushButton("Editar selecionado")
        edit_cost.clicked.connect(self._edit_cost)
        template_cost = QPushButton("Estrutura padrão de custos")
        template_cost.clicked.connect(self._add_cost_template)
        delete_cost = QPushButton("Excluir custo selecionado")
        delete_cost.clicked.connect(self._delete_cost)
        costs_toolbar.addWidget(add_cost)
        costs_toolbar.addWidget(edit_cost)
        costs_toolbar.addWidget(template_cost)
        costs_toolbar.addWidget(delete_cost)
        costs_toolbar.addStretch()
        costs_layout.addLayout(costs_toolbar)
        self.costs_table = QTableWidget(0, 5)
        self.costs_table.setHorizontalHeaderLabels(["Categoria", "Descrição", "Qtd.", "Custo unit.", "Total"])
        self._configure_table(self.costs_table)
        self.costs_table.cellDoubleClicked.connect(lambda *_: self._edit_cost())
        costs_layout.addWidget(self.costs_table, 1)
        self.costs_total = QLabel()
        self.costs_total.setObjectName("page_subtitle")
        costs_layout.addWidget(self.costs_total)
        note = QLabel(
            "Os custos itemizados são a base do preço sugerido quando houver itens. "
            "Sem itens detalhados, o sistema usa os valores agregados da aba Viabilidade. "
            "Esses custos internos não aparecem como custo no PDF do cliente."
        )
        note.setWordWrap(True)
        costs_layout.addWidget(note)
        tabs.addTab(costs_tab, "Custos da viabilidade")

        quote_tab = QWidget()
        quote_layout = QVBoxLayout(quote_tab)
        quote_form = QFormLayout()
        self.company_name = QLineEdit()
        self.company_document = QLineEdit()
        self.company_contact = QLineEdit()
        self.company_address = QLineEdit()
        self.quote_number = QLineEdit(f"{project['code']}-ORC")
        self.quote_date = QDateEdit()
        self.quote_date.setCalendarPopup(True)
        self.quote_date.setDisplayFormat("dd/MM/yyyy")
        self.quote_date.setDate(QDate.currentDate())
        self.valid_days = QDoubleSpinBox()
        self.valid_days.setDecimals(0)
        self.valid_days.setRange(1, 3650)
        self.valid_days.setValue(30)
        self.target_margin = QDoubleSpinBox()
        self.target_margin.setRange(0, 99.9)
        self.target_margin.setDecimals(1)
        self.target_margin.setSuffix(" %")
        self.target_margin.setValue(35.0)
        self.delivery = QLineEdit()
        self.delivery.setPlaceholderText("Prazo ou data prevista")
        self.payment = QLineEdit()
        self.payment.setPlaceholderText("Ex.: 50% na aprovação e 50% na entrega")
        self.warranty = QLineEdit()
        self.exclusions = QTextEdit()
        self.exclusions.setMaximumHeight(65)
        quote_form.addRow("Empresa / marca", self.company_name)
        quote_form.addRow("CNPJ / documento", self.company_document)
        quote_form.addRow("Contato", self.company_contact)
        quote_form.addRow("Endereço", self.company_address)
        quote_form.addRow("Número da proposta", self.quote_number)
        quote_form.addRow("Data da proposta", self.quote_date)
        quote_form.addRow("Validade (dias)", self.valid_days)
        quote_form.addRow("Margem bruta alvo", self.target_margin)
        quote_form.addRow("Prazo de entrega", self.delivery)
        quote_form.addRow("Condições de pagamento", self.payment)
        quote_form.addRow("Garantia", self.warranty)
        quote_form.addRow("Exclusões / observações", self.exclusions)
        quote_layout.addLayout(quote_form)
        pricing_note = QLabel(
            "O preço sugerido é calculado a partir do custo total e da margem bruta alvo. "
            "Se o preço de venda estiver preenchido na aba Viabilidade, ele prevalece. "
            "Use R$ 0,00 nessa aba para aplicar automaticamente a margem alvo."
        )
        pricing_note.setWordWrap(True)
        pricing_note.setObjectName("page_subtitle")
        quote_layout.addWidget(pricing_note)
        line_toolbar = QHBoxLayout()
        add_line = QPushButton("+ Item do orçamento")
        add_line.clicked.connect(self._add_quote_line)
        delete_line = QPushButton("Excluir item")
        delete_line.clicked.connect(self._delete_quote_line)
        line_toolbar.addWidget(add_line)
        line_toolbar.addWidget(delete_line)
        refresh_quote = QPushButton("Atualizar cálculo")
        refresh_quote.clicked.connect(self._refresh_quote_calculation)
        line_toolbar.addWidget(refresh_quote)
        line_toolbar.addStretch()
        quote_layout.addLayout(line_toolbar)
        self.quote_table = QTableWidget(0, 4)
        self.quote_table.setHorizontalHeaderLabels(["Descrição", "Quantidade", "Preço unit.", "Subtotal"])
        self._configure_table(self.quote_table)
        quote_layout.addWidget(self.quote_table, 1)
        self.quote_total = QLabel()
        self.quote_total.setObjectName("page_title")
        quote_layout.addWidget(self.quote_total)
        export = QPushButton("Gerar orçamento em PDF")
        export.setObjectName("primary_button")
        export.clicked.connect(self._export_quote)
        quote_layout.addWidget(export, alignment=Qt.AlignmentFlag.AlignRight)
        tabs.addTab(quote_tab, "Orçamento comercial")

        self._load_files()
        self._load_costs()
        self._load_quote_settings()
        self._load_quote_lines()

    @staticmethod
    def _configure_table(table):
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        table.verticalHeader().setVisible(False)
        table.setAlternatingRowColors(True)

    def _selected_id(self, table, column=0):
        item = table.item(table.currentRow(), column) if table.currentRow() >= 0 else None
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _load_files(self):
        rows = list_project_attachments(self.project["id"])
        self.files_table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            values = [
                ATTACHMENT_CATEGORIES.get(row["category"], row["category"]),
                row["original_name"], row.get("version_label") or "—",
                row.get("description") or "—", row["created_at"],
            ]
            for col, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                if col == 0:
                    item.setData(Qt.ItemDataRole.UserRole, row["id"])
                self.files_table.setItem(i, col, item)
            self.files_table.item(i, 1).setData(Qt.ItemDataRole.UserRole + 1, str(row["absolute_path"]))
        self._preview_file()

    def _preview_file(self):
        row = self.files_table.currentRow()
        item = self.files_table.item(row, 1) if row >= 0 else None
        path = item.data(Qt.ItemDataRole.UserRole + 1) if item else None
        if not path:
            self.file_preview.setPixmap(QPixmap())
            self.file_preview.setText("Selecione uma foto para pré-visualizar.\nDuplo clique abre arquivos de outros tipos.")
            return
        pixmap = QPixmap(path)
        if pixmap.isNull():
            self.file_preview.setPixmap(QPixmap())
            self.file_preview.setText("Este arquivo não possui pré-visualização de imagem.\nDuplo clique para abrir.")
            return
        self.file_preview.setText("")
        self.file_preview.setPixmap(
            pixmap.scaled(
                self.file_preview.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )

    def _add_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Selecionar protótipo ou referência")
        if not path:
            return
        try:
            add_project_attachment(
                self.project["id"], path, self.file_category.currentData(),
                self.file_description.text(), self.file_version.text(),
            )
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Não foi possível anexar", str(error))
            return
        self.file_description.clear()
        self.file_version.clear()
        self._load_files()

    def _open_file(self):
        attachment_id = self._selected_id(self.files_table)
        if attachment_id is None:
            return
        path = self.files_table.item(self.files_table.currentRow(), 1).data(Qt.ItemDataRole.UserRole + 1)
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(path)):
            QMessageBox.warning(self, "Arquivo", "Não foi possível abrir o arquivo.")

    def _delete_file(self):
        attachment_id = self._selected_id(self.files_table)
        if attachment_id is None:
            return
        if QMessageBox.question(self, "Remover anexo", "Remover o arquivo do projeto?") != QMessageBox.StandardButton.Yes:
            return
        try:
            delete_project_attachment(attachment_id)
        except (ValueError, OSError) as error:
            QMessageBox.warning(self, "Arquivo", str(error))
        self._load_files()

    def _load_costs(self):
        rows = list_project_cost_items(self.project["id"])
        self.costs_table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            vals = [COST_CATEGORIES[row["category"]], row["description"],
                    f"{row['quantity_milli']/1000:g} {row['unit_label']}",
                    _money(row["unit_cost_cents"]), _money(row["total_cost_cents"])]
            for col, value in enumerate(vals):
                item = QTableWidgetItem(str(value))
                if col == 0:
                    item.setData(Qt.ItemDataRole.UserRole, row["id"])
                self.costs_table.setItem(i, col, item)
        preview = get_project_quote_preview(self.project["id"])
        lines = [f"Custos itemizados: {_money(preview['itemized_cost_cents'])}"]
        if preview["itemized_contingency_cents"]:
            lines.append(f"Contingência: {_money(preview['itemized_contingency_cents'])}")
        lines.append(f"Total de custo estimado: {_money(preview['itemized_total_cost_cents'])}")
        lines.append(f"Custo estimado por unidade: {_money(preview['itemized_unit_cost_cents'])}")
        lines.append(
            f"Taxas comerciais globais: {preview['commercial_fee_basis_points'] / 100:.2f}% "
            f"({_money(preview['commercial_fees_per_unit_cents'])} por unidade)"
        )
        lines.append(
            f"Resultado estimado por unidade após taxas: "
            f"{_money(preview['itemized_unit_profit_cents'])}"
        )
        if preview["itemized_margin_basis_points"] is not None:
            lines.append(f"Margem estimada após taxas: {preview['itemized_margin_basis_points'] / 100:.1f}%")
        lines.append(f"Preço unitário sugerido pela margem alvo: {_money(preview['suggested_unit_price_cents'])}")
        lines.append(f"Preço unitário usado no orçamento: {_money(preview['selected_unit_price_cents'])}")
        self.costs_total.setText("\n".join(lines))

    def _cost_values(self, dialog):
        return {
            "category": dialog.category.currentData(),
            "description": dialog.description.text(),
            "quantity_milli": round(dialog.quantity.value() * 1000),
            "unit_label": dialog.unit.text().strip() or "un",
            "unit_cost_cents": round(dialog.unit_cost.value() * 100),
        }

    def _add_cost(self):
        dialog = ProjectCostItemForm(self)
        if not dialog.exec():
            return
        try:
            add_project_cost_item(self.project["id"], **self._cost_values(dialog))
        except ValueError as error:
            QMessageBox.warning(self, "Custo", str(error))
            return
        self._load_costs()

    def _edit_cost(self):
        item_id = self._selected_id(self.costs_table)
        if item_id is None:
            return
        item = next(
            (row for row in list_project_cost_items(self.project["id"])
             if row["id"] == item_id), None
        )
        if not item:
            return
        dialog = ProjectCostItemForm(self, item=item)
        if not dialog.exec():
            return
        try:
            update_project_cost_item(item_id, **self._cost_values(dialog))
        except ValueError as error:
            QMessageBox.warning(self, "Custo", str(error))
            return
        self._load_costs()

    def _add_cost_template(self):
        try:
            inserted = seed_project_cost_template(self.project["id"])
        except ValueError as error:
            QMessageBox.warning(self, "Estrutura de custos", str(error))
            return
        self._load_costs()
        QMessageBox.information(
            self, "Estrutura de custos",
            f"{inserted} item(ns) padrão adicionado(s). Informe quantidades e custos unitários; "
            "itens já existentes foram preservados.",
        )

    def _delete_cost(self):
        item_id = self._selected_id(self.costs_table)
        if item_id is None:
            return
        try:
            delete_project_cost_item(item_id)
        except ValueError as error:
            QMessageBox.warning(self, "Custo", str(error))
        self._load_costs()

    def _load_quote_settings(self):
        preview = get_project_quote_preview(self.project["id"])
        settings = preview["settings"]
        self.company_name.setText(settings.get("company_name") or "")
        self.company_document.setText(settings.get("company_document") or "")
        self.company_contact.setText(settings.get("company_contact") or "")
        self.company_address.setText(settings.get("company_address") or "")
        self.quote_number.setText(settings.get("quote_number") or f"{self.project['code']}-ORC")
        self.quote_date.setDate(QDate.fromString(preview["quote_date"], "yyyy-MM-dd"))
        self.valid_days.setValue(settings.get("valid_days") or 30)
        self.target_margin.setValue(
            (settings.get("target_margin_basis_points")
             if settings.get("target_margin_basis_points") is not None else 3500) / 100
        )
        self.delivery.setText(settings.get("delivery_term") or (
            f"Data prevista: {self.project['target_date']}" if self.project.get("target_date") else ""
        ))
        self.payment.setText(settings.get("payment_terms") or "")
        self.warranty.setText(settings.get("warranty_terms") or "")
        self.exclusions.setPlainText(settings.get("exclusions") or "")

    def _load_quote_lines(self):
        preview = get_project_quote_preview(self.project["id"])
        lines = preview["lines"]
        self.quote_table.setRowCount(len(lines))
        for i, row in enumerate(lines):
            vals = [row["description"], f"{row['quantity_milli']/1000:g} {row.get('unit_label') or 'un'}",
                    _money(row["unit_price_cents"]), _money(row["line_total_cents"])]
            for col, value in enumerate(vals):
                item = QTableWidgetItem(str(value))
                if col == 0:
                    item.setData(Qt.ItemDataRole.UserRole, row.get("id"))
                self.quote_table.setItem(i, col, item)
        total_text = f"Total da proposta: {_money(preview['total_cents'])}"
        if preview.get("pricing_warning"):
            total_text += "\n⚠ " + preview["pricing_warning"]
        self.quote_total.setText(total_text)

    def _add_quote_line(self):
        dialog = ProjectQuoteLineForm(self)
        if not dialog.exec():
            return
        try:
            add_project_quote_line(
                self.project["id"], dialog.description.text(),
                round(dialog.quantity.value() * 1000),
                dialog.unit.text().strip() or "un",
                round(dialog.price.value() * 100),
            )
        except ValueError as error:
            QMessageBox.warning(self, "Orçamento", str(error))
            return
        self._load_quote_lines()

    def _delete_quote_line(self):
        line_id = self._selected_id(self.quote_table)
        if line_id is None:
            QMessageBox.information(self, "Orçamento", "O item automático da viabilidade não pode ser excluído. Adicione um item manual para substituir a composição automática.")
            return
        try:
            delete_project_quote_line(line_id)
        except ValueError as error:
            QMessageBox.warning(self, "Orçamento", str(error))
        self._load_quote_lines()

    def _save_quote_settings(self):
        save_project_quote_settings(
            self.project["id"], company_name=self.company_name.text(),
            company_document=self.company_document.text(),
            company_contact=self.company_contact.text(),
            company_address=self.company_address.text(),
            quote_number=self.quote_number.text(),
            quote_date=self.quote_date.date().toString("yyyy-MM-dd"),
            valid_days=int(self.valid_days.value()),
            delivery_term=self.delivery.text(),
            payment_terms=self.payment.text(),
            warranty_terms=self.warranty.text(),
            exclusions=self.exclusions.toPlainText(),
            target_margin_basis_points=round(self.target_margin.value() * 100),
        )

    def _refresh_quote_calculation(self):
        try:
            self._save_quote_settings()
            self._load_quote_lines()
            self._load_costs()
        except Exception as error:
            QMessageBox.warning(self, "Cálculo do orçamento", str(error))

    def _export_quote(self):
        self._save_quote_settings()
        default_name = f"{self.project['code']}_proposta.pdf"
        path, _ = QFileDialog.getSaveFileName(
            self, "Salvar orçamento em PDF", default_name, "PDF (*.pdf)"
        )
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        try:
            generated = generate_project_quote_pdf(self.project["id"], path)
        except Exception as error:
            QMessageBox.critical(self, "Falha ao gerar orçamento", str(error))
            return
        QMessageBox.information(self, "Orçamento gerado", f"PDF salvo em:\n{generated}")
