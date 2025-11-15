# stock_insights_app.py
import sys
import os
from datetime import timedelta
import pandas as pd
import numpy as np

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QFileDialog, QMessageBox, QComboBox, QCheckBox, QSpinBox
)
from PyQt5.QtCore import Qt

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure


# ------------------------
# Utility functions
# ------------------------
def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Make column names lowercase and strip, and map common aliases."""
    df = df.copy()
    df.columns = df.columns.str.strip().str.lower()
    # map common aliases to canonical names
    alias_map = {
        "date": ["date", "day", "timestamp"],
        "company": ["company", "ticker", "symbol", "name"],
        "open": ["open"],
        "high": ["high"],
        "low": ["low"],
        "close": ["close", "adj close", "price"],
        "volume": ["volume", "vol"]
    }
    col_map = {}
    for canonical, aliases in alias_map.items():
        for a in aliases:
            if a in df.columns:
                col_map[a] = canonical
                break
    # rename what we found
    inv_map = {orig: col_map[orig] for orig in col_map}
    df = df.rename(columns=inv_map)
    return df


def safe_read_csv(path: str) -> pd.DataFrame:
    df = pd.read_csv(path, low_memory=False)
    df = normalize_columns(df)
    return df


def compute_multi_period_returns(df: pd.DataFrame, min_rows=30) -> pd.DataFrame:
    """
    Input: cleaned tidy dataframe with columns: date, company, close (case-insensitive).
    Output: DataFrame with Company and returns for 3 months, 1 year, 5 years, 10 years, and total.
    """
    # normalize again and ensure correct types
    df = df.copy()
    df.columns = df.columns.str.lower()
    if "date" not in df.columns or "company" not in df.columns or "close" not in df.columns:
        raise KeyError("Required columns missing. Need at least: date, company, close")

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date", "close", "company"])
    df = df.sort_values(["company", "date"])

    periods = {
        "3 Months": 90,
        "1 Year": 365,
        "5 Years": 365 * 5,
        "10 Years": 365 * 10
    }

    results = []
    for company, grp in df.groupby("company"):
        grp = grp.sort_values("date").reset_index(drop=True)
        if len(grp) < min_rows:
            # still include but mark None
            first_price = grp["close"].iloc[0] if len(grp) > 0 else np.nan
            last_price = grp["close"].iloc[-1] if len(grp) > 0 else np.nan
        else:
            first_price = grp["close"].iloc[0]
            last_price = grp["close"].iloc[-1]

        if pd.isna(first_price) or first_price == 0:
            total = None
        else:
            total = ((last_price - first_price) / first_price) * 100

        row = {"Company": company, "Total Return": total}
        # For each period compute return from last available price minus price at (last_date - period)
        last_date = grp["date"].max() if len(grp) > 0 else None
        for label, days in periods.items():
            if last_date is None:
                row[label] = None
                continue
            period_start_date = last_date - pd.Timedelta(days=days)
            # find nearest row on or before period_start_date
            historical = grp[grp["date"] <= period_start_date]
            if len(historical) == 0:
                # not enough history; as fallback, try using earliest price if it is within some window
                row[label] = None
            else:
                period_price = historical.iloc[-1]["close"]
                if pd.isna(period_price) or period_price == 0:
                    row[label] = None
                else:
                    row[label] = ((last_price - period_price) / period_price) * 100
        results.append(row)
    return pd.DataFrame(results)


# ------------------------
# PyQt5 App
# ------------------------
class StockInsightsWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AI Financial Insights — PyQt5")
        self.resize(1000, 700)

        # state
        self.df = None  # raw tidy prices
        self.returns_df = None

        # UI
        self._build_ui()

    def _build_ui(self):
        # central widget
        w = QWidget()
        layout = QVBoxLayout()
        w.setLayout(layout)
        self.setCentralWidget(w)

        # controls row
        ctrl_row = QHBoxLayout()

        self.btn_open = QPushButton("Open CSV")
        self.btn_open.clicked.connect(self.open_csv)
        ctrl_row.addWidget(self.btn_open)

        ctrl_row.addWidget(QLabel("Company:"))
        self.cmb_company = QComboBox()
        self.cmb_company.addItem("All Companies")
        self.cmb_company.currentIndexChanged.connect(self.on_company_changed)
        ctrl_row.addWidget(self.cmb_company)

        self.btn_calc = QPushButton("Compute Returns")
        self.btn_calc.clicked.connect(self.compute_returns)
        ctrl_row.addWidget(self.btn_calc)

        self.chk_show_total_bar = QCheckBox("Show Total Return Bar (All companies)")
        self.chk_show_total_bar.setChecked(True)
        ctrl_row.addWidget(self.chk_show_total_bar)

        ctrl_row.addWidget(QLabel("Min rows (filter):"))
        self.spin_min_rows = QSpinBox()
        self.spin_min_rows.setRange(2, 1000)
        self.spin_min_rows.setValue(30)
        ctrl_row.addWidget(self.spin_min_rows)

        self.btn_save_returns = QPushButton("Save Returns CSV")
        self.btn_save_returns.clicked.connect(self.save_returns_csv)
        self.btn_save_returns.setEnabled(False)
        ctrl_row.addWidget(self.btn_save_returns)

        layout.addLayout(ctrl_row)

        # plot area
        self.figure = Figure(figsize=(8, 5))
        self.canvas = FigureCanvas(self.figure)
        layout.addWidget(self.canvas)

        # status
        self.status = QLabel("Load a cleaned CSV (tidy): columns must include Date, Company, Close ...")
        layout.addWidget(self.status)

    # --------------------
    # Actions
    # --------------------
    def open_csv(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open stock CSV", os.getcwd(), "CSV Files (*.csv);;All files (*.*)")
        if not path:
            return
        try:
            df = safe_read_csv(path)
            # normalize expected columns to lowercase
            df.columns = df.columns.str.lower()
            if not all(c in df.columns for c in ["date", "company", "close"]):
                QMessageBox.critical(self, "Error", "CSV must contain at minimum: Date, Company, Close (case-insensitive).")
                return
            # ensure types
            df["date"] = pd.to_datetime(df["date"], errors="coerce")
            df["close"] = pd.to_numeric(df["close"], errors="coerce")
            df = df.dropna(subset=["date", "company", "close"])
            self.df = df.sort_values(["company", "date"]).reset_index(drop=True)
            self.status.setText(f"Loaded {os.path.basename(path)} — {len(self.df)} rows, {self.df['company'].nunique()} companies")
            # populate company list
            self.cmb_company.blockSignals(True)
            self.cmb_company.clear()
            self.cmb_company.addItem("All Companies")
            for c in sorted(self.df["company"].unique()):
                self.cmb_company.addItem(c)
            self.cmb_company.blockSignals(False)
            self.returns_df = None
            self.btn_save_returns.setEnabled(False)
            self.figure.clf(); self.canvas.draw()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load CSV: {e}")

    def compute_returns(self):
        if self.df is None:
            QMessageBox.information(self, "No data", "Please load a cleaned CSV first.")
            return
        try:
            min_rows = int(self.spin_min_rows.value())
            self.returns_df = compute_multi_period_returns(self.df, min_rows=min_rows)
            # show results in plot
            self.btn_save_returns.setEnabled(True)
            self.status.setText("Computed multi-period returns for loaded companies.")
            self.plot_returns()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed computing returns: {e}")

    def save_returns_csv(self):
        if self.returns_df is None:
            QMessageBox.information(self, "No returns", "Compute returns first.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save returns CSV", "data/multi_period_returns.csv", "CSV Files (*.csv)")
        if not path:
            return
        try:
            self.returns_df.to_csv(path, index=False)
            self.status.setText(f"Saved returns to: {path}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save CSV: {e}")

    def on_company_changed(self):
        # update plot when user switches company
        if self.returns_df is not None:
            self.plot_returns()

    # --------------------
    # Plotting helpers
    # --------------------
    def plot_returns(self):
        self.figure.clf()
        ax = self.figure.add_subplot(111)

        company = self.cmb_company.currentText()
        show_total_bar = self.chk_show_total_bar.isChecked()

        if company == "All Companies":
            if self.returns_df is None or self.returns_df.empty:
                ax.text(0.5, 0.5, "No returns computed yet.", ha="center")
            else:
                # basic bar chart of total return
                plot_df = self.returns_df.copy()
                # normalize and handle None
                plot_df["Total Return"] = pd.to_numeric(plot_df["Total Return"], errors="coerce")
                plot_df = plot_df.dropna(subset=["Total Return"]).sort_values("Total Return", ascending=False)
                ax.bar(plot_df["Company"], plot_df["Total Return"], color="tab:cyan", edgecolor="k")
                ax.set_ylabel("Total Return (%)")
                ax.set_title("Total Return by Company")
                ax.tick_params(axis='x', rotation=45)
                # annotate
                for i, v in enumerate(plot_df["Total Return"]):
                    ax.text(i, v + (abs(v) * 0.02 if v!=0 else 0.5), f"{v:.1f}%", ha="center", fontsize=8)
        else:
            # show line plot of multi-period returns for single company
            if self.returns_df is None or self.returns_df.empty:
                ax.text(0.5, 0.5, "No returns computed yet.", ha="center")
            else:
                row = self.returns_df[self.returns_df["Company"] == company]
                if row.empty:
                    ax.text(0.5, 0.5, f"No returns available for {company}", ha="center")
                else:
                    # gather available periods
                    r = row.iloc[0].to_dict()
                    # keep periods in a wanted order
                    order = ["3 Months", "1 Year", "5 Years", "10 Years", "Total Return"]
                    x_labels = []
                    y_vals = []
                    for k in order:
                        if k in r and pd.notna(r[k]):
                            x_labels.append(k)
                            y_vals.append(r[k])
                    if not y_vals:
                        ax.text(0.5, 0.5, "Not enough history to compute periods for this company.", ha="center")
                    else:
                        ax.plot(x_labels, y_vals, marker='o', linestyle='-', color='tab:blue')
                        ax.set_ylabel("Return (%)")
                        ax.set_title(f"Multi-Period Returns — {company}")
                        ax.grid(True, linestyle="--", alpha=0.5)
                        for i, v in enumerate(y_vals):
                            ax.text(i, v + (abs(v)*0.02 if v!=0 else 0.5), f"{v:.1f}%", ha="center", fontsize=9)

        self.canvas.draw()


def main():
    app = QApplication(sys.argv)
    window = StockInsightsWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
