#!/usr/bin/env python
"""Build the Toko Kerabat QA report from the supplied DOCX template and test evidence."""

from __future__ import annotations

import json
import tempfile
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT.parent / "Template_Laporan_Dokumentasi_Aplikasi_Laravel_REV.docx"
OUTPUT = ROOT / "reports" / "Laporan_QA_Toko_Kerabat.docx"
PHPUNIT_JUNIT = ROOT / "results" / "phpunit-junit.xml"
PLAYWRIGHT_JSON = ROOT / "results" / "test-results.json"
PLAYWRIGHT_EVIDENCE = ROOT / "results" / "evidence.jsonl"
PLAYWRIGHT_LOGS = ROOT / "results" / "logs.jsonl"
SCREENSHOTS_DIR = ROOT / "screenshots"
BUG_REGISTRY = ROOT / "bugs" / "bugs.json"

FONT = "Arial"
NAVY = "17365D"
BLUE = "2E75B6"
PALE_BLUE = "D9EAF7"
GREY = "5B6573"
WHITE = "FFFFFF"
BLACK = "222222"
TODAY = date(2026, 12, 8)

FEATURES = [
    {
        "id": "F01", "name": "Katalog dan filter menu", "route": "/", "actors": "Guest, customer",
        "goal": "Menampilkan menu yang tersedia dan membantu pengunjung menyaring kategori.",
        "flow": "Buka storefront → lihat kartu atau empty state → pilih kategori → daftar mengikuti kategori.",
        "result": "Browser TC001–TC002 PASS; PHPUnit storefront PASS.",
        "screenshots": ["TC002_PUBLIC_FILTER_MENU_STEP01_PASS.png"],
    },
    {
        "id": "F02", "name": "Reservasi meja", "route": "/reservasi; /ruang-kerja/reservasi", "actors": "Guest, customer, operator, admin",
        "goal": "Mengajukan reservasi dan mengelola status reservasi.",
        "flow": "Isi identitas, tanggal, waktu, jumlah orang → server memvalidasi → simpan status menunggu → petugas memperbarui status.",
        "result": "Form browser TC003 PASS untuk pemeriksaan field/batas; submit tidak dilakukan. PHPUnit validasi dan penyimpanan PASS.",
        "screenshots": ["TC003_PUBLIC_RESERVASI_STEP01_PASS.png"],
    },
    {
        "id": "F03", "name": "Pesanan dan keranjang", "route": "/pesanan; /akun/pesanan", "actors": "Guest, customer",
        "goal": "Menyusun pesanan makanan dan menyimpan detail pesanan menggunakan harga dari server.",
        "flow": "Pilih menu → atur jumlah → tinjau keranjang → checkout mengirim pesanan → server memvalidasi menu dan menyimpan transaksi.",
        "result": "Browser TC004 PASS untuk interaksi keranjang; checkout tidak dikirim. PHPUnit pesanan valid/tidak valid PASS. APP-BUG-01 telah diverifikasi setelah perbaikan.",
        "screenshots": ["TC004_PUBLIC_TAS_PESANAN_STEP01_PASS.png"],
    },
    {
        "id": "F04", "name": "Autentikasi dan registrasi", "route": "/masuk; /daftar; /keluar", "actors": "Guest, customer, operator, owner, admin",
        "goal": "Membuat sesi pengguna dan akun customer serta mengakhiri sesi.",
        "flow": "Buka login/registrasi → isi data → server validasi kredensial → arahkan sesuai role → logout mengakhiri sesi.",
        "result": "Browser TC005–TC006 PASS untuk struktur form; submit login/registrasi belum diuji di browser. PHPUnit proses akun dan akses PASS.",
        "screenshots": ["TC005_PUBLIC_LOGIN_STEP01_PASS.png", "TC006_PUBLIC_REGISTRASI_CUSTOMER_STEP01_PASS.png"],
    },
    {
        "id": "F05", "name": "Pemulihan dan reset password", "route": "/lupa-kata-sandi; /reset-kata-sandi", "actors": "Customer, operator, owner, admin",
        "goal": "Memproses permintaan pemulihan dengan tinjauan admin dan reset melalui token.",
        "flow": "Kirim permintaan → admin meninjau → bila disetujui jalur reset/token digunakan → pengguna menetapkan password baru.",
        "result": "Browser TC007 PASS untuk halaman/form; alur approval dan pengiriman email tidak dijalankan di browser. PHPUnit recovery/reset PASS.",
        "screenshots": ["TC007_PUBLIC_PEMULIHAN_PASSWORD_STEP01_PASS.png"],
    },
    {
        "id": "F06", "name": "Riwayat pesanan customer", "route": "/akun/pesanan", "actors": "Customer",
        "goal": "Menampilkan pesanan milik customer yang sedang masuk.",
        "flow": "Customer login → buka riwayat → aplikasi membatasi hasil ke akun customer terkait.",
        "result": "PHPUnit menguji pembatasan riwayat ke customer terkait; browser belum diuji.", "screenshots": [],
    },
    {
        "id": "F07", "name": "Dashboard ruang kerja", "route": "/ruang-kerja", "actors": "Operator, owner, admin",
        "goal": "Menyediakan halaman awal operasional sesuai role.",
        "flow": "Guest diarahkan ke login → pengguna berhak masuk → dashboard dan navigasi disesuaikan dengan role.",
        "result": "TC008 PASS untuk redirect guest. Pengujian dashboard terautentikasi terblokir karena akun QA tidak tersedia.",
        "screenshots": ["TC008_PUBLIC_AKSES_RUANG_KERJA_STEP01_PASS.png"],
    },
    {
        "id": "F08", "name": "Pengelolaan reservasi", "route": "/ruang-kerja/reservasi", "actors": "Operator, admin",
        "goal": "Meninjau reservasi dan memperbarui status atau menghapus catatan sesuai izin.",
        "flow": "Petugas membuka daftar → memilih reservasi → melakukan aksi yang tersedia → aplikasi menyimpan perubahan.",
        "result": "Diwakili test PHPUnit pengelolaan status/aksi; browser belum diuji.", "screenshots": [],
    },
    {
        "id": "F09", "name": "Pengelolaan pesanan, struk, dan arsip", "route": "/ruang-kerja/pesanan", "actors": "Operator, admin",
        "goal": "Memproses pesanan, menampilkan struk/arsip, dan membatasi ekspor sesuai role.",
        "flow": "Petugas membuka daftar aktif → memproses status → melihat struk atau arsip → admin dapat mengekspor sesuai izin.",
        "result": "Diwakili test PHPUnit status, struk, arsip, dan CSV; browser belum diuji.", "screenshots": [],
    },
    {
        "id": "F10", "name": "Manajemen menu", "route": "/ruang-kerja/menu", "actors": "Operator, admin",
        "goal": "Menambah, mengubah, menghapus, dan mengatur ketersediaan menu.",
        "flow": "Petugas membuka katalog → mengisi atau memilih menu → aplikasi memvalidasi → data katalog diperbarui.",
        "result": "Diwakili test PHPUnit CRUD dan pembatasan owner; browser belum diuji.", "screenshots": [],
    },
    {
        "id": "F11", "name": "Inventori dan mutasi stok", "route": "/ruang-kerja/bahan-baku; /ruang-kerja/mutasi-stok", "actors": "Owner (baca), admin (baca/tulis)",
        "goal": "Memantau bahan baku dan merekam masuk/keluar stok.",
        "flow": "Pengguna berhak membuka inventori → admin memilih bahan dan jenis mutasi → sistem menghitung saldo sebelum/sesudah.",
        "result": "Diwakili test PHPUnit saldo dan izin role; browser belum diuji.", "screenshots": [],
    },
    {
        "id": "F12", "name": "Akun, role, dan kepegawaian", "route": "/ruang-kerja/akun", "actors": "Admin",
        "goal": "Mengelola akun, role, status kerja, dan permintaan pemulihan.",
        "flow": "Admin mencari akun → melakukan perubahan yang diizinkan → sistem menjaga aturan akun admin dan menyimpan riwayat.",
        "result": "Diwakili test PHPUnit akses dan aturan akun. TC009 untuk customer diblokir karena akun QA tidak tersedia; browser belum memverifikasi panel admin.", "screenshots": [],
    },
    {
        "id": "F13", "name": "Absensi, rekap, dan sanksi", "route": "/ruang-kerja/absensi", "actors": "Admin; pegawai melihat data sendiri",
        "goal": "Mencatat kehadiran, meninjau rekap, dan mengelola tindakan disiplin.",
        "flow": "Admin memilih pegawai/tanggal → menyimpan status absensi → sistem membatasi data pegawai dan menyajikan rekap.",
        "result": "Diwakili test PHPUnit validasi tanggal, role, rekap, dan pengiriman peringatan; browser/email nyata belum diuji.", "screenshots": [],
    },
    {
        "id": "F14", "name": "Laporan keuangan", "route": "/ruang-kerja/laporan; /ruang-kerja/laporan/debit-kredit", "actors": "Owner, admin",
        "goal": "Meringkas penjualan, pengeluaran, saldo, dan ekspor periode.",
        "flow": "Pilih periode → server agregasi transaksi → tampilkan ringkasan → admin dapat merekam pengeluaran/ekspor sesuai izin.",
        "result": "Diwakili test PHPUnit periode, validasi, role, dan CSV; browser belum diuji.", "screenshots": [],
    },
    {
        "id": "F15", "name": "Pengumuman suara", "route": "/ruang-kerja/pengumuman-suara; /pengumuman-suara/aktif", "actors": "Operator, admin; pengunjung menerima pengumuman",
        "goal": "Mengelola rekaman pengumuman dan menyajikan audio yang aktif.",
        "flow": "Petugas merekam/mengunggah → sistem menyimpan dan mengatur state → client publik mengambil audio/state aktif.",
        "result": "Diwakili test PHPUnit upload, akses, dan lifecycle; microphone/audio nyata belum diuji.", "screenshots": [],
    },
    {
        "id": "F16", "name": "Profil dan password akun", "route": "/profil", "actors": "Customer, operator, owner, admin",
        "goal": "Memperbarui profil, foto, data customer terkait, dan password.",
        "flow": "Pengguna login → membuka profil → memperbarui data yang diizinkan → aplikasi memvalidasi dan menyimpan.",
        "result": "Diwakili test PHPUnit profil/foto/password; browser belum diuji.", "screenshots": [],
    },
]

INDONESIAN_MONTHS = (
    "Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus",
    "September", "Oktober", "November", "Desember",
)


def format_date_id(value: date) -> str:
    return f"{value.day} {INDONESIAN_MONTHS[value.month - 1]} {value.year}"


def apply_font(run, size: int = 12, bold: bool = False, color: str = BLACK) -> None:
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor.from_string(color)
    r_pr = run._element.get_or_add_rPr()
    fonts = r_pr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        r_pr.append(fonts)
    for key in ("ascii", "hAnsi", "cs", "eastAsia"):
        fonts.set(qn(f"w:{key}"), FONT)


def set_cell_shading(cell, fill: str) -> None:
    properties = cell._tc.get_or_add_tcPr()
    shading = properties.find(qn("w:shd"))
    if shading is None:
        shading = OxmlElement("w:shd")
        properties.append(shading)
    shading.set(qn("w:fill"), fill)
    shading.set(qn("w:val"), "clear")


def repeat_table_header(row) -> None:
    properties = row._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    properties.append(header)


def add_page_field(paragraph, instruction: str, cached: str = "1") -> None:
    run = paragraph.add_run()
    apply_font(run, 9, color=GREY)
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    code = OxmlElement("w:instrText")
    code.set(qn("xml:space"), "preserve")
    code.text = instruction
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    result = OxmlElement("w:t")
    result.text = cached
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for element in (begin, code, separate, result, end):
        run._element.append(element)


def add_toc_field(paragraph, instruction: str, placeholder: str) -> None:
    run = paragraph.add_run()
    apply_font(run, 11, color=GREY)
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    code = OxmlElement("w:instrText")
    code.set(qn("xml:space"), "preserve")
    code.text = instruction
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    result = OxmlElement("w:t")
    result.text = placeholder
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for element in (begin, code, separate, result, end):
        run._element.append(element)


def set_update_fields(document) -> None:
    settings = document.settings._element
    update = settings.find(qn("w:updateFields"))
    if update is None:
        update = OxmlElement("w:updateFields")
        settings.append(update)
    update.set(qn("w:val"), "true")


def clear_template_content(document) -> None:
    body = document._element.body
    section_properties = body.sectPr
    for child in list(body):
        if child is not section_properties:
            body.remove(child)


def configure_document(document) -> None:
    clear_template_content(document)
    for section in document.sections:
        section.page_width = Cm(21)
        section.page_height = Cm(29.7)
        section.top_margin = Cm(2.4)
        section.bottom_margin = Cm(2.4)
        section.left_margin = Cm(2.6)
        section.right_margin = Cm(2.4)
        section.different_first_page_header_footer = True

        header = section.header.paragraphs[0]
        header.clear()
        header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        header.paragraph_format.space_after = Pt(4)
        apply_font(header.add_run("TOKO KERABAT  |  LAPORAN DOKUMENTASI APLIKASI"), 8, True, NAVY)

        footer = section.footer.paragraphs[0]
        footer.clear()
        footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
        footer.add_run("Toko Kerabat  •  Halaman ")
        add_page_field(footer, "PAGE")
        footer.add_run(" dari ")
        add_page_field(footer, "NUMPAGES")
        for run in footer.runs:
            apply_font(run, 9, color=GREY)

        for part in (section.first_page_header, section.first_page_footer):
            for paragraph in part.paragraphs:
                paragraph.clear()

    for name in ("Normal", "Body Text", "List Paragraph"):
        style = document.styles[name]
        style.font.name = FONT
        style.font.size = Pt(11)
        style.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        style.paragraph_format.line_spacing = 1.15
        if name == "Normal":
            style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    for name, size, color in (
        ("Heading 1", 16, NAVY),
        ("Heading 2", 13, BLUE),
        ("Heading 3", 12, BLACK),
    ):
        style = document.styles[name]
        style.font.name = FONT
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(color)
        style.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        style.paragraph_format.keep_with_next = True

    caption_style = document.styles["Caption"]
    caption_style.font.name = FONT
    caption_style.font.size = Pt(9)
    caption_style.font.color.rgb = RGBColor.from_string(NAVY)
    caption_style.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    set_update_fields(document)


def add_paragraph(document, text: str, *, align=WD_ALIGN_PARAGRAPH.JUSTIFY, size: int = 11, italic=False):
    paragraph = document.add_paragraph()
    paragraph.alignment = align
    paragraph.paragraph_format.space_after = Pt(6)
    paragraph.paragraph_format.line_spacing = 1.15
    if text:
        run = paragraph.add_run(text)
        apply_font(run, size=size, color=BLACK)
        run.italic = italic
    return paragraph


def add_heading(document, text: str, level: int = 1):
    paragraph = document.add_paragraph(style=f"Heading {level}")
    paragraph.paragraph_format.space_before = Pt(12 if level == 1 else 8)
    paragraph.paragraph_format.space_after = Pt(5)
    paragraph.add_run(text)
    for run in paragraph.runs:
        apply_font(run, size={1: 16, 2: 13, 3: 12}[level], bold=True, color={1: NAVY, 2: BLUE, 3: BLACK}[level])
    return paragraph


def add_caption(document, kind: str, number: int, title: str):
    paragraph = document.add_paragraph(style="Caption")
    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
    paragraph.paragraph_format.keep_with_next = True
    run = paragraph.add_run(f"{kind} ")
    apply_font(run, 9, True, NAVY)
    field_run = paragraph.add_run()
    apply_font(field_run, 9, True, NAVY)
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    code = OxmlElement("w:instrText")
    code.set(qn("xml:space"), "preserve")
    code.text = f" SEQ {kind} \\* ARABIC "
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    result = OxmlElement("w:t")
    result.text = str(number)
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for element in (begin, code, separate, result, end):
        field_run._element.append(element)
    title_run = paragraph.add_run(f". {title}")
    apply_font(title_run, 9, True, NAVY)
    return paragraph


def add_table(document, headers, rows, caption: str, number: int):
    add_caption(document, "Tabel", number, caption)
    table = document.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    repeat_table_header(table.rows[0])

    for index, value in enumerate(headers):
        cell = table.rows[0].cells[index]
        cell.text = ""
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        set_cell_shading(cell, NAVY)
        paragraph = cell.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_after = Pt(2)
        run = paragraph.add_run(str(value))
        apply_font(run, 9, True, WHITE)

    for row in rows:
        cells = table.add_row().cells
        for index, value in enumerate(row):
            cells[index].text = ""
            cells[index].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            paragraph = cells[index].paragraphs[0]
            paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
            paragraph.paragraph_format.space_after = Pt(1)
            paragraph.paragraph_format.line_spacing = 1.0
            run = paragraph.add_run(str(value))
            apply_font(run, 9, color=BLACK)

    spacer = document.add_paragraph()
    spacer.paragraph_format.space_after = Pt(2)
    return table


def add_page_break(document) -> None:
    document.add_page_break()


def create_flow_diagram(path: Path) -> None:
    from PIL import Image, ImageDraw, ImageFont

    image = Image.new("RGB", (1600, 480), "white")
    draw = ImageDraw.Draw(image)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\times.ttf", 28)
        title_font = ImageFont.truetype(r"C:\Windows\Fonts\timesbd.ttf", 34)
    except OSError:
        font = ImageFont.load_default()
        title_font = font

    draw.text((50, 25), "Alur ringkas berdasarkan route dan kontrol akses", fill=f"#{NAVY}", font=title_font)
    labels = [
        "Pengunjung\nStorefront dan menu",
        "Reservasi /\npesanan guest",
        "Operator / Admin\nOperasional",
        "Owner / Admin\nStok dan laporan",
    ]
    x_positions = [45, 445, 845, 1245]
    for index, (x, label) in enumerate(zip(x_positions, labels)):
        box = (x, 150, x + 290, 330)
        draw.rounded_rectangle(box, radius=18, fill=f"#{PALE_BLUE}", outline=f"#{NAVY}", width=4)
        bounds = draw.multiline_textbbox((0, 0), label, font=font, spacing=8, align="center")
        width = bounds[2] - bounds[0]
        height = bounds[3] - bounds[1]
        draw.multiline_text(
            (x + (290 - width) / 2, 150 + (180 - height) / 2),
            label,
            fill=f"#{BLACK}",
            font=font,
            spacing=8,
            align="center",
        )
        if index < len(x_positions) - 1:
            draw.line((x + 300, 240, x_positions[index + 1] - 18, 240), fill=f"#{BLUE}", width=5)
            draw.polygon(
                [(x_positions[index + 1] - 18, 228), (x_positions[index + 1] - 18, 252), (x_positions[index + 1] - 2, 240)],
                fill=f"#{BLUE}",
            )
    image.save(path, format="PNG")


def create_use_case_diagram(path: Path) -> None:
    from PIL import Image, ImageDraw, ImageFont

    image = Image.new("RGB", (1600, 940), "white")
    draw = ImageDraw.Draw(image)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 22)
        title_font = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 32)
    except OSError:
        font = ImageFont.load_default()
        title_font = font

    draw.text((50, 25), "Use Case Diagram — Toko Kerabat", fill=f"#{NAVY}", font=title_font)
    boundary = (380, 90, 1220, 890)
    draw.rounded_rectangle(boundary, radius=18, outline=f"#{NAVY}", width=4)
    draw.text((660, 105), "Sistem Toko Kerabat", fill=f"#{NAVY}", font=font)

    def actor(x: int, y: int, label: str) -> None:
        draw.ellipse((x - 18, y, x + 18, y + 36), outline=f"#{BLACK}", width=3)
        draw.line((x, y + 36, x, y + 105), fill=f"#{BLACK}", width=3)
        draw.line((x - 34, y + 62, x + 34, y + 62), fill=f"#{BLACK}", width=3)
        draw.line((x, y + 105, x - 30, y + 150), fill=f"#{BLACK}", width=3)
        draw.line((x, y + 105, x + 30, y + 150), fill=f"#{BLACK}", width=3)
        draw.multiline_text((x - 70, y + 158), label, fill=f"#{BLACK}", font=font, align="center")

    actor(185, 310, "Guest")
    actor(185, 640, "Customer")
    actor(1410, 200, "Operator")
    actor(1410, 470, "Owner")
    actor(1410, 700, "Admin")

    use_cases = [
        (600, 185, "Lihat dan filter menu"),
        (600, 295, "Buat reservasi dan pesanan"),
        (600, 405, "Registrasi, login, dan pemulihan"),
        (600, 515, "Lihat riwayat dan profil"),
        (600, 625, "Kelola reservasi dan pesanan"),
        (600, 735, "Kelola menu dan pengumuman suara"),
        (600, 810, "Kelola stok, pegawai, absensi, dan laporan"),
    ]
    centers = []
    for x, y, label in use_cases:
        bounds = (x, y, x + 460, y + 70)
        draw.ellipse(bounds, fill=f"#{PALE_BLUE}", outline=f"#{BLUE}", width=3)
        draw.text((x + 22, y + 21), label, fill=f"#{BLACK}", font=font)
        centers.append((y + 35, x, x + 460))

    for y, left, right in centers[:3]:
        draw.line((219, 385, left, y), fill=f"#{GREY}", width=2)
    for y, left, right in centers[:4]:
        draw.line((219, 715, left, y), fill=f"#{GREY}", width=2)
    for y, left, right in centers[4:6]:
        draw.line((right, y, 1373, 275), fill=f"#{GREY}", width=2)
    for y, left, right in centers[6:7]:
        draw.line((right, y, 1373, 545), fill=f"#{GREY}", width=2)
    for y, left, right in centers[2:7]:
        draw.line((right, y, 1373, 775), fill=f"#{GREY}", width=2)

    image.save(path, format="PNG")


def create_activity_diagram(path: Path) -> None:
    from PIL import Image, ImageDraw, ImageFont

    image = Image.new("RGB", (1400, 1000), "white")
    draw = ImageDraw.Draw(image)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 23)
        title_font = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 32)
    except OSError:
        font = ImageFont.load_default()
        title_font = font

    draw.text((50, 25), "Activity Diagram — Reservasi / Pemesanan", fill=f"#{NAVY}", font=title_font)

    def box(bounds: tuple[int, int, int, int], label: str, rounded: bool = True) -> None:
        if rounded:
            draw.rounded_rectangle(bounds, radius=18, fill=f"#{PALE_BLUE}", outline=f"#{NAVY}", width=3)
        else:
            draw.rectangle(bounds, fill=f"#{PALE_BLUE}", outline=f"#{NAVY}", width=3)
        lines = label.split("\n")
        line_heights = [draw.textbbox((0, 0), line, font=font)[3] for line in lines]
        text_height = sum(line_heights) + 4 * (len(lines) - 1)
        y = bounds[1] + ((bounds[3] - bounds[1]) - text_height) / 2
        for line, height in zip(lines, line_heights):
            text_width = draw.textbbox((0, 0), line, font=font)[2]
            draw.text((bounds[0] + ((bounds[2] - bounds[0]) - text_width) / 2, y), line, fill=f"#{BLACK}", font=font)
            y += height + 4

    def arrow(start: tuple[int, int], end: tuple[int, int]) -> None:
        draw.line((*start, *end), fill=f"#{BLUE}", width=4)
        draw.polygon([(end[0] - 10, end[1] - 10), (end[0] + 10, end[1] - 10), end], fill=f"#{BLUE}")

    draw.ellipse((590, 80, 810, 135), fill=f"#{PALE_BLUE}", outline=f"#{NAVY}", width=3)
    draw.text((630, 97), "Mulai", fill=f"#{BLACK}", font=font)
    box((430, 190, 970, 290), "Pengunjung mengisi data reservasi / memilih menu")
    box((500, 350, 900, 450), "Sistem memvalidasi input dan ketersediaan")
    diamond = [(700, 500), (880, 585), (700, 670), (520, 585)]
    draw.polygon(diamond, fill=f"#{PALE_BLUE}", outline=f"#{NAVY}")
    draw.text((640, 565), "Input valid?", fill=f"#{BLACK}", font=font)
    box((60, 530, 380, 650), "Tampilkan pesan kesalahan\ndan minta koreksi", rounded=False)
    box((900, 530, 1320, 650), "Simpan reservasi / pesanan\ndengan aturan server", rounded=False)
    box((900, 730, 1320, 830), "Tampilkan konfirmasi hasil")
    draw.ellipse((1010, 900, 1210, 955), fill=f"#{PALE_BLUE}", outline=f"#{NAVY}", width=3)
    draw.text((1070, 917), "Selesai", fill=f"#{BLACK}", font=font)

    arrow((700, 135), (700, 190))
    arrow((700, 290), (700, 350))
    arrow((700, 450), (700, 500))
    arrow((520, 585), (380, 585))
    draw.text((405, 548), "Tidak", fill=f"#{GREY}", font=font)
    arrow((880, 585), (900, 585))
    draw.text((885, 548), "Ya", fill=f"#{GREY}", font=font)
    arrow((1110, 650), (1110, 730))
    arrow((1110, 830), (1110, 900))
    image.save(path, format="PNG")


def create_erd_diagram(path: Path) -> None:
    from PIL import Image, ImageDraw, ImageFont

    image = Image.new("RGB", (1850, 1050), "white")
    draw = ImageDraw.Draw(image)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 19)
        title_font = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 32)
        entity_font = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 21)
    except OSError:
        font = ImageFont.load_default()
        title_font = font
        entity_font = font

    draw.text((40, 20), "ERD Ringkas — Relasi Data Inti", fill=f"#{NAVY}", font=title_font)
    entities = {
        "users": (60, 150, ["id (PK)", "role", "email"]),
        "customers": (390, 100, ["id (PK)", "user_id (FK, nullable)", "nama / telepon"]),
        "reservasis": (760, 90, ["id (PK)", "customer_id (FK)", "tanggal / status"]),
        "pesanans": (760, 360, ["id (PK)", "customer_id (FK)", "reservasi_id (FK)", "total / status"]),
        "detail_pesanans": (1130, 360, ["id (PK)", "pesanan_id (FK)", "menu_id (FK)", "jumlah / subtotal"]),
        "menus": (1130, 90, ["id (PK)", "owner_id (FK)", "nama / harga"]),
        "owners": (1500, 90, ["id (PK)", "nama"]),
        "inventory_items": (60, 650, ["id (PK)", "name", "quantity"]),
        "stock_movements": (390, 650, ["id (PK)", "inventory_item_id (FK)", "user_id (FK)", "type / quantity"]),
    }
    width = 280
    heights = {}
    for name, (x, y, fields) in entities.items():
        height = 42 + 31 * len(fields)
        heights[name] = height
    links = [
        ("users", "customers", "0..1 : 1", "right"),
        ("customers", "reservasis", "1 : N", "right"),
        ("customers", "pesanans", "1 : N", "right"),
        ("reservasis", "pesanans", "0..1 : N", "down"),
        ("pesanans", "detail_pesanans", "1 : N", "right"),
        ("menus", "detail_pesanans", "1 : N", "down"),
        ("owners", "menus", "1 : N", "left"),
        ("inventory_items", "stock_movements", "1 : N", "right"),
    ]
    for source, target, cardinality, direction in links:
        sx, sy, _ = entities[source]
        tx, ty, _ = entities[target]
        if direction == "right":
            start = (sx + width, sy + 45)
            end = (tx, ty + 45)
        elif direction == "left":
            start = (sx, sy + 45)
            end = (tx + width, ty + 45)
        else:
            start = (sx + width // 2, sy + heights[source])
            end = (tx + width // 2, ty)
        draw.line((*start, *end), fill=f"#{GREY}", width=3)
        midpoint = ((start[0] + end[0]) // 2, (start[1] + end[1]) // 2)
        draw.text((midpoint[0] - 35, midpoint[1] - 24), cardinality, fill=f"#{BLUE}", font=font)

    for name, (x, y, fields) in entities.items():
        height = heights[name]
        draw.rectangle((x, y, x + width, y + height), fill="white", outline=f"#{NAVY}", width=3)
        draw.rectangle((x, y, x + width, y + 42), fill=f"#{NAVY}")
        draw.text((x + 12, y + 9), name, fill="white", font=entity_font)
        for index, field in enumerate(fields):
            draw.text((x + 12, y + 50 + index * 31), field, fill=f"#{BLACK}", font=font)

    draw.text((60, 910), "FK = foreign key. Diagram ini merangkum relasi pada migration dan tidak menampilkan semua tabel/kolom.", fill=f"#{GREY}", font=font)
    image.save(path, format="PNG")


def read_phpunit_results() -> dict:
    if not PHPUNIT_JUNIT.exists():
        return {"available": False, "status": "NOT RECORDED", "tests": None, "assertions": None}

    root = ET.parse(PHPUNIT_JUNIT).getroot()
    all_suites = list(root.iter("testsuite"))
    test_suites = [
        suite
        for suite in all_suites
        if not any(child.tag.rsplit("}", 1)[-1] == "testsuite" for child in list(suite))
    ]
    aggregate = root if root.tag.rsplit("}", 1)[-1] in {"testsuite", "testsuites"} else None
    has_aggregate_counts = aggregate is not None and any(
        key in aggregate.attrib for key in ("tests", "assertions", "failures", "errors", "skipped")
    )
    if has_aggregate_counts:
        suites_for_counts = [aggregate]
    else:
        suites_for_counts = [
            child
            for child in list(root)
            if child.tag.rsplit("}", 1)[-1] == "testsuite"
            and "tests" in child.attrib
        ] or test_suites
    total = sum(int(suite.attrib.get("tests", 0)) for suite in suites_for_counts)
    failures = sum(int(suite.attrib.get("failures", 0)) for suite in suites_for_counts)
    errors = sum(int(suite.attrib.get("errors", 0)) for suite in suites_for_counts)
    skipped = sum(int(suite.attrib.get("skipped", 0)) for suite in suites_for_counts)
    assertions = sum(int(suite.attrib.get("assertions", 0)) for suite in suites_for_counts)
    by_class = defaultdict(lambda: {"tests": 0, "failures": 0, "errors": 0, "skipped": 0})

    for case in root.iter("testcase"):
        class_name = case.attrib.get("className") or case.attrib.get("classname") or case.attrib.get("class") or "Tidak diketahui"
        row = by_class[class_name.rsplit("\\", 1)[-1]]
        row["tests"] += 1
        row["failures"] += sum(child.tag.rsplit("}", 1)[-1] == "failure" for child in case)
        row["errors"] += sum(child.tag.rsplit("}", 1)[-1] == "error" for child in case)
        row["skipped"] += sum(child.tag.rsplit("}", 1)[-1] in {"skipped", "skip"} for child in case)

    return {
        "available": True,
        "status": "PASS" if failures == 0 and errors == 0 else "FAIL",
        "tests": total,
        "passed": total - failures - errors - skipped,
        "failures": failures,
        "errors": errors,
        "skipped": skipped,
        "assertions": assertions,
        "by_class": dict(sorted(by_class.items())),
    }


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def read_bug_registry() -> dict:
    if not BUG_REGISTRY.exists():
        return {"bugs": []}
    return json.loads(BUG_REGISTRY.read_text(encoding="utf-8"))


def read_playwright_results() -> dict:
    if not PLAYWRIGHT_JSON.exists():
        return {
            "available": False,
            "status": "NOT TESTED",
            "passed": 0,
            "failed": 0,
            "skipped": 0,
            "blocked": 0,
            "screenshots": [],
            "logs": [],
            "evidence": [],
            "console_errors": 0,
            "failed_requests": 0,
        }

    data = json.loads(PLAYWRIGHT_JSON.read_text(encoding="utf-8"))
    stats = data.get("stats", {})
    logs = read_jsonl(PLAYWRIGHT_LOGS)
    evidence = read_jsonl(PLAYWRIGHT_EVIDENCE)
    passed = stats.get("expected", stats.get("passed", 0))
    failed = stats.get("unexpected", stats.get("failed", 0)) + stats.get("flaky", 0)
    skipped = stats.get("skipped", 0)
    blocked = sum(log.get("status") == "BLOCKED" for log in logs)
    screenshots = [
        item
        for item in evidence
        if item.get("result") == "PASS"
        and (SCREENSHOTS_DIR / Path(item.get("file", "")).name).is_file()
    ]
    return {
        "available": True,
        "status": "FAIL" if failed else ("PASS WITH BLOCKED TESTS" if blocked else "PASS"),
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "blocked": blocked,
        "tests": passed + failed + skipped,
        "screenshots": screenshots,
        "logs": logs,
        "evidence": evidence,
        "console_errors": sum(len(log.get("console_errors", [])) for log in logs),
        "failed_requests": sum(len(log.get("failed_requests", [])) for log in logs),
        "started_at": stats.get("startTime"),
        "duration_ms": stats.get("duration"),
    }


def browser_summary(playwright: dict) -> str:
    if not playwright["available"]:
        return "Status: Backend PHPUnit lulus; browser belum diuji"
    return (
        f"Status: browser {playwright['passed']} PASS / {playwright['failed']} FAIL / "
        f"{playwright['blocked']} BLOCKED"
    )


def create_cover(document, playwright: dict) -> None:
    for _ in range(3):
        paragraph = document.add_paragraph()
        paragraph.paragraph_format.space_after = Pt(12)
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_after = Pt(18)
    run = paragraph.add_run("LOGO UNIVERSITAS")
    apply_font(run, 12, True, GREY)
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(38)
    paragraph.paragraph_format.space_after = Pt(14)
    run = paragraph.add_run("TOKO KERABAT")
    apply_font(run, 23, True, NAVY)

    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_after = Pt(10)
    run = paragraph.add_run("LAPORAN DOKUMENTASI APLIKASI")
    apply_font(run, 20, True, BLACK)

    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_after = Pt(22)
    run = paragraph.add_run("Proyek Kelompok Berbasis Laravel")
    apply_font(run, 14, color=BLUE)

    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(24)
    for text in (
        "Studi kasus: Toko Kerabat",
        "Framework: Laravel 13.33.0  |  PHP 8.5.10",
        f"Tanggal baseline: {format_date_id(TODAY)}",
        "Disusun oleh: Kelompok pengembang Toko Kerabat",
        "Nama kelompok dan anggota: belum tercatat pada data proyek",
        "Fakultas Teknologi Informasi  |  Program Studi Teknik Informatika (S1)",
        "Universitas Hasyim Asy’ari Tebuireng Jombang  |  Jombang",
        "Tahun akademik: 2026",
        browser_summary(playwright),
    ):
        run = paragraph.add_run(text + "\n")
        apply_font(run, 11, color=GREY)

    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(32)
    run = paragraph.add_run("Dokumen disusun dari source code dan hasil uji yang tercatat.\nKredensial dan data pribadi tidak disertakan.")
    apply_font(run, 10, color=GREY)
    add_page_break(document)


def create_preliminaries(document, table_count: int, playwright: dict) -> None:
    add_heading(document, "IDENTITAS KELOMPOK", 1)
    add_table(
        document,
        ["Identitas", "Keterangan"],
        [
            ["Nama aplikasi", "Toko Kerabat"],
            ["Studi kasus", "Pemesanan makanan dan pengelolaan operasional usaha kuliner"],
            ["Nama kelompok", "Belum tersedia pada berkas proyek"],
            ["Anggota kelompok", "Belum tersedia pada berkas proyek; perlu diisi oleh kelompok"],
            ["Framework / bahasa", "Laravel Framework 13.33.0 / PHP 8.5.10"],
            ["Database", "MySQL untuk konfigurasi runtime; SQLite in-memory untuk pengujian PHPUnit"],
            ["Template view", "Blade"],
            ["Route terdaftar", "71 route aplikasi (Artisan route:list)"],
            [
                "Browser target",
                f"Chromium desktop; {playwright['passed']} PASS, {playwright['failed']} FAIL, "
                f"{playwright['blocked']} BLOCKED" if playwright["available"] else "Chromium melalui Playwright; belum dieksekusi",
            ],
            ["Tanggal pemeriksaan", format_date_id(TODAY)],
        ],
        "Identitas kelompok dan aplikasi",
        table_count,
    )
    add_paragraph(
        document,
        "Nama kelompok dan anggota tidak tercatat pada workspace sehingga sengaja ditandai "
        "untuk dilengkapi oleh kelompok. Versi framework, database runtime, dan teknologi "
        "pengujian diambil dari konfigurasi proyek dan bukti run yang tersedia.",
    )
    add_page_break(document)

    add_heading(document, "DAFTAR ISI", 1)
    paragraph = document.add_paragraph()
    add_toc_field(paragraph, 'TOC \\o "1-2" \\h \\z \\u', "Buka di Word/LibreOffice, lalu perbarui field untuk membentuk daftar isi dan nomor halaman.")
    add_page_break(document)

    add_heading(document, "DAFTAR TABEL", 1)
    paragraph = document.add_paragraph()
    add_toc_field(paragraph, 'TOC \\h \\z \\c "Tabel"', "Perbarui field Daftar Tabel di Word/LibreOffice.")
    add_page_break(document)

    add_heading(document, "DAFTAR GAMBAR", 1)
    paragraph = document.add_paragraph()
    add_toc_field(paragraph, 'TOC \\h \\z \\c "Gambar"', "Perbarui field Daftar Gambar di Word/LibreOffice.")
    add_page_break(document)


def create_bab1(document, playwright: dict) -> None:
    add_heading(document, "BAB I. PENDAHULUAN", 1)
    add_heading(document, "1.1 Latar Belakang", 2)
    add_paragraph(
        document,
        "Aplikasi Toko Kerabat menyediakan katalog makanan dan reservasi/pesanan untuk "
        "pengunjung, serta fungsi operasional bagi customer, operator, owner dan admin. "
        "Kombinasi transaksi, otorisasi berbasis role, data pegawai, stok dan laporan "
        "memerlukan pemeriksaan terstruktur. Discovery harus merujuk implementasi aktual "
        "dan tidak menganggap halaman telah diuji hanya karena route terdaftar.",
    )
    add_heading(document, "1.2 Identifikasi Permasalahan", 2)
    for item in (
        "Pengunjung memerlukan satu jalur yang jelas untuk menemukan menu, mengajukan reservasi, dan membuat pesanan.",
        "Petugas memerlukan cara terpusat untuk memproses reservasi/pesanan serta mempertahankan riwayat transaksi.",
        "Pengelolaan stok, kepegawaian, absensi, pengeluaran, dan laporan membutuhkan data serta aturan yang berbeda per fungsi.",
        "Aplikasi memiliki guest, customer, operator, owner, dan admin sehingga akses halaman dan tindakan harus dibatasi per peran.",
        "Input transaksi dan data operasional memerlukan validasi server agar nilai dan perubahan mengikuti aturan aplikasi.",
    ):
        add_paragraph(document, item, align=WD_ALIGN_PARAGRAPH.LEFT)
    add_heading(document, "1.3 Tujuan Pengembangan", 2)
    add_paragraph(
        document,
        "Menyediakan layanan katalog, reservasi dan pemesanan makanan, serta fasilitas "
        "operasional untuk pegawai dan pengelola. Pengembangan juga bertujuan menjaga "
        "pemisahan akses berdasarkan peran dan merekam transaksi serta perubahan data "
        "operasional secara terstruktur.",
    )
    add_heading(document, "1.4 Manfaat Aplikasi", 2)
    add_paragraph(
        document,
        "Pengunjung dapat melihat menu, mengirim reservasi dan membuat pesanan. Customer "
        "dapat melihat riwayat pesanannya; operator mengelola kegiatan layanan; owner dan "
        "admin memantau stok serta laporan sesuai kewenangan. Data terpusat membantu "
        "mengurangi pencatatan manual dan memudahkan penelusuran transaksi.",
    )
    add_heading(document, "1.5 Deskripsi Singkat Studi Kasus", 2)
    add_paragraph(
        document,
        "Toko Kerabat adalah aplikasi web usaha kuliner yang menggabungkan storefront "
        "publik dan ruang kerja internal. Route pembayaran eksternal tidak ditemukan pada "
        "route web yang diperiksa; karena itu laporan menyebut proses sebagai pemesanan, "
        "bukan pembayaran online.",
    )
    add_heading(document, "1.6 Ruang Lingkup dan Metode Dokumentasi", 2)
    add_paragraph(
        document,
        "Dokumentasi mengacu pada route, controller, view, model, migration, test PHP dan "
        "aset bukti yang tersedia. Suite PHPUnit tercatat dijalankan dengan konfigurasi "
        "testing. Browser menjalankan smoke test desktop read-only; "
        "pengujian role berakun, transaksi tulis, layanan email aktual, microphone/audio, "
        "export manual, load, accessibility lintas viewport dan penetration testing belum "
        "dieksekusi.",
    )
    add_heading(document, "1.7 Kriteria Status QA", 2)
    add_paragraph(
        document,
        "Metode mengikuti discovery adaptif, test berbasis requirement dan risiko, serta "
        "pemisahan bukti source code, PHPUnit, dan browser. PASS berarti assertion pada "
        "runner bersangkutan lulus; FAIL berarti hasil aktual tidak sesuai; BLOCKED berarti "
        "prasyarat menghalangi eksekusi; NOT TESTED berarti belum dicoba. Persentase hanya "
        "dihitung bila denominator dan hasil run tersedia.",
    )
    add_heading(document, "1.8 Sistematika", 2)
    add_paragraph(
        document,
        "Bab II memuat analisis dan perancangan; Bab III menjelaskan implementasi; Bab IV "
        "mendokumentasikan fitur; Bab V menyajikan pengujian dan QA; Bab VI berisi "
        "kesimpulan dan saran pengembangan.",
    )


def create_bab2(document, table_count: int, figure_count: int, temporary_dir: Path) -> tuple[int, int]:
    add_page_break(document)
    add_heading(document, "BAB II. ANALISIS DAN PERANCANGAN", 1)
    add_heading(document, "2.1 Gambaran Umum", 2)
    add_paragraph(
        document,
        "Aplikasi memadukan storefront dengan aplikasi operasional. Guest dapat melihat "
        "menu, mengajukan reservasi dan membuat pesanan tanpa route pembayaran yang "
        "teridentifikasi. Akun customer memiliki halaman riwayat; operator, owner dan "
        "admin mendapat akses ruang kerja dengan batasan route per peran.",
    )
    add_heading(document, "2.2 Analisis Kebutuhan Sistem", 2)
    requirements = [
        ["Fungsional", "Melihat/filter menu; membuat reservasi dan pesanan; autentikasi dan riwayat; operasi reservasi/pesanan/menu; inventori; akun/kepegawaian; absensi; laporan; pengumuman suara; profil.", "Ditemukan pada route, controller, view, dan test."],
        ["Keamanan/akses", "Membatasi route dan aksi berdasarkan guest, customer, operator, owner, dan admin.", "Middleware dan test akses; uji browser role masih terbatas."],
        ["Validasi data", "Memeriksa input transaksi, akun, periode laporan, dan data operasional.", "Code-inspected dan diwakili suite PHPUnit."],
        ["Lingkungan runtime", "Laravel 13.33.0 / PHP 8.5.10; koneksi runtime MySQL; PHPUnit memakai SQLite in-memory.", "Diperiksa dari konfigurasi proyek dan run tercatat."],
        ["Kebutuhan perangkat minimum", "Belum ditentukan pada dokumen proyek yang ditemukan.", "Perlu ditetapkan dari target deployment dan kebutuhan pengguna."],
    ]
    add_table(document, ["Kategori", "Kebutuhan yang teridentifikasi", "Sumber/batas bukti"], requirements, "Kebutuhan sistem dari implementasi yang ditinjau", table_count + 1)
    table_count += 1
    add_heading(document, "2.3 Identifikasi Aktor", 2)
    add_table(
        document,
        ["Aktor", "Akses yang ditemukan", "Batas penting"],
        [
            ["Guest", "Storefront, reservasi/order POST, login/registrasi/pemulihan", "Tidak memiliki akses workspace"],
            ["Customer", "Fitur publik, riwayat order, profil", "Route workspace tidak mengizinkan role customer"],
            ["Operator", "Dashboard, reservasi, order, menu, suara; indeks absensi", "Tidak dapat menulis inventory/attendance; export order dibatasi"],
            ["Owner", "Dashboard, laporan, inventory read, attendance view", "Tidak diberi akses menu manajemen atau akun"],
            ["Admin", "Akses workspace dan tindakan administratif", "Aturan bisnis melindungi admin terakhir/akun sendiri"],
        ],
        "Aktor dan hak akses berdasarkan middleware route",
        table_count + 1,
    )
    table_count += 1
    add_heading(document, "2.4 Daftar Fitur", 2)
    feature_rows = [[item["id"], item["name"], item["route"], item["actors"]] for item in FEATURES]
    add_table(document, ["ID", "Fitur", "Route utama", "Aktor"], feature_rows, "Inventaris fitur aplikasi", table_count + 1)
    table_count += 1
    add_heading(document, "2.5 Use Case Diagram", 2)
    use_case_path = temporary_dir / "use-case.png"
    create_use_case_diagram(use_case_path)
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.add_run().add_picture(str(use_case_path), width=Cm(15.7))
    add_caption(document, "Gambar", figure_count + 1, "Use case berdasarkan route dan peran yang ditemukan")
    figure_count += 1
    add_paragraph(document, "Diagram diringkas dari middleware, route, dan modul yang ada. Hubungan use case belum diverifikasi melalui sesi uji seluruh role.", italic=True)

    add_heading(document, "2.6 Activity Diagram", 2)
    activity_path = temporary_dir / "activity.png"
    create_activity_diagram(activity_path)
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.add_run().add_picture(str(activity_path), width=Cm(15.7))
    add_caption(document, "Gambar", figure_count + 1, "Activity diagram ringkas reservasi/pemesanan")
    figure_count += 1
    add_paragraph(document, "Alur validasi dan penyimpanan diringkas dari controller serta test backend; submit transaksi tidak dilakukan pada smoke test browser.", italic=True)

    add_heading(document, "2.7 ERD dan Struktur Database", 2)
    erd_path = temporary_dir / "erd.png"
    create_erd_diagram(erd_path)
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.add_run().add_picture(str(erd_path), width=Cm(15.7))
    add_caption(document, "Gambar", figure_count + 1, "ERD ringkas relasi inti berdasarkan migration")
    figure_count += 1
    add_paragraph(document, "ERD ini merupakan ringkasan relasi inti, bukan seluruh tabel dan kolom. Struktur lain meliputi akun/pemulihan, owner/karyawan, absensi, sanksi, pengeluaran, dan pengumuman suara.", italic=True)

    add_heading(document, "2.8 Teknologi yang Digunakan", 2)
    technologies = [
        ["Backend", "Laravel Framework 13.33.0; PHP 8.5.10"],
        ["Database runtime / test", "MySQL / SQLite in-memory pada PHPUnit"],
        ["View", "Blade"],
        ["Backend test", "PHPUnit 12.5.36; Laravel HTTP/feature tests"],
        ["Browser test", "Playwright 1.48+ dan Chromium desktop; Node.js >=20.6"],
    ]
    add_table(document, ["Bagian", "Teknologi/versi yang teridentifikasi"], technologies, "Teknologi aplikasi dan QA", table_count + 1)
    table_count += 1
    add_heading(document, "2.9 Alur Aplikasi", 2)
    diagram = temporary_dir / "application-flow.png"
    create_flow_diagram(diagram)
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.add_run().add_picture(str(diagram), width=Cm(15.7))
    add_caption(document, "Gambar", figure_count + 1, "Alur ringkas pengguna dan ruang kerja berdasarkan route")
    figure_count += 1
    add_paragraph(
        document,
        "Diagram merangkum route dan batas role yang dibaca dari source. Diagram ini "
        "bukan bukti navigasi visual atau verifikasi transaksi di browser.",
        italic=True,
    )
    return table_count, figure_count


def create_bab3(document, table_count: int) -> int:
    add_page_break(document)
    add_heading(document, "BAB III. IMPLEMENTASI APLIKASI", 1)
    add_heading(document, "3.1 Lingkungan Pengembangan", 2)
    add_paragraph(
        document,
        "Workspace proyek berjalan pada Windows melalui Laragon. Versi yang teridentifikasi "
        "adalah PHP 8.5.10 dan Laravel Framework 13.33.0. Konfigurasi aplikasi memakai "
        "MySQL sebagai koneksi runtime default; test PHPUnit menggunakan SQLite in-memory, "
        "session/cache array, dan mailer array. Browser baseline memakai Chromium desktop "
        "pada viewport 1366x768.",
    )
    add_heading(document, "3.2 Struktur Proyek Laravel", 2)
    structure = [
        ["routes/web.php", "Definisi route web dan middleware role."],
        ["app/Http/Controllers", "Logika request untuk storefront, akun, pesanan, stok, laporan, absensi, dan fitur lain."],
        ["app/Models", "Model Eloquent untuk pengguna, customer, menu, pesanan, inventori, dan data operasional."],
        ["resources/views", "Template antarmuka Blade untuk halaman publik dan ruang kerja."],
        ["database/migrations", "Definisi struktur tabel dan foreign key."],
        ["tests/Feature dan tests/Unit", "Test backend PHPUnit."],
        ["QA/tests, QA/results, QA/screenshots", "Test Playwright, hasil JSON/log, dan screenshot yang tersedia."],
    ]
    add_table(document, ["Lokasi", "Tanggung jawab"], structure, "Struktur proyek yang ditinjau", table_count + 1)
    table_count += 1
    add_heading(document, "3.3 Implementasi Database", 2)
    add_paragraph(
        document,
        "Migration mendefinisikan data akun, customer, owner/karyawan, menu, reservasi, "
        "pesanan dan detailnya, inventori/mutasi stok, pemulihan password, absensi, sanksi, "
        "pengeluaran, serta pengumuman suara. Relasi inti tampak pada ERD Bab II; tabel "
        "lain dan seluruh kolom tetap dapat ditelusuri di `database/migrations`. Database "
        "runtime lokal tidak digunakan oleh baseline PHPUnit.",
    )
    schema = [
        ["Transaksi", "customers, reservasis, pesanans, detail_pesanans", "Customer memiliki reservasi/pesanan; detail menghubungkan pesanan dan menu."],
        ["Akun dan peran", "users, customers, owners, karyawans", "Customer dapat terhubung ke user; akun memiliki role."],
        ["Operasional", "inventory_items, stock_movements, attendance_records, disciplinary_actions, employment_events, expenses", "Mutasi dan catatan terkait pengguna sesuai foreign key pada migration."],
        ["Dukungan aplikasi", "password_recovery_requests, voice_announcements", "Permintaan pemulihan dan state/pengumuman suara."],
    ]
    add_table(document, ["Kelompok data", "Tabel utama", "Relasi/fungsi"], schema, "Ringkasan struktur database dari migration", table_count + 1)
    table_count += 1
    add_heading(document, "3.4 Implementasi Fitur", 2)
    add_paragraph(
        document,
        "Daftar implementasi per fitur, tujuan, aktor, alur penggunaan, hasil baseline, "
        "dan ketersediaan screenshot dirinci pada Bab IV. Keberadaan route atau source "
        "tidak dianggap sebagai bukti bahwa seluruh tampilan sudah dipakai di browser.",
    )
    add_heading(document, "3.5 Penjelasan Alur Kerja Aplikasi", 2)
    add_paragraph(
        document,
        "Pengunjung membuka storefront, melihat menu, lalu dapat mengirim reservasi atau "
        "pesanan. Customer dapat login dan meninjau riwayatnya. Operator menjalankan alur "
        "reservasi/pesanan/menu; owner melihat inventori dan laporan; admin memiliki "
        "tindakan pengelolaan tambahan. Akses langsung seluruh role belum diverifikasi "
        "melalui browser pada baseline ini.",
    )
    add_heading(document, "3.6 Screenshot Hasil Implementasi", 2)
    add_paragraph(
        document,
        "Screenshot browser aktual yang tersedia ditempatkan pada dokumentasi fitur Bab IV "
        "dan bukti QA Bab V. Gambar hanya tersedia untuk halaman publik yang benar-benar "
        "dibuka pada run: storefront/filter, form reservasi, keranjang sisi-klien, "
        "autentikasi/pemulihan, dan redirect guest. Screenshot fitur internal tidak "
        "tersedia pada baseline; tidak dibuat gambar pengganti.",
    )
    add_heading(document, "3.7 Aturan Bisnis yang Ditemukan", 2)
    rules = [
        ["BR-01", "Tanggal reservasi hari ini atau berikutnya (Asia/Jakarta); 1-99 orang.", "StorefrontController validation", "Code-inspected"],
        ["BR-02", "Order memuat 1-20 item, menu tersedia/distinct, quantity 1-50.", "StorefrontController validation + transaksi", "Laravel-tested"],
        ["BR-03", "Password minimal 10 karakter serta mengandung huruf dan angka.", "Auth/reset/profile/user management", "Laravel-tested"],
        ["BR-04", "Email registrasi customer unik; akun aktif wajib untuk login.", "AuthController", "Laravel-tested"],
        ["BR-05", "Recovery customer/operator/owner memerlukan persetujuan admin; admin memakai jalur token tersendiri.", "Password recovery/reset controllers", "Laravel-tested; mail delivery unverified"],
        ["BR-06", "Minimal satu admin aktif dipertahankan; admin tidak mengubah/menghapus diri sendiri.", "UserManagementController", "Laravel-tested"],
        ["BR-07", "Operator dengan riwayat kepegawaian tidak dapat dihapus; perubahan memakai dismiss/rehire.", "UserManagementController", "Laravel-tested"],
        ["BR-08", "Status reservasi/order: menunggu, diproses, selesai, dibatalkan.", "DashboardController/OrderManagementController", "Code-inspected"],
        ["BR-09", "Perubahan status order selesai hanya dapat dilakukan admin.", "OrderManagementController", "Laravel-tested"],
        ["BR-10", "Absensi hanya mencatat operator; tanggal tidak di masa depan; terlambat wajib 0<jam<=24.", "AttendanceController", "Laravel-tested"],
    ]
    add_table(document, ["ID", "Aturan", "Sumber", "Status bukti"], rules, "Aturan bisnis dan sumber implementasi", table_count + 1)
    return table_count + 1


def create_bab4(document, figure_count: int) -> int:
    add_page_break(document)
    add_heading(document, "BAB IV. DOKUMENTASI FITUR", 1)
    add_paragraph(
        document,
        "Dokumentasi berikut mengikuti 16 fitur pada inventaris. Hasil aktual membedakan "
        "yang terlihat di browser, yang diuji melalui PHPUnit, yang hanya diperiksa pada "
        "source, dan yang belum diuji. Screenshot hanya disertakan jika file bukti aktual "
        "tersedia.",
    )
    feature_screenshots = {
        "TC002_PUBLIC_FILTER_MENU_STEP01_PASS.png": "Filter menu kategori — TC002",
        "TC003_PUBLIC_RESERVASI_STEP01_PASS.png": "Formulir reservasi — TC003",
        "TC004_PUBLIC_TAS_PESANAN_STEP01_PASS.png": "Keranjang sisi-klien — TC004",
        "TC005_PUBLIC_LOGIN_STEP01_PASS.png": "Formulir login — TC005",
        "TC006_PUBLIC_REGISTRASI_CUSTOMER_STEP01_PASS.png": "Formulir registrasi — TC006",
        "TC007_PUBLIC_PEMULIHAN_PASSWORD_STEP01_PASS.png": "Formulir pemulihan password — TC007",
        "TC008_PUBLIC_AKSES_RUANG_KERJA_STEP01_PASS.png": "Redirect guest — TC008",
    }
    feature_heading = 0
    for feature in FEATURES:
        feature_heading += 1
        add_heading(document, f"4.{feature_heading} {feature['id']} — {feature['name']}", 2)
        add_paragraph(document, f"Tujuan dan fungsi: {feature['goal']}", align=WD_ALIGN_PARAGRAPH.LEFT)
        add_paragraph(document, f"Cara kerja dan alur penggunaan: {feature['flow']}", align=WD_ALIGN_PARAGRAPH.LEFT)
        add_paragraph(document, f"Aktor: {feature['actors']}. Route utama: {feature['route']}.", align=WD_ALIGN_PARAGRAPH.LEFT)
        add_paragraph(document, f"Hasil baseline: {feature['result']}", align=WD_ALIGN_PARAGRAPH.LEFT)
        existing_images = []
        for filename in feature["screenshots"]:
            image_path = SCREENSHOTS_DIR / filename
            if image_path.is_file():
                existing_images.append((filename, image_path))
        if existing_images:
            for filename, image_path in existing_images:
                paragraph = document.add_paragraph()
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                paragraph.paragraph_format.keep_with_next = True
                paragraph.add_run().add_picture(str(image_path), width=Cm(14.5))
                figure_count += 1
                add_caption(document, "Gambar", figure_count, feature_screenshots.get(filename, feature["name"]))
                add_paragraph(document, f"Bukti aktual: QA/screenshots/{filename}", align=WD_ALIGN_PARAGRAPH.LEFT, size=9)
        else:
            add_paragraph(
                document,
                "Screenshot browser untuk fitur ini tidak tersedia pada baseline. Status dari test backend/source tidak dinyatakan sebagai screenshot UI.",
                align=WD_ALIGN_PARAGRAPH.LEFT,
                size=10,
                italic=True,
            )
    return figure_count


def create_bab5(document, table_count: int, phpunit: dict, playwright: dict, bug_registry: dict) -> int:
    add_page_break(document)
    add_heading(document, "BAB V. PENGUJIAN DAN QUALITY ASSURANCE (QA)", 1)
    add_heading(document, "5.1 Metode Black Box dan White Box", 2)
    add_paragraph(
        document,
        "Mengikuti pembedaan pada GeeksforGeeks [8], Black Box menilai input, output, navigasi, dan tampilan dari sisi pengguna tanpa menjadikan detail kode sebagai expected result utama; White Box meninjau struktur serta logika internal. Prosedur dokumentasi mengikuti skill QA proyek [9]. Pada baseline ini Playwright menjalankan smoke test Chromium desktop, sedangkan inspeksi source dan test Laravel/PHPUnit memeriksa validasi, aturan bisnis, data, dan izin. Kedua metode saling melengkapi.",
    )
    method_rows = [
        ["Black Box", "Playwright/Chromium; assertion pada katalog, filter, form, keranjang, dan redirect.", "Read-only; 9 PASS, 0 FAIL, 2 BLOCKED."],
        ["White Box", "Inspeksi route/controller/middleware/model/migration dan suite PHPUnit feature/unit.", "151 PASS, 967 assertion; coverage instrumentation tidak dijalankan."],
    ]
    add_table(document, ["Metode", "Pelaksanaan", "Hasil/batas"], method_rows, "Penerapan pengujian Black Box dan White Box", table_count + 1)
    table_count += 1

    add_heading(document, "5.2 Ringkasan Hasil dan Persentase QA", 2)
    php_tests = phpunit.get("tests") or 0
    php_passed = phpunit.get("passed") or 0
    php_failed = (phpunit.get("failures") or 0) + (phpunit.get("errors") or 0)
    php_skipped = phpunit.get("skipped") or 0
    browser_total = playwright.get("tests", 0)
    browser_passed = playwright.get("passed", 0)
    browser_failed = playwright.get("failed", 0)
    browser_blocked = playwright.get("blocked", 0)
    php_pass_rate = php_passed / (php_passed + php_failed) * 100 if php_passed + php_failed else None
    php_execution = (php_tests - php_skipped) / php_tests * 100 if php_tests else None
    browser_pass_rate = browser_passed / (browser_passed + browser_failed) * 100 if browser_passed + browser_failed else None
    browser_execution = (browser_passed + browser_failed) / browser_total * 100 if browser_total else None
    browser_blocked_rate = browser_blocked / browser_total * 100 if browser_total else None
    combined_tests = php_tests + browser_total
    combined_execution_count = php_tests - php_skipped + browser_passed + browser_failed
    combined_execution = combined_execution_count / combined_tests * 100 if combined_tests else None
    browser_features = {
        item.get("feature_id") for item in playwright.get("evidence", [])
        if item.get("feature_id") in {feature["id"] for feature in FEATURES}
    }
    screenshot_count = len(playwright.get("screenshots", []))
    metrics = [
        ["PHPUnit status: planned / executed / PASS / FAIL / BLOCKED / NOT TESTED / N/A", f"{php_tests} / {php_tests - php_skipped} / {php_passed} / {php_failed} / 0 / 0 / 0" if phpunit["available"] else "Tidak tercatat"],
        ["PHPUnit cases: total / PASS / FAIL / error / skipped", f"{php_tests} / {php_passed} / {phpunit.get('failures', 0)} / {phpunit.get('errors', 0)} / {php_skipped}" if phpunit["available"] else "Tidak tercatat"],
        ["PHPUnit pass rate", f"{php_passed}/{php_passed + php_failed} = {php_pass_rate:.2f}%" if php_pass_rate is not None else "N/A"],
        ["PHPUnit execution coverage", f"{php_tests - php_skipped}/{php_tests} = {php_execution:.2f}%" if php_execution is not None else "N/A"],
        ["PHPUnit assertions", str(phpunit.get("assertions", "Tidak tercatat"))],
        ["Black Box cases: total / PASS / FAIL / BLOCKED", f"{browser_total} / {browser_passed} / {browser_failed} / {browser_blocked}" if playwright["available"] else "Tidak tercatat"],
        ["Black Box status: planned / executed / PASS / FAIL / BLOCKED / NOT TESTED / N/A", f"{browser_total} / {browser_passed + browser_failed} / {browser_passed} / {browser_failed} / {browser_blocked} / 0 / 0" if playwright["available"] else "Tidak tercatat"],
        ["Black Box pass rate pada kasus yang dieksekusi", f"{browser_passed}/{browser_passed + browser_failed} = {browser_pass_rate:.2f}%" if browser_pass_rate is not None else "N/A"],
        ["Black Box execution coverage", f"{browser_passed + browser_failed}/{browser_total} = {browser_execution:.2f}%" if browser_execution is not None else "N/A"],
        ["Black Box blocked share", f"{browser_blocked}/{browser_total} = {browser_blocked_rate:.2f}%" if browser_blocked_rate is not None else "N/A"],
        ["Feature coverage suite backend", "16/16 = 100% terwakili setidaknya satu test PHPUnit; bukan berarti semua skenario/role/UI lulus."],
        ["Feature coverage browser", f"{len(browser_features)}/16 = {len(browser_features) / 16 * 100:.2f}% berdasarkan Feature ID yang memiliki bukti run browser."],
        ["Requirement annotation browser", "7/9 = 77.78%; REQ-08 dan REQ-09 terblokir. Ini trace ID pada test, bukan katalog SRS yang disahkan."],
        ["Screenshot evidence", f"{screenshot_count}/{browser_passed} = {screenshot_count / browser_passed * 100:.2f}% dari test browser PASS" if browser_passed else "N/A"],
        ["Gabungan eksekusi dua runner (informasi)", f"{combined_execution_count}/{combined_tests} = {combined_execution:.2f}%; tidak menjadi satu metrik code coverage." if combined_tests else "N/A"],
        ["Statement / branch / condition / path coverage", "N/A — coverage instrumentation tidak dijalankan."],
        ["Browser console error / failed request", f"{playwright.get('console_errors', 0)} / {playwright.get('failed_requests', 0)}"],
    ]
    add_table(document, ["Metrik", "Perhitungan dan hasil"], metrics, "Persentase QA dengan denominator", table_count + 1)
    table_count += 1
    add_paragraph(
        document,
        "Pass rate = PASS ÷ (PASS + FAIL) × 100%. BLOCKED tidak dihitung sebagai PASS. Execution coverage browser = (PASS + FAIL) ÷ seluruh kasus terencana. Feature coverage backend adalah pemetaan fitur F01–F16 ke minimal satu test suite; ia bukan cakupan semua kombinasi skenario. Tidak dibuat satu skor QA berbobot karena kedua runner menguji lapisan yang berbeda.",
    )

    add_heading(document, "5.3 Hasil Pengujian Black Box", 2)
    browser_cases = [
        ["TC000", "Lingkungan", "Beranda target lokal dapat dibuka.", "Beranda Toko Kerabat merespons dan judul/heading terdeteksi.", "PASS"],
        ["TC001", "F01", "Katalog menu atau empty state tampil.", "Bagian katalog memenuhi assertion yang ditentukan.", "PASS"],
        ["TC002", "F01", "Filter menampilkan kategori aktif.", "Kartu yang terlihat sesuai kategori terpilih.", "PASS"],
        ["TC003", "F02", "Field reservasi dan batas input ditampilkan.", "Atribut tanggal/jumlah orang terverifikasi; form tidak dikirim.", "PASS"],
        ["TC004", "F03", "Keranjang dihitung dan toast tidak menutupi tombol checkout.", "Assertion keranjang/regresi lulus; transaksi tidak dikirim.", "PASS"],
        ["TC005", "F04", "Form login menyediakan email dan password.", "Field email/password dan tombol masuk terlihat.", "PASS"],
        ["TC006", "F04", "Form registrasi meminta identitas dan konfirmasi password.", "Field registrasi dan minlength terverifikasi.", "PASS"],
        ["TC007", "F05", "Halaman recovery menjelaskan tinjauan administrator.", "Field email dan keterangan administrator terlihat.", "PASS"],
        ["TC008", "F07", "Guest tidak dapat membuka ruang kerja.", "Guest diarahkan ke halaman masuk.", "PASS"],
        ["TC009", "F12", "Customer ditolak di manajemen akun.", "Tidak dieksekusi: akun customer QA belum tersedia.", "BLOCKED"],
        ["TC010", "F07", "Admin membaca halaman workspace tanpa mengubah data.", "Tidak dieksekusi: akun admin QA belum tersedia.", "BLOCKED"],
    ]
    add_table(document, ["No.", "Fitur", "Skenario Pengujian", "Hasil Aktual", "Status"], browser_cases, "Test case Black Box browser", table_count + 1)
    table_count += 1
    add_paragraph(document, "Sebelas test case browser menghasilkan sembilan PASS dan dua BLOCKED. Tidak ada submit reservasi/pesanan, akses terautentikasi, atau mutasi data pada run browser ini.")
    role_rows = [
        ["Guest", "TC008", "1 PASS", "Redirect ke login."],
        ["PUBLIC (tanpa sesi)", "TC001–TC007", "7 PASS", "Halaman katalog, form, dan keranjang; form/transaksi tidak disubmit."],
        ["Customer", "TC009", "1 BLOCKED", "Kredensial QA tidak tersedia."],
        ["Admin", "TC010", "1 BLOCKED", "Kredensial QA tidak tersedia."],
        ["Operator / owner", "—", "NOT TESTED", "Tidak ada browser journey role pada baseline."],
    ]
    add_table(document, ["Aktor/role", "Kasus", "Hasil", "Catatan"], role_rows, "Ringkasan hasil browser per aktor", table_count + 1)
    table_count += 1

    add_heading(document, "5.4 Hasil Pengujian White Box", 2)
    if phpunit["available"]:
        class_rows = []
        for class_name, outcome in phpunit["by_class"].items():
            passed = outcome["tests"] - outcome["failures"] - outcome["errors"] - outcome["skipped"]
            status = "PASS" if outcome["failures"] == 0 and outcome["errors"] == 0 else "FAIL"
            class_rows.append([class_name, outcome["tests"], passed, outcome["failures"], outcome["errors"], status])
        add_table(document, ["Test class", "Total", "PASS", "FAIL", "Error", "Status"], class_rows, "Ringkasan PHPUnit per test class", table_count + 1)
    else:
        add_table(document, ["Status", "Keterangan"], [["NOT RECORDED", "JUnit XML tidak tersedia."]], "Hasil PHPUnit yang belum tercatat", table_count + 1)
    table_count += 1
    feature_test_map = [
        ["F01", "StorefrontTest"], ["F02–F03", "StorefrontTest; StorefrontControllerTest"],
        ["F04, F06, F07, F12", "AccountAccessTest"], ["F05", "PasswordRecoveryTest; UserProfileTest"],
        ["F08–F09", "OrderManagementTest"], ["F10", "MenuManagementTest"],
        ["F11", "InventoryManagementTest"], ["F13", "AttendanceManagementTest"],
        ["F14", "DebitCreditReportTest"], ["F15", "VoiceAnnouncementTest"], ["F16", "UserProfileTest"],
    ]
    add_table(document, ["ID fitur", "Test backend yang mewakili"], feature_test_map, "Pemetaan fitur terhadap suite PHPUnit", table_count + 1)
    table_count += 1
    add_paragraph(document, "White Box pada laporan ini merujuk pemeriksaan kode dan perilaku internal melalui suite terisolasi. Karena tidak ada coverage driver, statement/branch/path coverage tetap tidak diketahui.")

    add_heading(document, "5.5 Identifikasi Bug dan Tindakan Perbaikan", 2)
    app_bug = next((bug for bug in bug_registry.get("bugs", []) if bug.get("id") == "APP-BUG-01"), {})
    bug_status = app_bug.get("status", "not recorded").replace("_", " ").upper()
    bug_rows = [[
        app_bug.get("id", "APP-BUG-01"), app_bug.get("title", "Toast menutupi sebagian tombol checkout"),
        app_bug.get("severity", "low").upper(), app_bug.get("actualResult", "Tidak tercatat."),
        app_bug.get("resolution", "Belum ada perbaikan tercatat."), bug_status,
    ]]
    add_table(document, ["ID", "Bug", "Severity", "Hasil aktual", "Tindakan", "Status"], bug_rows, "Bug aplikasi dan tindakan perbaikan", table_count + 1)
    table_count += 1
    add_paragraph(document, "Satu bug Low ditemukan dan diverifikasi ulang: 1/1 = 100% dari bug yang terdaftar. Bukti pre-fix tersimpan pada arsip; assertion regresi dan screenshot TC004 mendukung status verified.")

    add_heading(document, "5.6 Bukti Pengujian", 2)
    evidence_rows = [[item.get("test_case_id", ""), item.get("result", ""), item.get("file", "")] for item in playwright.get("screenshots", [])]
    if evidence_rows:
        add_table(document, ["Test case", "Status", "Screenshot aktual"], evidence_rows, "Daftar bukti screenshot browser", table_count + 1)
        table_count += 1
    add_paragraph(document, "Bukti JSON dan log tersedia pada QA/results/evidence.jsonl, QA/results/logs.jsonl, dan QA/results/test-results.json. Bukti visual pilihan ditampilkan pada bagian berikutnya.")

    add_heading(document, "5.7 Hasil Evaluasi dan Batasan", 2)
    add_paragraph(
        document,
        "Backend suite dan kasus browser yang dieksekusi tidak melaporkan kegagalan. Black Box belum mencakup seluruh fitur, role, transaksi, atau viewport. White Box belum mempunyai persentase line/branch/path. Browser crawler, role login, operasi tulis, mailer nyata, audio/microphone, ekspor manual, responsive/accessibility, load, dan penetration belum diverifikasi. Hasil ini bukan klaim aplikasi bebas bug atau siap produksi.",
    )
    add_heading(document, "5.8 Tindakan Perbaikan dan Rencana Lanjut", 2)
    for index, item in enumerate((
        "Sediakan akun customer dan admin khusus QA untuk mengulang TC009–TC010.",
        "Uji transaksi pada database QA terisolasi dengan data dan prosedur cleanup.",
        "Jalankan coverage instrumentation PHPUnit jika driver tersedia dan laporkan line/branch terpisah.",
        "Uji fitur internal, viewport mobile, output CSV, email QA, dan perangkat audio.",
    ), 1):
        add_paragraph(document, f"{index}. {item}", align=WD_ALIGN_PARAGRAPH.LEFT)
    return table_count


def create_browser_evidence_section(document, playwright: dict, figure_count: int, bug_registry: dict) -> int:
    add_page_break(document)
    add_heading(document, "5.9 Analisis Visual Bukti Screenshot", 2)
    add_paragraph(
        document,
        "Sembilan screenshot viewport berasal dari eksekusi Playwright Chromium pada "
        "1366x768 dan disimpan di QA/screenshots. Enam gambar berikut menunjukkan alur "
        "representatif serta perbandingan temuan keranjang sebelum/sesudah perbaikan. "
        "Field password dimasking netral; tidak ada kredensial atau data transaksi uji.",
    )
    selected = {
        "TC000": (
            "Beranda storefront",
            "Header, navigasi, judul utama, dan hero tampil pada viewport awal.",
        ),
        "TC002": (
            "Filter menu kategori",
            "Kategori Camilan terpilih; assertion memastikan kartu yang terlihat sesuai kategori aktif.",
        ),
        "TC004": (
            "Tas pesanan setelah perbaikan",
            "Setelah drawer dibuka, toast tidak lagi menutupi CTA. Assertion TC004 memverifikasi opacity 0; transaksi tidak dikirim.",
        ),
        "TC003": (
            "Formulir reservasi",
            "Field tanggal dan jumlah orang diperiksa untuk batas input; formulir tidak dikirim.",
        ),
        "TC005": (
            "Formulir login",
            "Field email/password dan tombol masuk terlihat; password dikosongkan serta dimasking.",
        ),
    }
    evidence_by_case = {
        item.get("test_case_id"): item
        for item in playwright.get("screenshots", [])
        if item.get("test_case_id") in selected
    }
    app_bug = next((bug for bug in bug_registry.get("bugs", []) if bug.get("id") == "APP-BUG-01"), {})
    images = []
    for case_id, (title, analysis) in selected.items():
        if case_id == "TC004" and app_bug.get("preFixEvidence"):
            pre_fix_path = ROOT / Path(app_bug["preFixEvidence"])
            if pre_fix_path.is_file():
                images.append((
                    "TC004 sebelum perbaikan",
                    "Tas pesanan sebelum perbaikan — bukti arsip",
                    "Baseline memperlihatkan toast sukses menutupi sebagian tombol Kirim pesanan. File ini dipertahankan sebagai bukti historis, bukan hasil run terkini.",
                    pre_fix_path,
                ))
        evidence = evidence_by_case.get(case_id)
        if evidence is None:
            continue
        image_path = SCREENSHOTS_DIR / Path(evidence["file"]).name
        if image_path.is_file():
            images.append((case_id, title, analysis, image_path))

    included = 0
    for case_id, title, analysis, image_path in images:
        if included in {2, 3, 4, 5}:
            add_page_break(document)
        paragraph = document.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.keep_with_next = True
        paragraph.add_run().add_picture(str(image_path), width=Cm(15.7))
        figure_count += 1
        add_caption(document, "Gambar", figure_count, f"{title} — {case_id}")
        add_paragraph(
            document,
            f"Bukti: {image_path.relative_to(ROOT).as_posix()}",
            align=WD_ALIGN_PARAGRAPH.LEFT,
            size=9,
        )
        add_paragraph(document, analysis, size=10)
        included += 1
    if included == 0:
        add_paragraph(document, "Screenshot browser tidak tersedia pada run yang dibaca; tidak ada gambar yang dibuat sebagai pengganti.")
    return figure_count


def create_bab6(document, playwright: dict, bug_registry: dict) -> None:
    app_bug = next((bug for bug in bug_registry.get("bugs", []) if bug.get("id") == "APP-BUG-01"), {})
    bug_status = app_bug.get("status", "not recorded").replace("_", " ").upper()
    bug_outcome = (
        "APP-BUG-01 yang ditemukan pada baseline telah diperbaiki dan diverifikasi ulang oleh test regresi TC004."
        if bug_status == "VERIFIED"
        else f"Status temuan APP-BUG-01 pada registry adalah {bug_status}."
    )
    add_page_break(document)
    add_heading(document, "BAB VI. PENUTUP", 1)
    add_heading(document, "6.1 Kesimpulan Pengembangan dan QA", 2)
    add_paragraph(
        document,
        "Suite PHPUnit Laravel lulus 151 test dengan 967 assertion pada konfigurasi test "
        f"terisolasi yang digunakan. Browser smoke test menghasilkan {playwright['passed']} "
        f"PASS, {playwright['failed']} FAIL, dan {playwright['blocked']} BLOCKED dengan "
        f"{len(playwright['screenshots'])} screenshot. Pass rate untuk kasus yang dieksekusi "
        "adalah 100%, execution coverage browser 81,82%, dan feature coverage browser "
        "37,50% (6/16). Suite PHP mewakili 16/16 fitur pada tingkat minimal test backend; "
        "statement/branch/path coverage belum diukur. Hasil ini belum mencakup seluruh "
        "role, transaksi, perangkat, atau layanan eksternal. "
        + bug_outcome,
    )
    add_heading(document, "6.2 Hasil Evaluasi Keseluruhan", 2)
    add_paragraph(
        document,
        "Tidak ada kegagalan test pada hasil run yang tercatat; dua skenario browser "
        "terblokir karena akun QA belum tersedia. Satu bug usability ditemukan dan "
        "statusnya verified setelah perbaikan serta retest. Persentase pass tidak boleh "
        "dibaca sebagai jaminan bebas bug, cakupan kode 100%, atau persetujuan produksi.",
    )
    add_heading(document, "6.3 Saran Pengembangan Selanjutnya", 2)
    recommendations = [
        "Uji ulang perilaku toast dan drawer pada beberapa viewport, khususnya mobile, sebelum sign-off UI.",
        "Sediakan akun customer dan admin khusus QA secara lokal, lalu jalankan ulang TC009-TC010; jangan menaruh password pada source code atau laporan.",
        "Tambahkan skenario transaksi hanya pada database QA terisolasi dengan data seed dan rencana cleanup yang disetujui.",
        "Pastikan setiap skenario yang menulis data memakai fixture terisolasi dan rencana cleanup yang disetujui.",
        "Verifikasi output CSV, mailer recovery/surat peringatan, upload foto, dan pengumuman suara dengan service/perangkat QA.",
        "Minta konfirmasi pemilik produk atas aturan bisnis yang belum tercantum, lalu jadikan requirement terukur.",
        "Jalankan accessibility/responsive review pada beberapa viewport sebelum sign-off UI.",
    ]
    for index, recommendation in enumerate(recommendations, 1):
        add_paragraph(document, f"{index}. {recommendation}", align=WD_ALIGN_PARAGRAPH.LEFT)


def create_bibliography(document) -> None:
    add_page_break(document)
    add_heading(document, "DAFTAR PUSTAKA", 1)
    references = [
        "[1] International Organization for Standardization. ISO/IEC 25010:2023, Systems and software engineering — Systems and software Quality Requirements and Evaluation (SQuaRE) — Product quality model. https://www.iso.org/standard/78176.html. Diakses 8 Desember 2026.",
        "[2] International Software Testing Qualifications Board. Certified Tester Foundation Level (CTFL) v4.0. https://istqb.org/certifications/certified-tester-foundation-level-ctfl-v4-0/. Diakses 8 Desember 2026.",
        "[3] Laravel. HTTP Tests — Laravel 13.x Documentation. https://laravel.com/docs/13.x/http-tests. Diakses 8 Desember 2026.",
        "[4] Microsoft. Playwright Test Reporters. https://playwright.dev/docs/test-reporters. Diakses 8 Desember 2026.",
        "[5] Bergmann, S. PHPUnit Manual, 12.5. https://docs.phpunit.de/en/12.5/. Diakses 8 Desember 2026.",
        "[6] Garousi, V. & Mäntylä, M. V. (2016). When and what to automate in software testing? A multi-vocal literature review. Information and Software Technology, 76, 92–117. https://doi.org/10.1016/j.infsof.2016.04.015.",
        "[7] Wiklund, K., Eldh, S., Sundmark, D. & Lundqvist, K. (2017). Impediments for software test automation: A systematic literature review. Software Testing, Verification and Reliability, 27(8), e1639. https://doi.org/10.1002/stvr.1639.",
        "[8] GeeksforGeeks. Black Box Testing Vs White Box Testing. Terakhir diperbarui 29 Agustus 2026. https://www.geeksforgeeks.org/software-testing/differences-between-black-box-testing-vs-white-box-testing/. Diakses 8 Desember 2026.",
        "[9] LurreDev-Official. SKILL-VIBE-CODE — QA. https://github.com/LurreDev-Official/SKILL-VIBE-CODE/tree/main/QA. Diakses 8 Desember 2026.",
    ]
    for reference in references:
        paragraph = document.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        paragraph.paragraph_format.left_indent = Cm(0.7)
        paragraph.paragraph_format.first_line_indent = Cm(-0.7)
        paragraph.paragraph_format.space_after = Pt(7)
        run = paragraph.add_run(reference)
        apply_font(run, 10, color=BLACK)
    add_paragraph(
        document,
        "Catatan verifikasi: metadata bibliografis dua artikel jurnal diperiksa melalui DOI/Crossref "
        "dan tautan penerbit (Elsevier dan Wiley). Laporan tidak mengklaim status indeks Scopus "
        "sebagai fakta yang diverifikasi langsung. Referensi QA fiktif dari dokumen lama dihapus.",
        size=10,
        italic=True,
    )


def create_appendix(document) -> None:
    add_page_break(document)
    add_heading(document, "LAMPIRAN", 1)
    add_heading(document, "A. Perintah yang dijalankan", 2)
    for command in (
        "php artisan route:list --except-vendor --no-ansi  →  71 route.",
        "vendor/bin/phpunit --log-junit=QA/results/phpunit-junit.xml  →  151 test lulus, 967 assertion, exit code 0.",
        "npm test (dari QA)  →  9 passed, 0 failed, 2 skipped/blocked; sembilan screenshot aktual tersimpan.",
        "HTTP GET http://127.0.0.1:8000  →  storefront merespons; title dan heading Toko Kerabat terverifikasi.",
    ):
        add_paragraph(document, command, align=WD_ALIGN_PARAGRAPH.LEFT)
    add_heading(document, "B. Bukti dan privasi", 2)
    add_paragraph(
        document,
        "Tidak ada isi .env, cookie, token, atau data transaksi pribadi yang dimasukkan ke "
        "laporan. Screenshot browser berasal dari run aktual; field password dimasking. "
        "Sumber bukti backend adalah JUnit dan bukti browser berada di QA/results serta "
        "QA/screenshots.",
    )
    add_heading(document, "C. Cara memperbarui field Word", 2)
    add_paragraph(
        document,
        "Dokumen menggunakan Heading 1/2 Word untuk Navigation Pane dan field TOC/SEQ untuk "
        "daftar isi/tabel/gambar. Saat dokumen dibuka, pilih seluruh dokumen (Ctrl+A), tekan "
        "F9, lalu pilih pembaruan seluruh tabel bila Word menanyakan pilihan. Simpan dokumen "
        "setelah nomor halaman dan daftar field diperbarui.",
    )


def main() -> None:
    if not TEMPLATE.exists():
        raise FileNotFoundError(f"Template laporan tidak ditemukan: {TEMPLATE}")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    phpunit = read_phpunit_results()
    playwright = read_playwright_results()
    bug_registry = read_bug_registry()
    document = Document(TEMPLATE)
    configure_document(document)

    table_count = 0
    figure_count = 0
    with tempfile.TemporaryDirectory(prefix="tokokerabat-qa-") as temp_dir:
        temporary_dir = Path(temp_dir)
        create_cover(document, playwright)
        create_preliminaries(document, table_count=1, playwright=playwright)
        table_count = 1
        create_bab1(document, playwright)
        table_count, figure_count = create_bab2(document, table_count, figure_count, temporary_dir)
        table_count = create_bab3(document, table_count)
        figure_count = create_bab4(document, figure_count)
        table_count = create_bab5(document, table_count, phpunit, playwright, bug_registry)
        figure_count = create_browser_evidence_section(document, playwright, figure_count, bug_registry)
        create_bab6(document, playwright, bug_registry)
        create_bibliography(document)
        create_appendix(document)
        document.save(OUTPUT)

    print(f"Laporan dibuat: {OUTPUT}")
    print(f"Status PHPUnit: {phpunit['status']}; status Playwright: {playwright['status']}")
    print(f"Tabel: {table_count}; gambar: {figure_count}; screenshot browser: {len(playwright.get('screenshots', []))}")


if __name__ == "__main__":
    main()
