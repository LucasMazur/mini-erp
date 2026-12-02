from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from app.database.connection import get_connection
from app.ui.pages.stock_intelligence_dialog import StockIntelligenceDialog


class BarChart(QWidget):
    def __init__(self, title, parent=None):
        super().__init__(parent)
        self.title = title
        self.values = []
        self.setMinimumHeight(230)

    def set_values(self, values):
        self.values = values
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QColor("#EAF0FC"))
        font = QFont()
        font.setPointSize(11)
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(0, 20, self.title)

        if not self.values:
            painter.setPen(QColor("#8D9BB6"))
            painter.drawText(0, 60, "Sem dados para o período.")
            return

        max_value = max(value for _, value in self.values) or 1
        top = 42
        row_height = min(34, (self.height() - top - 8) / len(self.values))
        label_width = 125
        value_width = 85
        bar_width = max(30, self.width() - label_width - value_width - 18)

        for index, (label, value) in enumerate(self.values):
            y = top + index * row_height
            painter.setPen(QColor("#A8B5CC"))
            painter.drawText(
                QRectF(0, y, label_width - 8, row_height),
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                str(label)[:18],
            )
            background = QRectF(label_width, y + 7, bar_width, 13)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#253149"))
            painter.drawRoundedRect(background, 6, 6)
            filled = QRectF(
                label_width, y + 7, bar_width * value / max_value, 13
            )
            painter.setBrush(QColor("#7C5CFF"))
            painter.drawRoundedRect(filled, 6, 6)
            painter.setPen(QColor("#EAF0FC"))
            painter.drawText(
                QRectF(label_width + bar_width + 8, y, value_width, row_height),
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
                self._format_value(value),
            )

    @staticmethod
    def _format_value(value):
        return f"{value:,.0f}".replace(",", ".")


class MonthlyChart(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.values = []
        self.setMinimumHeight(250)

    def set_values(self, values):
        self.values = values
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QColor("#263445"))
        font = QFont()
        font.setPointSize(11)
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(0, 20, "Fluxo de caixa mensal — últimos 6 meses")

        if not self.values:
            painter.setPen(QColor("#8D9BB6"))
            painter.drawText(0, 60, "Sem dados para o período.")
            return

        left, right, top, bottom = 42, 12, 45, 35
        chart_width = max(1, self.width() - left - right)
        chart_height = max(1, self.height() - top - bottom)
        maximum = max(abs(value) for _, value in self.values) or 1
        zero_y = top + chart_height / 2

        painter.setPen(QPen(QColor("#2A3850"), 1))
        for step in range(5):
            y = top + chart_height * step / 4
            painter.drawLine(int(left), int(y), int(left + chart_width), int(y))
        painter.setPen(QPen(QColor("#51627D"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(int(left), int(zero_y), int(left + chart_width), int(zero_y))

        count = len(self.values)
        points = []
        for index, (month, value) in enumerate(self.values):
            x = left + chart_width * (index + 0.5) / count
            y = zero_y - (value / maximum) * (chart_height / 2)
            points.append((x, y))
            painter.setPen(QColor("#7C5CFF"))
            painter.drawText(
                QRectF(x - 30, top + chart_height + 8, 60, 22),
                Qt.AlignmentFlag.AlignHCenter,
                month,
            )

        painter.setPen(QPen(QColor("#526B86"), 3))
        for first, second in zip(points, points[1:]):
            painter.drawLine(int(first[0]), int(first[1]), int(second[0]), int(second[1]))

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#526B86"))
        for x, y in points:
            painter.drawEllipse(int(x - 4), int(y - 4), 8, 8)


class DashboardPage(QWidget):
    def __init__(self, on_navigate=None):
        super().__init__()
        self.on_navigate = on_navigate
        self.value_labels = {}
        self._create_interface()
        self.refresh_data()

    def _create_interface(self):
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        outer_layout.addWidget(scroll_area)

        content_widget = QWidget()
        scroll_area.setWidget(content_widget)

        layout = QVBoxLayout(content_widget)
        layout.setContentsMargins(28, 24, 28, 28)
        layout.setSpacing(14)
        self.content_layout = layout

        title = QLabel("Visão geral da loja")
        title.setObjectName("section_title")
        layout.addWidget(title)

        subtitle = QLabel(
            "Veja o que está acontecendo na loja. Clique nos indicadores para abrir os detalhes."
        )
        subtitle.setObjectName("page_subtitle")
        layout.addWidget(subtitle)

        stock_shortcut_row = QHBoxLayout()
        stock_shortcut_row.addStretch()
        self.stock_intelligence_button = QPushButton("📦 Inteligência de estoque")
        self.stock_intelligence_button.setObjectName("primary_button")
        self.stock_intelligence_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.stock_intelligence_button.setMinimumHeight(38)
        self.stock_intelligence_button.clicked.connect(self.open_stock_intelligence)
        stock_shortcut_row.addWidget(self.stock_intelligence_button)
        layout.addLayout(stock_shortcut_row)

        onboarding_title = QLabel("Primeiros passos")
        onboarding_title.setObjectName("page_subtitle")
        layout.addWidget(onboarding_title)

        onboarding_hint = QLabel(
            "Siga esta sequência para começar: organize os cadastros, defina as receitas, "
            "registre compras, produza e depois lance as vendas. Use os botões ? ao lado "
            "dos campos para entender como preencher cada informação."
        )
        onboarding_hint.setWordWrap(True)
        layout.addWidget(onboarding_hint)

        onboarding_layout = QGridLayout()
        onboarding_layout.setSpacing(6)
        onboarding_steps = [
            ("1. Categorias", 7),
            ("2. Fornecedores", 8),
            ("3. Materiais", 2),
            ("4. Produtos", 1),
            ("5. Receitas", 4),
            ("6. Compras", 3),
            ("7. Produção", 5),
            ("8. Vendas", 6),
            ("9. Financeiro", 11),
        ]
        self.onboarding_layout = onboarding_layout
        self.onboarding_buttons = []
        for step_index, (step_text, page_index) in enumerate(onboarding_steps):
            step_button = QPushButton(step_text)
            step_button.setObjectName("dashboard_step_button")
            step_button.setCursor(Qt.CursorShape.PointingHandCursor)
            step_button.setMinimumHeight(34)
            if self.on_navigate:
                step_button.clicked.connect(
                    lambda checked=False, index=page_index: self.on_navigate(index)
                )
            self.onboarding_buttons.append(step_button)
            onboarding_layout.addWidget(step_button, step_index // 3, step_index % 3)
        layout.addLayout(onboarding_layout)

        priority_title = QLabel("O que precisa da sua atenção")
        priority_title.setObjectName("page_subtitle")
        layout.addWidget(priority_title)

        cards_layout = QGridLayout()
        cards_layout.setSpacing(12)
        self.cards_layout = cards_layout
        self.card_widgets = []
        indicators = [
            ("Materiais abaixo do mínimo", "low_stock_count", "0", 2,
             "Clique para abrir Materiais e conferir o que precisa ser reposto."),
            ("Vendas neste mês", "sales_month", "R$ 0,00", 6,
             "Total das vendas confirmadas neste mês. Clique para consultar as vendas."),
            ("Resultado estimado do mês", "operating_result", "R$ 0,00", 9,
             "Vendas menos custo dos produtos vendidos e despesas operacionais registradas."),
            ("Movimento líquido do mês", "financial", "R$ 0,00", 9,
             "Entradas menos saídas registradas neste mês; não representa o saldo bancário atual."),
            ("Compras neste mês", "purchases_month", "R$ 0,00", 3,
             "Valor das compras de materiais registradas neste mês."),
            ("Valor estimado do estoque", "stock_value", "R$ 0,00", 2,
             "Valor calculado a partir das movimentações registradas no estoque."),
            ("Produções neste mês", "productions", "0", 5,
             "Quantidade de lotes de produção registrados neste mês."),
            ("Produtos com saldo", "products_stock", "0", 1,
             "Produtos acabados que possuem quantidade disponível para venda."),
            ("Faturamento acumulado", "sales_all_time", "R$ 0,00", 6,
             "Soma das vendas não estornadas desde o início do uso do ERP."),
            ("Vendas registradas", "sales_count_all_time", "0", 6,
             "Número de vendas confirmadas e não estornadas."),
            ("Margem bruta do mês", "gross_margin", "R$ 0,00", 9,
             "Vendas do mês menos o custo dos produtos vendidos; também mostra o percentual."),
        ]
        for index, (name, key, value, page_index, description) in enumerate(indicators):
            card, value_label = self._create_card(
                name, value, page_index, description
            )
            self.value_labels[key] = value_label
            self.card_widgets.append(card)
            cards_layout.addWidget(card, index // 3, index % 3)
        for column in range(3):
            cards_layout.setColumnStretch(column, 1)
        layout.addLayout(cards_layout)

        charts_layout = QGridLayout()
        charts_layout.setSpacing(14)
        self.charts_layout = charts_layout
        self.monthly_chart = MonthlyChart()
        self.top_products_chart = BarChart(
            "Produtos mais vendidos (quantidade)"
        )
        self.low_stock_chart = BarChart(
            "Materiais abaixo do mínimo (quantidade a repor)"
        )
        charts_layout.addWidget(self.monthly_chart, 0, 0)
        charts_layout.addWidget(self.top_products_chart, 0, 1)
        charts_layout.addWidget(self.low_stock_chart, 1, 0, 1, 2)
        layout.addLayout(charts_layout)
        layout.addStretch()
        self._reflow_layouts()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._reflow_layouts()

    def _reflow_layouts(self):
        if not hasattr(self, "charts_layout"):
            return
        width = max(1, self.width())
        self.content_layout.setContentsMargins(16 if width < 760 else 22 if width < 1050 else 28, 16 if width < 760 else 24, 16 if width < 760 else 22 if width < 1050 else 28, 20)
        card_columns = 1 if width < 680 else 2 if width < 1080 else 3
        while self.cards_layout.count():
            self.cards_layout.takeAt(0)
        for index, card in enumerate(self.card_widgets):
            self.cards_layout.addWidget(card, index // card_columns, index % card_columns)
        for column in range(3):
            self.cards_layout.setColumnStretch(column, 1 if column < card_columns else 0)
        step_columns = 1 if width < 600 else 2 if width < 920 else 3
        while self.onboarding_layout.count():
            self.onboarding_layout.takeAt(0)
        for index, button in enumerate(self.onboarding_buttons):
            self.onboarding_layout.addWidget(button, index // step_columns, index % step_columns)
        chart_columns = 1 if width < 900 else 2
        while self.charts_layout.count():
            self.charts_layout.takeAt(0)
        self.charts_layout.addWidget(self.monthly_chart, 0, 0)
        self.charts_layout.addWidget(self.top_products_chart, 1 if chart_columns == 1 else 0, 0 if chart_columns == 1 else 1)
        self.charts_layout.addWidget(self.low_stock_chart, 2 if chart_columns == 1 else 1, 0, 1, chart_columns)

    def _create_card(self, name, value, page_index, description):
        card = QPushButton()
        card.setObjectName("dashboard_card")
        card.setCursor(Qt.CursorShape.PointingHandCursor)
        card.setMinimumHeight(128)
        card.setToolTip(description)
        card.setAccessibleName(f"{name}. {description}")
        card.setStyleSheet(
            "QPushButton#dashboard_card { text-align: left; }"
            "QPushButton#dashboard_card:hover { border: 1px solid #7C5CFF; }"
            "QPushButton#dashboard_card:pressed { background: #1D2942; }"
        )
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 14, 16, 14)
        card_layout.setSpacing(7)
        name_label = QLabel(name)
        name_label.setObjectName("card_name")
        name_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        value_label = QLabel(value)
        value_label.setObjectName("card_value")
        value_label.setWordWrap(True)
        value_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        description_label = QLabel(description)
        description_label.setObjectName("page_subtitle")
        description_label.setWordWrap(True)
        description_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        card_layout.addWidget(name_label)
        card_layout.addWidget(value_label)
        card_layout.addWidget(description_label)
        if self.on_navigate:
            card.clicked.connect(
                lambda checked=False, index=page_index: self.on_navigate(index)
            )
        return card, value_label

    @staticmethod
    def _format_currency(cents):
        return f"R$ {cents / 100:,.2f}".replace(",", "X").replace(
            ".", ","
        ).replace("X", ".")

    def open_stock_intelligence(self):
        dialog = StockIntelligenceDialog(self)
        dialog.exec()

    def refresh_data(self):
        with get_connection() as connection:
            sales = connection.execute(
                """
                SELECT COALESCE(SUM(total_cents), 0) AS total
                FROM sales
                WHERE reversed_at IS NULL
                  AND sale_date >= date('now', 'localtime', 'start of month')
                  AND sale_date < date('now', 'localtime', 'start of month', '+1 month')
                """
            ).fetchone()

            sales_all_time = connection.execute(
                """
                SELECT COUNT(*) AS sales_count,
                       COALESCE(SUM(total_cents), 0) AS total
                FROM sales
                WHERE reversed_at IS NULL
                """
            ).fetchone()

            gross_margin = connection.execute(
                """
                SELECT
                    COALESCE((
                        SELECT SUM(s.total_cents)
                        FROM sales s
                        WHERE s.reversed_at IS NULL
                          AND s.sale_date >= date('now', 'localtime', 'start of month')
                          AND s.sale_date < date('now', 'localtime', 'start of month', '+1 month')
                    ), 0) AS revenue_cents,
                    COALESCE((
                        SELECT -SUM(sm.value_cents)
                        FROM stock_movements sm
                        JOIN sales s
                          ON sm.reference_type = 'sale'
                         AND sm.reference_id = s.id
                        WHERE sm.movement_type = 'sale'
                          AND s.reversed_at IS NULL
                          AND s.sale_date >= date('now', 'localtime', 'start of month')
                          AND s.sale_date < date('now', 'localtime', 'start of month', '+1 month')
                    ), 0) AS cost_cents
                """
            ).fetchone()

            purchases = connection.execute(
                """
                SELECT COALESCE(SUM(amount_cents), 0) AS total
                FROM financial_transactions
                WHERE origin = 'purchase'
                  AND direction = 'expense'
                  AND transaction_date >= date('now', 'localtime', 'start of month')
                  AND transaction_date < date('now', 'localtime', 'start of month', '+1 month')
                  AND NOT EXISTS (
                      SELECT 1
                      FROM financial_transactions reversal
                      WHERE reversal.origin = 'purchase_reversal'
                        AND reversal.reference_id = financial_transactions.reference_id
                  )
                """
            ).fetchone()

            stock_value = connection.execute(
                """
                SELECT COALESCE(SUM(value_cents), 0) AS total
                FROM stock_movements
                """
            ).fetchone()

            product_stock = connection.execute(
                """
                SELECT COUNT(*) AS total
                FROM products p
                WHERE p.active = 1 AND COALESCE((
                    SELECT SUM(sm.quantity_milli)
                    FROM stock_movements sm
                    WHERE sm.product_id = p.id
                ), 0) > 0
                """
            ).fetchone()

            productions = connection.execute(
                """
                SELECT COUNT(*) AS total
                FROM productions
                WHERE occurred_at >= date('now', 'localtime', 'start of month')
                  AND occurred_at < date('now', 'localtime', 'start of month', '+1 month')
                """
            ).fetchone()

            financial = connection.execute(
                """
                SELECT
                    COALESCE(SUM(CASE WHEN direction = 'income'
                        THEN amount_cents ELSE 0 END), 0) -
                    COALESCE(SUM(CASE WHEN direction = 'expense'
                        THEN amount_cents ELSE 0 END), 0) AS balance
                FROM financial_transactions
                WHERE transaction_date >= date('now', 'localtime', 'start of month')
                  AND transaction_date < date('now', 'localtime', 'start of month', '+1 month')
                """
            ).fetchone()

            operating_expenses = connection.execute(
                """
                SELECT COALESCE(SUM(amount_cents), 0) AS total
                FROM financial_transactions
                WHERE direction = 'expense'
                  AND origin = 'manual'
                  AND COALESCE(category, '') <> 'Compra de materiais'
                  AND transaction_date >= date('now', 'localtime', 'start of month')
                  AND transaction_date < date('now', 'localtime', 'start of month', '+1 month')
                """
            ).fetchone()

            monthly_rows = connection.execute(
                """
                SELECT strftime('%Y-%m', transaction_date) AS month,
                       COALESCE(SUM(CASE WHEN direction = 'income'
                           THEN amount_cents ELSE 0 END), 0) AS income,
                       COALESCE(SUM(CASE WHEN direction = 'expense'
                           THEN amount_cents ELSE 0 END), 0) AS expense
                FROM financial_transactions
                WHERE transaction_date >= date('now', 'localtime', 'start of month', '-5 months')
                  AND transaction_date < date('now', 'localtime', 'start of month', '+1 month')
                GROUP BY strftime('%Y-%m', transaction_date)
                ORDER BY month
                """
            ).fetchall()

            top_products = connection.execute(
                """
                SELECT si.product_name_snapshot AS name,
                       SUM(si.quantity_milli) AS quantity
                FROM sale_items si
                JOIN sales s ON s.id = si.sale_id
                WHERE s.reversed_at IS NULL
                GROUP BY si.product_name_snapshot
                ORDER BY quantity DESC
                LIMIT 5
                """
            ).fetchall()

            low_stock = connection.execute(
                """
                SELECT m.name,
                       COALESCE(SUM(sm.quantity_milli), 0) AS current_stock,
                       m.minimum_stock_quantity_milli AS minimum_stock
                FROM materials m
                LEFT JOIN stock_movements sm ON sm.material_id = m.id
                WHERE m.active = 1
                GROUP BY m.id
                HAVING current_stock <= 0 OR current_stock < minimum_stock
                ORDER BY CASE WHEN current_stock <= 0 THEN 0 ELSE 1 END,
                         current_stock - minimum_stock
                LIMIT 8
                """
            ).fetchall()

            low_stock_total = connection.execute(
                """
                SELECT COUNT(*) AS total
                FROM (
                    SELECT m.id
                    FROM materials m
                    LEFT JOIN stock_movements sm ON sm.material_id = m.id
                    WHERE m.active = 1
                    GROUP BY m.id
                    HAVING COALESCE(SUM(sm.quantity_milli), 0) <= 0
                        OR COALESCE(SUM(sm.quantity_milli), 0)
                            < m.minimum_stock_quantity_milli
                )
                """
            ).fetchone()["total"]

        self.value_labels["sales_month"].setText(
            self._format_currency(sales["total"])
        )
        self.value_labels["sales_all_time"].setText(
            self._format_currency(sales_all_time["total"])
        )
        self.value_labels["sales_count_all_time"].setText(
            str(sales_all_time["sales_count"])
        )
        self.value_labels["purchases_month"].setText(
            self._format_currency(purchases["total"])
        )
        self.value_labels["stock_value"].setText(
            self._format_currency(stock_value["total"])
        )
        self.value_labels["low_stock_count"].setText(str(low_stock_total))
        self.value_labels["low_stock_count"].setStyleSheet(
            "color: #FF6B7A;" if low_stock else "color: #45E0C8;"
        )
        self.value_labels["products_stock"].setText(str(product_stock["total"]))
        self.value_labels["productions"].setText(
            f"{productions['total']} lotes"
        )
        gross_profit = (
            gross_margin["revenue_cents"] - gross_margin["cost_cents"]
        )
        margin_percent = (
            gross_profit / gross_margin["revenue_cents"] * 100
            if gross_margin["revenue_cents"] > 0 else 0
        )
        self.value_labels["gross_margin"].setText(
            f"{self._format_currency(gross_profit)} ({margin_percent:.1f}%)"
            .replace(".", ",")
        )
        self.value_labels["gross_margin"].setStyleSheet(
            "color: #45E0C8;" if gross_profit >= 0 else "color: #FF6B7A;"
        )
        operating_result = gross_profit - operating_expenses["total"]
        self.value_labels["operating_result"].setText(
            self._format_currency(operating_result)
        )
        self.value_labels["operating_result"].setStyleSheet(
            "color: #187443;" if operating_result >= 0 else "color: #B42318;"
        )
        self.value_labels["financial"].setText(
            self._format_currency(financial["balance"])
        )
        self.value_labels["financial"].setStyleSheet(
            "color: #187443;" if financial["balance"] >= 0
            else "color: #B42318;"
        )

        month_names = {
            "01": "Jan", "02": "Fev", "03": "Mar", "04": "Abr",
            "05": "Mai", "06": "Jun", "07": "Jul", "08": "Ago",
            "09": "Set", "10": "Out", "11": "Nov", "12": "Dez",
        }
        monthly_data = {row["month"]: row for row in monthly_rows}
        month_keys = connection_month_keys()
        chart_values = []
        for key in month_keys:
            row = monthly_data.get(key, {"income": 0, "expense": 0})
            month_label = f"{month_names[key[5:7]]}/{key[2:4]}"
            chart_values.append((
                month_label,
                (row["income"] - row["expense"]) / 100,
            ))
        self.monthly_chart.set_values(chart_values)
        self.top_products_chart.set_values([
            (row["name"], row["quantity"] / 1_000_000) for row in top_products
        ])
        self.low_stock_chart.set_values([
            (row["name"], max(0, row["minimum_stock"] - row["current_stock"]) / 1_000_000)
            for row in low_stock
        ])


def connection_month_keys():
    from datetime import date

    today = date.today().replace(day=1)
    months = []
    for offset in range(5, -1, -1):
        year = today.year
        month = today.month - offset
        while month <= 0:
            month += 12
            year -= 1
        months.append(f"{year:04d}-{month:02d}")
    return months
