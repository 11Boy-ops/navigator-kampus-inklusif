"""Alat bantu data denah.

  python denah_tools.py bangun   -> gedung.csv + simpul.csv + sisi.csv  =>  denah.json, lalu diperiksa
  python denah_tools.py cek      -> memeriksa denah.json yang sudah ada

Hanya memakai library bawaan Python.
"""
import csv, json, sys
from collections import defaultdict, deque
from pathlib import Path

DIR = Path(__file__).parent
TIPE_SIMPUL = {"ruangan", "persimpangan", "pintu_masuk", "area_terbuka", "ruang_terbatas"}
TIPE_SISI = {"lorong", "tangga", "ramp", "jalur_luar"}


def baca(nama):
    """Membaca CSV menjadi list dict (spasi dipangkas, sel kosong jadi string kosong)."""
    with open(DIR / nama, newline="", encoding="utf-8-sig") as f:
        return [{k: (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f)]


def angka(teks, tipe=float):
    """Mengubah teks menjadi angka; sel kosong menjadi None."""
    return tipe(teks) if teks else None


def bangun():
    gedung = [{"kode": r["kode"], "nama": r["nama"], "lantai": [int(x) for x in r["lantai"].split(";")]}
              for r in baca("gedung.csv")]
    simpul = []
    for r in baca("simpul.csv"):
        d = {"id": r["id"], "gedung": r["gedung"], "lantai": int(r["lantai"]), "nama": r["nama"],
             "tipe": r["tipe"], "x": angka(r["x_m"]), "y": angka(r["y_m"])}
        if r["kapasitas"]: d["kapasitas"] = int(r["kapasitas"])
        if r["catatan"]: d["catatan"] = r["catatan"]
        simpul.append(d)
    sisi = []
    for r in baca("sisi.csv"):
        d = {"asal": r["asal"], "tujuan": r["tujuan"], "jarak_m": angka(r["jarak_m"]),
             "tipe": r["tipe"], "kondisi": "baik"}
        if r["jumlah_anak_tangga"]: d["jumlah_anak_tangga"] = int(r["jumlah_anak_tangga"])
        if r["kemiringan"]: d["kemiringan"] = float(r["kemiringan"])
        if r["hambatan"]: d["hambatan"] = r["hambatan"]
        if r["catatan"]: d["catatan"] = r["catatan"]
        sisi.append(d)
    return {"meta": {"versi": 1, "satuan_jarak": "meter", "arah_sisi": "dua arah"},
            "gedung": gedung, "simpul": simpul, "sisi": sisi}


def jangkau(mulai, adj, sp, boleh):
    """BFS dari satu simpul; 'boleh' menentukan sisi/simpul mana yang boleh dilewati."""
    terlihat, antre = {mulai}, deque([mulai])
    while antre:
        u = antre.popleft()
        for v, tipe in adj[u]:
            if v not in terlihat and boleh(tipe, sp[v]):
                terlihat.add(v); antre.append(v)
    return terlihat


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
        if e["tipe"] in ("lorong", "ramp") and not (sama_g and sama_l): galat.append(f"{e['tipe'].capitalize()} harus di gedung dan lantai yang sama: {label}")
        if e["tipe"] == "jalur_luar" and sama_g: galat.append(f"Jalur luar harus menghubungkan dua gedung berbeda: {label}")
        if e["tipe"] == "tangga" and not e.get("jumlah_anak_tangga"): peringatan.append(f"Jumlah anak tangga belum diisi: {label}")
        if e["tipe"] == "ramp" and e.get("kemiringan") is None: peringatan.append(f"Kemiringan ramp belum diisi: {label}")
        adj[a].append((t, e["tipe"])); adj[t].append((a, e["tipe"]))

    if sp and not galat:
        mulai = next((i for i, s in sp.items() if s["tipe"] == "pintu_masuk"), next(iter(sp)))
        semua = jangkau(mulai, adj, sp, lambda tipe, s: True)
        for i in sp:
            if i not in semua: peringatan.append(f"Terputus dari jaringan (belum tersambung ke simpul lain): {i}")
        kr = jangkau(mulai, adj, sp, lambda tipe, s: tipe != "tangga" and s["tipe"] != "ruang_terbatas")
        tak = [s["nama"] + f" ({i})" for i, s in sp.items() if s["tipe"] == "ruangan" and i not in kr]
        return galat, peringatan, tak
    return galat, peringatan, []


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
    if perintah == "bangun":
        data = bangun()
        (DIR / "denah.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print("denah.json dibuat.")
    else:
        data = json.loads((DIR / "denah.json").read_text(encoding="utf-8"))
    sys.exit(laporkan(data))
