"""Alat bantu data denah.

  python denah_tools.py bangun   -> gedung.csv + simpul.csv + sisi.csv => denah.json + denah_preview.html, lalu diperiksa
  python denah_tools.py gambar   -> denah.json => denah_preview.html
  python denah_tools.py cek      -> memeriksa denah.json yang sudah ada
  Tambahkan nama folder untuk memakai data lain, mis.: python data/denah_tools.py bangun data/draf_k10

Hanya memakai library bawaan Python. File CSV boleh berpemisah koma atau titik koma
(Excel berbahasa Indonesia biasanya memakai titik koma dan koma desimal; keduanya dikenali).
"""
import csv, html, io, json, math, re, sys
from collections import defaultdict, deque
from pathlib import Path

DIR = Path(__file__).parent
TIPE_SIMPUL = {"ruangan", "persimpangan", "titik_pintu", "pintu_masuk", "pintu_tanpa_ramp", "area_terbuka", "ruang_terbatas"}
TIPE_SISI = {"lorong", "selasar", "tangga", "ramp", "jalur_luar"}
WARNA_SIMPUL = {"ruangan": "#7F77DD", "persimpangan": "#888780", "titik_pintu": "#B4B2A9", "pintu_masuk": "#1D9E75", "pintu_tanpa_ramp": "#BA7517",
                "area_terbuka": "#639922", "ruang_terbatas": "#E24B4A"}


def reader_nomor(_r, urutan, _teks) -> int:
    """Nomor baris pada file (baris judul = 1). Baris kosong yang dilewati membuat nomor ini perkiraan terbaik."""
    return urutan + 2


def baca(nama):
    """Membaca CSV menjadi list dict. Pemisah dideteksi otomatis; baris kosong dilewati."""
    teks = (DIR / nama).read_text(encoding="utf-8-sig")
    judul = teks.splitlines()[0] if teks.strip() else ""
    pemisah = ";" if judul.count(";") > judul.count(",") else ","
    hasil = []
    for r in csv.DictReader(io.StringIO(teks), delimiter=pemisah):
        baris = {(k or "").strip(): (v or "").strip() for k, v in r.items() if k}
        if any(baris.values()):                      # Excel sering menyisakan baris kosong
            baris["_baris"] = reader_nomor(r, len(hasil), teks)
            hasil.append(baris)
    return hasil


def angka(teks, tipe=float):
    """Teks menjadi angka (koma desimal diterima); sel kosong menjadi None."""
    return tipe(teks.replace(",", ".")) if teks else None


WAJIB_GEDUNG = {"kode", "nama", "lantai"}
WAJIB_SIMPUL = {"id", "gedung", "lantai", "nama", "tipe", "x_m", "y_m"}
WAJIB_SISI = {"asal", "tujuan", "jarak_m", "tipe"}


def _kolom_lengkap(nama, baris, wajib, galat) -> bool:
    """Memastikan baris judul memuat semua kolom wajib. Kolom opsional boleh tidak ada."""
    kurang = sorted(wajib - set(baris[0])) if baris else []
    if kurang:
        galat.append(f"{nama}: kolom wajib tidak ada: {', '.join(kurang)}. Periksa baris judul, nama kolom harus persis sama dengan template.")
    return not kurang


def _ambil_angka(r, kolom, nama_file, tipe, galat, peringatan):
    """Membaca satu sel angka dengan pesan galat yang menyebut file, baris, dan isinya."""
    teks = r.get(kolom, "")
    pengenal = r.get("id") or f"{r.get('asal', '?')} - {r.get('tujuan', '?')}"
    try:
        nilai = angka(teks, tipe)
    except ValueError:
        galat.append(f"{nama_file} baris {r['_baris']} ({pengenal}): kolom {kolom} berisi '{teks}', bukan angka.")
        return None
    if teks and re.fullmatch(r"\d{1,3}\.\d{3}", teks):
        peringatan.append(f"{nama_file} baris {r['_baris']} ({pengenal}): {kolom} '{teks}' terbaca sebagai {nilai:g} (titik dianggap desimal). "
                          f"Jika maksudnya {teks.replace('.', '')}, tulis tanpa titik pemisah ribuan.")
    return nilai


def bangun():
    """Membaca tiga CSV. Mengembalikan (data, daftar_galat_baca, daftar_peringatan_baca)."""
    galat, peringatan = [], []
    baris_gedung, baris_simpul, baris_sisi = baca("gedung.csv"), baca("simpul.csv"), baca("sisi.csv")
    gedung, simpul, sisi = [], [], []
    if _kolom_lengkap("gedung.csv", baris_gedung, WAJIB_GEDUNG, galat):
        for r in baris_gedung:
            try:
                gedung.append({"kode": r["kode"], "nama": r["nama"],
                               "lantai": [int(x) for x in re.split(r"[;|,\s]+", r["lantai"]) if x]})
            except ValueError:
                galat.append(f"gedung.csv baris {r['_baris']} ({r['kode']}): kolom lantai berisi '{r['lantai']}', harus angka lantai (mis. 1;2;3).")
    if _kolom_lengkap("simpul.csv", baris_simpul, WAJIB_SIMPUL, galat):
        for r in baris_simpul:
            lantai = _ambil_angka(r, "lantai", "simpul.csv", int, galat, peringatan)
            x = _ambil_angka(r, "x_m", "simpul.csv", float, galat, peringatan)
            y = _ambil_angka(r, "y_m", "simpul.csv", float, galat, peringatan)
            d = {"id": r["id"], "gedung": r["gedung"], "lantai": lantai, "nama": r["nama"], "tipe": r["tipe"], "x": x, "y": y}
            kapasitas = _ambil_angka(r, "kapasitas", "simpul.csv", int, galat, peringatan)
            if kapasitas is not None: d["kapasitas"] = kapasitas
            if r.get("kode"): d["kode"] = r["kode"]
            if r.get("catatan"): d["catatan"] = r["catatan"]
            simpul.append(d)
    if _kolom_lengkap("sisi.csv", baris_sisi, WAJIB_SISI, galat):
        for r in baris_sisi:
            d = {"asal": r["asal"], "tujuan": r["tujuan"], "jarak_m": _ambil_angka(r, "jarak_m", "sisi.csv", float, galat, peringatan),
                 "tipe": r["tipe"], "kondisi": "baik"}
            anak = _ambil_angka(r, "jumlah_anak_tangga", "sisi.csv", int, galat, peringatan)
            miring = _ambil_angka(r, "kemiringan", "sisi.csv", float, galat, peringatan)
            if anak is not None: d["jumlah_anak_tangga"] = anak
            if miring is not None: d["kemiringan"] = miring
            if r.get("hambatan"): d["hambatan"] = r["hambatan"]
            if r.get("catatan"): d["catatan"] = r["catatan"]
            sisi.append(d)
    data = {"meta": {"versi": 1, "satuan_jarak": "meter", "arah_sisi": "dua arah"},
            "gedung": gedung, "simpul": simpul, "sisi": sisi}
    return data, galat, peringatan


def jangkau(mulai, adj, sp, boleh):
    """BFS dari satu simpul; 'boleh' menentukan sisi/simpul mana yang boleh dilewati."""
    terlihat, antre = {mulai}, deque([mulai])
    while antre:
        u = antre.popleft()
        for v, tipe in adj[u]:
            if v not in terlihat and boleh(tipe, sp[v]):
                terlihat.add(v); antre.append(v)
    return terlihat


def selisih_koordinat(A, T, jarak):
    """Jarak menurut koordinat dan apakah selisihnya terlalu besar dibanding jarak_m."""
    if None in (A.get("x"), A.get("y"), T.get("x"), T.get("y")): return None, False
    d = math.hypot(A["x"] - T["x"], A["y"] - T["y"])
    return d, abs(d - jarak) > max(1.5, 0.35 * jarak)


def cek(data):
    galat, peringatan = [], []
    ged = {g["kode"]: set(g["lantai"]) for g in data["gedung"]}
    sp = {}
    for s in data["simpul"]:
        if s["id"] in sp: galat.append(f"ID simpul ganda: {s['id']}")
        sp[s["id"]] = s
        if s["gedung"] not in ged: galat.append(f"Gedung tidak dikenal pada {s['id']}")
        elif s["lantai"] not in ged[s["gedung"]]: galat.append(f"Lantai {s['lantai']} tidak ada di {s['gedung']} ({s['id']})")
        if s["tipe"] not in TIPE_SIMPUL: galat.append(f"Tipe simpul tidak valid pada {s['id']}: {s['tipe']}")
        if s.get("x") is None or s.get("y") is None: galat.append(f"Koordinat kosong pada {s['id']}")

    pasangan, adj = set(), defaultdict(list)
    for e in data["sisi"]:
        a, t = e["asal"], e["tujuan"]; label = f"{a} - {t}"
        if a not in sp or t not in sp: galat.append(f"Simpul tidak ditemukan pada sisi {label}"); continue
        if a == t: galat.append(f"Sisi menghubungkan simpul yang sama: {label}"); continue
        kunci = frozenset((a, t))
        if kunci in pasangan: galat.append(f"Sisi ganda (sisi bersifat dua arah, cukup ditulis sekali): {label}")
        pasangan.add(kunci)
        if not e.get("jarak_m") or e["jarak_m"] <= 0: galat.append(f"Jarak harus > 0 pada {label}")
        if e["tipe"] not in TIPE_SISI: galat.append(f"Tipe sisi tidak valid pada {label}: {e['tipe']}"); continue
        A, T = sp[a], sp[t]
        sama_g, sama_l = A["gedung"] == T["gedung"], A["lantai"] == T["lantai"]
        if e["tipe"] == "tangga" and not (sama_g and not sama_l): galat.append(f"Tangga harus menghubungkan lantai berbeda di gedung yang sama: {label}")
        if e["tipe"] in ("lorong", "selasar", "ramp") and not (sama_g and sama_l): galat.append(f"{e['tipe'].capitalize()} harus di gedung dan lantai yang sama: {label}")
        if e["tipe"] == "jalur_luar" and sama_g: galat.append(f"Jalur luar harus menghubungkan dua gedung berbeda: {label}")
        if e["tipe"] == "tangga" and not e.get("jumlah_anak_tangga"): peringatan.append(f"Jumlah anak tangga belum diisi: {label}")
        if e["tipe"] == "ramp" and e.get("kemiringan") is None: peringatan.append(f"Kemiringan ramp belum diisi: {label}")
        if e["tipe"] in ("lorong", "selasar", "ramp") and e.get("jarak_m"):
            d, janggal = selisih_koordinat(A, T, e["jarak_m"])
            if janggal:
                peringatan.append(f"Koordinat tidak cocok dengan jarak pada {label}: koordinat {d:.1f} m, jarak_m {e['jarak_m']:g} m (periksa x_m/y_m atau jarak_m)")
        adj[a].append((t, e["tipe"])); adj[t].append((a, e["tipe"]))

    if sp and not galat:
        mulai = next((i for i, s in sp.items() if s["tipe"] == "pintu_masuk"), next(iter(sp)))
        semua = jangkau(mulai, adj, sp, lambda tipe, s: True)
        for i in sp:
            if i not in semua: peringatan.append(f"Terputus dari jaringan (belum tersambung ke simpul lain): {i}")
        pintu = [i for i, s in sp.items() if s["tipe"] == "pintu_masuk"] or [mulai]
        kr = set()                                  # terjangkau tanpa tangga dari salah satu pintu masuk
        for p in pintu:
            kr |= jangkau(p, adj, sp, lambda tipe, s: tipe != "tangga" and s["tipe"] not in ("ruang_terbatas", "pintu_tanpa_ramp"))
        tak = [s["nama"] + f" ({i})" for i, s in sp.items() if s["tipe"] == "ruangan" and i not in kr]
        return galat, peringatan, tak
    return galat, peringatan, []


def gambar(data):
    """Menggambar peta tiap gedung dan lantai dari koordinat; mengembalikan teks HTML."""
    sp = {s["id"]: s for s in data["simpul"]}
    lantai = defaultdict(list)
    for s in data["simpul"]:
        if s.get("x") is not None and s.get("y") is not None:
            lantai[(s["gedung"], s["lantai"])].append(s)
    bagian = []
    for (g, l), daftar in sorted(lantai.items()):
        mnx, mxx = min(s["x"] for s in daftar), max(s["x"] for s in daftar)
        mny, mxy = min(s["y"] for s in daftar), max(s["y"] for s in daftar)
        lebar_m, tinggi_m = mxx - mnx + 10, mxy - mny + 8
        sk = max(4, min(60, 900 / lebar_m, 560 / tinggi_m))
        P = lambda x, y: ((x - mnx + 5) * sk, (y - mny + 4) * sk)
        W, H = lebar_m * sk, tinggi_m * sk
        o = [f'<svg viewBox="0 0 {W:.0f} {H:.0f}" width="{W:.0f}" height="{H:.0f}" xmlns="http://www.w3.org/2000/svg" font-family="Arial, sans-serif">',
             f'<rect width="{W:.0f}" height="{H:.0f}" fill="#fff" stroke="#ccc"/>']
        langkah = 1 if lebar_m <= 45 else 5
        for gx in range(math.ceil(mnx - 5), math.floor(mxx + 5) + 1):
            if gx % langkah: continue
            px, _ = P(gx, 0); mayor = gx % 5 == 0
            o.append(f'<line x1="{px:.1f}" y1="0" x2="{px:.1f}" y2="{H:.0f}" stroke="{"#bbb" if mayor else "#eee"}" stroke-width="{0.8 if mayor else 0.5}"/>')
            if mayor: o.append(f'<text x="{px+2:.1f}" y="11" font-size="10" fill="#777">{gx}</text>')
        for gy in range(math.ceil(mny - 4), math.floor(mxy + 4) + 1):
            if gy % langkah: continue
            _, py = P(0, gy); mayor = gy % 5 == 0
            o.append(f'<line x1="0" y1="{py:.1f}" x2="{W:.0f}" y2="{py:.1f}" stroke="{"#bbb" if mayor else "#eee"}" stroke-width="{0.8 if mayor else 0.5}"/>')
            if mayor: o.append(f'<text x="2" y="{py-2:.1f}" font-size="10" fill="#777">{gy}</text>')
        catatan = defaultdict(list)
        for e in data["sisi"]:
            A, T = sp.get(e["asal"]), sp.get(e["tujuan"])
            if not A or not T: continue
            ada_a, ada_t = (A["gedung"], A["lantai"]) == (g, l), (T["gedung"], T["lantai"]) == (g, l)
            if ada_a and ada_t and None not in (A.get("x"), A.get("y"), T.get("x"), T.get("y")):
                x1, y1 = P(A["x"], A["y"]); x2, y2 = P(T["x"], T["y"])
                d, janggal = selisih_koordinat(A, T, e.get("jarak_m") or 0) if e["tipe"] in ("lorong", "selasar", "ramp") else (None, False)
                warna = "#E24B4A" if janggal else ("#1D9E75" if e["tipe"] == "ramp" else "#888780")
                putus = ' stroke-dasharray="7 4"' if e["tipe"] == "ramp" else ""
                o.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{warna}" stroke-width="{3 if janggal else 2.2}"{putus}/>')
                teks = f'{e["tipe"]} {e.get("jarak_m", 0):g} m' + (f' (koordinat {d:.1f} m)' if janggal else "")
                o.append(f'<text x="{(x1+x2)/2+4:.1f}" y="{(y1+y2)/2-5:.1f}" font-size="11" fill="{"#A32D2D" if janggal else "#444"}">{html.escape(teks)}</text>')
            elif ada_a != ada_t:
                dalam, luar = (A, T) if ada_a else (T, A)
                catatan[dalam["id"]].append(f'-> {luar["id"]} ({e["tipe"]}, {e.get("jarak_m", 0):g} m)')
        for s in daftar:
            px, py = P(s["x"], s["y"])
            if s["tipe"] == "titik_pintu":                      # titik kecil tanpa label
                o.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3" fill="{WARNA_SIMPUL[s["tipe"]]}"/>')
                continue
            o.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="7" fill="{WARNA_SIMPUL.get(s["tipe"], "#555")}" stroke="#222" stroke-width="1"/>')
            o.append(f'<text x="{px+10:.1f}" y="{py-6:.1f}" font-size="12" font-weight="bold" fill="#222">{html.escape(s["nama"])}</text>')
            o.append(f'<text x="{px+10:.1f}" y="{py+7:.1f}" font-size="10" fill="#666">{html.escape(s["id"])} ({s["x"]:g}, {s["y"]:g})</text>')
            for i, t in enumerate(catatan[s["id"]]):
                o.append(f'<text x="{px+10:.1f}" y="{py+19+i*11:.1f}" font-size="10" fill="#8a4b00">{html.escape(t)}</text>')
        o.append("</svg>")
        bagian.append(f'<h2>{html.escape(g)} - lantai {l}</h2>' + "".join(o))
    legenda = "".join(f'<span style="margin-right:14px"><span style="display:inline-block;width:11px;height:11px;border-radius:50%;background:{w};border:1px solid #222"></span> {t}</span>'
                      for t, w in WARNA_SIMPUL.items())
    return ('<!doctype html><html lang="id"><head><meta charset="utf-8"><title>Pratinjau denah</title></head>'
            '<body style="font-family:Arial,sans-serif;margin:20px;color:#222">'
            '<h1>Pratinjau denah dari koordinat</h1>'
            '<p>Peta digambar dari <code>x_m</code>, <code>y_m</code>, dan <code>jarak_m</code>. Garis merah = koordinat tidak cocok dengan jarak (periksa angkanya). '
            'Garis putus-putus hijau = ramp. Satuan grid: meter.</p>'
            f'<p>{legenda}</p>' + "".join(bagian) + '</body></html>')


def laporkan(data):
    galat, peringatan, tak = cek(data)
    print(f"Simpul: {len(data['simpul'])} | Sisi: {len(data['sisi'])}")
    for g in galat: print("GALAT      :", g)
    for p in peringatan: print("PERINGATAN :", p)
    if not galat:
        print("Tidak terjangkau Kursi Roda (bahan audit aksesibilitas):", ", ".join(tak) if tak else "tidak ada")
    print("HASIL:", "ADA GALAT, perbaiki dulu" if galat else "data valid")
    return 1 if galat else 0


if __name__ == "__main__":
    perintah = sys.argv[1] if len(sys.argv) > 1 else "cek"
    if len(sys.argv) > 2:                                   # folder data lain, mis. data/draf_k10
        DIR = Path(sys.argv[2])
    if perintah == "bangun":
        data, galat_baca, peringatan_baca = bangun()
        for p in peringatan_baca: print("PERINGATAN :", p)
        if galat_baca:
            for g in galat_baca: print("GALAT      :", g)
            print(f"HASIL: {len(galat_baca)} masalah pada pembacaan CSV. denah.json TIDAK dibuat, perbaiki dulu.")
            sys.exit(1)
        (DIR / "denah.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print("denah.json dibuat.")
    else:
        data = json.loads((DIR / "denah.json").read_text(encoding="utf-8"))
    if perintah in ("bangun", "gambar"):
        (DIR / "denah_preview.html").write_text(gambar(data), encoding="utf-8")
        print("denah_preview.html dibuat (buka dengan browser).")
    if perintah != "gambar":
        sys.exit(laporkan(data))
