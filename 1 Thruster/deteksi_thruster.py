
import argparse
import time
import cv2

from ultralytics import YOLO
from penggerak import Pixhawk, KECEPATAN_KIRIM, MODE_GUIDED


# ================= PENGATURAN =================

GAS = 0.3
KEYAKINAN = 0.5

# True = membalik kamera secara horizontal agar tidak mirror
MIRROR_KAMERA = True


# ================= DETEKSI BUOY =================

def lihat_buoy(model, gambar):

    hasil = model(
        gambar,
        conf=KEYAKINAN,
        verbose=False
    )[0]

    ada_merah = False
    ada_hijau = False

    for kelas in hasil.boxes.cls.tolist():

        nama = model.names[int(kelas)].lower()

        if "red" in nama or "merah" in nama:
            ada_merah = True

        if "green" in nama or "hijau" in nama:
            ada_hijau = True

    return ada_merah, ada_hijau, hasil


# ================= LOGIKA THRUSTER =================

def tentukan_gas(ada_merah, ada_hijau):

    if ada_merah and not ada_hijau:
        return -GAS

    elif ada_hijau and not ada_merah:
        return GAS

    return 0.0


# ================= MEMBUKA KAMERA =================

def buka_kamera(sumber):

    if sumber.isdigit():

        kamera = cv2.VideoCapture(
            int(sumber),
            cv2.CAP_DSHOW
        )

        if not kamera.isOpened():
            kamera.release()
            kamera = cv2.VideoCapture(int(sumber))

    else:
        kamera = cv2.VideoCapture(sumber)

    if kamera.isOpened():
        kamera.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    return kamera


# ================= PROGRAM UTAMA =================

def main():

    parser = argparse.ArgumentParser(
        description="Deteksi buoy dan kendali satu thruster."
    )

    parser.add_argument(
        "--sumber",
        required=True,
        help="Nomor kamera atau file video"
    )

    parser.add_argument(
        "--model",
        default="best.pt",
        help="Lokasi model YOLO"
    )

    parser.add_argument(
        "--port",
        help="Port Pixhawk, contoh COM5"
    )

    args = parser.parse_args()

    video = None
    pixhawk = None
    pixhawk_aktif = False

    try:

        # Memuat YOLO
        print("Memuat model YOLO...")
        model = YOLO(args.model)

        print("Model berhasil dimuat!")
        print("Kelas:", model.names)

        # Membuka kamera
        print("\nMembuka kamera...")
        video = buka_kamera(args.sumber)

        if not video.isOpened():
            raise SystemExit("Kamera gagal dibuka.")

        print("Kamera berhasil dibuka!")

        # ================= PIXHAWK =================

        if args.port:

            print("\nPERINGATAN KESELAMATAN!")
            print("Propeller harus dilepas atau kapal diangkat.")
            print("Jauhkan tangan dari thruster.")

            konfirmasi = input(
                "Ketik y jika kondisi sudah aman: "
            ).strip().lower()

            if konfirmasi != "y":
                print("Program dibatalkan.")
                return

            pixhawk = Pixhawk(args.port, 115200)

            print("Menunggu data arah kapal...")

            if not pixhawk.tunggu(
                lambda: pixhawk.yaw is not None,
                30
            ):
                raise SystemExit("Arah kapal tidak diterima.")

            print("Mengatur mode GUIDED...")
            pixhawk.atur_mode(MODE_GUIDED)

            if not pixhawk.tunggu(
                lambda: pixhawk.mode == MODE_GUIDED,
                15
            ):
                raise SystemExit("Gagal mengatur mode GUIDED.")

            print("Mengaktifkan ARM...")
            pixhawk.arm()

            if not pixhawk.tunggu(
                lambda: pixhawk.armed,
                15
            ):
                raise SystemExit("Pixhawk gagal ARM.")

            pixhawk_aktif = True
            print("Pixhawk berhasil ARM.")

        # ================= PROSES KAMERA =================

        print("\nDeteksi dimulai!")
        print("Tekan Q untuk menghentikan program.")

        while True:

            ada, gambar = video.read()

            if not ada:
                print("\nGagal membaca kamera.")
                break

            # PERBAIKAN MIRROR: hanya dilakukan satu kali
            if MIRROR_KAMERA:
                gambar = cv2.flip(gambar, 1)

            # YOLO memproses gambar yang sudah dibalik
            ada_merah, ada_hijau, hasil = lihat_buoy(
                model,
                gambar
            )

            # Menentukan gas
            gas = tentukan_gas(
                ada_merah,
                ada_hijau
            )

            # Mengirim perintah ke Pixhawk
            if pixhawk is not None and pixhawk_aktif:

                pixhawk.perbarui()
                pixhawk.kirim_heartbeat()
                pixhawk.gerak(gas, 0.0)

            # Menggambar kotak deteksi
            tampilan = hasil.plot()

            # Informasi deteksi
            status = (
                f"Merah: {'ADA' if ada_merah else 'TIDAK'} | "
                f"Hijau: {'ADA' if ada_hijau else 'TIDAK'} | "
                f"Gas: {gas:+.2f}"
            )

            cv2.putText(
                tampilan,
                status,
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (0, 255, 255),
                2
            )

            # Menampilkan kamera
            cv2.imshow(
                "DETEKSI BUOY - THRUSTER",
                tampilan
            )

            # Status terminal
            print(
                f"\rMerah: {'ada' if ada_merah else '-'} "
                f"Hijau: {'ada' if ada_hijau else '-'} "
                f"Gas: {gas:+.2f}",
                end="",
                flush=True
            )

            # Keluar menggunakan Q
            if cv2.waitKey(1) & 0xFF == ord("q"):
                print("\nProgram dihentikan.")
                break

            time.sleep(1.0 / KECEPATAN_KIRIM)

    except KeyboardInterrupt:
        print("\nProgram dihentikan pengguna.")

    finally:

        # Menghentikan thruster jika Pixhawk sudah terhubung
        if pixhawk is not None:

            print("\nMenghentikan thruster...")

            try:
                if pixhawk_aktif:
                    pixhawk.berhenti()
                else:
                    print(
                        "Pixhawk belum ARM; "
                        "tidak mengirim perintah gerak."
                    )

            except Exception as error:
                print("Kesalahan saat menghentikan Pixhawk:", error)

        if video is not None:
            video.release()

        cv2.destroyAllWindows()

        print("Program selesai.")


if __name__ == "__main__":
    main()
