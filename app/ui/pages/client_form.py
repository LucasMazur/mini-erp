from PySide6.QtWidgets import (
    QDialog, QFormLayout, QHBoxLayout, QLineEdit, QMessageBox,
    QPushButton, QTextEdit, QVBoxLayout, QLabel,
)
from app.services.client_service import create_client


class ClientForm(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Cadastrar cliente")
        self.resize(520, 500)
        layout = QVBoxLayout(self)
        title = QLabel("Novo cliente")
        title.setObjectName("page_title")
        layout.addWidget(title)
        form = QFormLayout()
        self.name = QLineEdit()
        self.document = QLineEdit()
        self.phone = QLineEdit()
        self.email = QLineEdit()
        self.address = QTextEdit()
        self.address.setMaximumHeight(80)
        self.notes = QTextEdit()
        self.notes.setMaximumHeight(80)
        form.addRow("Nome / razão social *", self.name)
        form.addRow("CPF / CNPJ", self.document)
        form.addRow("Telefone / WhatsApp", self.phone)
        form.addRow("E-mail", self.email)
        form.addRow("Endereço", self.address)
        form.addRow("Observações", self.notes)
        layout.addLayout(form)
        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = QPushButton("Cancelar")
        cancel.clicked.connect(self.reject)
        buttons.addWidget(cancel)
        save = QPushButton("Salvar cliente")
        save.setObjectName("primary_button")
        save.clicked.connect(self._save)
        buttons.addWidget(save)
        layout.addLayout(buttons)
        self.client_id = None

    def _save(self):
        try:
            self.client_id = create_client(
                name=self.name.text(),
                document=self.document.text(),
                phone=self.phone.text(),
                email=self.email.text(),
                address=self.address.toPlainText(),
                notes=self.notes.toPlainText(),
            )
        except ValueError as error:
            QMessageBox.warning(self, "Não foi possível salvar", str(error))
            return
        self.accept()
