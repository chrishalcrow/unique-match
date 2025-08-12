"""
Waveform Matching Results GUI
Main GUI module for displaying paired waveform objects
"""

import sys
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QAbstractItemView,
    QLabel, QSplitter, QTableWidget, QTableWidgetItem, QHeaderView, 
    QGroupBox, QStatusBar, QGridLayout
)
from PyQt6.QtGui import QBrush, QColor
from PyQt6.QtCore import Qt, pyqtSignal
import pyqtgraph as pg
import numpy as np
from data_handler import WaveformDataHandler


class WaveformMatchItem(QTableWidgetItem):
    """Custom list item for waveform matches"""
    def __init__(self, match_id, match_data, MMs, parent=None):
        super().__init__(parent)

        self.match_id = match_id
        self.match_data = match_data
        self.MMs = MMs
        
        match_text = f"{match_id}\t "
        self.setText(match_text)


class WaveformGridWidget(QWidget):
    def __init__(self, rows=6, cols=2, parent=None):
        super().__init__(parent)
        
        self.rows = rows
        self.cols = cols
        
        # Store the actual PyQtGraph plot data items in 2D array
        self.plot_data_items = np.empty((rows, cols), dtype=object)
        self.plot_widgets = np.empty((rows, cols), dtype=object)
        
        self.init_grid()

    def init_grid(self):
        layout = QGridLayout()

        for row in range(self.rows):
            for col in range(self.cols):
                # Create plot widget
                plot_widget = pg.PlotWidget(background='white')
                plot_widget.getPlotItem().hideAxis('bottom')
                self.plot_widgets[row, col] = plot_widget

                plot_item_1 = plot_widget.plot([], [], pen=pg.mkPen('r', width=5))
                plot_item_2 = plot_widget.plot([], [], pen=pg.mkPen('g', width=5))
                plot_item_3 = plot_widget.plot([], [], pen=pg.mkPen('b', width=5))
                self.plot_data_items[row, col] = [plot_item_1, plot_item_2, plot_item_3]
                
                layout.addWidget(plot_widget, row, col)
        
        self.setLayout(layout)

    def display_pairs(self, matches_data):

        if isinstance(matches_data, dict):
            match = list(matches_data.values())[0]
        else:
            match = matches_data[0]
        waveforms = match.waveforms

        # print(f"{match.match_id=}")
        # print(f"{(waveforms[0,:,0] == waveforms[0,:,1])=}")

        ymax = np.max(waveforms)
        ymin = np.min(waveforms)            

        a=0
        for row in range(self.rows):
            for col in range(self.cols):

                for analyzed_index in range(3):

                    self.plot_data_items[row, col][analyzed_index].setData(waveforms[analyzed_index,:,a])

                self.plot_widgets[row, col].setYRange(ymin, ymax)
                a += 1
        
class MatchSelectionWidget(QWidget):
    """Widget for selecting which matches to display"""
    
    matches_selected = pyqtSignal(list)  # Signal when matches are selected
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.data_handler = parent.data_handler
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        # Match list
        match_group = QGroupBox("Available Matches")
        match_layout = QVBoxLayout()

        num_matches = len(self.data_handler.matches)
        
        self.match_list = QTableWidget(num_matches,5)
        for a in range(5):
            self.match_list.horizontalHeader().setSectionResizeMode(a, QHeaderView.ResizeMode.ResizeToContents)
        
        self.match_list.setHorizontalHeaderLabels(['1', '2', 'score', '3', 'score'])
        self.match_list.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.match_list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.match_list.verticalHeader().setVisible(False)
        # self.match_list.setSortingEnabled(True)

        self.match_list.itemSelectionChanged.connect(self.display_selected_match)
        match_layout.addWidget(self.match_list)
        
        # match_layout.addLayout(button_layout)
        match_group.setLayout(match_layout)
        layout.addWidget(match_group)
        
        # Info label
        self.info_label = QLabel("No data loaded")
        layout.addWidget(self.info_label)
        
        self.setLayout(layout)

        self.populate_match_list()

        #self.match_list.setCurrentRow(1)

    def set_data_handler(self, data_handler):
        """Set the data handler and populate the match list"""
        self.data_handler = data_handler
        self.populate_match_list()
        self.populate_channel_filter()
    
    def populate_match_list(self):
        """Populate the list widget with available matches"""
        if not self.data_handler:
            return
            
        MM = self.data_handler.MM
        compute_scores = self.data_handler.compute_scores
        for a, (match_id, match_data) in enumerate(self.data_handler.matches.items()):
            
            self.match_list.setItem(a,0,WaveformMatchItem(match_id, match_data, [MM[0][1][match_id], MM[0][2][match_id]]))
            self.match_list.setItem(a,1,QTableWidgetItem(f"{MM[0][1][match_id]}"))
            self.match_list.setItem(a,2,QTableWidgetItem(f"{compute_scores[0][1][match_id,MM[0][1][match_id]]:.2f}"))
            self.match_list.setItem(a,3,QTableWidgetItem(f"{MM[0][2][match_id]}"))
            self.match_list.setItem(a,4,QTableWidgetItem(f"{compute_scores[0][2][match_id,MM[0][2][match_id]]:.2f}"))
            
        self.setColumnColors()
        
        self.info_label.setText(f"Loaded matches")

    def display_selected_match(self):
        """Emit signal with selected match"""

        selected_items = self.match_list.selectedItems()
        
        if selected_items and self.data_handler:
            selected_match_id = selected_items[0].match_id
            match_data = self.data_handler.get_matches_data([selected_match_id])
            self.matches_selected.emit(match_data)

            
    def setColumnColors(self):
        colors = ['#ffe6e6', '#e6ffe6','#e6ffe6', '#e6e6ff','#e6e6ff']
        
        for col, color in enumerate(colors):
            for row in range(self.match_list.rowCount()):
                item = self.match_list.item(row, col)
                if item is None:
                    item = QTableWidgetItem()
                    self.match_list.setItem(row, col, item)
                item.setBackground(QBrush(QColor(color)))

class MainWindow(QMainWindow):
    """Main application window"""
    
    def __init__(self):
        super().__init__()

        self.is_true = False

        self.data_handler = WaveformDataHandler()
        self.setStyleSheet("background-color: white;")

        self.data_handler.load_from_file("")
        self.init_ui()
        self.setup_connections()

        
    
    def init_ui(self):
        self.setWindowTitle("Waveform Matching Results Viewer")
        self.setGeometry(100, 100, 1200, 800)
        
        # Central widget with splitter
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QHBoxLayout()
        
        # Create splitter for resizable panes
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Left panel - match selection
        self.match_selection_widget = MatchSelectionWidget(parent=self)
        self.match_selection_widget.setMaximumWidth(400)
        splitter.addWidget(self.match_selection_widget)
        
        # Right panel - waveform display
        self.waveform_display = WaveformGridWidget()
        splitter.addWidget(self.waveform_display)
        
        # Set splitter proportions
        splitter.setSizes([300, 900])
        
        main_layout.addWidget(splitter)
        central_widget.setLayout(main_layout)

        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")

        self.display_matches(self.data_handler.matches)


    def setup_connections(self):
        """Setup signal-slot connections"""
        self.match_selection_widget.matches_selected.connect(self.display_matches)
    
    def load_data(self):
        """Load waveform data (placeholder - implement file dialog)"""
        # For now, load sample data
        success = self.data_handler.load_sample_data()
        
        if success:
            self.match_selection_widget.set_data_handler(self.data_handler)
            self.status_bar.showMessage("Sample data loaded successfully")
        else:
            self.status_bar.showMessage("Failed to load data")
    
    def display_matches(self, matches_data):
        """Display selected match in the waveform widget"""

        self.waveform_display.display_pairs(matches_data)
        if matches_data:
            if isinstance(matches_data, dict):
                match = list(matches_data.values())[0]
            else:
                match = matches_data[0]
            self.status_bar.showMessage(f"Displaying match {match.match_id}")
        else:
            self.status_bar.showMessage("No match selected")
    
    def clear_display(self):
        """Clear the waveform display"""
        self.waveform_display.clear_display()
        self.status_bar.showMessage("Display cleared")


def main():
    """Main application entry point"""
    app = QApplication(sys.argv)
    
    # Set application style
    app.setStyle('Fusion')
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()