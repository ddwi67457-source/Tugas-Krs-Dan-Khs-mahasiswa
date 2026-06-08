"""
cetak_pdf.py - Modul ekspor laporan KRS dan KHS ke file PDF
Modul 3 - Langkah Export PDF menggunakan ReportLab
Jalankan: pip install reportlab
"""
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle,
    Paragraph, Spacer
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
import os
from datetime import date

from db_config import get_connection


# ============================================================
# Konversi Nilai (duplikat dari app.py agar berdiri sendiri)
# ============================================================
def konversi_nilai(nilai):
    nilai = float(nilai)
    if nilai >= 85:  return "A", 4.00
    elif nilai >= 75: return "B", 3.00
    elif nilai >= 65: return "C", 2.00
    elif nilai >= 50: return "D", 1.00
    else:             return "E", 0.00


def hitung_ip(data_khs):
    total_sks, total_mutu = 0, 0.0
    for row in data_khs:
        total_sks  += row[5]
        total_mutu += float(row[9])
    ip = round(total_mutu / total_sks, 2) if total_sks > 0 else 0.0
    return total_sks, round(total_mutu, 2), ip


# ============================================================
# Helper Styles
# ============================================================
def _styles():
    s = getSampleStyleSheet()
    judul   = ParagraphStyle("judul",  parent=s["Heading1"], alignment=TA_CENTER,
                              fontSize=14, spaceAfter=4)
    subj    = ParagraphStyle("subj",   parent=s["Normal"],   alignment=TA_CENTER,
                              fontSize=11, spaceAfter=2)
    normal  = ParagraphStyle("normal", parent=s["Normal"],   fontSize=9)
    bold    = ParagraphStyle("bold",   parent=s["Normal"],   fontSize=9,
                              fontName="Helvetica-Bold")
    return judul, subj, normal, bold


def _header_table():
    """Membuat header surat keterangan resmi universitas."""
    return [
        Paragraph("<b>UNIVERSITAS MUHAMMADIYAH PALU</b>", _styles()[0]),
        Paragraph("Fakultas Teknik — Program Studi Informatika", _styles()[1]),
        Paragraph("Jl. Jabal Nur No. 1 Tondo, Kota Palu, Sulawesi Tengah", _styles()[2]),
    ]


# ============================================================
# Ekspor KRS ke PDF
# ============================================================
def export_krs_pdf(nim: str, output_dir: str = ".") -> str:
    """Menghasilkan file PDF laporan KRS mahasiswa."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT m.nim, m.nama_mahasiswa, m.prodi,
               mk.kode_mk, mk.nama_matakuliah, mk.sks,
               k.kelas, k.ruang, k.hari, k.jam, d.nama_dosen
        FROM tbkrs k
        JOIN tbmahasiswa m   ON k.nim=m.nim
        JOIN tbmatakuliah mk ON k.kode_mk=mk.kode_mk
        JOIN tbdosen d       ON k.nuptk=d.nuptk
        WHERE m.nim=%s ORDER BY k.hari, k.jam
    """, (nim,))
    data = cursor.fetchall()
    conn.close()

    if not data:
        raise ValueError(f"Tidak ada data KRS untuk NIM {nim}")

    fname = os.path.join(output_dir, f"KRS_{nim}.pdf")
    doc   = SimpleDocTemplate(fname, pagesize=A4,
                               leftMargin=2*cm, rightMargin=2*cm,
                               topMargin=2*cm, bottomMargin=2*cm)
    st_j, st_s, st_n, st_b = _styles()
    story = []

    # Header
    story.append(Paragraph("KARTU RENCANA STUDI (KRS)", st_j))
    story.append(Paragraph("Universitas Muhammadiyah Palu", st_s))
    story.append(Spacer(1, 0.3*cm))

    # Info Mahasiswa
    info_data = [
        ["NIM",         ":", data[0][0],   "Nama",  ":", data[0][1]],
        ["Program Studi",":", data[0][2],  "Tanggal",":", str(date.today())],
    ]
    info_tbl = Table(info_data, colWidths=[3*cm, 0.4*cm, 5*cm, 2.5*cm, 0.4*cm, 5*cm])
    info_tbl.setStyle(TableStyle([
        ("FONTSIZE", (0,0), (-1,-1), 9),
        ("BOTTOMPADDING", (0,0), (-1,-1), 3),
    ]))
    story.append(info_tbl)
    story.append(Spacer(1, 0.5*cm))

    # Tabel KRS
    headers = ["No", "Kode MK", "Nama Mata Kuliah", "SKS",
               "Kelas", "Ruang", "Hari", "Jam", "Dosen Pengampu"]
    rows = [headers]
    total_sks = 0
    for i, row in enumerate(data, 1):
        jam_str = str(row[9])[:5] if row[9] else "-"
        rows.append([i, row[3], row[4], row[5], row[6], row[7], row[8], jam_str, row[10]])
        total_sks += row[5]
    rows.append(["", "", "TOTAL SKS", total_sks, "", "", "", "", ""])

    tbl = Table(rows, colWidths=[0.8*cm, 1.8*cm, 5.2*cm, 0.8*cm,
                                  1*cm, 1*cm, 1.5*cm, 1.2*cm, 4*cm])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c4a6e")),
        ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
        ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",   (0,0), (-1,-1), 8),
        ("ALIGN",      (0,0), (-1,-1), "CENTER"),
        ("ALIGN",      (2,1), (2,-1), "LEFT"),
        ("ALIGN",      (8,1), (8,-1), "LEFT"),
        ("ROWBACKGROUNDS", (0,1), (-1,-2), [colors.white, colors.HexColor("#f0f4f8")]),
        ("BACKGROUND", (0,-1), (-1,-1), colors.HexColor("#d6e8f5")),
        ("FONTNAME",   (0,-1), (-1,-1), "Helvetica-Bold"),
        ("GRID",       (0,0), (-1,-1), 0.4, colors.HexColor("#a0b8cc")),
        ("TOPPADDING", (0,0), (-1,-1), 4),
        ("BOTTOMPADDING", (0,0), (-1,-1), 4),
    ]))
    story.append(tbl)

    # TTD
    story.append(Spacer(1, 1.5*cm))
    ttd_data = [
        ["Palu, " + str(date.today()), ""],
        ["Dosen Wali / Pembimbing Akademik", "Mahasiswa"],
        ["", ""],
        ["", ""],
        ["(____________________________)", f"({data[0][1]})"],
    ]
    ttd_tbl = Table(ttd_data, colWidths=[8*cm, 7*cm])
    ttd_tbl.setStyle(TableStyle([
        ("FONTSIZE",  (0,0), (-1,-1), 9),
        ("ALIGN",     (0,0), (-1,-1), "CENTER"),
        ("TOPPADDING",(0,0), (-1,-1), 3),
    ]))
    story.append(ttd_tbl)

    doc.build(story)
    print(f"PDF KRS berhasil disimpan: {fname}")
    return fname


# ============================================================
# Ekspor KHS ke PDF
# ============================================================
def export_khs_pdf(nim: str, output_dir: str = ".") -> str:
    """Menghasilkan file PDF laporan KHS mahasiswa."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT m.nim, m.nama_mahasiswa, m.prodi,
               mk.kode_mk, mk.nama_matakuliah, mk.sks,
               n.nilai_angka, n.nilai_huruf, n.bobot, n.mutu
        FROM tbnilai n
        JOIN tbkrs k        ON n.id_krs=k.id_krs
        JOIN tbmahasiswa m  ON k.nim=m.nim
        JOIN tbmatakuliah mk ON k.kode_mk=mk.kode_mk
        WHERE m.nim=%s ORDER BY mk.kode_mk
    """, (nim,))
    data = cursor.fetchall()
    conn.close()

    if not data:
        raise ValueError(f"Tidak ada data KHS untuk NIM {nim}")

    total_sks, total_mutu, ip = hitung_ip(data)
    ip_label = ("Cumlaude" if ip >= 3.75 else
                "Sangat Memuaskan" if ip >= 3.5 else
                "Memuaskan" if ip >= 3.0 else
                "Cukup" if ip >= 2.0 else "Tidak Lulus")

    fname = os.path.join(output_dir, f"KHS_{nim}.pdf")
    doc   = SimpleDocTemplate(fname, pagesize=A4,
                               leftMargin=2*cm, rightMargin=2*cm,
                               topMargin=2*cm, bottomMargin=2*cm)
    st_j, st_s, st_n, st_b = _styles()
    story = []

    story.append(Paragraph("KARTU HASIL STUDI (KHS)", st_j))
    story.append(Paragraph("Universitas Muhammadiyah Palu", st_s))
    story.append(Spacer(1, 0.3*cm))

    info_data = [
        ["NIM",         ":", data[0][0],   "Nama",  ":", data[0][1]],
        ["Program Studi",":", data[0][2],  "Tanggal",":", str(date.today())],
    ]
    info_tbl = Table(info_data, colWidths=[3*cm, 0.4*cm, 5*cm, 2.5*cm, 0.4*cm, 5*cm])
    info_tbl.setStyle(TableStyle([
        ("FONTSIZE", (0,0), (-1,-1), 9),
        ("BOTTOMPADDING", (0,0), (-1,-1), 3),
    ]))
    story.append(info_tbl)
    story.append(Spacer(1, 0.5*cm))

    headers = ["No","Kode MK","Nama Mata Kuliah","SKS",
               "Nilai Angka","Nilai Huruf","Bobot","Mutu"]
    rows = [headers]
    for i, row in enumerate(data, 1):
        rows.append([i, row[3], row[4], row[5],
                     f"{float(row[6]):.2f}", row[7],
                     f"{float(row[8]):.2f}", f"{float(row[9]):.2f}"])

    # Baris total
    rows.append(["","","TOTAL","","","",f"{total_sks} SKS",f"{total_mutu:.2f}"])
    rows.append(["","","","","","",
                 Paragraph("<b>IP SEMESTER</b>", st_b),
                 Paragraph(f"<b>{ip:.2f}</b>", st_b)])

    tbl = Table(rows, colWidths=[0.7*cm, 1.8*cm, 5.5*cm, 0.8*cm,
                                  2*cm, 1.8*cm, 1.8*cm, 1.8*cm])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2c4a6e")),
        ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
        ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",   (0,0), (-1,-1), 8),
        ("ALIGN",      (0,0), (-1,-1), "CENTER"),
        ("ALIGN",      (2,1), (2,-2), "LEFT"),
        ("ROWBACKGROUNDS", (0,1), (-1,-3), [colors.white, colors.HexColor("#f0f4f8")]),
        ("BACKGROUND", (0,-2), (-1,-1), colors.HexColor("#d6e8f5")),
        ("FONTNAME",   (0,-2), (-1,-1), "Helvetica-Bold"),
        ("GRID",       (0,0), (-1,-1), 0.4, colors.HexColor("#a0b8cc")),
        ("TOPPADDING", (0,0), (-1,-1), 4),
        ("BOTTOMPADDING", (0,0), (-1,-1), 4),
    ]))
    story.append(tbl)

    # Keterangan IP
    story.append(Spacer(1, 0.3*cm))
    ip_tbl = Table([[f"Predikat Kelulusan: {ip_label}"]],
                    colWidths=[16*cm])
    ip_tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,-1), colors.HexColor("#eafaf1")),
        ("FONTNAME",      (0,0), (-1,-1), "Helvetica-Bold"),
        ("FONTSIZE",      (0,0), (-1,-1), 10),
        ("ALIGN",         (0,0), (-1,-1), "CENTER"),
        ("TOPPADDING",    (0,0), (-1,-1), 6),
        ("BOTTOMPADDING", (0,0), (-1,-1), 6),
        ("BOX",           (0,0), (-1,-1), 1, colors.HexColor("#27ae60")),
    ]))
    story.append(ip_tbl)

    # TTD
    story.append(Spacer(1, 1.2*cm))
    ttd_data = [
        ["Palu, " + str(date.today()), ""],
        ["Dosen Wali / Pembimbing Akademik", "Mahasiswa"],
        ["", ""],
        ["", ""],
        ["(____________________________)", f"({data[0][1]})"],
    ]
    ttd_tbl = Table(ttd_data, colWidths=[8*cm, 7*cm])
    ttd_tbl.setStyle(TableStyle([
        ("FONTSIZE", (0,0), (-1,-1), 9),
        ("ALIGN",    (0,0), (-1,-1), "CENTER"),
        ("TOPPADDING",(0,0), (-1,-1), 3),
    ]))
    story.append(ttd_tbl)

    doc.build(story)
    print(f"PDF KHS berhasil disimpan: {fname}")
    return fname


# ============================================================
# CLI untuk pengujian
# ============================================================
if __name__ == "__main__":
    import sys
    nim = sys.argv[1] if len(sys.argv) > 1 else "2210101001"
    print(f"Mengekspor laporan untuk NIM: {nim}")
    try:
        export_krs_pdf(nim)
        export_khs_pdf(nim)
    except ValueError as e:
        print(f"Error: {e}")
    except Exception as e:
        print(f"Gagal mengekspor: {e}")
