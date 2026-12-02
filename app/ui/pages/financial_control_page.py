from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QComboBox, QHBoxLayout, QLabel, QMessageBox, QPushButton,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget, QInputDialog,
)

from app.services.financial_entries_service import (
    cancel_entry, get_entry_summary, list_entries, settle_entry,
)
from app.services.sales_service import PAYMENT_METHODS
from app.ui.pages.financial_entry_dialog import FinancialEntryDialog


class FinancialControlPage(QWidget):
    def __init__(self):
        super().__init__()
        self._create_interface()
        self.refresh_data()

    @staticmethod
    def _currency(cents):
        return f"R$ {cents / 100:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

    def _create_interface(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(12)

        title = QLabel("Contas a pagar e receber")
        title.setObjectName("page_title")
        layout.addWidget(title)
        subtitle = QLabel(
            "Controle vencimentos e registre quando o dinheiro realmente entrar ou sair."
        )
        subtitle.setWordWrap(True)
        subtitle.setObjectName("page_subtitle")
        layout.addWidget(subtitle)

        tutorial = QLabel(
            "TUTORIAL — COMO USAR\n"
            "1. Clique em 'Conta a receber' para valores que clientes devem pagar; "
            "ou 'Conta a pagar' para compromissos da loja.\n"
            "2. Preencha descrição, categoria, valor e vencimento. Salve como pendente.\n"
            "3. Selecione uma pendência quando o pagamento/recebimento acontecer.\n"
            "4. Clique em 'Marcar como recebido/pago' e escolha a forma de pagamento.\n"
            "5. A baixa gera o lançamento no fluxo de caixa e nos relatórios. "
            "Pendências não entram no caixa realizado.\n"
            "6. 'Cancelar pendência' cancela apenas lançamentos ainda não baixados.\nAtenção: compras já registradas em Compras e vendas já registradas em Vendas geram movimentações financeiras automaticamente. Não cadastre a mesma operação novamente aqui, para evitar duplicidade."
        )
        tutorial.setWordWrap(True)
        tutorial.setObjectName("page_subtitle")
        layout.addWidget(tutorial)

        summary = QHBoxLayout()
        self.receivable_label = QLabel("A receber: R$ 0,00")
        self.payable_label = QLabel("A pagar: R$ 0,00")
        self.overdue_label = QLabel("Vencido: R$ 0,00")
        for label in (self.receivable_label, self.payable_label, self.overdue_label):
            label.setObjectName("card_value")
            label.setWordWrap(True)
            summary.addWidget(label)
        layout.addLayout(summary)

        actions = QHBoxLayout()
        self.type_filter = QComboBox()
        self.type_filter.addItem("Todos os tipos", None)
        self.type_filter.addItem("Contas a receber", "receivable")
        self.type_filter.addItem("Contas a pagar", "payable")
        self.type_filter.currentIndexChanged.connect(self.refresh_data)
        actions.addWidget(self.type_filter)

        self.status_filter = QComboBox()
        self.status_filter.addItem("Pendentes", "pending")
        self.status_filter.addItem("Todas", None)
        self.status_filter.addItem("Baixadas", "settled")
        self.status_filter.addItem("Canceladas", "canceled")
        self.status_filter.currentIndexChanged.connect(self.refresh_data)
        actions.addWidget(self.status_filter)
        actions.addStretch()

        receivable = QPushButton("+ Conta a receber")
        receivable.setObjectName("primary_button")
        receivable.clicked.connect(lambda: self._new_entry("receivable"))
        actions.addWidget(receivable)
        payable = QPushButton("+ Conta a pagar")
        payable.clicked.connect(lambda: self._new_entry("payable"))
        actions.addWidget(payable)
        layout.addLayout(actions)

        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels(
            ["Vencimento", "Tipo", "Descrição", "Categoria", "Valor", "Situação", "Baixa em"]
        )
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        for column in range(7):
            header.setSectionResizeMode(
                column, header.ResizeMode.Stretch if column == 2 else header.ResizeMode.ResizeToContents
            )
        self.table.itemSelectionChanged.connect(self._update_actions)
        layout.addWidget(self.table, 1)

        buttons = QHBoxLayout()
        buttons.addStretch()
        self.settle_button = QPushButton("Marcar como recebido/pago")
        self.settle_button.setObjectName("primary_button")
        self.settle_button.clicked.connect(self._settle_selected)
        buttons.addWidget(self.settle_button)
        self.cancel_button = QPushButton("Cancelar pendência")
        self.cancel_button.clicked.connect(self._cancel_selected)
        buttons.addWidget(self.cancel_button)
        layout.addLayout(buttons)

    def refresh_data(self, *_):
        summary = get_entry_summary()
        self.receivable_label.setText("A receber: " + self._currency(summary["pending_receivable"]))
        self.payable_label.setText("A pagar: " + self._currency(summary["pending_payable"]))
        overdue = summary["overdue_receivable"] + summary["overdue_payable"]
        self.overdue_label.setText("Vencido: " + self._currency(overdue))

        entries = list_entries(self.status_filter.currentData(), self.type_filter.currentData())
        self.table.setRowCount(len(entries))
        for row, entry in enumerate(entries):
            due = entry["due_date"]
            due_text = f"{due[8:10]}/{due[5:7]}/{due[:4]}"
            settled = entry["settled_date"] or ""
            settled_text = f"{settled[8:10]}/{settled[5:7]}/{settled[:4]}" if settled else "—"
            status = {"pending": "Pendente", "settled": "Baixada", "canceled": "Cancelada"}[entry["status"]]
            if entry["status"] == "pending" and due < QDate.currentDate().toString("yyyy-MM-dd"):
                status = "Vencida"
            values = [
                due_text, "A receber" if entry["entry_type"] == "receivable" else "A pagar",
                entry["description"], entry["category"] or "—",
                self._currency(entry["amount_cents"]), status, settled_text,
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, entry["id"])
                if column == 4:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(row, column, item)
        self._update_actions()

    def _selected_entry(self):
        row = self.table.currentRow()
        if row < 0 or self.table.item(row, 0) is None:
            return None
        return self.table.item(row, 0).data(Qt.ItemDataRole.UserRole)

    def _update_actions(self):
        entry_id = self._selected_entry()
        entry = next((item for item in list_entries() if item["id"] == entry_id), None)
        pending = bool(entry and entry["status"] == "pending")
        self.settle_button.setEnabled(pending)
        self.cancel_button.setEnabled(pending)

    def _new_entry(self, entry_type):
        dialog = FinancialEntryDialog(entry_type, self)
        if dialog.exec():
            self.refresh_data()

    def _settle_selected(self):
        entry_id = self._selected_entry()
        if entry_id is None:
            return
        entry = next((item for item in list_entries() if item["id"] == entry_id), None)
        if not entry:
            return
        verb = "recebido" if entry["entry_type"] == "receivable" else "pago"
        if QMessageBox.question(
            self, "Confirmar baixa",
            f"Confirma que '{entry['description']}' foi {verb}?\n"
            "A movimentação será registrada no fluxo de caixa.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        ) != QMessageBox.StandardButton.Yes:
            return
        payment, accepted = QInputDialog.getItem(
            self, "Forma de pagamento", "Selecione a forma utilizada:",
            sorted(PAYMENT_METHODS), 0, False,
        )
        if not accepted:
            return
        try:
            settle_entry(entry_id, QDate.currentDate().toString("yyyy-MM-dd"), payment)
        except (ValueError, RuntimeError) as error:
            QMessageBox.warning(self, "Não foi possível baixar", str(error))
            return
        QMessageBox.information(self, "Lançamento baixado", "A movimentação foi registrada.")
        self.refresh_data()

    def _cancel_selected(self):
        entry_id = self._selected_entry()
        if entry_id is None:
            return
        if QMessageBox.question(
            self, "Cancelar pendência", "Deseja cancelar este lançamento pendente?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        ) != QMessageBox.StandardButton.Yes:
            return
        try:
            cancel_entry(entry_id)
        except ValueError as error:
            QMessageBox.warning(self, "Não foi possível cancelar", str(error))
            return
        self.refresh_data()
