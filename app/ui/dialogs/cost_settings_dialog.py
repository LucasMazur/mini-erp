from PySide6.QtWidgets import (
    QDialog, QFormLayout, QDoubleSpinBox, QHBoxLayout, QLabel,
    QMessageBox, QPushButton, QVBoxLayout,
)

from app.services.cost_settings_service import (
    DEFAULT_SETTINGS, get_cost_settings, save_cost_settings,
)


class CostSettingsDialog(QDialog):
    """Global rates used by product and production cost calculations."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Configurações globais de custos")
        self.resize(620, 650)
        self._inputs = {}
        self._create_interface()
        self._load_values()

    def _money_input(self, key, label):
        field = QDoubleSpinBox()
        field.setDecimals(2)
        field.setRange(0, 999999999.99)
        field.setPrefix("R$ ")
        field.setGroupSeparatorShown(True)
        self._inputs[key] = field
        self.form.addRow(label, field)
        return field

    def _number_input(self, key, label, suffix="", decimals=2, maximum=100000000):
        field = QDoubleSpinBox()
        field.setDecimals(decimals)
        field.setRange(0, maximum)
        field.setSuffix(suffix)
        field.setGroupSeparatorShown(True)
        self._inputs[key] = field
        self.form.addRow(label, field)
        return field

    def _create_interface(self):
        layout = QVBoxLayout(self)
        title = QLabel("Custos globais")
        title.setObjectName("page_title")
        layout.addWidget(title)
        intro = QLabel(
            "Defina as tarifas e taxas usadas pelo sistema. Os valores são "
            "compartilhados por todos os produtos; cada produto informa apenas "
            "seu tempo de produção e consumo."
        )
        intro.setObjectName("page_subtitle")
        intro.setWordWrap(True)
        layout.addWidget(intro)

        self.form = QFormLayout()
        self.form.setVerticalSpacing(10)
        self._money_input("labor_rate_per_hour_cents", "Mão de obra por hora")
        self._money_input("electricity_rate_per_kwh_cents", "Energia elétrica (R$/kWh)")
        self._number_input("machine_power_watts", "Potência média da máquina", " W", 1)
        self._money_input("machine_purchase_cost_cents", "Valor de compra da máquina")
        self._number_input("machine_lifetime_hours", "Vida útil estimada", " horas", 0)
        self._money_input(
            "maintenance_cost_per_machine_hour_cents",
            "Reserva de manutenção por hora de máquina",
        )
        self._number_input(
            "material_waste_basis_points", "Perda/refugo de material", "%", 2, 100
        )
        layout.addLayout(self.form)

        section = QLabel("Taxas sobre vendas (para margem, não para estoque)")
        section.setObjectName("form_section_title")
        layout.addWidget(section)
        self._number_input("payment_fee_basis_points", "Taxa da maquininha/cartão", "%", 2, 100)
        self._number_input("marketplace_fee_basis_points", "Comissão de marketplace", "%", 2, 100)
        self._number_input("sales_tax_basis_points", "Impostos variáveis sobre venda", "%", 2, 100)

        self.depreciation_label = QLabel("Depreciação estimada: —")
        self.depreciation_label.setObjectName("form_section_hint")
        layout.addWidget(self.depreciation_label)
        self._inputs["machine_purchase_cost_cents"].valueChanged.connect(
            self._update_depreciation
        )
        self._inputs["machine_lifetime_hours"].valueChanged.connect(
            self._update_depreciation
        )

        note = QLabel(
            "Dica: tinta, primer, verniz, lixa, cola, ferragens, ecobag base, "
            "etiquetas e embalagem podem ser cadastrados como materiais e incluídos "
            "na receita. Assim o estoque é baixado e o custo não é contado duas vezes."
        )
        note.setObjectName("form_section_hint")
        note.setWordWrap(True)
        layout.addWidget(note)

        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = QPushButton("Cancelar")
        cancel.clicked.connect(self.reject)
        buttons.addWidget(cancel)
        save = QPushButton("Salvar configurações")
        save.setObjectName("primary_button")
        save.clicked.connect(self._save)
        buttons.addWidget(save)
        layout.addLayout(buttons)

    def _load_values(self):
        values = get_cost_settings()
        for key, field in self._inputs.items():
            value = values.get(key, DEFAULT_SETTINGS[key])
            if key.endswith("_cents"):
                field.setValue(value / 100)
            elif key.endswith("_basis_points"):
                field.setValue(value / 100)
            else:
                field.setValue(value)
        self._update_depreciation()

    def _update_depreciation(self, *_):
        price = self._inputs["machine_purchase_cost_cents"].value()
        hours = self._inputs["machine_lifetime_hours"].value()
        value = price / hours if hours > 0 else 0
        self.depreciation_label.setText(
            f"Depreciação estimada: R$ {value:,.2f}/hora de máquina".replace(",", "X").replace(".", ",").replace("X", ".")
        )

    def _save(self):
        values = {}
        for key, field in self._inputs.items():
            value = field.value()
            if key.endswith("_cents"):
                value = round(value * 100)
            elif key.endswith("_basis_points"):
                value = round(value * 100)
            else:
                value = round(value)
            values[key] = int(value)

        try:
            save_cost_settings(values)
        except ValueError as error:
            QMessageBox.warning(self, "Configuração inválida", str(error))
            return

        QMessageBox.information(
            self, "Custos atualizados",
            "As configurações globais foram salvas. Serão usadas nos próximos cálculos e produções.",
        )
        self.accept()
