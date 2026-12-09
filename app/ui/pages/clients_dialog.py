from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush
from PySide6.QtWidgets import (
    QDialog, QHBoxLayout, QLabel, QMessageBox, QPushButton,
    QTableWidget, QTableWidgetItem, QVBoxLayout,
)
from app.services.client_service import deactivate_client, get_client, list_clients
from app.ui.pages.client_form import ClientForm


class ClientsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Cadastro de clientes")
        self.resize(900, 560)
        layout = QVBoxLayout(self)
        title = QLabel("Clientes")
        title.setObjectName("page_title")
        layout.addWidget(title)
        subtitle = QLabel("Cadastre os clientes e vincule-os aos projetos personalizados.")
        subtitle.setObjectName("page_subtitle")
        layout.addWidget(subtitle)
        actions = QHBoxLayout()
        add = QPushButton("+ Novo cliente")
        add.setObjectName("primary_button")
        add.clicked.connect(self._new)
        edit = QPushButton("Editar selecionado")
        edit.clicked.connect(self._edit)
        deactivate = QPushButton("Desativar selecionado")
        deactivate.clicked.connect(self._deactivate)
        actions.addWidget(add)
        actions.addWidget(edit)
        actions.addWidget(deactivate)
        actions.addStretch()
        layout.addLayout(actions)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Código", "Nome / razão social", "CPF / CNPJ", "Telefone", "E-mail"])
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, header.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, header.ResizeMode.Stretch)
        for col in (2, 3, 4):
            header.setSectionResizeMode(col, header.ResizeMode.ResizeToContents)
        self.table.cellDoubleClicked.connect(lambda *_: self._edit())
        layout.addWidget(self.table, 1)
        self.refresh_data()

    def refresh_data(self):
        rows = list_clients(active_only=False)
        self.table.setRowCount(len(rows))
        for row, client in enumerate(rows):
            values = [client["code"], client["name"], client.get("document") or "—",
                      client.get("phone") or "—", client.get("email") or "—"]
            for col, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                if col == 0:
                    item.setData(Qt.ItemDataRole.UserRole, client["id"])
                if not client["active"]:
                    item.setForeground(QBrush(Qt.GlobalColor.gray))
                self.table.setItem(row, col, item)

    def _selected_id(self):
        row = self.table.currentRow()
        item = self.table.item(row, 0) if row >= 0 else None
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _new(self):
        if ClientForm(self).exec():
            self.refresh_data()

    def _edit(self):
        client_id = self._selected_id()
        if client_id is None:
            return
        client = get_client(client_id)
        if client and client["active"] and ClientForm(self, client).exec():
            self.refresh_data()

    def _deactivate(self):
        client_id = self._selected_id()
        if client_id is None:
            return
        if QMessageBox.question(
            self, "Desativar cliente",
            "Desativar este cliente? Os projetos já vinculados continuarão preservados.",
        ) != QMessageBox.StandardButton.Yes:
            return
        try:
            deactivate_client(client_id)
        except ValueError as error:
            QMessageBox.warning(self, "Cliente", str(error))
        self.refresh_data()
