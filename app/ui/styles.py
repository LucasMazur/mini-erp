APP_STYLE = """
/* MAZURON ERP — dark responsive design system */
QWidget {
    font-family: "Segoe UI";
    font-size: 13px;
    color: #E7ECF7;
    background: #101827;
}
QMainWindow, #app_shell, #content_area, #page_stack { background: #101827; }
QLabel { background: transparent; }

/* Sidebar */
#sidebar { background: #0C1321; border: none; }
#brand_mark {
    color: #FFFFFF; background: #7C5CFF; border-radius: 13px;
    min-width: 43px; max-width: 43px; min-height: 43px; max-height: 43px;
    font-size: 27px; font-weight: 900;
}
#brand_name { color: #F5F7FF; font-size: 17px; font-weight: 800; letter-spacing: 2px; }
#brand_erp { color: #8D9BB6; font-size: 9px; font-weight: 700; letter-spacing: 2px; }
#brand_tagline { color: #8D9BB6; font-size: 11px; padding-top: 8px; }
#menu_section { color: #65748F; font-size: 9px; font-weight: 800; letter-spacing: 1.5px; padding: 10px 9px 4px 9px; }
#menu_button {
    color: #AAB7D0; background: transparent; border: 1px solid transparent;
    border-radius: 9px; text-align: left; padding: 9px 11px;
    font-size: 12px; font-weight: 600;
}
#menu_button:hover { color: #FFFFFF; background: #1B2940; }
#menu_button:checked {
    color: #FFFFFF; background: #292448;
    border: 1px solid #4C3D8E; font-weight: 700;
}
#sidebar_footer_card { background: #151F31; border: 1px solid #26334B; border-radius: 11px; }
#sidebar_footer_title { color: #E4EBF8; font-size: 10px; font-weight: 800; }
#sidebar_footer { color: #8796B2; font-size: 9px; }

/* Header */
#topbar { background: #141F32; border: none; border-bottom: 1px solid #26334B; }
#topbar_title { color: #F5F7FF; font-size: 17px; font-weight: 800; }
#topbar_subtitle { color: #8D9BB6; font-size: 10px; }
#topbar_date { color: #A8B5CC; font-size: 11px; padding: 0 8px; }
#local_status { color: #45E0C8; background: #123D3A; border-radius: 10px; padding: 7px 10px; font-size: 10px; font-weight: 700; }
#topbar_action, #primary_button {
    color: #FFFFFF; background: #7C5CFF; border: 1px solid #7C5CFF;
    border-radius: 8px; padding: 9px 15px; font-weight: 700;
}
#topbar_action:hover, #primary_button:hover { background: #6847E8; border-color: #6847E8; }

/* Headings and cards */
#page_title { color: #F5F7FF; font-size: 25px; font-weight: 800; }
#page_subtitle { color: #8D9BB6; font-size: 12px; }
#section_title { color: #EAF0FC; font-size: 15px; font-weight: 750; }
#dashboard_card, #form_card {
    background: #19243A; border: 1px solid #283650; border-radius: 13px;
}
#dashboard_card:hover { border: 1px solid #7C5CFF; background: #1D2942; }
#card_name { color: #9BAAC4; font-size: 11px; font-weight: 600; }
#card_value { color: #F5F7FF; font-size: 25px; font-weight: 800; }
#form_section_title { color: #EAF0FC; font-size: 14px; font-weight: 750; }
#form_section_hint { color: #8D9BB6; font-size: 10px; }
#sale_total { color: #F5F7FF; font-size: 25px; font-weight: 800; }
#dashboard_step_button { color: #D9D2FF; background: #292448; border: 1px solid #433875; padding: 5px 7px; font-size: 10px; border-radius: 7px; }
#dashboard_step_button:hover { background: #372F5D; border-color: #7C5CFF; }
#field_help_button { color: #B7C7E4; background: #202E46; border: 1px solid #344561; border-radius: 10px; font-weight: 800; padding: 0; }
#field_help_button:hover { background: #2A3B58; border-color: #7C5CFF; }

/* Buttons */
QPushButton {
    color: #D5DEEF; background: #202E46; border: 1px solid #344561;
    border-radius: 8px; padding: 8px 13px; font-weight: 600;
}
QPushButton:hover { background: #293B58; border-color: #516787; }
QPushButton:pressed { background: #1A263B; }
QPushButton:disabled { color: #65748F; background: #151F31; border-color: #253149; }
QPushButton#primary_button { color: #FFFFFF; background: #7C5CFF; border-color: #7C5CFF; }
QPushButton#danger_button {
    color: #FFFFFF; background: #B9384A; border: 1px solid #D44B5D;
    border-radius: 7px; padding: 5px 12px; font-weight: 750;
}
QPushButton#danger_button:hover { background: #D04456; border-color: #F16A79; }
QPushButton#danger_button:pressed { background: #8F2636; }


/* Inputs */
QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox, QDateEdit, QTimeEdit {
    color: #E7ECF7; background: #151F31; border: 1px solid #344561;
    border-radius: 8px; padding: 8px 10px; min-height: 20px;
    selection-background-color: #7C5CFF;
}
QLineEdit:hover, QComboBox:hover, QDoubleSpinBox:hover, QSpinBox:hover, QDateEdit:hover, QTimeEdit:hover { border-color: #566B8C; }
QLineEdit:focus, QComboBox:focus, QDoubleSpinBox:focus, QSpinBox:focus, QDateEdit:focus, QTimeEdit:focus { border: 1px solid #7C5CFF; }
QLineEdit:disabled, QComboBox:disabled { color: #65748F; background: #121B2B; }
QComboBox::drop-down { border: none; width: 26px; }
QComboBox QAbstractItemView { color: #E7ECF7; background: #19243A; border: 1px solid #344561; selection-background-color: #292448; selection-color: #FFFFFF; padding: 5px; }
QTextEdit, QPlainTextEdit {
    color: #E7ECF7; background: #151F31; border: 1px solid #344561;
    border-radius: 8px; padding: 8px; selection-background-color: #7C5CFF;
}
QTextEdit:focus, QPlainTextEdit:focus { border: 1px solid #7C5CFF; }

/* Tables */
QTableWidget, QTableView, QTreeWidget, QTreeView {
    color: #D5DEEF; background: #151F31; alternate-background-color: #19243A;
    border: 1px solid #283650; border-radius: 10px;
    gridline-color: #26334B; selection-background-color: #292448;
    selection-color: #FFFFFF; outline: none;
}
QTableWidget::item, QTableView::item, QTreeWidget::item { padding: 8px; border: none; }
QTableWidget::item:selected, QTableView::item:selected { background: #292448; color: #FFFFFF; }
QHeaderView::section {
    color: #A8B5CC; background: #1B2940; border: none;
    border-bottom: 1px solid #344561; padding: 10px 8px;
    font-size: 10px; font-weight: 800;
}

/* Tabs and grouped content */
QTabWidget::pane { background: #151F31; border: 1px solid #283650; border-radius: 9px; }
QTabBar::tab { color: #8D9BB6; background: transparent; padding: 10px 15px; border: none; border-bottom: 2px solid transparent; font-weight: 650; }
QTabBar::tab:selected { color: #BFB2FF; border-bottom: 2px solid #7C5CFF; }
QGroupBox { background: #19243A; border: 1px solid #283650; border-radius: 10px; margin-top: 12px; padding: 12px; font-weight: 700; }
QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 5px; color: #A8B5CC; }
QCheckBox, QRadioButton { spacing: 8px; color: #D5DEEF; }
QCheckBox::indicator { width: 16px; height: 16px; }
QCheckBox::indicator:unchecked { border: 1px solid #51627D; border-radius: 4px; background: #151F31; }
QCheckBox::indicator:checked { border: 1px solid #7C5CFF; border-radius: 4px; background: #7C5CFF; }
QRadioButton::indicator { width: 15px; height: 15px; }
QRadioButton::indicator:unchecked { border: 1px solid #51627D; border-radius: 8px; background: #151F31; }
QRadioButton::indicator:checked { border: 5px solid #7C5CFF; border-radius: 8px; background: #151F31; }

/* Dialogs, scrollbars and helper widgets */
QDialog, QMessageBox { color: #E7ECF7; background: #101827; }
QToolTip { color: #FFFFFF; background: #293B58; border: 1px solid #516787; padding: 5px 7px; }
QScrollBar:vertical { background: transparent; width: 9px; margin: 2px; }
QScrollBar::handle:vertical { background: #344561; border-radius: 4px; min-height: 28px; }
QScrollBar::handle:vertical:hover { background: #516787; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar:horizontal { background: transparent; height: 9px; margin: 2px; }
QScrollBar::handle:horizontal { background: #344561; border-radius: 4px; min-width: 28px; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
"""
