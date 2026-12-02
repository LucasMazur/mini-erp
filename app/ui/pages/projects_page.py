from PySide6.QtCore import Qt, QDate
from PySide6.QtWidgets import (
    QComboBox, QDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox, QPushButton, QTableWidget, QTableWidgetItem, QTextEdit,
    QVBoxLayout, QWidget, QDateEdit, QTabWidget,
)
from app.services.project_service import (
    create_project, update_project, list_projects, get_project,
    PROJECT_STATUSES, PROJECT_PRIORITIES,
)

STATUS_LABELS = {
    "entrada": "Entrada", "briefing": "Briefing", "viabilidade": "Viabilidade",
    "planejamento": "Planejamento", "em_execucao": "Em execução",
    "testes": "Testes", "entrega": "Entrega", "concluido": "Concluído",
    "cancelado": "Cancelado",
}


class ProjectForm(QDialog):
    def __init__(self, parent=None, project=None):
        super().__init__(parent)
        self.project = project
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
        self.client = QLineEdit()
        self.client.setPlaceholderText("Cliente ou solicitante")
        form.addRow("Cliente / solicitante", self.client)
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
        self.entry_date = QDateEdit()
        self.entry_date.setCalendarPopup(True)
        self.entry_date.setDisplayFormat("dd/MM/yyyy")
        self.entry_date.setDate(QDate.currentDate())
        form.addRow("Data de entrada *", self.entry_date)
        self.target_date = QDateEdit()
        self.target_date.setCalendarPopup(True)
        self.target_date.setDisplayFormat("dd/MM/yyyy")
        self.target_date.setSpecialValueText("Não definido")
        self.target_date.setMinimumDate(QDate(2000, 1, 1))
        self.target_date.setDate(QDate(2000, 1, 1))
        form.addRow("Prazo desejado", self.target_date)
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

        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = QPushButton("Cancelar")
        cancel.clicked.connect(self.reject)
        buttons.addWidget(cancel)
        save = QPushButton("Salvar projeto")
        save.setObjectName("primary_button")
        save.clicked.connect(self._save)
        buttons.addWidget(save)
        layout.addLayout(buttons)
        if project:
            self._load(project)

    def _load(self, p):
        self.code.setText(p.get("code") or "")
        self.name.setText(p["name"] or "")
        self.client.setText(p.get("client_name") or "")
        self.kind.setCurrentIndex(self.kind.findData(p["project_type"]))
        self.responsible.setText(p.get("responsible") or "")
        self.priority.setCurrentIndex(self.priority.findData(p["priority"]))
        self.status.setCurrentIndex(self.status.findData(p["status"]))
        self.entry_date.setDate(QDate.fromString(p["entry_date"], "yyyy-MM-dd"))
        if p.get("target_date"):
            self.target_date.setDate(QDate.fromString(p["target_date"], "yyyy-MM-dd"))
        for widget, key in ((self.objective,"objective"),(self.need,"client_need"),
            (self.scope,"scope"),(self.deliverables,"deliverables"),
            (self.constraints,"constraints"),(self.notes,"notes")):
            widget.setPlainText(p.get(key) or "")

    def _save(self):
        if not self.name.text().strip():
            QMessageBox.warning(self, "Campo obrigatório", "Informe o nome do projeto.")
            self.name.setFocus()
            return
        target = self.target_date.date()
        values = {
            "name": self.name.text().strip(),
            "client_name": self.client.text().strip() or None,
            "project_type": self.kind.currentData(),
            "responsible": self.responsible.text().strip() or None,
            "priority": self.priority.currentData(),
            "status": self.status.currentData(),
            "entry_date": self.entry_date.date().toString("yyyy-MM-dd"),
            "target_date": target.toString("yyyy-MM-dd") if target > QDate(2000,1,1) else None,
            "objective": self.objective.toPlainText().strip() or None,
            "client_need": self.need.toPlainText().strip() or None,
            "scope": self.scope.toPlainText().strip() or None,
            "deliverables": self.deliverables.toPlainText().strip() or None,
            "constraints": self.constraints.toPlainText().strip() or None,
            "notes": self.notes.toPlainText().strip() or None,
        }
        try:
            if self.project:
                update_project(self.project["id"], **values)
            else:
                create_project(**values)
        except (ValueError, KeyError) as error:
            QMessageBox.warning(self, "Não foi possível salvar", str(error))
            return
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
        layout.addLayout(toolbar)
        actions = QHBoxLayout()
        self.edit_btn = QPushButton("Abrir / editar selecionado")
        self.edit_btn.setEnabled(False)
        self.edit_btn.clicked.connect(self._edit)
        actions.addWidget(self.edit_btn)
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
            vals = [p["code"], p["name"], p.get("client_name") or "—",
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
        self.edit_btn.setEnabled(self._selected() is not None)

    def _new(self):
        if ProjectForm(self).exec():
            self.refresh_data()

    def _edit(self):
        p = self._selected()
        if p:
            full = get_project(p["id"])
            if full and ProjectForm(self, full).exec():
                self.refresh_data()
