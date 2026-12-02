from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)
from PySide6.QtGui import QColor, QBrush

from app.services.stock_intelligence_service import get_stock_intelligence


class StockIntelligenceDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Inteligência de estoque")
        self.resize(1280, 650)
        self.setMinimumSize(1000, 560)
        self._create_interface()
        self.load_data()

    def _create_interface(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(12)

        title = QLabel("Inteligência de estoque")
        title.setObjectName("page_title")
        layout.addWidget(title)

        subtitle = QLabel(
            "Acompanhe consumo, necessidade de reposição e materiais parados."
        )
        subtitle.setObjectName("page_subtitle")
        layout.addWidget(subtitle)

        self.summary_label = QLabel()
        self.summary_label.setWordWrap(True)
        layout.addWidget(self.summary_label)

        self.table = QTableWidget()
        self.table.setColumnCount(12)
        self.table.setHorizontalHeaderLabels([
            "Material",
            "Estoque atual",
            "Mínimo",
            "Ideal",
            "Repor",
            "Consumo 30d",
            "Consumo 60d",
            "Consumo 90d",
            "Custo unitário",
            "Custo estimado",
            "Última movimentação",
            "Situação",
        ])
        self.table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.setWordWrap(False)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(38)
        self.table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(
            0, header.ResizeMode.Stretch
        )
        for column in range(1, 12):
            header.setSectionResizeMode(
                column, header.ResizeMode.ResizeToContents
            )

        layout.addWidget(self.table, 1)

        footer = QHBoxLayout()
        footer.addStretch()
        close_button = QPushButton("Fechar")
        close_button.clicked.connect(self.accept)
        footer.addWidget(close_button)
        layout.addLayout(footer)

    @staticmethod
    def _format_quantity(quantity_milli):
        quantity = quantity_milli / 1_000_000
        return f"{quantity:,.3f}".replace(",", "X").replace(
            ".", ","
        ).replace("X", ".")

    @staticmethod
    def _format_money(value_cents):
        if value_cents is None:
            return "—"
        value = value_cents / 100
        return (
            "R$ "
            + f"{value:,.2f}".replace(",", "X").replace(
                ".", ","
            ).replace("X", ".")
        )

    def _format_unit_cost(self, cost_cents_per_milli, unit):
        # Converte centavos por milésimo da unidade para R$/unidade.
        value = cost_cents_per_milli * 1_000_000 / 100
        return f"R$ {float(value):,.4f}/{unit}".replace(",", "X").replace(
            ".", ","
        ).replace("X", ".")

    def load_data(self):
        materials = get_stock_intelligence()
        self.table.setRowCount(len(materials))

        no_movement = 0
        below_minimum = 0
        replenishment_count = 0

        for row, material in enumerate(materials):
            unit = material["unit_symbol"]
            last_movement = material["last_movement_at"]

            if not last_movement:
                no_movement += 1
                last_movement_text = "Sem movimentação"
            else:
                last_movement_text = str(last_movement)[:10]

            if material["status"] == "Abaixo do mínimo":
                below_minimum += 1
            if material["replenishment_quantity_milli"] is not None and (
                material["replenishment_quantity_milli"] > 0
            ):
                replenishment_count += 1

            ideal = material["target_stock_quantity_milli"]
            replenishment = material["replenishment_quantity_milli"]

            values = [
                f'{material["name"]} ({material["code"] or "sem código"})',
                f'{self._format_quantity(material["current_quantity_milli"])} {unit}',
                f'{self._format_quantity(material["minimum_stock_quantity_milli"])} {unit}',
                (
                    f"{self._format_quantity(ideal)} {unit}"
                    if ideal > 0 else "Não definido"
                ),
                (
                    f"{self._format_quantity(replenishment)} {unit}"
                    if replenishment is not None else "—"
                ),
                f'{self._format_quantity(material["consumption_30d_milli"])} {unit}',
                f'{self._format_quantity(material["consumption_60d_milli"])} {unit}',
                f'{self._format_quantity(material["consumption_90d_milli"])} {unit}',
                self._format_unit_cost(
                    material["average_cost_cents_per_milli"], unit
                ),
                self._format_money(
                    material["estimated_replenishment_cost_cents"]
                ),
                last_movement_text,
                material["status"],
            ]

            for column, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                if column in range(1, 10):
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignRight
                        | Qt.AlignmentFlag.AlignVCenter
                    )
                if column == 11:
                    if material["status"] == "Sem estoque":
                        background, foreground = "#FDE8E8", "#B42318"
                    elif material["status"] == "Abaixo do mínimo":
                        background, foreground = "#FFF1DB", "#A15C00"
                    elif material["status"] == "Reposição recomendada":
                        background, foreground = "#FFF7D6", "#8A6500"
                    else:
                        background, foreground = "#E5F5EC", "#187443"
                    item.setBackground(QBrush(QColor(background)))
                    item.setForeground(QBrush(QColor(foreground)))
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignCenter
                        | Qt.AlignmentFlag.AlignVCenter
                    )
                self.table.setItem(row, column, item)

        self.summary_label.setText(
            f"Materiais ativos: {len(materials)}"
            f"    •    Abaixo do mínimo: {below_minimum}"
            f"    •    Com reposição sugerida: {replenishment_count}"
            f"    •    Sem movimentação registrada: {no_movement}"
        )
