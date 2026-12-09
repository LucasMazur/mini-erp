from PySide6.QtCore import Qt, QDate
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.database.connection import is_test_mode
from app.ui.pages.dashboard_page import DashboardPage
from app.ui.pages.categories_page import CategoriesPage
from app.ui.pages.materials_page import MaterialsPage
from app.ui.pages.products_page import ProductsPage
from app.ui.pages.productions_page import ProductionsPage
from app.ui.pages.purchases_page import PurchasesPage
from app.ui.pages.recipes_page import RecipesPage
from app.ui.pages.sales_page import SalesPage
from app.ui.pages.suppliers_page import SuppliersPage
from app.ui.pages.sellers_page import SellersPage
from app.ui.pages.reports_page import ReportsPage
from app.ui.pages.financial_control_page import FinancialControlPage
from app.ui.pages.projects_page import ProjectsPage
from app.ui.dialogs.cost_settings_dialog import CostSettingsDialog


class MainWindow(QMainWindow):
    PAGE_INFO = {
        0: ("Visão geral", "Acompanhe os números mais importantes do seu negócio."),
        1: ("Produtos", "Cadastre e organize seus produtos acabados."),
        2: ("Materiais", "Gerencie matérias-primas e níveis de estoque."),
        3: ("Compras", "Registre entradas e acompanhe seus fornecedores."),
        4: ("Receitas", "Defina os materiais necessários para cada produto."),
        5: ("Produção", "Transforme materiais em produtos prontos para venda."),
        6: ("Vendas", "Registre vendas e acompanhe suas movimentações."),
        7: ("Categorias", "Organize produtos e materiais por categoria."),
        8: ("Fornecedores", "Mantenha os dados dos seus fornecedores."),
        9: ("Relatórios", "Analise resultados e consulte seu histórico."),
        10: ("Vendedores", "Acompanhe consignações, vendas e repasses."),
        11: ("Financeiro", "Controle contas a pagar, receber e vencimentos."),
        12: ("Projetos", "Gerencie briefing, planejamento, execução e entrega de projetos."),
    }

    def __init__(self, test_mode=None):
        super().__init__()
        self.test_mode = is_test_mode() if test_mode is None else test_mode
        title = "MAZURON ERP — AMBIENTE DE TESTE" if self.test_mode else "MAZURON ERP"
        self.setWindowTitle(title)
        self.setMinimumSize(680, 520)
        self._fit_to_screen()
        self.menu_buttons = {}
        self.sidebar = None
        self.sidebar_layout = None
        self.menu_sections = []
        self.brand_text_widget = None
        self.brand_descriptor_widget = None
        self.tagline_widget = None
        self.footer_widget = None
        self._create_interface()

    def _fit_to_screen(self):
        """Start inside the available desktop area, including VNC desktops."""
        screen = QGuiApplication.primaryScreen()
        if screen is None:
            self.resize(1100, 720)
            return
        area = screen.availableGeometry()
        width = max(self.minimumWidth(), min(1360, area.width() - 24))
        height = max(self.minimumHeight(), min(850, area.height() - 48))
        x = area.x() + (area.width() - width) // 2
        y = area.y() + 8
        self.setGeometry(x, y, width, height)

    def _create_interface(self):
        central_widget = QWidget()
        central_widget.setObjectName("app_shell")
        self.setCentralWidget(central_widget)

        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.sidebar = self._create_sidebar()
        main_layout.addWidget(self.sidebar)

        content_area = QWidget()
        content_area.setObjectName("content_area")
        content_layout = QVBoxLayout(content_area)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        content_layout.addWidget(self._create_topbar())

        self.pages = QStackedWidget()
        self.pages.setObjectName("page_stack")
        for page in (
            DashboardPage(on_navigate=self._navigate_to), ProductsPage(), MaterialsPage(), PurchasesPage(),
            RecipesPage(), ProductionsPage(), SalesPage(), CategoriesPage(),
            SuppliersPage(), ReportsPage(), SellersPage(), FinancialControlPage(), ProjectsPage(),
        ):
            self.pages.addWidget(page)

        content_layout.addWidget(self.pages, 1)
        main_layout.addWidget(content_area, 1)
        self._navigate_to(0)

    def _create_sidebar(self):
        sidebar = QFrame()
        sidebar.setFixedWidth(238)
        sidebar.setObjectName("sidebar")
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(18, 24, 18, 18)
        layout.setSpacing(7)

        brand = QHBoxLayout()
        brand.setSpacing(11)
        mark = QLabel("M")
        mark.setObjectName("brand_mark")
        mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        brand.addWidget(mark)

        brand_text = QVBoxLayout()
        brand_text.setSpacing(1)
        name = QLabel("MAZURON")
        name.setObjectName("brand_name")
        self.brand_text_widget = name
        brand_text.addWidget(name)
        descriptor = QLabel("GESTÃO • ERP")
        descriptor.setObjectName("brand_erp")
        self.brand_descriptor_widget = descriptor
        brand_text.addWidget(descriptor)
        brand.addLayout(brand_text)
        brand.addStretch()
        layout.addLayout(brand)

        tagline_text = (
            "⚠ AMBIENTE DE TESTE — dados fictícios"
            if self.test_mode
            else "Controle simples. Decisões melhores."
        )
        tagline = QLabel(tagline_text)
        tagline.setObjectName("brand_tagline")
        tagline.setWordWrap(True)
        if self.test_mode:
            tagline.setStyleSheet("color: #ff6b6b; font-weight: bold;")
        layout.addWidget(tagline)
        self.tagline_widget = tagline
        layout.addSpacing(14)

        self._add_menu_section(layout, "INÍCIO", [("⌂", "Visão geral", 0)])
        self._add_menu_section(
            layout, "OPERAÇÃO",
            [("▦", "Produtos", 1), ("◫", "Materiais", 2),
             ("↙", "Compras", 3), ("◇", "Receitas", 4),
             ("⚙", "Produção", 5), ("↗", "Vendas", 6)]
        )
        self._add_menu_section(
            layout, "GESTÃO",
            [("▤", "Categorias", 7), ("♧", "Fornecedores", 8),
             ("▥", "Relatórios", 9), ("♙", "Vendedores", 10),
             ("$", "Financeiro", 11), ("▣", "Projetos", 12)]
        )

        layout.addStretch()
        footer = QFrame()
        footer.setObjectName("sidebar_footer_card")
        footer_layout = QVBoxLayout(footer)
        footer_layout.setContentsMargins(12, 11, 12, 11)
        footer_layout.setSpacing(3)
        footer_title = QLabel("MAZURON ERP")
        footer_title.setObjectName("sidebar_footer_title")
        footer_layout.addWidget(footer_title)
        footer_text = QLabel(
            "Banco de TESTE • sem dados reais"
            if self.test_mode
            else "Modo local • Seus dados no dispositivo"
        )
        footer_text.setObjectName("sidebar_footer")
        footer_text.setWordWrap(True)
        footer_layout.addWidget(footer_text)
        layout.addWidget(footer)
        self.footer_widget = footer
        self.sidebar_layout = layout
        return sidebar

    def _add_menu_section(self, layout, title, items):
        section = QLabel(title)
        section.setObjectName("menu_section")
        self.menu_sections.append(section)
        layout.addWidget(section)
        for symbol, label, page_index in items:
            button = QPushButton(f"{symbol}    {label}")
            button.setObjectName("menu_button")
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setCheckable(True)
            button.setMinimumHeight(38)
            button.setToolTip(label)
            button.setProperty("menu_symbol", symbol)
            button.setProperty("menu_label", label)
            self.menu_buttons[page_index] = button
            button.clicked.connect(
                lambda checked=False, index=page_index: self._navigate_to(index)
            )
            layout.addWidget(button)

    def _create_topbar(self):
        topbar = QFrame()
        topbar.setObjectName("topbar")
        layout = QHBoxLayout(topbar)
        layout.setContentsMargins(22, 12, 22, 12)
        layout.setSpacing(10)

        titles = QVBoxLayout()
        titles.setSpacing(2)
        self.current_page_title = QLabel(
            "MAZURON ERP • TESTE" if self.test_mode else "MAZURON ERP"
        )
        self.current_page_title.setObjectName("topbar_title")
        if self.test_mode:
            self.current_page_title.setStyleSheet("color: #ff6b6b;")
        titles.addWidget(self.current_page_title)
        self.current_page_subtitle = QLabel("Sistema de gestão • " + self.PAGE_INFO[0][0])
        self.current_page_subtitle.setObjectName("topbar_subtitle")
        titles.addWidget(self.current_page_subtitle)
        layout.addLayout(titles)
        layout.addStretch()

        self.date_label = QLabel(QDate.currentDate().toString("dd/MM/yyyy"))
        self.date_label.setObjectName("topbar_date")
        layout.addWidget(self.date_label)

        local_status = QLabel(
            "●  BANCO DE TESTE" if self.test_mode else "●  Operação local"
        )
        local_status.setObjectName("local_status")
        if self.test_mode:
            local_status.setStyleSheet("color: #ff6b6b; font-weight: bold;")
        layout.addWidget(local_status)

        costs_button = QPushButton("⚙ Custos")
        costs_button.setCursor(Qt.CursorShape.PointingHandCursor)
        costs_button.clicked.connect(self._open_cost_settings)
        layout.addWidget(costs_button)

        project_button = QPushButton("+ Novo projeto")
        self.project_button = project_button
        project_button.setCursor(Qt.CursorShape.PointingHandCursor)
        project_button.clicked.connect(self._open_new_project)
        layout.addWidget(project_button)

        sale_button = QPushButton("+ Nova venda")
        self.sale_button = sale_button
        sale_button.setObjectName("topbar_action")
        sale_button.setCursor(Qt.CursorShape.PointingHandCursor)
        sale_button.clicked.connect(lambda: self._navigate_to(6))
        layout.addWidget(sale_button)
        return topbar

    def _open_new_project(self):
        self._navigate_to(12)
        page = self.pages.widget(12)
        open_new = getattr(page, "open_new_project", None)
        if callable(open_new):
            open_new()

    def _open_cost_settings(self):
        dialog = CostSettingsDialog(self)
        if dialog.exec():
            # Refresh the production page so the next preview uses updated rates.
            page = self.pages.widget(5)
            refresh = getattr(page, "refresh_data", None)
            if callable(refresh):
                refresh()

    def _navigate_to(self, index):
        self.pages.setCurrentIndex(index)
        title, subtitle = self.PAGE_INFO[index]
        self.current_page_title.setText(
            "MAZURON ERP • TESTE" if self.test_mode else "MAZURON ERP"
        )
        self.current_page_subtitle.setText(f"Sistema de gestão • {title}  /  {subtitle}")

        page = self.pages.widget(index)
        refresh = getattr(page, "refresh_data", None)
        if callable(refresh):
            refresh()

        for page_index, button in self.menu_buttons.items():
            button.setChecked(page_index == index)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        width = self.width()
        compact = width < 1120
        narrow = width < 820

        self.sidebar.setFixedWidth(76 if compact else 238)
        self.sidebar_layout.setContentsMargins(
            8 if compact else 16, 16, 8 if compact else 16, 12
        )
        self.brand_text_widget.setVisible(not compact)
        self.brand_descriptor_widget.setVisible(not compact)
        self.tagline_widget.setVisible(not compact)
        self.footer_widget.setVisible(not compact)
        for section in self.menu_sections:
            section.setVisible(not compact)

        for button in self.menu_buttons.values():
            symbol = button.property("menu_symbol")
            label = button.property("menu_label")
            button.setText(str(symbol) if compact else f"{symbol}    {label}")
            button.setMinimumHeight(42 if compact else 38)
            button.setStyleSheet(
                "text-align: center; padding: 8px 2px;" if compact else ""
            )

        self.date_label.setVisible(not narrow)
        self.current_page_subtitle.setVisible(not narrow)
        self.sale_button.setText("+" if narrow else "+ Nova venda")
        self.sale_button.setToolTip("Nova venda")
        self.project_button.setText("+" if narrow else "+ Novo projeto")
        self.project_button.setToolTip("Novo projeto")
