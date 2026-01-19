from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QTableWidget, QTableWidgetItem
import db


class AnalyticsView(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)

        self.last30_label = QLabel(self)
        self.layout.addWidget(self.last30_label)

        self.status_table = QTableWidget(self)
        self.status_table.setColumnCount(2)
        self.status_table.setHorizontalHeaderLabels(["Status", "Count"])
        self.layout.addWidget(self.status_table)

        self.company_table = QTableWidget(self)
        self.company_table.setColumnCount(2)
        self.company_table.setHorizontalHeaderLabels(["Company", "Count"])
        self.layout.addWidget(self.company_table)

        self.refresh()

    def refresh(self):
        self.last30_label.setText(f"Applications in last 30 days: {db.count_last_30_days()}")

        status = db.breakdown_by_status()
        self.status_table.setRowCount(len(status))
        for r, (s, cnt) in enumerate(status):
            self.status_table.setItem(r, 0, QTableWidgetItem(s))
            self.status_table.setItem(r, 1, QTableWidgetItem(str(cnt)))
        self.status_table.resizeColumnsToContents()

        companies = db.breakdown_by_company()
        self.company_table.setRowCount(len(companies))
        for r, (c, cnt) in enumerate(companies):
            self.company_table.setItem(r, 0, QTableWidgetItem(c))
            self.company_table.setItem(r, 1, QTableWidgetItem(str(cnt)))
        self.company_table.resizeColumnsToContents()
