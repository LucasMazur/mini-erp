from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QComboBox, QDateEdit, QDialog, QDoubleSpinBox, QFormLayout,
    QHBoxLayout, QLabel, QMessageBox, QPushButton, QTextEdit, QVBoxLayout,
)

from app.services.financial_entries_service import create_entry
from app.ui.widgets.field_help import add_field_help


CATEGORIES = {
    "receivable": ["Venda", "Encomenda", "Consignação", "Serviço", "Outras receitas"],
    "payable": ["Material", "Embalagem", "Frete", "Taxa", "Equipamento",
                 "Marketing", "Energia", "Aluguel", "Outras despesas"],
}


class FinancialEntryDialog(QDialog):
    def __init__(self, entry_type, parent=None):
        super().__init__(parent)
        if entry_type not in {"receivable", "payable"}:
            raise ValueError("Tipo de lançamento inválido.")
        self.entry_type = entry_type
        title = "Nova conta a receber" if entry_type == "receivable" else "Nova conta a pagar"
        self.setWindowTitle(title)
        self.setMinimumWidth(560)
        self._create_interface()

    def _create_interface(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(12)

        title = QLabel(self.windowTitle())
        title.setObjectName("page_title")
        layout.addWidget(title)

        guide = QLabel(
            "Como cadastrar:\n"
            "1. Informe o que será recebido ou pago.\n"
            "2. Escolha a categoria e o valor total.\n"
            "3. Defina o vencimento.\n"
            "4. Confira os dados e salve.\n"
            "O lançamento ficará PENDENTE. Ele só entra no fluxo de caixa realizado "
            "quando você usar 'Marcar como recebido/pago'."
        )
        guide.setWordWrap(True)
        guide.setObjectName("page_subtitle")
        layout.addWidget(guide)

        form = QFormLayout()
        form.setVerticalSpacing(12)
        self.description = QTextEdit()
        self.description.setFixedHeight(68)
        self.description.setPlaceholderText("Ex.: Pedido personalizado — cliente")
        form.addRow("Descrição *", self.description)

        self.category = QComboBox()
        self.category.addItems(CATEGORIES[self.entry_type])
        form.addRow("Categoria", self.category)

        self.amount = QDoubleSpinBox()
        self.amount.setDecimals(2)
        self.amount.setRange(0.01, 999999999.99)
        self.amount.setPrefix("R$ ")
        self.amount.setMinimumHeight(40)
        form.addRow("Valor *", self.amount)

        self.due_date = QDateEdit()
        self.due_date.setCalendarPopup(True)
        self.due_date.setDisplayFormat("dd/MM/yyyy")
        self.due_date.setDate(QDate.currentDate())
        form.addRow("Vencimento *", self.due_date)
        add_field_help(form, self.windowTitle())
        layout.addLayout(form)

        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = QPushButton("Cancelar")
        cancel.clicked.connect(self.reject)
        buttons.addWidget(cancel)
        save = QPushButton("Salvar como pendente")
        save.setObjectName("primary_button")
        save.clicked.connect(self._save)
        buttons.addWidget(save)
        layout.addLayout(buttons)

    def _save(self):
        description = self.description.toPlainText().strip()
        if not description:
            QMessageBox.warning(self, "Campo obrigatório", "Informe a descrição.")
            self.description.setFocus()
            return
        try:
            create_entry(
                self.entry_type, description, self.category.currentText(),
                round(self.amount.value() * 100),
                self.due_date.date().toString("yyyy-MM-dd"),
            )
        except (ValueError, RuntimeError) as error:
            QMessageBox.warning(self, "Não foi possível salvar", str(error))
            return
        self.accept()
