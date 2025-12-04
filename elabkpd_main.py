# ===========================================================
# e-LabKPD (Full Version)
# Python + Tkinter + SQLite + Background + Logo + Modern UI
# ===========================================================

import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
import sqlite3
import hashlib
from datetime import datetime
import csv
import os
import shutil
from PIL import Image, ImageTk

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

def log_keluar(id_log):
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT id_log FROM penggunaan WHERE id_log=?", (id_log,))
    if not c.fetchone():
        conn.close()
        return False

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute("UPDATE penggunaan SET masa_keluar=? WHERE id_log=?", (now, id_log))
    conn.commit()
    conn.close()
    return True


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

def list_logs(date=None, search=None):
    conn = get_conn()
    c = conn.cursor()

    query = "SELECT * FROM penggunaan"
    conditions = []
    params = []

    if date:
        conditions.append("masa_masuk LIKE ?")
        params.append(date + "%")

    if search:
        conditions.append("(nama_pelajar LIKE ? OR nombor_komputer LIKE ? OR id_log LIKE ?)")
        like = "%" + search + "%"
        params.extend([like, like, like])

    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    query += " ORDER BY masa_masuk DESC"

    c.execute(query, params)
    rows = c.fetchall()
    conn.close()
    return rows

def export_csv(path, rows):
    headers = ["ID Log", "ID Pelajar", "Nama", "Komputer", "Masa Masuk", "Masa Keluar"]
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

        # Logout
        ttk.Label(self, text="Log Keluar").pack(pady=5)
        self.logout_id = ttk.Entry(self, width=20)
        self.logout_id.pack()
        ttk.Button(self, text="Sahkan Log Keluar", command=self.logkeluar).pack(pady=5)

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

    def logkeluar(self):
        try:
            id_log = int(self.logout_id.get())
        except:
            messagebox.showerror("Ralat", "ID tidak sah.")
            return

        if log_keluar(id_log):
            messagebox.showinfo("Selesai", "Log keluar direkodkan.")
        else:
            messagebox.showerror("Ralat", "ID Log tidak ditemui.")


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

        # TABLE
        self.table = ttk.Treeview(self, columns=("idlog","idpel","nama","pc","masuk","keluar"),
                                  show="headings", height=12)

        for c in ("idlog","idpel","nama","pc","masuk","keluar"):
            self.table.heading(c, text=c)
            self.table.column(c, width=120)

        self.table.pack(pady=10)

        # Controls
        cf = ttk.Frame(self)
        cf.pack()

        ttk.Label(cf, text="Tarikh (YYYY-MM-DD):").grid(row=0, column=0)
        self.fdate = ttk.Entry(cf, width=15)
        self.fdate.grid(row=0, column=1)

        ttk.Label(cf, text="Cari:").grid(row=0, column=2)
        self.fsearch = ttk.Entry(cf, width=15)
        self.fsearch.grid(row=0, column=3)

        ttk.Button(cf, text="Tapis", command=self.refresh).grid(row=0, column=4)
        ttk.Button(cf, text="Reset", command=self.reset_filter).grid(row=0, column=5)

        ttk.Button(self, text="Eksport CSV", command=self.export_csv).pack(pady=5)
        ttk.Button(self, text="Backup DB", command=self.backup).pack(pady=5)
        ttk.Button(self, text="Tukar Password", command=self.tukarpassword).pack(pady=5)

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

        date = self.fdate.get().strip()
        search = self.fsearch.get().strip()

        rows = list_logs(date if date else None, search if search else None)

        for i in self.table.get_children():
            self.table.delete(i)

        for r in rows:
            self.table.insert("", "end", values=r)

    def reset_filter(self):
        self.fdate.delete(0, tk.END)
        self.fsearch.delete(0, tk.END)
        self.refresh()

    def export_csv(self):
        rows = [self.table.item(i)["values"] for i in self.table.get_children()]
        path = filedialog.asksaveasfilename(defaultextension=".csv")
        if path:
            export_csv(path, rows)
            messagebox.showinfo("Selesai", "CSV berjaya disimpan.")

    def backup(self):
        dest = backup_db()
        if dest:
            messagebox.showinfo("Backup", f"Disimpan ke {dest}")
        else:
            messagebox.showerror("Ralat", "Gagal backup.")

    def tukarpassword(self):
        if not self.user:
            return

        old = simpledialog.askstring("Password Lama", "Masukkan password lama:", show="*")
        new = simpledialog.askstring("Password Baru", "Masukkan password baru:", show="*")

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
        # Load Background
        # -----------------------------
        try:
            bg = Image.open("background.jpg").resize((900, 700))
            self.bg_img = ImageTk.PhotoImage(bg)
            bg_label = tk.Label(self, image=self.bg_img)
        except FileNotFoundError:
            bg_label = tk.Label(self, bg="white")
        bg_label.place(x=0, y=0, relwidth=1, relheight=1)

        # -----------------------------
        # Load Logo
        # -----------------------------
        try:
            logo = Image.open("logo.jpg").resize((130, 130))
            self.logo_img = ImageTk.PhotoImage(logo)
            logo_label = tk.Label(self, image=self.logo_img, bg="white")
        except FileNotFoundError:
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
