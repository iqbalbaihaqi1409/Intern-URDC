
from deteksi_thruster import tentukan_gas

# Daftar pengujian
pengujian = [
    ("Buoy merah saja", True, False, -0.3),
    ("Buoy hijau saja", False, True, 0.3),
    ("Buoy merah dan hijau", True, True, 0.0),
    ("Tidak ada buoy", False, False, 0.0),
]

print("=" * 55)
print("PENGUJIAN LOGIKA DETEKSI BUOY DAN THRUSTER")
print("=" * 55)

berhasil = 0

for nama, merah, hijau, target in pengujian:

    hasil = tentukan_gas(merah, hijau)

    status = "LULUS" if hasil == target else "GAGAL"

    if status == "LULUS":
        berhasil += 1

    print(f"\nPengujian : {nama}")
    print(f"Gas       : {hasil:+.2f}")
    print(f"Target    : {target:+.2f}")
    print(f"Hasil     : {status}")

print("\n" + "=" * 55)
print(f"TOTAL: {berhasil}/{len(pengujian)} PENGUJIAN LULUS")
print("=" * 55)
