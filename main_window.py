from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
	QApplication,
	QMainWindow,
	QWidget,
	QVBoxLayout,
	QToolBar,
	QPushButton,
	QTabWidget,
	QLabel,
	QMessageBox,
)
from PySide6.QtGui import QAction

import db
from views import ApplicationsModel, setup_table
from dialogs import NewApplicationDialog
from analytics import AnalyticsView

class MainWindow(QMainWindow):
	def __init__(self):
		super().__init__()
		self.setWindowTitle("Application Tracker")
		self.resize(1000, 600)

		# Central tabs
		self.tabs = QTabWidget(self)
		self.setCentralWidget(self.tabs)

		# Applications tab
		self.app_tab = QWidget(self)
		self.app_layout = QVBoxLayout(self.app_tab)
		self.model = ApplicationsModel(self)
		table = self._create_table_widget()
		self.proxy = setup_table(table, self.model)
		self.app_layout.addWidget(table)

		# Toolbar actions
		toolbar = QToolBar("Main", self)
		self.addToolBar(toolbar)
		add_action = QAction("Add Application", self)
		add_action.triggered.connect(self.add_application)
		toolbar.addAction(add_action)

		refresh_action = QAction("Refresh", self)
		refresh_action.triggered.connect(self.refresh)
		toolbar.addAction(refresh_action)

		self.tabs.addTab(self.app_tab, "Applications")
		# Analytics tab
		self.analytics = AnalyticsView(self)
		self.tabs.addTab(self.analytics, "Analytics")

		# Initial load
		self.refresh()

	def _create_table_widget(self):
		from PySide6.QtWidgets import QTableView

		self.table = QTableView(self)
		self.table.setSortingEnabled(True)
		self.table.setAlternatingRowColors(True)
		self.table.verticalHeader().setVisible(False)
		return self.table

	def add_application(self):
		dlg = NewApplicationDialog(self)
		if dlg.exec() == dlg.accepted:
			self.refresh()

	def refresh(self):
		# Apply ghosted update on startup and refresh model
		updated = db.apply_ghosted_on_startup()
		self.model.refresh()
		self.analytics.refresh()
		if updated:
			QMessageBox.information(
				self,
				"Ghosted Update",
				f"Auto-updated {updated} application(s) to Ghosted.",
			)

def run():
	import sys
	# Ensure DB is initialized
	db.create_tables()

	app = QApplication(sys.argv)
	w = MainWindow()
	w.show()
	sys.exit(app.exec())

