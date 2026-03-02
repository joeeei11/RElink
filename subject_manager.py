
# -*- coding: utf-8 -*-
"""
subject_manager.py

受试者管理模块，实现一个独立的标签页，用于录入和维护受试者（病人）信息。
字段包括：
  - id: 自增主键
  - name: 姓名或编号
  - age: 年龄
  - gender: 性别（男/女/其他）
  - contact: 联系方式
  - dominant_hand: 惯用手（左/右/双）
  - onset_time: 发病时间（可自由输入）
"""
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QTableWidgetItem, QHeaderView, QDialog, QFormLayout
)

# --- Fluent UI 组件库 ---
from qfluentwidgets import (
    CardWidget,
    PrimaryPushButton, PushButton,
    ComboBox, SpinBox, LineEdit, TableWidget,
    SubtitleLabel, StrongBodyLabel, BodyLabel,
    FluentIcon as FIF
)


class SubjectFormDialog(QDialog):
    """用于新增或编辑受试者信息的表单对话框"""
    def __init__(self, parent=None, subject=None):
        super().__init__(parent)
        self.setWindowTitle("受试者信息")
        self.setMinimumWidth(360)
        self.subject = subject or {}

        # 表单字段 — 使用 Fluent 控件
        self.edit_name = LineEdit(self)
        self.edit_name.setPlaceholderText("请输入姓名或代号")
        self.edit_name.setText(self.subject.get('name', ''))
        self.edit_name.setClearButtonEnabled(True)

        self.spin_age = SpinBox(self)
        self.spin_age.setRange(0, 120)
        if 'age' in self.subject:
            try:
                self.spin_age.setValue(int(self.subject['age']))
            except Exception:
                self.spin_age.setValue(0)

        self.cmb_gender = ComboBox(self)
        self.cmb_gender.addItems(["男", "女", "其他"])
        if 'gender' in self.subject and self.subject['gender'] in ["男", "女", "其他"]:
            index = ["男", "女", "其他"].index(self.subject['gender'])
            self.cmb_gender.setCurrentIndex(index)

        self.edit_contact = LineEdit(self)
        self.edit_contact.setPlaceholderText("请输入联系方式")
        self.edit_contact.setText(self.subject.get('contact', ''))
        self.edit_contact.setClearButtonEnabled(True)

        self.cmb_hand = ComboBox(self)
        self.cmb_hand.addItems(["左手", "右手", "双手"])
        if 'dominant_hand' in self.subject and self.subject['dominant_hand'] in ["左手", "右手", "双手"]:
            idx = ["左手", "右手", "双手"].index(self.subject['dominant_hand'])
            self.cmb_hand.setCurrentIndex(idx)

        self.edit_onset = LineEdit(self)
        self.edit_onset.setPlaceholderText("请输入发病时间")
        self.edit_onset.setText(self.subject.get('onset_time', ''))
        self.edit_onset.setClearButtonEnabled(True)

        # 布局 — 使用 StrongBodyLabel 作为表单标签
        form = QFormLayout()
        form.addRow(StrongBodyLabel("姓名/代号："), self.edit_name)
        form.addRow(StrongBodyLabel("年龄："), self.spin_age)
        form.addRow(StrongBodyLabel("性别："), self.cmb_gender)
        form.addRow(StrongBodyLabel("联系方式："), self.edit_contact)
        form.addRow(StrongBodyLabel("惯用手："), self.cmb_hand)
        form.addRow(StrongBodyLabel("发病时间："), self.edit_onset)

        btn_layout = QHBoxLayout()
        self.btn_ok = PrimaryPushButton(FIF.SAVE, "保存", self)
        self.btn_cancel = PushButton(FIF.CLOSE, "取消", self)
        self.btn_ok.clicked.connect(self.accept)
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addStretch(1)
        btn_layout.addWidget(self.btn_ok)
        btn_layout.addWidget(self.btn_cancel)

        layout = QVBoxLayout()
        layout.addLayout(form)
        layout.addLayout(btn_layout)
        self.setLayout(layout)

    def get_data(self):
        """返回表单数据"""
        return {
            'name': self.edit_name.text().strip(),
            'age': self.spin_age.value(),
            'gender': self.cmb_gender.currentText(),
            'contact': self.edit_contact.text().strip(),
            'dominant_hand': self.cmb_hand.currentText(),
            'onset_time': self.edit_onset.text().strip(),
        }


class SubjectManager(QWidget):
    """受试者管理面板，实现受试者列表展示和增删改功能"""

    info = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        from core.data_manager import DataManager
        self.dm = DataManager()
        self.setWindowTitle("受试者管理")
        self._build_ui()
        self.load_subjects()

    def _build_ui(self):
        # 主布局
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(12)

        # 标题
        header = SubtitleLabel("受试者管理")
        main_layout.addWidget(header)

        # 表格 — 使用 Fluent TableWidget
        self.table = TableWidget(self)
        self.table.setColumnCount(7)
        self.table.setRowCount(0)
        self.table.setHorizontalHeaderLabels([
            "ID", "姓名/代号", "年龄", "性别", "联系方式", "惯用手", "发病时间"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setAlternatingRowColors(True)
        self.table.setBorderVisible(True)
        self.table.setBorderRadius(8)

        # 操作按钮卡片 — 使用 Fluent CardWidget
        btn_card = CardWidget(self)
        btn_card_layout = QVBoxLayout(btn_card)
        btn_card_layout.setContentsMargins(16, 12, 16, 12)

        card_header = StrongBodyLabel("操作")
        btn_card_layout.addWidget(card_header)

        btn_layout = QHBoxLayout()
        self.btn_add = PrimaryPushButton(FIF.ADD, "新增", self)
        self.btn_edit = PushButton(FIF.EDIT, "编辑", self)
        self.btn_delete = PushButton(FIF.DELETE, "删除", self)
        self.btn_add.clicked.connect(self.add_subject)
        self.btn_edit.clicked.connect(self.edit_subject)
        self.btn_delete.clicked.connect(self.delete_subject)
        btn_layout.addWidget(self.btn_add)
        btn_layout.addWidget(self.btn_edit)
        btn_layout.addWidget(self.btn_delete)
        btn_layout.addStretch(1)
        btn_card_layout.addLayout(btn_layout)

        # 组装
        main_layout.addWidget(self.table)
        main_layout.addWidget(btn_card)
        self.setLayout(main_layout)

    # --- 数据加载与刷新 ---
    def load_subjects(self):
        """从数据库加载所有受试者到表格"""
        rows = self.dm.get_subjects()
        self.table.setRowCount(len(rows))
        columns = ["id", "name", "age", "gender", "contact", "dominant_hand", "onset_time"]
        for row_idx, row_data in enumerate(rows):
            for col_idx, col_name in enumerate(columns):
                value = row_data.get(col_name)
                item = QTableWidgetItem(str(value) if value is not None else "")
                item.setFlags(item.flags() ^ Qt.ItemIsEditable)  # 禁止直接编辑
                self.table.setItem(row_idx, col_idx, item)

    # --- 操作函数 ---
    def add_subject(self):
        dlg = SubjectFormDialog(self)
        if dlg.exec_() == QDialog.Accepted:
            data = dlg.get_data()
            self.dm.add_subject(
                data['name'], data['age'], data['gender'],
                data['contact'], data['dominant_hand'], data['onset_time']
            )
            self.info.emit(f"新增受试者: {data['name']}")
            self.load_subjects()

    def edit_subject(self):
        # 获取当前选中的行
        current_row = self.table.currentRow()
        if current_row < 0:
            return
        subject_id = int(self.table.item(current_row, 0).text())
        # 读取该受试者数据
        subj = self.dm.get_subject(subject_id)
        if not subj:
            return
        dlg = SubjectFormDialog(self, subject=subj)
        if dlg.exec_() == QDialog.Accepted:
            data = dlg.get_data()
            self.dm.update_subject(subject_id, **data)
            self.info.emit(f"编辑受试者 ID={subject_id}: {data['name']}")
            self.load_subjects()

    def delete_subject(self):
        current_row = self.table.currentRow()
        if current_row < 0:
            return
        subject_id = int(self.table.item(current_row, 0).text())
        self.dm.delete_subject(subject_id)
        self.info.emit(f"删除受试者 ID={subject_id}")
        self.load_subjects()
