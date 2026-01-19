from typing import List, Any
from PySide6.QtCore import QAbstractTableModel, Qt, QModelIndex
from PySide6.QtCore import QSortFilterProxyModel
from PySide6.QtWidgets import QTableView, QStyledItemDelegate, QComboBox
import db

COLUMNS = [
    ("Company", "company"),
    ("Job Title", "title"),
    ("Job ID", "job_id"),
    ("Date Applied", "applied_date"),
    ("Salary", "salary"),
    ("Job Board", "job_board"),
    ("Status", "status"),
]


class ApplicationsModel(QAbstractTableModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._rows: List[dict] = []

    def refresh(self, order_by: str | None = None, ascending: bool = True):
        self.beginResetModel()
        self._rows = db.list_applications(order_by=order_by, ascending=ascending)
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()) -> int:
        return len(self._rows)

    def columnCount(self, parent=QModelIndex()) -> int:
        return len(COLUMNS)

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.DisplayRole) -> Any:
        if role != Qt.DisplayRole:
            return None
        if orientation == Qt.Horizontal:
            return COLUMNS[section][0]
        return section + 1

    def data(self, index: QModelIndex, role: int = Qt.DisplayRole) -> Any:
        if not index.isValid():
            return None
        row = self._rows[index.row()]
        key = COLUMNS[index.column()][1]
        if role in (Qt.DisplayRole, Qt.EditRole):
            return row.get(key)
        if role == Qt.UserRole:
            return row
        return None

    def flags(self, index: QModelIndex) -> Qt.ItemFlags:
        if not index.isValid():
            return Qt.ItemIsEnabled
        # Only status is editable via delegate
        if COLUMNS[index.column()][1] == "status":
            return Qt.ItemIsSelectable | Qt.ItemIsEnabled | Qt.ItemIsEditable
        return Qt.ItemIsSelectable | Qt.ItemIsEnabled

    def get_application_id(self, row: int) -> int:
        return int(self._rows[row]["id"]) if 0 <= row < len(self._rows) else -1

    def setData(self, index: QModelIndex, value: Any, role: int = Qt.EditRole) -> bool:
        if not index.isValid() or role != Qt.EditRole:
            return False
        key = COLUMNS[index.column()][1]
        if key != "status":
            return False
        status = str(value)
        if status not in db.STATUSES:
            return False
        app_id = self.get_application_id(index.row())
        db.update_status(app_id, status)
        self._rows[index.row()]["status"] = status
        self.dataChanged.emit(index, index, [Qt.DisplayRole, Qt.EditRole])
        return True


class ApplicationsProxy(QSortFilterProxyModel):
    def lessThan(self, left: QModelIndex, right: QModelIndex) -> bool:
        # Custom sort for date and numeric columns
        left_key = COLUMNS[left.column()][1]
        right_key = COLUMNS[right.column()][1]
        lv = left.data(Qt.DisplayRole)
        rv = right.data(Qt.DisplayRole)
        if left_key == "applied_date":
            # YYYY-MM-DD lexical compare works for ISO date strings
            return (lv or "") < (rv or "")
        if left_key == "salary":
            try:
                return int(lv or 0) < int(rv or 0)
            except Exception:
                return False
        # default case-insensitive string compare
        return str(lv or "").lower() < str(rv or "").lower()


def setup_table(view: QTableView, model: ApplicationsModel) -> ApplicationsProxy:
    proxy = ApplicationsProxy(view)
    proxy.setSourceModel(model)
    view.setModel(proxy)
    view.setSortingEnabled(True)
    view.setSelectionBehavior(QTableView.SelectRows)
    view.setSelectionMode(QTableView.SingleSelection)
    view.horizontalHeader().setStretchLastSection(True)
    # Status delegate for editable combo box
    status_col = next(i for i, (_, key) in enumerate(COLUMNS) if key == "status")
    view.setItemDelegateForColumn(status_col, StatusDelegate(view))
    return proxy


class StatusDelegate(QStyledItemDelegate):
    def createEditor(self, parent, option, index):
        combo = QComboBox(parent)
        combo.addItems(list(db.STATUSES))
        return combo

    def setEditorData(self, editor, index):
        value = index.data(Qt.EditRole)
        i = editor.findText(str(value))
        if i >= 0:
            editor.setCurrentIndex(i)

    def setModelData(self, editor, model, index):
        value = editor.currentText()
        # Handle proxy models by mapping to source
        if isinstance(model, QSortFilterProxyModel):
            source_index = model.mapToSource(index)
            source_model = source_index.model()
            source_model.setData(source_index, value, Qt.EditRole)
        else:
            model.setData(index, value, Qt.EditRole)
