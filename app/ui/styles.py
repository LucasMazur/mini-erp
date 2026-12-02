APP_STYLE = """
/* MAZURON ERP — visual system */
QWidget {
    font-family: "Segoe UI";
    font-size: 13px;
    color: #26313D;
}
QMainWindow, #app_shell { background: #F3F5F8; }
QLabel { background: transparent; }

/* Sidebar */
#sidebar { background: #17212B; border: none; }
#brand_mark {
    color: #17212B; background: #D7E2EA; border-radius: 13px;
    min-width: 43px; max-width: 43px; min-height: 43px; max-height: 43px;
    font-size: 27px; font-weight: 900;
}
#brand_name { color: #F7FAFC; font-size: 17px; font-weight: 800; letter-spacing: 2px; }
#brand_erp { color: #91A4B5; font-size: 9px; font-weight: 700; letter-spacing: 2px; }
#brand_tagline { color: #91A1B0; font-size: 11px; padding-top: 8px; }
#menu_section {
    color: #718496; font-size: 9px; font-weight: 800;
    letter-spacing: 1.5px; padding: 10px 9px 4px 9px;
}
#menu_button {
    color: #B9C5CF; background: transparent; border: 1px solid transparent;
    border-radius: 9px; text-align: left; padding: 9px 11px;
    font-size: 12px; font-weight: 600;
}
#menu_button:hover { color: #FFFFFF; background: #253442; }
#menu_button:checked {
    color: #FFFFFF; background: #34495A;
    border: 1px solid #40596D; font-weight: 700;
}
#sidebar_footer_card {
    background: #202E3A; border: 1px solid #2B3D4B; border-radius: 11px;
}
#sidebar_footer_title { color: #E4EBF0; font-size: 10px; font-weight: 800; }
#sidebar_footer { color: #8FA1B0; font-size: 9px; }

/* Header */
#content_area { background: #F3F5F8; }
#topbar {
    background: #FFFFFF; border: none; border-bottom: 1px solid #E6EAF0;
}
#topbar_title { color: #202B36; font-size: 17px; font-weight: 800; }
#topbar_subtitle { color: #8A96A3; font-size: 10px; }
#topbar_date { color: #697786; font-size: 11px; padding: 0 10px; }
#local_status {
    color: #247A57; background: #EAF6F0; border-radius: 10px;
    padding: 7px 10px; font-size: 10px; font-weight: 700;
}
#topbar_action {
    color: #FFFFFF; background: #276B59; border: 1px solid #276B59;
    border-radius: 8px; padding: 9px 14px; font-weight: 700;
}
#topbar_action:hover { background: #1F594A; }

/* Page headings and cards */
#page_title { color: #202B36; font-size: 25px; font-weight: 800; }
#page_subtitle { color: #84919E; font-size: 12px; }
#section_title { color: #263442; font-size: 15px; font-weight: 750; }
#dashboard_card, #form_card {
    background: #FFFFFF; border: 1px solid #E5EAF0; border-radius: 13px;
}
#card_name { color: #82909E; font-size: 11px; font-weight: 600; }
#card_value { color: #202B36; font-size: 25px; font-weight: 800; }
#form_section_title { color: #263442; font-size: 14px; font-weight: 750; }
#form_section_hint { color: #8A96A3; font-size: 10px; }
#sale_total { color: #202B36; font-size: 25px; font-weight: 800; }

#dashboard_step_button {
    padding: 5px 7px; font-size: 10px; border-radius: 7px;
}
#field_help_button {
    color: #526B86; background: #F1F5F8; border: 1px solid #DCE3EA;
    border-radius: 10px; font-weight: 800; padding: 0;
}
#field_help_button:hover { background: #E3EBF2; border-color: #A8BACB; }

/* Buttons */
QPushButton {
    color: #344252; background: #FFFFFF; border: 1px solid #DCE3EA;
    border-radius: 8px; padding: 8px 13px; font-weight: 600;
}
QPushButton:hover { background: #F4F7F9; border-color: #B8C5D0; }
QPushButton:pressed { background: #E9EEF2; }
QPushButton:disabled { color: #AAB4BE; background: #F1F3F5; border-color: #E5E9ED; }
#primary_button {
    color: #FFFFFF; background: #276B59; border: 1px solid #276B59;
    border-radius: 8px; padding: 9px 16px; font-weight: 700;
}
#primary_button:hover { background: #1F594A; border-color: #1F594A; }

/* Inputs */
QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox, QDateEdit, QTimeEdit {
    color: #263442; background: #FFFFFF; border: 1px solid #DCE3EA;
    border-radius: 8px; padding: 8px 10px; min-height: 20px;
    selection-background-color: #D5E7E1;
}
QLineEdit:hover, QComboBox:hover, QDoubleSpinBox:hover, QSpinBox:hover,
QDateEdit:hover, QTimeEdit:hover { border-color: #AEBCC8; }
QLineEdit:focus, QComboBox:focus, QDoubleSpinBox:focus, QSpinBox:focus,
QDateEdit:focus, QTimeEdit:focus { border: 1px solid #438C78; }
QLineEdit:disabled, QComboBox:disabled { color: #9AA5AF; background: #F1F3F5; }
QComboBox::drop-down { border: none; width: 26px; }
QComboBox QAbstractItemView {
    color: #263442; background: #FFFFFF; border: 1px solid #DCE3EA;
    selection-background-color: #E8F2EE; selection-color: #263442; padding: 5px;
}
QTextEdit {
    color: #263442; background: #FFFFFF; border: 1px solid #DCE3EA;
    border-radius: 8px; padding: 8px; selection-background-color: #D5E7E1;
}
QTextEdit:focus { border: 1px solid #438C78; }

/* Tables */
QTableWidget {
    color: #344252; background: #FFFFFF; alternate-background-color: #F7F9FB;
    border: 1px solid #E5EAF0; border-radius: 10px;
    gridline-color: #EDF0F3; selection-background-color: #E4F0EB;
    selection-color: #263442; outline: none;
}
QTableWidget::item { padding: 8px; border: none; }
QTableWidget::item:selected { background: #E4F0EB; color: #263442; }
QHeaderView::section {
    color: #687786; background: #F5F7F9; border: none;
    border-bottom: 1px solid #E5EAF0; padding: 10px 8px;
    font-size: 10px; font-weight: 800;
}

/* Tabs and grouped content */
QTabWidget::pane { background: transparent; border: 1px solid #E5EAF0; border-radius: 9px; }
QTabBar::tab {
    color: #758391; background: transparent; padding: 10px 15px;
    border: none; border-bottom: 2px solid transparent; font-weight: 650;
}
QTabBar::tab:selected { color: #276B59; border-bottom: 2px solid #276B59; }
QGroupBox {
    background: #FFFFFF; border: 1px solid #E5EAF0;
    border-radius: 10px; margin-top: 12px; padding: 12px;
    font-weight: 700;
}
QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 5px; color: #526171; }
QCheckBox { spacing: 8px; color: #344252; }
QCheckBox::indicator { width: 16px; height: 16px; }
QCheckBox::indicator:unchecked { border: 1px solid #BCC7D0; border-radius: 4px; background: #FFFFFF; }
QCheckBox::indicator:checked { border: 1px solid #276B59; border-radius: 4px; background: #276B59; }
QRadioButton { spacing: 7px; color: #344252; }
QRadioButton::indicator { width: 15px; height: 15px; }
QRadioButton::indicator:unchecked { border: 1px solid #BCC7D0; border-radius: 8px; background: #FFFFFF; }
QRadioButton::indicator:checked { border: 5px solid #276B59; border-radius: 8px; background: #FFFFFF; }

/* Dialogs, scrollbars and helper widgets */
QDialog, QMessageBox { background: #F3F5F8; }
QToolTip { color: #FFFFFF; background: #263442; border: none; padding: 5px 7px; }
QScrollBar:vertical { background: transparent; width: 9px; margin: 2px; }
QScrollBar::handle:vertical { background: #C7D0D8; border-radius: 4px; min-height: 28px; }
QScrollBar::handle:vertical:hover { background: #AAB7C2; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar:horizontal { background: transparent; height: 9px; margin: 2px; }
QScrollBar::handle:horizontal { background: #C7D0D8; border-radius: 4px; min-width: 28px; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
"""