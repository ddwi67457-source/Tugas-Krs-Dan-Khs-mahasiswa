"""
app.py - Aplikasi KRS dan KHS Mahasiswa
Modul 2: GUI Menu Utama & CRUD Data Akademik
Modul 3: Integrasi KRS, Nilai, Laporan KRS & KHS
"""
import tkinter as tk
from tkinter import ttk, messagebox
import mysql.connector
from db_config import get_connection

# ============================================================
# MODUL 3 - Konversi Nilai dan Kalkulasi IP
# ============================================================
def konversi_nilai(nilai):
    """Mengkonversi nilai angka ke huruf dan bobot."""
    nilai = float(nilai)
    if nilai >= 85:
        return "A", 4.00
    elif nilai >= 75:
        return "B", 3.00
    elif nilai >= 65:
        return "C", 2.00
    elif nilai >= 50:
        return "D", 1.00
    else:
        return "E", 0.00


def hitung_ip_semester(data_khs):
    """Menghitung total SKS, total mutu, dan IP semester dari data KHS."""
    total_sks = 0
    total_mutu = 0.0
    for row in data_khs:
        sks  = row[5]
        mutu = float(row[9])
        total_sks   += sks
        total_mutu  += mutu
    ip_semester = round(total_mutu / total_sks, 2) if total_sks > 0 else 0.0
    return total_sks, round(total_mutu, 2), ip_semester


# ============================================================
# MODUL 3 - Fungsi Data KRS & KHS
# ============================================================
def laporan_krs(nim):
    """Mengambil data KRS mahasiswa berdasarkan NIM."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT m.nim, m.nama_mahasiswa, m.prodi,
               mk.kode_mk, mk.nama_matakuliah, mk.sks,
               k.kelas, k.ruang, k.hari, k.jam, d.nama_dosen
        FROM tbkrs k
        JOIN tbmahasiswa m  ON k.nim     = m.nim
        JOIN tbmatakuliah mk ON k.kode_mk = mk.kode_mk
        JOIN tbdosen d      ON k.nuptk   = d.nuptk
        WHERE m.nim = %s
        ORDER BY k.hari, k.jam
    """, (nim,))
    data = cursor.fetchall()
    conn.close()
    return data


def laporan_khs(nim):
    """Mengambil data KHS mahasiswa berdasarkan NIM."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT m.nim, m.nama_mahasiswa, m.prodi,
               mk.kode_mk, mk.nama_matakuliah, mk.sks,
               n.nilai_angka, n.nilai_huruf, n.bobot, n.mutu
        FROM tbnilai n
        JOIN tbkrs k        ON n.id_krs  = k.id_krs
        JOIN tbmahasiswa m  ON k.nim     = m.nim
        JOIN tbmatakuliah mk ON k.kode_mk = mk.kode_mk
        WHERE m.nim = %s
        ORDER BY mk.kode_mk
    """, (nim,))
    data = cursor.fetchall()
    conn.close()
    return data


def simpan_nilai(id_krs, nilai_angka):
    """Menyimpan nilai mahasiswa ke tabel tbnilai."""
    conn = get_connection()
    cursor = conn.cursor()
    nilai_huruf, bobot = konversi_nilai(nilai_angka)
    cursor.execute("""
        SELECT tbmatakuliah.sks
        FROM tbkrs
        JOIN tbmatakuliah ON tbkrs.kode_mk = tbmatakuliah.kode_mk
        WHERE tbkrs.id_krs = %s
    """, (id_krs,))
    result = cursor.fetchone()
    if result:
        sks  = result[0]
        mutu = sks * bobot
        # Cek apakah sudah ada nilai untuk KRS ini
        cursor.execute("SELECT id_nilai FROM tbnilai WHERE id_krs = %s", (id_krs,))
        existing = cursor.fetchone()
        if existing:
            cursor.execute("""
                UPDATE tbnilai
                SET nilai_angka=%s, nilai_huruf=%s, bobot=%s, mutu=%s
                WHERE id_krs=%s
            """, (nilai_angka, nilai_huruf, bobot, mutu, id_krs))
            msg = "Nilai berhasil diperbarui"
        else:
            cursor.execute("""
                INSERT INTO tbnilai (id_krs, nilai_angka, nilai_huruf, bobot, mutu)
                VALUES (%s, %s, %s, %s, %s)
            """, (id_krs, nilai_angka, nilai_huruf, bobot, mutu))
            msg = "Nilai berhasil disimpan"
        conn.commit()
        conn.close()
        return True, msg
    else:
        conn.close()
        return False, "Data KRS tidak ditemukan"


# ============================================================
# MAIN APPLICATION CLASS
# ============================================================
class AplikasiAkademik(tk.Tk):
    """Kelas utama Aplikasi KRS dan KHS Mahasiswa."""

    def __init__(self):
        super().__init__()
        self.title("Sistem Informasi Akademik")
        self.geometry("1100x680")
        self.configure(bg="#f0f0f0")
        self.resizable(True, True)

        # ── Style ──
        self.style = ttk.Style(self)
        self.style.theme_use("clam")
        self.style.configure("Treeview",
            background="white", foreground="#1e2a3a",
            rowheight=26, fieldbackground="white", font=("Arial", 9))
        self.style.configure("Treeview.Heading",
            background="#4a7ab5", foreground="white", font=("Arial", 9, "bold"))
        self.style.map("Treeview", background=[("selected", "#4a90d9")])
        self.style.configure("TCombobox", fieldbackground="white")

        self._build_header()
        self._build_menubar()
        self._build_tabbar()
        self._build_breadcrumb()
        self._build_content_area()
        self._show_home()

    # ── Header biru ──────────────────────────────────────────
    def _build_header(self):
        hdr = tk.Frame(self, bg="#2155a3", height=65)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)

        # Judul utama
        tk.Label(hdr,
            text="SISTEM INFORMASI AKADEMIK VERSION 1.0",
            font=("Arial", 16, "bold"), bg="#2155a3", fg="white"
        ).pack(pady=(10, 2))

        tk.Label(hdr,
            text="Python + Tkinter + MySQL  |  CRUD Mahasiswa, Dosen, Mata Kuliah, KRS, Nilai, Laporan KRS/KHS",
            font=("Arial", 8), bg="#2155a3", fg="#b8d0f0"
        ).pack()

    # ── Menu bar (Data Master / Transaksi / Laporan / Keluar) ─
    def _build_menubar(self):
        menubar = tk.Menu(self)

        m_master = tk.Menu(menubar, tearoff=0)
        m_master.add_command(label="Data Mahasiswa",   command=self.form_mahasiswa)
        m_master.add_command(label="Data Dosen",       command=self.form_dosen)
        m_master.add_command(label="Data Mata Kuliah", command=self.form_matakuliah)

        m_transaksi = tk.Menu(menubar, tearoff=0)
        m_transaksi.add_command(label="Input KRS",   command=self.form_krs)
        m_transaksi.add_command(label="Input Nilai", command=self.form_nilai)

        m_laporan = tk.Menu(menubar, tearoff=0)
        m_laporan.add_command(label="Laporan KRS", command=self.tampil_laporan_krs)
        m_laporan.add_command(label="Laporan KHS", command=self.tampil_laporan_khs)

        menubar.add_cascade(label="Data Master",        menu=m_master)
        menubar.add_cascade(label="Transaksi",          menu=m_transaksi)
        menubar.add_cascade(label="Laporan",            menu=m_laporan)
        menubar.add_command(label="Keluar",             command=self.quit)
        self.config(menu=menubar)

    # ── Tab bar (tombol horizontal di bawah header) ───────────
    def _build_tabbar(self):
        self.tabbar = tk.Frame(self, bg="#e0e0e0", height=32)
        self.tabbar.pack(fill="x")
        self.tabbar.pack_propagate(False)

        self._tab_buttons = {}
        tabs = [
            ("MENU UTAMA",      self._show_home),
            ("Mahasiswa",       self.form_mahasiswa),
            ("Dosen",           self.form_dosen),
            ("Mata Kuliah",     self.form_matakuliah),
            ("KRS",             self.form_krs),
            ("Nilai",           self.form_nilai),
            ("Laporan KRS/KHS", self.tampil_laporan_khs),
            ("Refresh",         self._show_home),
            ("Keluar",          self.quit),
        ]
        for label, cmd in tabs:
            btn = tk.Button(self.tabbar, text=label, command=cmd,
                bg="#d4d4d4", fg="#333333", relief="flat",
                font=("Arial", 8, "bold"), padx=10, pady=6,
                cursor="hand2", activebackground="#4a7ab5",
                activeforeground="white", bd=0)
            btn.pack(side="left")
            self._tab_buttons[label] = btn

        # Highlight tab aktif
        self._active_tab = "MENU UTAMA"
        self._highlight_tab("MENU UTAMA")

    def _highlight_tab(self, label):
        """Ubah warna tab yang aktif."""
        for lbl, btn in self._tab_buttons.items():
            if lbl == label:
                btn.config(bg="#4a7ab5", fg="white")
            else:
                btn.config(bg="#d4d4d4", fg="#333333")
        self._active_tab = label

    # ── Breadcrumb ───────────────────────────────────────────
    def _build_breadcrumb(self):
        self.breadcrumb_frame = tk.Frame(self, bg="#f5f5f5",
                                          highlightbackground="#cccccc",
                                          highlightthickness=1)
        self.breadcrumb_frame.pack(fill="x")
        self.breadcrumb_var = tk.StringVar(value="Menu Utama")
        tk.Label(self.breadcrumb_frame, textvariable=self.breadcrumb_var,
            font=("Arial", 8), bg="#f5f5f5", fg="#555555", padx=8, pady=3
        ).pack(anchor="w")

    def _set_breadcrumb(self, path: str):
        self.breadcrumb_var.set(path)

    # ── Content Area ─────────────────────────────────────────
    def _build_content_area(self):
        self.content = tk.Frame(self, bg="white",
                                 highlightbackground="#cccccc",
                                 highlightthickness=1)
        self.content.pack(fill="both", expand=True, padx=6, pady=4)

    def _clear_content(self):
        for w in self.content.winfo_children():
            w.destroy()

    def _page_title(self, text, breadcrumb=None):
        tk.Label(self.content, text=text,
            font=("Arial", 12, "bold"), bg="white", fg="#2155a3"
        ).pack(anchor="w", padx=10, pady=(8, 2))
        ttk.Separator(self.content, orient="horizontal").pack(fill="x", padx=8, pady=3)
        if breadcrumb:
            self._set_breadcrumb(breadcrumb)

    # ── Beranda / Menu Utama ──────────────────────────────────
    def _show_home(self):
        self._clear_content()
        self._highlight_tab("MENU UTAMA")
        self._set_breadcrumb("Menu Utama")

        outer = tk.Frame(self.content, bg="white")
        outer.pack(expand=True, fill="both")

        # Judul
        tk.Label(outer,
            text="MENU UTAMA",
            font=("Arial", 16, "bold"), bg="white", fg="#1a1a1a"
        ).pack(pady=(30, 6))

        tk.Label(outer,
            text=(
            ),
            font=("Arial", 9), bg="white", fg="#444444",
            justify="center", wraplength=620
        ).pack(pady=(0, 20))

        # Grid tombol — 2 kolom × 3 baris
        btn_frame = tk.Frame(outer, bg="white")
        btn_frame.pack()

        menu_items = [
            ("Kelola Data Mahasiswa",   self.form_mahasiswa),
            ("Kelola Data Dosen",       self.form_dosen),
            ("Kelola Data Mata Kuliah", self.form_matakuliah),
            ("Input KRS Mahasiswa",     self.form_krs),
            ("Input Nilai Mahasiswa",   self.form_nilai),
            ("Cetak Laporan KRS/KHS",   self.tampil_laporan_khs),
        ]
        for i, (label, cmd) in enumerate(menu_items):
            r, c = divmod(i, 2)
            btn = tk.Button(btn_frame, text=label, command=cmd,
                bg="white", fg="#333333",
                font=("Arial", 10), width=22, height=2,
                relief="solid", bd=1, cursor="hand2",
                activebackground="#2155a3", activeforeground="white")
            btn.grid(row=r, column=c, padx=12, pady=8)

    # ================================================================
    # HELPER: membuat frame + treeview + scrollbar
    # ================================================================
    def _make_treeview(self, parent, columns, widths):
        frame = tk.Frame(parent, bg="white")
        frame.pack(fill="both", expand=True, padx=10, pady=5)
        tree = ttk.Treeview(frame, columns=columns, show="headings", height=14)
        vsb = ttk.Scrollbar(frame, orient="vertical",   command=tree.yview)
        hsb = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        for col, w in zip(columns, widths):
            tree.heading(col, text=col)
            tree.column(col, width=w, anchor="center")
        vsb.pack(side="right",  fill="y")
        hsb.pack(side="bottom", fill="x")
        tree.pack(side="left",  fill="both", expand=True)
        return tree

    # ================================================================
    # MODUL 2 - FORM MAHASISWA (Lengkap semua field)
    # ================================================================
    def form_mahasiswa(self):
        self._clear_content()
        self._highlight_tab("Mahasiswa")
        self._page_title("Data Mahasiswa", "Menu Utama  >  Mahasiswa")

        # ── Input Frame ──
        inp = tk.LabelFrame(self.content, text="Input Data Mahasiswa",
            font=("Arial", 10, "bold"), bg="white", fg="#1e2a3a", padx=10, pady=8)
        inp.pack(fill="x", padx=10, pady=4)

        labels = ["NIM", "Nama Mahasiswa", "Program Studi", "Jenis Kelamin",
                  "Tempat Lahir", "Tanggal Lahir", "Alamat",
                  "Desa/Kelurahan", "Kecamatan", "Kabupaten/Kota", "Provinsi"]
        entries = {}
        prodi_options = ["Informatika", "Sistem Informasi", "Teknik Sipil",
                         "Teknik Elektro", "Akuntansi", "Manajemen"]

        for i, lbl in enumerate(labels):
            r, c = divmod(i, 2)
            tk.Label(inp, text=lbl+":", font=("Arial", 9), bg="white",
                     anchor="w").grid(row=r, column=c*3,   sticky="w", padx=(5,2), pady=3)
            if lbl == "Jenis Kelamin":
                w = ttk.Combobox(inp, values=["L","P"], width=28, state="readonly")
            elif lbl == "Program Studi":
                w = ttk.Combobox(inp, values=prodi_options, width=28)
            else:
                w = tk.Entry(inp, width=30, font=("Arial", 9))
            w.grid(row=r, column=c*3+1, padx=(0,15), pady=3, sticky="w")
            entries[lbl] = w

        # ── Tombol Aksi ──
        btn_frame = tk.Frame(inp, bg="white")
        btn_frame.grid(row=6, column=0, columnspan=6, pady=8)

        def get_values():
            return (entries["NIM"].get().strip(),
                    entries["Nama Mahasiswa"].get().strip(),
                    entries["Program Studi"].get().strip(),
                    entries["Jenis Kelamin"].get(),
                    entries["Tempat Lahir"].get().strip(),
                    entries["Tanggal Lahir"].get().strip() or None,
                    entries["Alamat"].get().strip(),
                    entries["Desa/Kelurahan"].get().strip(),
                    entries["Kecamatan"].get().strip(),
                    entries["Kabupaten/Kota"].get().strip(),
                    entries["Provinsi"].get().strip())

        def bersihkan():
            for w in entries.values():
                if isinstance(w, ttk.Combobox):
                    w.set("")
                else:
                    w.delete(0, tk.END)

        def simpan():
            vals = get_values()
            if not vals[0] or not vals[1]:
                messagebox.showwarning("Peringatan", "NIM dan Nama wajib diisi!")
                return
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO tbmahasiswa
                    (nim,nama_mahasiswa,prodi,jenis_kelamin,tempat_lahir,tanggal_lahir,
                     alamat,desa_kelurahan,kecamatan,kabupaten_kota,provinsi)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """, vals)
                conn.commit()
                conn.close()
                messagebox.showinfo("Sukses", "Data mahasiswa berhasil disimpan ✓")
                bersihkan()
                tampil()
            except mysql.connector.Error as e:
                messagebox.showerror("Error", f"Gagal menyimpan: {e}")

        def ubah():
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("Peringatan", "Pilih data yang akan diubah!")
                return
            vals = get_values()
            if not vals[0]:
                messagebox.showwarning("Peringatan", "NIM wajib diisi!")
                return
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE tbmahasiswa SET
                    nama_mahasiswa=%s,prodi=%s,jenis_kelamin=%s,tempat_lahir=%s,
                    tanggal_lahir=%s,alamat=%s,desa_kelurahan=%s,kecamatan=%s,
                    kabupaten_kota=%s,provinsi=%s
                    WHERE nim=%s
                """, vals[1:] + (vals[0],))
                conn.commit()
                conn.close()
                messagebox.showinfo("Sukses", "Data mahasiswa berhasil diperbarui ✓")
                tampil()
            except mysql.connector.Error as e:
                messagebox.showerror("Error", f"Gagal mengubah: {e}")

        def hapus():
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("Peringatan", "Pilih data yang akan dihapus!")
                return
            nim = tree.item(sel[0])["values"][0]
            if not messagebox.askyesno("Konfirmasi", f"Hapus mahasiswa NIM {nim}?"):
                return
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("DELETE FROM tbmahasiswa WHERE nim=%s", (nim,))
                conn.commit()
                conn.close()
                messagebox.showinfo("Sukses", "Data berhasil dihapus ✓")
                bersihkan()
                tampil()
            except mysql.connector.Error as e:
                messagebox.showerror("Error", f"Gagal menghapus: {e}")

        def tampil():
            for row in tree.get_children():
                tree.delete(row)
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("""SELECT nim,nama_mahasiswa,prodi,jenis_kelamin,
                                         tempat_lahir,tanggal_lahir,kabupaten_kota
                                  FROM tbmahasiswa ORDER BY nim""")
                for row in cursor.fetchall():
                    tree.insert("", "end", values=row)
                conn.close()
            except mysql.connector.Error as e:
                messagebox.showerror("Error", str(e))

        def on_tree_select(event):
            sel = tree.selection()
            if not sel:
                return
            nim = tree.item(sel[0])["values"][0]
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM tbmahasiswa WHERE nim=%s", (nim,))
                row = cursor.fetchone()
                conn.close()
                if row:
                    bersihkan()
                    field_keys = ["NIM","Nama Mahasiswa","Program Studi","Jenis Kelamin",
                                  "Tempat Lahir","Tanggal Lahir","Alamat",
                                  "Desa/Kelurahan","Kecamatan","Kabupaten/Kota","Provinsi"]
                    for key, val in zip(field_keys, row):
                        w = entries[key]
                        if isinstance(w, ttk.Combobox):
                            w.set(str(val) if val else "")
                        else:
                            w.insert(0, str(val) if val else "")
            except mysql.connector.Error as e:
                messagebox.showerror("Error", str(e))

        colors = [("#27ae60","white","💾 Simpan",   simpan),
                  ("#2980b9","white","✏️ Ubah",     ubah),
                  ("#e74c3c","white","🗑 Hapus",    hapus),
                  ("#95a5a6","white","🔄 Bersihkan",bersihkan),
                  ("#1e2a3a","white","📋 Tampil",   tampil)]
        for bg, fg, txt, cmd in colors:
            tk.Button(btn_frame, text=txt, command=cmd, bg=bg, fg=fg,
                font=("Arial", 9, "bold"), width=12, relief="flat",
                cursor="hand2", padx=6, pady=4
            ).pack(side="left", padx=4)

        # ── Treeview ──
        cols = ["NIM","Nama Mahasiswa","Program Studi","JK","Tempat Lahir","Tgl Lahir","Kab/Kota"]
        tree = self._make_treeview(self.content, cols, [110,180,130,40,110,100,120])
        tree.bind("<<TreeviewSelect>>", on_tree_select)
        tampil()

    # ================================================================
    # MODUL 2 - FORM DOSEN
    # ================================================================
    def form_dosen(self):
        self._clear_content()
        self._highlight_tab("Dosen")
        self._page_title("Data Dosen", "Menu Utama  >  Dosen")

        inp = tk.LabelFrame(self.content, text="Input Data Dosen",
            font=("Arial", 10, "bold"), bg="white", fg="#1e2a3a", padx=10, pady=8)
        inp.pack(fill="x", padx=10, pady=4)

        fields = [
            ("NUPTK",                "entry"),
            ("Nama Dosen",           "entry"),
            ("Pendidikan Terakhir",  ["S2","S3"]),
            ("Jabatan Fungsional",   ["Asisten Ahli","Lektor","Lektor Kepala","Guru Besar"]),
            ("Jenis Kelamin",        ["L","P"]),
            ("Alamat",               "entry"),
        ]
        entries = {}
        for i, (lbl, typ) in enumerate(fields):
            r, c = divmod(i, 2)
            tk.Label(inp, text=lbl+":", font=("Arial", 9), bg="white",
                     anchor="w").grid(row=r, column=c*3, sticky="w", padx=(5,2), pady=3)
            if isinstance(typ, list):
                w = ttk.Combobox(inp, values=typ, width=28, state="readonly")
            else:
                w = tk.Entry(inp, width=30, font=("Arial", 9))
            w.grid(row=r, column=c*3+1, padx=(0,15), pady=3, sticky="w")
            entries[lbl] = w

        btn_frame = tk.Frame(inp, bg="white")
        btn_frame.grid(row=3, column=0, columnspan=6, pady=8)

        def bersihkan():
            for w in entries.values():
                if isinstance(w, ttk.Combobox): w.set("")
                else: w.delete(0, tk.END)

        def tampil():
            for row in tree.get_children():
                tree.delete(row)
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("""SELECT nuptk,nama_dosen,pendidikan_terakhir,
                                         jabatan_fungsional,jenis_kelamin
                                  FROM tbdosen ORDER BY nama_dosen""")
                for row in cursor.fetchall():
                    tree.insert("", "end", values=row)
                conn.close()
            except mysql.connector.Error as e:
                messagebox.showerror("Error", str(e))

        def simpan():
            vals = (entries["NUPTK"].get().strip(),
                    entries["Nama Dosen"].get().strip(),
                    entries["Pendidikan Terakhir"].get(),
                    entries["Jabatan Fungsional"].get(),
                    entries["Jenis Kelamin"].get(),
                    entries["Alamat"].get().strip())
            if not vals[0] or not vals[1]:
                messagebox.showwarning("Peringatan", "NUPTK dan Nama wajib diisi!")
                return
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO tbdosen
                    (nuptk,nama_dosen,pendidikan_terakhir,jabatan_fungsional,jenis_kelamin,alamat)
                    VALUES (%s,%s,%s,%s,%s,%s)
                """, vals)
                conn.commit(); conn.close()
                messagebox.showinfo("Sukses", "Data dosen berhasil disimpan ✓")
                bersihkan(); tampil()
            except mysql.connector.Error as e:
                messagebox.showerror("Error", f"Gagal menyimpan: {e}")

        def ubah():
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("Peringatan", "Pilih data yang akan diubah!"); return
            nuptk = entries["NUPTK"].get().strip()
            if not nuptk:
                messagebox.showwarning("Peringatan", "NUPTK wajib diisi!"); return
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE tbdosen SET
                    nama_dosen=%s,pendidikan_terakhir=%s,jabatan_fungsional=%s,
                    jenis_kelamin=%s,alamat=%s WHERE nuptk=%s
                """, (entries["Nama Dosen"].get().strip(),
                      entries["Pendidikan Terakhir"].get(),
                      entries["Jabatan Fungsional"].get(),
                      entries["Jenis Kelamin"].get(),
                      entries["Alamat"].get().strip(), nuptk))
                conn.commit(); conn.close()
                messagebox.showinfo("Sukses", "Data dosen berhasil diperbarui ✓"); tampil()
            except mysql.connector.Error as e:
                messagebox.showerror("Error", str(e))

        def hapus():
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("Peringatan", "Pilih data yang akan dihapus!"); return
            nuptk = tree.item(sel[0])["values"][0]
            if not messagebox.askyesno("Konfirmasi", f"Hapus dosen NUPTK {nuptk}?"): return
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("DELETE FROM tbdosen WHERE nuptk=%s", (nuptk,))
                conn.commit(); conn.close()
                messagebox.showinfo("Sukses", "Data berhasil dihapus ✓")
                bersihkan(); tampil()
            except mysql.connector.Error as e:
                messagebox.showerror("Error", str(e))

        def on_select(event):
            sel = tree.selection()
            if not sel: return
            nuptk = tree.item(sel[0])["values"][0]
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM tbdosen WHERE nuptk=%s", (nuptk,))
                row = cursor.fetchone(); conn.close()
                if row:
                    bersihkan()
                    for key, val in zip(
                        ["NUPTK","Nama Dosen","Pendidikan Terakhir",
                         "Jabatan Fungsional","Jenis Kelamin","Alamat"], row):
                        w = entries[key]
                        if isinstance(w, ttk.Combobox): w.set(str(val) if val else "")
                        else: w.insert(0, str(val) if val else "")
            except mysql.connector.Error as e:
                messagebox.showerror("Error", str(e))

        for bg, fg, txt, cmd in [
            ("#27ae60","white","💾 Simpan",   simpan),
            ("#2980b9","white","✏️ Ubah",     ubah),
            ("#e74c3c","white","🗑 Hapus",    hapus),
            ("#95a5a6","white","🔄 Bersihkan",bersihkan),
            ("#1e2a3a","white","📋 Tampil",   tampil)]:
            tk.Button(btn_frame, text=txt, command=cmd, bg=bg, fg=fg,
                font=("Arial", 9, "bold"), width=12, relief="flat",
                cursor="hand2", padx=6, pady=4).pack(side="left", padx=4)

        cols = ["NUPTK","Nama Dosen","Pendidikan","Jabatan","JK"]
        tree = self._make_treeview(self.content, cols, [160,200,100,150,40])
        tree.bind("<<TreeviewSelect>>", on_select)
        tampil()

    # ================================================================
    # MODUL 2 - FORM MATA KULIAH
    # ================================================================
    def form_matakuliah(self):
        self._clear_content()
        self._highlight_tab("Mata Kuliah")
        self._page_title("Data Mata Kuliah", "Menu Utama  >  Mata Kuliah")

        inp = tk.LabelFrame(self.content, text="Input Data Mata Kuliah",
            font=("Arial", 10, "bold"), bg="white", fg="#1e2a3a", padx=10, pady=8)
        inp.pack(fill="x", padx=10, pady=4)

        fields_cfg = [
            ("Kode MK",        "entry"),
            ("Nama Mata Kuliah","entry"),
            ("SKS",            ["1","2","3","4","5","6"]),
            ("Semester",       ["I","II","III","IV","V","VI","VII","VIII"]),
        ]
        entries = {}
        for i, (lbl, typ) in enumerate(fields_cfg):
            tk.Label(inp, text=lbl+":", font=("Arial", 9), bg="white",
                     anchor="w").grid(row=i, column=0, sticky="w", padx=(5,5), pady=4)
            if isinstance(typ, list):
                w = ttk.Combobox(inp, values=typ, width=40, state="readonly")
            else:
                w = tk.Entry(inp, width=42, font=("Arial", 9))
            w.grid(row=i, column=1, padx=5, pady=4, sticky="w")
            entries[lbl] = w

        btn_frame = tk.Frame(inp, bg="white")
        btn_frame.grid(row=4, column=0, columnspan=2, pady=8)

        def bersihkan():
            for w in entries.values():
                if isinstance(w, ttk.Combobox): w.set("")
                else: w.delete(0, tk.END)

        def tampil():
            for row in tree.get_children():
                tree.delete(row)
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM tbmatakuliah ORDER BY semester, kode_mk")
                for row in cursor.fetchall():
                    tree.insert("", "end", values=row)
                conn.close()
            except mysql.connector.Error as e:
                messagebox.showerror("Error", str(e))

        def simpan():
            vals = (entries["Kode MK"].get().strip(),
                    entries["Nama Mata Kuliah"].get().strip(),
                    entries["SKS"].get(),
                    entries["Semester"].get())
            if not all(vals[:2]):
                messagebox.showwarning("Peringatan", "Kode MK dan Nama wajib diisi!"); return
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO tbmatakuliah (kode_mk,nama_matakuliah,sks,semester)
                    VALUES (%s,%s,%s,%s)
                """, vals)
                conn.commit(); conn.close()
                messagebox.showinfo("Sukses", "Data mata kuliah berhasil disimpan ✓")
                bersihkan(); tampil()
            except mysql.connector.Error as e:
                messagebox.showerror("Error", f"Gagal menyimpan: {e}")

        def ubah():
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("Peringatan", "Pilih data yang akan diubah!"); return
            kode = entries["Kode MK"].get().strip()
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE tbmatakuliah SET nama_matakuliah=%s,sks=%s,semester=%s
                    WHERE kode_mk=%s
                """, (entries["Nama Mata Kuliah"].get().strip(),
                      entries["SKS"].get(), entries["Semester"].get(), kode))
                conn.commit(); conn.close()
                messagebox.showinfo("Sukses", "Data berhasil diperbarui ✓"); tampil()
            except mysql.connector.Error as e:
                messagebox.showerror("Error", str(e))

        def hapus():
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("Peringatan", "Pilih data yang akan dihapus!"); return
            kode = tree.item(sel[0])["values"][0]
            if not messagebox.askyesno("Konfirmasi", f"Hapus mata kuliah {kode}?"): return
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("DELETE FROM tbmatakuliah WHERE kode_mk=%s", (kode,))
                conn.commit(); conn.close()
                messagebox.showinfo("Sukses", "Data berhasil dihapus ✓")
                bersihkan(); tampil()
            except mysql.connector.Error as e:
                messagebox.showerror("Error", str(e))

        def on_select(event):
            sel = tree.selection()
            if not sel: return
            row = tree.item(sel[0])["values"]
            bersihkan()
            for key, val in zip(["Kode MK","Nama Mata Kuliah","SKS","Semester"], row):
                w = entries[key]
                if isinstance(w, ttk.Combobox): w.set(str(val))
                else: w.insert(0, str(val))

        for bg, fg, txt, cmd in [
            ("#27ae60","white","💾 Simpan",   simpan),
            ("#2980b9","white","✏️ Ubah",     ubah),
            ("#e74c3c","white","🗑 Hapus",    hapus),
            ("#95a5a6","white","🔄 Bersihkan",bersihkan),
            ("#1e2a3a","white","📋 Tampil",   tampil)]:
            tk.Button(btn_frame, text=txt, command=cmd, bg=bg, fg=fg,
                font=("Arial", 9, "bold"), width=12, relief="flat",
                cursor="hand2", padx=6, pady=4).pack(side="left", padx=4)

        cols = ["Kode MK","Nama Mata Kuliah","SKS","Semester"]
        tree = self._make_treeview(self.content, cols, [90,280,50,80])
        tree.bind("<<TreeviewSelect>>", on_select)
        tampil()

    # ================================================================
    # MODUL 2 - FORM KRS
    # ================================================================
    def form_krs(self):
        self._clear_content()
        self._highlight_tab("KRS")
        self._page_title("Input KRS - Kartu Rencana Studi", "Menu Utama  >  KRS")

        inp = tk.LabelFrame(self.content, text="Input Data KRS",
            font=("Arial", 10, "bold"), bg="white", fg="#1e2a3a", padx=10, pady=8)
        inp.pack(fill="x", padx=10, pady=4)

        # Ambil data untuk dropdown
        def get_nim_list():
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("SELECT nim, nama_mahasiswa FROM tbmahasiswa ORDER BY nim")
                rows = cursor.fetchall(); conn.close()
                return [f"{r[0]} - {r[1]}" for r in rows]
            except: return []

        def get_mk_list():
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("SELECT kode_mk, nama_matakuliah, sks FROM tbmatakuliah ORDER BY kode_mk")
                rows = cursor.fetchall(); conn.close()
                return [f"{r[0]} - {r[1]} ({r[2]} SKS)" for r in rows]
            except: return []

        def get_dosen_list():
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("SELECT nuptk, nama_dosen FROM tbdosen ORDER BY nama_dosen")
                rows = cursor.fetchall(); conn.close()
                return [f"{r[0]} - {r[1]}" for r in rows]
            except: return []

        fields_cfg = [
            ("NIM Mahasiswa",   get_nim_list()),
            ("Mata Kuliah",     get_mk_list()),
            ("Dosen Pengampu",  get_dosen_list()),
            ("Kelas",           ["A","B","C","D"]),
            ("Ruang",           ["R01","R02","R03","R04","R05","R06"]),
            ("Hari",            ["Senin","Selasa","Rabu","Kamis","Jumat","Sabtu"]),
            ("Jam (HH:MM)",     "entry"),
        ]
        entries = {}
        for i, (lbl, vals) in enumerate(fields_cfg):
            r, c = divmod(i, 2)
            tk.Label(inp, text=lbl+":", font=("Arial", 9), bg="white",
                     anchor="w").grid(row=r, column=c*3, sticky="w", padx=(5,2), pady=3)
            if isinstance(vals, list):
                w = ttk.Combobox(inp, values=vals, width=35)
            else:
                w = tk.Entry(inp, width=37, font=("Arial", 9))
            w.grid(row=r, column=c*3+1, padx=(0,15), pady=3, sticky="w")
            entries[lbl] = w

        btn_frame = tk.Frame(inp, bg="white")
        btn_frame.grid(row=4, column=0, columnspan=6, pady=8)

        def bersihkan():
            for w in entries.values():
                if isinstance(w, ttk.Combobox): w.set("")
                else: w.delete(0, tk.END)

        def tampil():
            for row in tree.get_children():
                tree.delete(row)
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT k.id_krs, m.nim, m.nama_mahasiswa,
                           mk.kode_mk, mk.nama_matakuliah, mk.sks,
                           k.kelas, k.ruang, k.hari, k.jam, d.nama_dosen
                    FROM tbkrs k
                    JOIN tbmahasiswa m  ON k.nim=m.nim
                    JOIN tbmatakuliah mk ON k.kode_mk=mk.kode_mk
                    JOIN tbdosen d      ON k.nuptk=d.nuptk
                    ORDER BY m.nim, k.hari
                """)
                for row in cursor.fetchall():
                    tree.insert("", "end", values=row)
                conn.close()
            except mysql.connector.Error as e:
                messagebox.showerror("Error", str(e))

        def simpan():
            nim_val  = entries["NIM Mahasiswa"].get().split(" - ")[0].strip()
            mk_val   = entries["Mata Kuliah"].get().split(" - ")[0].strip()
            dos_val  = entries["Dosen Pengampu"].get().split(" - ")[0].strip()
            kelas    = entries["Kelas"].get()
            ruang    = entries["Ruang"].get()
            hari     = entries["Hari"].get()
            jam      = entries["Jam (HH:MM)"].get().strip()
            if not all([nim_val, mk_val, dos_val, hari, jam]):
                messagebox.showwarning("Peringatan", "Semua field wajib diisi!"); return
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO tbkrs (nim,kode_mk,kelas,ruang,hari,jam,nuptk)
                    VALUES (%s,%s,%s,%s,%s,%s,%s)
                """, (nim_val, mk_val, kelas, ruang, hari, jam, dos_val))
                conn.commit(); conn.close()
                messagebox.showinfo("Sukses", "KRS berhasil disimpan ✓")
                bersihkan(); tampil()
            except mysql.connector.Error as e:
                messagebox.showerror("Error", f"Gagal menyimpan: {e}")

        def hapus():
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("Peringatan", "Pilih data KRS yang akan dihapus!"); return
            id_krs = tree.item(sel[0])["values"][0]
            if not messagebox.askyesno("Konfirmasi", f"Hapus KRS ID-{id_krs}?"): return
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("DELETE FROM tbkrs WHERE id_krs=%s", (id_krs,))
                conn.commit(); conn.close()
                messagebox.showinfo("Sukses", "Data KRS berhasil dihapus ✓"); tampil()
            except mysql.connector.Error as e:
                messagebox.showerror("Error", str(e))

        for bg, fg, txt, cmd in [
            ("#27ae60","white","💾 Simpan", simpan),
            ("#e74c3c","white","🗑 Hapus",  hapus),
            ("#95a5a6","white","🔄 Bersihkan", bersihkan),
            ("#1e2a3a","white","📋 Tampil", tampil)]:
            tk.Button(btn_frame, text=txt, command=cmd, bg=bg, fg=fg,
                font=("Arial", 9, "bold"), width=12, relief="flat",
                cursor="hand2", padx=6, pady=4).pack(side="left", padx=4)

        cols = ["ID","NIM","Nama","Kode MK","Mata Kuliah","SKS","Kelas","Ruang","Hari","Jam","Dosen"]
        tree = self._make_treeview(self.content, cols,
                                   [45,100,150,75,160,45,50,50,65,65,160])
        tampil()

    # ================================================================
    # MODUL 3 - FORM INPUT NILAI
    # ================================================================
    def form_nilai(self):
        self._clear_content()
        self._highlight_tab("Nilai")
        self._page_title("Input Nilai Mahasiswa", "Menu Utama  >  Nilai")

        inp = tk.LabelFrame(self.content, text="Input Nilai",
            font=("Arial", 10, "bold"), bg="white", fg="#1e2a3a", padx=10, pady=8)
        inp.pack(fill="x", padx=10, pady=4)

        def get_krs_list():
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT k.id_krs, m.nim, m.nama_mahasiswa,
                           mk.kode_mk, mk.nama_matakuliah, mk.sks
                    FROM tbkrs k
                    JOIN tbmahasiswa m   ON k.nim=m.nim
                    JOIN tbmatakuliah mk ON k.kode_mk=mk.kode_mk
                    ORDER BY m.nim, mk.kode_mk
                """)
                rows = cursor.fetchall(); conn.close()
                return rows, [f"[{r[0]}] {r[2]} - {r[4]}" for r in rows]
            except: return [], []

        krs_data, krs_labels = get_krs_list()
        krs_map = {lbl: row for lbl, row in zip(krs_labels, krs_data)}

        # Row 0: Pilih KRS
        tk.Label(inp, text="Pilih KRS:", font=("Arial", 9), bg="white"
                 ).grid(row=0, column=0, sticky="w", padx=5, pady=4)
        combo_krs = ttk.Combobox(inp, values=krs_labels, width=45)
        combo_krs.grid(row=0, column=1, padx=5, pady=4, sticky="w")

        # Row 1: Info
        lbl_info = tk.Label(inp, text="", font=("Arial", 9), bg="white", fg="#2980b9")
        lbl_info.grid(row=1, column=0, columnspan=4, sticky="w", padx=5)

        # Row 2: Nilai Angka
        tk.Label(inp, text="Nilai Angka (0-100):", font=("Arial", 9),
                 bg="white").grid(row=2, column=0, sticky="w", padx=5, pady=4)
        entry_nilai = tk.Entry(inp, width=15, font=("Arial", 9))
        entry_nilai.grid(row=2, column=1, sticky="w", padx=5, pady=4)

        # Preview konversi
        lbl_preview = tk.Label(inp, text="", font=("Arial", 9, "bold"),
                                bg="white", fg="#27ae60")
        lbl_preview.grid(row=2, column=2, sticky="w", padx=10)

        def on_krs_select(event=None):
            sel = combo_krs.get()
            if sel in krs_map:
                row = krs_map[sel]
                lbl_info.config(
                    text=f"NIM: {row[1]}  |  Mahasiswa: {row[2]}  |  Kode MK: {row[3]}  |  SKS: {row[5]}"
                )

        def on_nilai_change(event=None):
            try:
                val = float(entry_nilai.get())
                huruf, bobot = konversi_nilai(val)
                lbl_preview.config(
                    text=f"→  {huruf}  (bobot {bobot:.2f})",
                    fg=("#27ae60" if bobot >= 3 else "#e67e22" if bobot >= 2 else "#e74c3c")
                )
            except:
                lbl_preview.config(text="")

        combo_krs.bind("<<ComboboxSelected>>", on_krs_select)
        entry_nilai.bind("<KeyRelease>", on_nilai_change)

        btn_frame = tk.Frame(inp, bg="white")
        btn_frame.grid(row=3, column=0, columnspan=4, pady=8)

        def simpan():
            sel = combo_krs.get()
            if sel not in krs_map:
                messagebox.showwarning("Peringatan", "Pilih data KRS terlebih dahulu!"); return
            id_krs = krs_map[sel][0]
            try:
                val = float(entry_nilai.get())
                if not 0 <= val <= 100:
                    raise ValueError("Nilai harus antara 0 dan 100")
            except ValueError as e:
                messagebox.showwarning("Peringatan", f"Nilai tidak valid: {e}"); return
            ok, msg = simpan_nilai(id_krs, val)
            if ok:
                messagebox.showinfo("Sukses", msg + " ✓")
                entry_nilai.delete(0, tk.END)
                lbl_preview.config(text="")
                tampil()
            else:
                messagebox.showerror("Error", msg)

        def tampil():
            for row in tree.get_children():
                tree.delete(row)
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT m.nim, m.nama_mahasiswa, mk.kode_mk, mk.nama_matakuliah,
                           mk.sks, n.nilai_angka, n.nilai_huruf, n.bobot, n.mutu
                    FROM tbnilai n
                    JOIN tbkrs k        ON n.id_krs=k.id_krs
                    JOIN tbmahasiswa m  ON k.nim=m.nim
                    JOIN tbmatakuliah mk ON k.kode_mk=mk.kode_mk
                    ORDER BY m.nim, mk.kode_mk
                """)
                for row in cursor.fetchall():
                    tree.insert("", "end", values=row)
                conn.close()
            except mysql.connector.Error as e:
                messagebox.showerror("Error", str(e))

        for bg, fg, txt, cmd in [
            ("#27ae60","white","💾 Simpan Nilai", simpan),
            ("#1e2a3a","white","📋 Tampil Semua", tampil)]:
            tk.Button(btn_frame, text=txt, command=cmd, bg=bg, fg=fg,
                font=("Arial", 9, "bold"), width=15, relief="flat",
                cursor="hand2", padx=6, pady=4).pack(side="left", padx=4)

        cols = ["NIM","Nama Mahasiswa","Kode MK","Mata Kuliah","SKS",
                "Nilai Angka","Nilai Huruf","Bobot","Mutu"]
        tree = self._make_treeview(self.content, cols,
                                   [100,160,80,180,45,90,90,70,70])
        tampil()

    # ================================================================
    # MODUL 3 - LAPORAN KRS
    # ================================================================
    def tampil_laporan_krs(self):
        self._clear_content()
        self._highlight_tab("Laporan KRS/KHS")
        self._page_title("Laporan KRS - Kartu Rencana Studi", "Menu Utama  >  Laporan  >  KRS")

        ctrl = tk.Frame(self.content, bg="white")
        ctrl.pack(fill="x", padx=10, pady=6)
        tk.Label(ctrl, text="Masukkan NIM:", font=("Arial", 10), bg="white").pack(side="left")
        entry_nim = tk.Entry(ctrl, width=20, font=("Arial", 10))
        entry_nim.pack(side="left", padx=8)

        def get_nim_options():
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("SELECT nim, nama_mahasiswa FROM tbmahasiswa ORDER BY nim")
                rows = cursor.fetchall(); conn.close()
                return [f"{r[0]} - {r[1]}" for r in rows]
            except: return []

        combo_nim = ttk.Combobox(ctrl, values=get_nim_options(), width=30)
        combo_nim.pack(side="left", padx=4)

        def on_combo(event=None):
            val = combo_nim.get().split(" - ")[0].strip()
            entry_nim.delete(0, tk.END)
            entry_nim.insert(0, val)

        combo_nim.bind("<<ComboboxSelected>>", on_combo)

        # Info panel
        info_frame = tk.LabelFrame(self.content, text="Informasi Mahasiswa",
            font=("Arial", 9, "bold"), bg="white", fg="#1e2a3a", padx=8, pady=6)
        info_frame.pack(fill="x", padx=10, pady=4)
        lbl_info = tk.Label(info_frame, text="—", font=("Arial", 9),
                             bg="white", fg="#2c4a6e")
        lbl_info.pack(anchor="w")

        def cetak_laporan():
            nim = entry_nim.get().strip()
            if not nim:
                messagebox.showwarning("Peringatan", "NIM belum diisi!"); return
            data = laporan_krs(nim)
            if not data:
                messagebox.showinfo("Info", f"Tidak ada data KRS untuk NIM {nim}"); return

            # Update info
            lbl_info.config(
                text=f"NIM: {data[0][0]}   |   Nama: {data[0][1]}   |   Prodi: {data[0][2]}"
            )
            for row in tree.get_children():
                tree.delete(row)
            total_sks = 0
            for i, row in enumerate(data, 1):
                jam_str = str(row[9]) if row[9] else "-"
                tree.insert("", "end", values=(i, row[3], row[4], row[5],
                                                row[6], row[7], row[8], jam_str, row[10]))
                total_sks += row[5]

            # Summary
            for w in summary_frame.winfo_children():
                w.destroy()
            tk.Label(summary_frame, text=f"Total Mata Kuliah: {len(data)}",
                font=("Arial", 10, "bold"), bg="#e8f4fd", fg="#1e2a3a"
            ).pack(side="left", padx=20)
            tk.Label(summary_frame, text=f"Total SKS: {total_sks}",
                font=("Arial", 10, "bold"), bg="#e8f4fd", fg="#2c4a6e"
            ).pack(side="left", padx=20)

        tk.Button(ctrl, text="🔍 Tampilkan KRS", command=cetak_laporan,
            bg="#2980b9", fg="white", font=("Arial", 9, "bold"),
            relief="flat", padx=10, pady=4, cursor="hand2"
        ).pack(side="left", padx=8)

        cols = ["No","Kode MK","Nama Mata Kuliah","SKS","Kelas","Ruang","Hari","Jam","Dosen Pengampu"]
        tree = self._make_treeview(self.content, cols,
                                   [35,75,200,45,50,50,70,65,180])

        summary_frame = tk.Frame(self.content, bg="#e8f4fd", height=35)
        summary_frame.pack(fill="x", padx=10, pady=4)

    # ================================================================
    # MODUL 3 - LAPORAN KHS
    # ================================================================
    def tampil_laporan_khs(self):
        self._clear_content()
        self._highlight_tab("Laporan KRS/KHS")
        self._page_title("Laporan KHS - Kartu Hasil Studi", "Menu Utama  >  Laporan  >  KHS")

        ctrl = tk.Frame(self.content, bg="white")
        ctrl.pack(fill="x", padx=10, pady=6)
        tk.Label(ctrl, text="Masukkan NIM:", font=("Arial", 10), bg="white").pack(side="left")
        entry_nim = tk.Entry(ctrl, width=20, font=("Arial", 10))
        entry_nim.pack(side="left", padx=8)

        def get_nim_options():
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("SELECT nim, nama_mahasiswa FROM tbmahasiswa ORDER BY nim")
                rows = cursor.fetchall(); conn.close()
                return [f"{r[0]} - {r[1]}" for r in rows]
            except: return []

        combo_nim = ttk.Combobox(ctrl, values=get_nim_options(), width=30)
        combo_nim.pack(side="left", padx=4)

        def on_combo(event=None):
            val = combo_nim.get().split(" - ")[0].strip()
            entry_nim.delete(0, tk.END)
            entry_nim.insert(0, val)

        combo_nim.bind("<<ComboboxSelected>>", on_combo)

        # Info panel
        info_frame = tk.LabelFrame(self.content, text="Informasi Mahasiswa",
            font=("Arial", 9, "bold"), bg="white", fg="#1e2a3a", padx=8, pady=6)
        info_frame.pack(fill="x", padx=10, pady=4)
        lbl_info = tk.Label(info_frame, text="—", font=("Arial", 9),
                             bg="white", fg="#2c4a6e")
        lbl_info.pack(anchor="w")

        def cetak_khs():
            nim = entry_nim.get().strip()
            if not nim:
                messagebox.showwarning("Peringatan", "NIM belum diisi!"); return
            data = laporan_khs(nim)
            if not data:
                messagebox.showinfo("Info",
                    f"Tidak ada data KHS untuk NIM {nim}.\n"
                    "Pastikan nilai sudah diinputkan melalui menu Input Nilai."
                ); return

            lbl_info.config(
                text=f"NIM: {data[0][0]}   |   Nama: {data[0][1]}   |   Prodi: {data[0][2]}"
            )
            for row in tree.get_children():
                tree.delete(row)
            for i, row in enumerate(data, 1):
                tree.insert("", "end", values=(
                    i, row[3], row[4], row[5],
                    f"{float(row[6]):.2f}", row[7],
                    f"{float(row[8]):.2f}", f"{float(row[9]):.2f}"
                ))

            total_sks, total_mutu, ip = hitung_ip_semester(data)

            # Summary dengan warna IP
            for w in summary_frame.winfo_children():
                w.destroy()
            ip_color = ("#27ae60" if ip >= 3.5 else "#e67e22" if ip >= 3.0
                        else "#e74c3c" if ip >= 2.0 else "#c0392b")
            ip_label = ("Cumlaude 🏆" if ip >= 3.75 else
                        "Sangat Memuaskan ⭐" if ip >= 3.5 else
                        "Memuaskan ✓" if ip >= 3.0 else
                        "Cukup" if ip >= 2.0 else "Tidak Lulus ✗")

            for txt, color in [
                (f"Total SKS: {total_sks}", "#1e2a3a"),
                (f"Total Mutu: {total_mutu:.2f}", "#2c4a6e"),
                (f"IP Semester: {ip:.2f}  ({ip_label})", ip_color),
            ]:
                tk.Label(summary_frame, text=txt, font=("Arial", 10, "bold"),
                    bg="#eafaf1", fg=color, padx=15, pady=6
                ).pack(side="left", padx=8)

        tk.Button(ctrl, text="🔍 Tampilkan KHS", command=cetak_khs,
            bg="#27ae60", fg="white", font=("Arial", 9, "bold"),
            relief="flat", padx=10, pady=4, cursor="hand2"
        ).pack(side="left", padx=8)

        cols = ["No","Kode MK","Nama Mata Kuliah","SKS",
                "Nilai Angka","Nilai Huruf","Bobot","Mutu"]
        tree = self._make_treeview(self.content, cols, [35,75,200,45,90,90,70,70])

        summary_frame = tk.Frame(self.content, bg="#eafaf1", height=40)
        summary_frame.pack(fill="x", padx=10, pady=4)


# ============================================================
# ENTRY POINT
# ============================================================
if __name__ == "__main__":
    app = AplikasiAkademik()
    app.mainloop()
