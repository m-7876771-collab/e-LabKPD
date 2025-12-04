# ===========================================================
# e-LabKPD (Full Version)
# Python + Tkinter + SQLite + Background + Logo + Modern UI
# ===========================================================

import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
import sqlite3
import hashlib
from datetime import datetime, timedelta
import csv
import os
import shutil
from PIL import Image, ImageTk

# Try to import tkcalendar, if not available, use fallback
try:
    from tkcalendar import DateEntry
    HAS_CALENDAR = True
except ImportError:
    HAS_CALENDAR = False

DB_FILE = "elabkpd.db"
BACKUP_FOLDER = "backups"

# ===========================================================
# DATABASE FUNCTIONS
# ===========================================================

def get_conn():
    return sqlite3.connect(DB_FILE)

def hash_pw(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

def init_db():
    conn = get_conn()
    c = conn.cursor()

    # Table Pelajar
    c.execute("""
    CREATE TABLE IF NOT EXISTS pelajar (
        id_pelajar INTEGER PRIMARY KEY AUTOINCREMENT,
        nama TEXT NOT NULL,
        no_matrik TEXT,
        kelas TEXT
    )
    """)

    # Table Penggunaan
    c.execute("""
    CREATE TABLE IF NOT EXISTS penggunaan (
        id_log INTEGER PRIMARY KEY AUTOINCREMENT,
        id_pelajar INTEGER,
        nama_pelajar TEXT,
        nombor_komputer TEXT,
        masa_masuk TEXT,
        masa_keluar TEXT
    )
    """)

    # Table Admin
    c.execute("""
    CREATE TABLE IF NOT EXISTS admin (
        id_admin INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password_hash TEXT
    )
    """)

    # Default admin
    c.execute("SELECT COUNT(*) FROM admin")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO admin (username, password_hash) VALUES (?, ?)",
                  ("admin", hash_pw("admin123")))
        conn.commit()

    conn.close()


# ===========================================================
# STUDENT FUNCTIONS
# ===========================================================

def register_student(nama, no_matrik, kelas):
    conn = get_conn()
    c = conn.cursor()
    c.execute("INSERT INTO pelajar (nama,no_matrik,kelas) VALUES (?,?,?)",
              (nama, no_matrik, kelas))
    conn.commit()
    idp = c.lastrowid
    conn.close()
    return idp

def log_masuk(id_pelajar, nama, komp):
    conn = get_conn()
    c = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute("""
        INSERT INTO penggunaan (id_pelajar,nama_pelajar,nombor_komputer,masa_masuk,masa_keluar)
        VALUES (?,?,?,?,NULL)
    """, (id_pelajar, nama, komp, now))
    conn.commit()
    idlog = c.lastrowid
    conn.close()
    return idlog


# ===========================================================
# ADMIN FUNCTIONS
# ===========================================================

def admin_login(username, password):
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT * FROM admin WHERE username=? AND password_hash=?", (username, hash_pw(password)))
    row = c.fetchone()
    conn.close()
    return row is not None

def change_password(username, old, new):
    if not admin_login(username, old):
        return False

    conn = get_conn()
    c = conn.cursor()
    c.execute("UPDATE admin SET password_hash=? WHERE username=?", (hash_pw(new), username))
    conn.commit()
    conn.close()
    return True

def list_logs(date_start=None, date_end=None, search=None):
    """List logs with date range and search support - without masa_keluar"""
    conn = get_conn()
    c = conn.cursor()

    query = "SELECT id_log, id_pelajar, nama_pelajar, nombor_komputer, masa_masuk FROM penggunaan"
    conditions = []
    params = []

    if date_start and date_end:
        conditions.append("DATE(masa_masuk) BETWEEN ? AND ?")
        params.extend([date_start, date_end])
    elif date_start:
        conditions.append("DATE(masa_masuk) = ?")
        params.append(date_start)

    if search:
        conditions.append("(nama_pelajar LIKE ? OR nombor_komputer LIKE ? OR id_log LIKE ?)")
        like = "%" + search + "%"
        params.extend([like, like, like])

    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    # Ensure data is sorted by date (newest first)
    query += " ORDER BY masa_masuk DESC"

    c.execute(query, params)
    rows = c.fetchall()
    conn.close()
    return rows

def export_csv(path, rows):
    headers = ["ID Log", "ID Pelajar", "Nama", "Komputer", "Masa Masuk"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)

def backup_db():
    if not os.path.exists(BACKUP_FOLDER):
        os.makedirs(BACKUP_FOLDER)

    filename = "backup_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".db"
    dest = os.path.join(BACKUP_FOLDER, filename)

    try:
        shutil.copy(DB_FILE, dest)
        return dest
    except:
        return None


# ===========================================================
# STUDENT UI
# ===========================================================

class StudentFrame(ttk.Frame):
    def __init__(self, container):
        super().__init__(container)
        self.build()

    def build(self):
        ttk.Label(self, text="Log Masuk Pelajar", font=("Segoe UI", 14, "bold")).pack(pady=5)

        frame = ttk.Frame(self)
        frame.pack(pady=10)

        ttk.Label(frame, text="Nama:").grid(row=0, column=0, sticky="w")
        self.nama = ttk.Entry(frame, width=30)
        self.nama.grid(row=0, column=1)

        ttk.Label(frame, text="No Matrik:").grid(row=1, column=0, sticky="w")
        self.matrik = ttk.Entry(frame, width=30)
        self.matrik.grid(row=1, column=1)

        ttk.Label(frame, text="Kelas:").grid(row=2, column=0, sticky="w")
        self.kelas = ttk.Entry(frame, width=30)
        self.kelas.grid(row=2, column=1)

        ttk.Label(frame, text="Komputer:").grid(row=3, column=0, sticky="w")
        self.komputer = ttk.Combobox(frame, values=[f"PC-{i}" for i in range(1, 31)], width=28)
        self.komputer.grid(row=3, column=1)
        self.komputer.current(0)

        ttk.Button(self, text="Daftar & Log Masuk", command=self.logmasuk).pack(pady=10)

    def logmasuk(self):
        nama = self.nama.get().strip()
        kelas = self.kelas.get().strip()
        matrik = self.matrik.get().strip()
        komp = self.komputer.get()

        if nama == "":
            messagebox.showwarning("Ralat", "Nama diperlukan.")
            return

        idp = register_student(nama, matrik, kelas)
        idlog = log_masuk(idp, nama, komp)

        messagebox.showinfo("Berjaya", f"Log masuk berjaya.\nID Log = {idlog}")

        self.nama.delete(0, tk.END)
        self.kelas.delete(0, tk.END)
        self.matrik.delete(0, tk.END)


# ===========================================================
# ADMIN UI
# ===========================================================

class AdminFrame(ttk.Frame):
    def __init__(self, container):
        super().__init__(container)
        self.user = None
        self.build()

    def build(self):
        ttk.Label(self, text="Admin Panel", font=("Segoe UI", 14, "bold")).pack(pady=5)

        lf = ttk.Frame(self)
        lf.pack()

        ttk.Label(lf, text="Username:").grid(row=0, column=0)
        self.u = ttk.Entry(lf, width=20)
        self.u.grid(row=0, column=1)

        ttk.Label(lf, text="Password:").grid(row=1, column=0)
        self.p = ttk.Entry(lf, width=20, show="*")
        self.p.grid(row=1, column=1)

        ttk.Button(lf, text="Login", command=self.login).grid(row=2, column=0, columnspan=2, pady=5)

        # Filter Section
        filter_section = ttk.LabelFrame(self, text="Carian & Penapisan", padding=10)
        filter_section.pack(fill="x", padx=10, pady=10)

        # Quick filter buttons untuk memudahkan carian
        quick_frame = ttk.Frame(filter_section)
        quick_frame.pack(fill="x", pady=5)
        
        ttk.Label(quick_frame, text="Carian Cepat:").pack(side="left", padx=5)
        ttk.Button(quick_frame, text="Hari Ini", command=self.filter_today).pack(side="left", padx=2)
        ttk.Button(quick_frame, text="Semua Rekod", command=self.filter_all).pack(side="left", padx=2)

        # Date range filter
        date_frame = ttk.Frame(filter_section)
        date_frame.pack(fill="x", pady=5)

        ttk.Label(date_frame, text="Dari Tarikh (YYYY-MM-DD):").grid(row=0, column=0, padx=5, sticky="w")
        
        if HAS_CALENDAR:
            self.cal_start = DateEntry(date_frame, width=12, background='darkblue',
                                      foreground='white', borderwidth=2, 
                                      date_pattern='yyyy-mm-dd')
            self.cal_start.grid(row=0, column=1, padx=5)
            # Auto-refresh when date is selected
            self.cal_start.bind("<<DateEntrySelected>>", lambda e: self.refresh())
        else:
            self.cal_start = ttk.Entry(date_frame, width=15)
            self.cal_start.grid(row=0, column=1, padx=5)
            self.cal_start.insert(0, datetime.now().strftime("%Y-%m-%d"))
            self.cal_start.bind("<KeyRelease>", lambda e: self.refresh())

        ttk.Label(date_frame, text="Hingga Tarikh (YYYY-MM-DD):").grid(row=0, column=2, padx=5, sticky="w")
        
        if HAS_CALENDAR:
            self.cal_end = DateEntry(date_frame, width=12, background='darkblue',
                                    foreground='white', borderwidth=2, 
                                    date_pattern='yyyy-mm-dd')
            self.cal_end.grid(row=0, column=3, padx=5)
            # Auto-refresh when date is selected
            self.cal_end.bind("<<DateEntrySelected>>", lambda e: self.refresh())
        else:
            self.cal_end = ttk.Entry(date_frame, width=15)
            self.cal_end.grid(row=0, column=3, padx=5)
            self.cal_end.insert(0, datetime.now().strftime("%Y-%m-%d"))
            self.cal_end.bind("<KeyRelease>", lambda e: self.refresh())

        # Search field
        search_frame = ttk.Frame(filter_section)
        search_frame.pack(fill="x", pady=5)

        ttk.Label(search_frame, text="Cari (Nama/Komputer/ID):").grid(row=0, column=0, padx=5, sticky="w")
        self.fsearch = ttk.Entry(search_frame, width=30)
        self.fsearch.grid(row=0, column=1, padx=5)
        self.fsearch.bind("<KeyRelease>", lambda e: self.refresh())

        # Action buttons
        action_frame = ttk.Frame(filter_section)
        action_frame.pack(fill="x", pady=5)

        ttk.Button(action_frame, text="Tapis", command=self.refresh).pack(side="left", padx=5)
        ttk.Button(action_frame, text="Reset", command=self.reset_filter).pack(side="left", padx=5)

        # Result count label
        self.result_label = ttk.Label(self, text="", font=("Segoe UI", 10, "bold"))
        self.result_label.pack(pady=5)

        # TABLE (without masa keluar column)
        table_frame = ttk.Frame(self)
        table_frame.pack(fill="both", expand=True, padx=10, pady=5)

        scroll_y = ttk.Scrollbar(table_frame, orient="vertical")
        scroll_x = ttk.Scrollbar(table_frame, orient="horizontal")

        self.table = ttk.Treeview(table_frame, 
                                  columns=("idlog","idpel","nama","pc","masuk"),
                                  show="headings", 
                                  height=12,
                                  yscrollcommand=scroll_y.set,
                                  xscrollcommand=scroll_x.set)

        headers = {
            "idlog": "ID Log",
            "idpel": "ID Pelajar", 
            "nama": "Nama Pelajar",
            "pc": "Komputer",
            "masuk": "Masa Masuk"
        }
        
        for c, text in headers.items():
            self.table.heading(c, text=text)
            if c == "masuk":
                self.table.column(c, width=180)
            elif c == "nama":
                self.table.column(c, width=150)
            else:
                self.table.column(c, width=100)

        scroll_y.config(command=self.table.yview)
        scroll_x.config(command=self.table.xview)

        self.table.pack(side="left", fill="both", expand=True)
        scroll_y.pack(side="right", fill="y")
        scroll_x.pack(side="bottom", fill="x")

        # Action buttons
        ttk.Button(self, text="Eksport CSV", command=self.export_csv).pack(pady=5)
        ttk.Button(self, text="Backup DB", command=self.backup).pack(pady=5)
        ttk.Button(self, text="Tukar Password", command=self.tukarpassword).pack(pady=5)

    def filter_today(self):
        """Quick filter for today"""
        today = datetime.now()
        if HAS_CALENDAR:
            self.cal_start.set_date(today)
            self.cal_end.set_date(today)
        else:
            today_str = today.strftime("%Y-%m-%d")
            self.cal_start.delete(0, tk.END)
            self.cal_start.insert(0, today_str)
            self.cal_end.delete(0, tk.END)
            self.cal_end.insert(0, today_str)
        self.fsearch.delete(0, tk.END)
        self.refresh()

    def filter_all(self):
        """Show all records"""
        if HAS_CALENDAR:
            # Set to a very early date and today
            early_date = datetime(2000, 1, 1)
            today = datetime.now()
            self.cal_start.set_date(early_date)
            self.cal_end.set_date(today)
        else:
            self.cal_start.delete(0, tk.END)
            self.cal_start.insert(0, "2000-01-01")
            self.cal_end.delete(0, tk.END)
            self.cal_end.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.fsearch.delete(0, tk.END)
        self.refresh()

    def login(self):
        user = self.u.get()
        pw = self.p.get()

        if admin_login(user, pw):
            self.user = user
            messagebox.showinfo("Berjaya", "Login admin berjaya.")
            self.refresh()
        else:
            messagebox.showerror("Gagal", "Maklumat salah.")

    def refresh(self):
        if not self.user:
            return

        if HAS_CALENDAR:
            date_start = self.cal_start.get_date().strftime("%Y-%m-%d")
            date_end = self.cal_end.get_date().strftime("%Y-%m-%d")
        else:
            date_start = self.cal_start.get().strip()
            date_end = self.cal_end.get().strip()

        search = self.fsearch.get().strip()
        
        # Filter by date range and search
        if date_start and date_end:
            rows = list_logs(date_start=date_start, date_end=date_end, search=search if search else None)
        elif date_start:
            rows = list_logs(date_start=date_start, search=search if search else None)
        else:
            rows = list_logs(search=search if search else None)

        # Clear and populate table
        for i in self.table.get_children():
            self.table.delete(i)

        for r in rows:
            self.table.insert("", "end", values=r)
        
        # Update result label
        count = len(rows)
        if count > 0:
            self.result_label.config(text=f"Jumlah rekod ditemui: {count}", foreground="green")
        else:
            self.result_label.config(text="Tiada rekod ditemui", foreground="red")

    def reset_filter(self):
        if HAS_CALENDAR:
            today = datetime.now()
            self.cal_start.set_date(today)
            self.cal_end.set_date(today)
        else:
            today = datetime.now().strftime("%Y-%m-%d")
            self.cal_start.delete(0, tk.END)
            self.cal_start.insert(0, today)
            self.cal_end.delete(0, tk.END)
            self.cal_end.insert(0, today)
        
        self.fsearch.delete(0, tk.END)
        self.refresh()

    def export_csv(self):
        if not self.user:
            messagebox.showwarning("Amaran", "Sila login dahulu.")
            return
            
        rows = [self.table.item(i)["values"] for i in self.table.get_children()]
        if not rows:
            messagebox.showwarning("Amaran", "Tiada data untuk dieksport.")
            return
            
        path = filedialog.asksaveasfilename(defaultextension=".csv", 
                                           filetypes=[("CSV files", "*.csv")])
        if path:
            export_csv(path, rows)
            messagebox.showinfo("Selesai", "CSV berjaya disimpan.")

    def backup(self):
        if not self.user:
            messagebox.showwarning("Amaran", "Sila login dahulu.")
            return
            
        dest = backup_db()
        if dest:
            messagebox.showinfo("Backup", f"Disimpan ke {dest}")
        else:
            messagebox.showerror("Ralat", "Gagal backup.")

    def tukarpassword(self):
        if not self.user:
            messagebox.showwarning("Amaran", "Sila login dahulu.")
            return

        old = simpledialog.askstring("Password Lama", "Masukkan password lama:", show="*")
        if not old:
            return
            
        new = simpledialog.askstring("Password Baru", "Masukkan password baru:", show="*")
        if not new:
            return

        if change_password(self.user, old, new):
            messagebox.showinfo("Berjaya", "Password telah ditukar.")
        else:
            messagebox.showerror("Gagal", "Password lama salah.")


# ===========================================================
# MAIN WINDOW (WITH BACKGROUND + LOGO + TABS)
# ===========================================================

class MainApp(tk.Tk):
    def __init__(self):
        super().__init__()

        self.title("e-LabKPD")
        self.geometry("900x700")
        self.resizable(False, False)

        # -----------------------------
        # Load Background - try .jpeg first, then .jpg
        # -----------------------------
        bg_loaded = False
        try:
            bg = Image.open("background.jpeg").resize((900, 700))
            self.bg_img = ImageTk.PhotoImage(bg)
            bg_label = tk.Label(self, image=self.bg_img)
            bg_label.place(x=0, y=0, relwidth=1, relheight=1)
            bg_loaded = True
        except FileNotFoundError:
            try:
                bg = Image.open("background.jpg").resize((900, 700))
                self.bg_img = ImageTk.PhotoImage(bg)
                bg_label = tk.Label(self, image=self.bg_img)
                bg_label.place(x=0, y=0, relwidth=1, relheight=1)
                bg_loaded = True
            except FileNotFoundError:
                pass
        
        if not bg_loaded:
            bg_label = tk.Label(self, bg="white")
            bg_label.place(x=0, y=0, relwidth=1, relheight=1)

        # -----------------------------
        # Load Logo - try .jpeg first, then .jpg
        # -----------------------------
        logo_loaded = False
        try:
            logo = Image.open("logo.jpeg").resize((130, 130))
            self.logo_img = ImageTk.PhotoImage(logo)
            logo_label = tk.Label(self, image=self.logo_img, bg="white")
            logo_label.place(relx=0.5, y=60, anchor="center")
            logo_loaded = True
        except FileNotFoundError:
            try:
                logo = Image.open("logo.jpg").resize((130, 130))
                self.logo_img = ImageTk.PhotoImage(logo)
                logo_label = tk.Label(self, image=self.logo_img, bg="white")
                logo_label.place(relx=0.5, y=60, anchor="center")
                logo_loaded = True
            except FileNotFoundError:
                pass
        
        if not logo_loaded:
            logo_label = tk.Label(self, width=130, height=7, bg="lightgrey", text="Logo")
            logo_label.place(relx=0.5, y=60, anchor="center")

        # -----------------------------
        # Title
        # -----------------------------
        title = tk.Label(
            self, 
            text="SISTEM REKOD PENGGUNAAN KOMPUTER (e-LabKPD)",
            font=("Segoe UI", 16, "bold"),
            bg="white"
        )
        title.place(relx=0.5, y=160, anchor="center")

        # -----------------------------
        # White Panel for Tabs
        # -----------------------------
        panel = tk.Frame(self, bg="white", width=780, height=450)
        panel.place(relx=0.5, rely=0.62, anchor="center")

        notebook = ttk.Notebook(panel)
        notebook.pack(fill="both", expand=True, padx=20, pady=20)

        notebook.add(StudentFrame(notebook), text="Pelajar")
        notebook.add(AdminFrame(notebook), text="Admin")


# ===========================================================
# RUN PROGRAM
# ===========================================================

if __name__ == "__main__":
    init_db()
    app = MainApp()
    app.mainloop()