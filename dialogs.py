from datetime import date
from PySide6.QtWidgets import (
    QDialog,
    QFormLayout,
    QLineEdit,
    QDialogButtonBox,
    QComboBox,
    QDateEdit,
    QSpinBox,
    QWidget,
)
from PySide6.QtCore import Qt, QDate
import db


class NewApplicationDialog(QDialog):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle("New Application")
        layout = QFormLayout(self)

        # Company
        self.company = QComboBox(self)
        self.company.setEditable(True)
        self.reload_companies()
        layout.addRow("Company", self.company)

        # Job title
        self.title = QLineEdit(self)
        layout.addRow("Job Title", self.title)

        # Job ID
        self.job_id = QLineEdit(self)
        layout.addRow("Job ID", self.job_id)

        # Applied date
        self.applied_date = QDateEdit(self)
        self.applied_date.setDisplayFormat("yyyy-MM-dd")
        self.applied_date.setDate(QDate.currentDate())
        self.applied_date.setCalendarPopup(True)
        layout.addRow("Date Applied", self.applied_date)

        # Salary
        self.salary = QSpinBox(self)
        self.salary.setMinimum(0)
        self.salary.setMaximum(10_000_000)
        self.salary.setSuffix(" USD")
        layout.addRow("Salary", self.salary)

        # Job board
        self.job_board = QComboBox(self)
        self.job_board.addItems(list(db.JOB_BOARDS))
        layout.addRow("Job Board", self.job_board)

        # Status
        self.status = QComboBox(self)
        self.status.addItems(list(db.STATUSES))
        self.status.setCurrentText("Waiting")
        layout.addRow("Status", self.status)

        # Buttons
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel, self)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def reload_companies(self):
        self.company.clear()
        for row in db.list_companies():
            self.company.addItem(row["name"], row["id"])  # display, id

    def get_values(self):
        return {
            "company_name": self.company.currentText().strip(),
            "title": self.title.text().strip(),
            "job_id": self.job_id.text().strip() or None,
            "applied_date": self.applied_date.date().toString("yyyy-MM-dd"),
            "salary": int(self.salary.value()) or None,
            "job_board": self.job_board.currentText(),
            "status": self.status.currentText(),
        }

    def validate(self) -> bool:
        vals = self.get_values()
        if not vals["company_name"]:
            self.company.setFocus()
            return False
        if not vals["title"]:
            self.title.setFocus()
            return False
        return True

    def accept(self) -> None:
        if not self.validate():
            return
        vals = self.get_values()
        db.add_application(**vals)
        super().accept()
