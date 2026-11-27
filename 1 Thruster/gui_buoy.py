
import sys
import json
import time
import cv2

from ultralytics import YOLO
from websockets.sync.client import connect

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QLabel,
    QVBoxLayout,
    QGridLayout,
    QFrame
)

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QImage, QPixmap


# ==================================================
# PENGATURAN
# ==================================================

MODEL_PATH = "best.pt"
CAMERA_SOURCE = 0

KEYAKINAN = 0.5
GAS = 0.3

MIRROR_KAMERA = True

WS_URL = "ws://127.0.0.1:8765"
INTERVAL_KIRIM = 0.1


# ==================================================
# DETEKSI BUOY
# ==================================================

def lihat_buoy(model, gambar):

    hasil = model(
        gambar,
        conf=KEYAKINAN,
        verbose=False
    )[0]

    confidence_merah = 0.0
    confidence_hijau = 0.0

    for kelas, confidence in zip(
        hasil.boxes.cls.tolist(),
        hasil.boxes.conf.tolist()
    ):

        nama = model.names[int(kelas)].lower()

        if "red" in nama or "merah" in nama:
            confidence_merah = max(
                confidence_merah,
                float(confidence)
            )

        elif "green" in nama or "hijau" in nama:
            confidence_hijau = max(
                confidence_hijau,
                float(confidence)
            )

    return confidence_merah, confidence_hijau, hasil


# ==================================================
# LOGIKA GAS SIMULASI
# ==================================================

def tentukan_gas(ada_merah, ada_hijau):

    if ada_merah and not ada_hijau:
        return -GAS

    elif ada_hijau and not ada_merah:
        return GAS

    return 0.0


# ==================================================
# MEMBUKA KAMERA
# ==================================================

def buka_kamera(sumber):

    kamera = cv2.VideoCapture(
        sumber,
        cv2.CAP_DSHOW
    )

    if not kamera.isOpened():
        kamera.release()
        kamera = cv2.VideoCapture(sumber)

    if kamera.isOpened():
        kamera.set(
            cv2.CAP_PROP_BUFFERSIZE,
            1
        )

    return kamera


# ==================================================
# GUI UTAMA
# ==================================================

class BuoyGUI(QMainWindow):

    def __init__(self):

        super().__init__()

        self.setWindowTitle(
            "ASV - Buoy Detection System"
        )

        self.setGeometry(
            100, 100, 1250, 850
        )

        # Memuat model YOLO
        print("Memuat model YOLO...")

        self.model = YOLO(MODEL_PATH)

        print("Model berhasil dimuat!")
        print("Kelas:", self.model.names)

        # Membuka kamera
        print("Membuka kamera...")

        self.kamera = buka_kamera(CAMERA_SOURCE)

        if not self.kamera.isOpened():
            raise RuntimeError("Kamera gagal dibuka!")

        print("Kamera berhasil dibuka!")

        # Koneksi WebSocket
        self.ws = None
        self.waktu_kirim_terakhir = 0

        try:
            self.ws = connect(
                WS_URL,
                open_timeout=3
            )

            print("WebSocket berhasil terhubung!")

        except Exception as error:
            print("WebSocket gagal terhubung:", error)
            print("Deteksi tetap berjalan secara lokal.")

        # Membuat GUI
        self.buat_tampilan()

        # Timer kamera
        self.timer = QTimer(self)

        self.timer.timeout.connect(
            self.perbarui_kamera
        )

        self.timer.start(30)


    # ==================================================
    # DESAIN GUI
    # ==================================================

    def buat_tampilan(self):

        utama = QWidget()
        self.setCentralWidget(utama)

        layout = QVBoxLayout(utama)

        layout.setContentsMargins(
            20, 15, 20, 15
        )

        layout.setSpacing(15)

        # Judul
        judul = QLabel(
            "ASV BUOY DETECTION SYSTEM"
        )

        judul.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        judul.setStyleSheet("""
            font-size: 28px;
            font-weight: bold;
            color: white;
            padding: 12px;
        """)

        layout.addWidget(judul)

        # Subjudul
        subjudul = QLabel(
            "AUTONOMOUS SURFACE VEHICLE"
        )

        subjudul.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        subjudul.setStyleSheet("""
            font-size: 13px;
            color: #9caac0;
        """)

        layout.addWidget(subjudul)

        # Tampilan kamera
        self.display_kamera = QLabel(
            "MENUNGGU KAMERA..."
        )

        self.display_kamera.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.display_kamera.setMinimumSize(
            800, 450
        )

        self.display_kamera.setStyleSheet("""
            background-color: #080d15;
            color: white;
            border: 2px solid #34445c;
            border-radius: 10px;
            font-size: 20px;
        """)

        layout.addWidget(
            self.display_kamera,
            stretch=1
        )

        # Panel informasi
        panel = QGridLayout()
        panel.setSpacing(12)

        self.status_merah = self.buat_kartu(
            "RED BUOY",
            "0.0%",
            "#ff5252"
        )

        self.status_hijau = self.buat_kartu(
            "GREEN BUOY",
            "0.0%",
            "#00df91"
        )

        self.status_thruster = self.buat_kartu(
            "THRUSTER COMMAND",
            "0.00",
            "#42a5f5"
        )

        panel.addWidget(self.status_merah, 0, 0)
        panel.addWidget(self.status_hijau, 0, 1)
        panel.addWidget(self.status_thruster, 0, 2)

        layout.addLayout(panel)

        # Status program
        self.status_program = QLabel(
            "STATUS: SISTEM AKTIF"
        )

        self.status_program.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.status_program.setStyleSheet("""
            background-color: #202b3b;
            color: #00df91;
            font-size: 16px;
            font-weight: bold;
            padding: 15px;
            border-radius: 8px;
        """)

        layout.addWidget(self.status_program)

        # Footer
        footer = QLabel(
            "YOLO COMPUTER VISION | WEBSOCKET | SIMULATION MODE"
        )

        footer.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        footer.setStyleSheet("""
            color: #78879c;
            font-size: 11px;
            padding: 5px;
        """)

        layout.addWidget(footer)

        utama.setStyleSheet("""
            QWidget {
                background-color: #151c28;
                color: white;
            }
        """)


    # ==================================================
    # KARTU INFORMASI
    # ==================================================

    def buat_kartu(self, judul, nilai, warna):

        kartu = QFrame()

        kartu.setStyleSheet("""
            QFrame {
                background-color: #202b3b;
                border: 1px solid #35445a;
                border-radius: 10px;
            }
        """)

        layout = QVBoxLayout(kartu)

        label_judul = QLabel(judul)

        label_judul.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        label_judul.setStyleSheet("""
            font-size: 14px;
            font-weight: bold;
            color: #aab9ce;
            padding: 8px;
            border: none;
        """)

        label_nilai = QLabel(nilai)

        label_nilai.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        label_nilai.setStyleSheet(f"""
            font-size: 28px;
            font-weight: bold;
            color: {warna};
            padding: 12px;
            border: none;
        """)

        layout.addWidget(label_judul)
        layout.addWidget(label_nilai)

        kartu.nilai = label_nilai

        return kartu


    # ==================================================
    # KIRIM DATA KE WEBSOCKET
    # ==================================================

    def kirim_data(self, confidence_merah,
                   confidence_hijau, gas, status):

        if self.ws is None:
            return

        sekarang = time.monotonic()

        if sekarang - self.waktu_kirim_terakhir < INTERVAL_KIRIM:
            return

        data = {
            "aksi": "update_deteksi",
            "confidence_merah": confidence_merah,
            "confidence_hijau": confidence_hijau,
            "perintah_gas": gas,
            "status_deteksi": status
        }

        try:
            self.ws.send(json.dumps(data))
            self.waktu_kirim_terakhir = sekarang

        except Exception as error:
            print("Koneksi WebSocket terputus:", error)

            try:
                self.ws.close()
            except Exception:
                pass

            self.ws = None


    # ==================================================
    # UPDATE KAMERA DAN YOLO
    # ==================================================

    def perbarui_kamera(self):

        ada, gambar = self.kamera.read()

        if not ada:
            self.status_program.setText(
                "STATUS: KAMERA TIDAK TERBACA"
            )
            return

        # Membalik kamera horizontal
        if MIRROR_KAMERA:
            gambar = cv2.flip(gambar, 1)

        # Deteksi YOLO
        (
            confidence_merah,
            confidence_hijau,
            hasil
        ) = lihat_buoy(
            self.model,
            gambar
        )

        ada_merah = confidence_merah > 0
        ada_hijau = confidence_hijau > 0

        # Menghitung gas simulasi
        gas = tentukan_gas(
            ada_merah,
            ada_hijau
        )

        # Gambar dasar bounding box
        tampilan = gambar.copy()

        # Menggambar kotak dan label
        for box in hasil.boxes:

            x1, y1, x2, y2 = map(
                int,
                box.xyxy[0].tolist()
            )

            kelas = int(box.cls[0])
            confidence = float(box.conf[0])

            nama = self.model.names[kelas].upper()

            if "RED" in nama or "MERAH" in nama:
                warna = (0, 0, 255)

            elif "GREEN" in nama or "HIJAU" in nama:
                warna = (0, 255, 0)

            else:
                warna = (255, 255, 255)

            label = f"{nama} {confidence * 100:.1f}%"

            cv2.rectangle(
                tampilan,
                (x1, y1),
                (x2, y2),
                warna,
                2
            )

            ukuran = cv2.getTextSize(
                label,
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                2
            )[0]

            posisi_y = max(
                y1,
                ukuran[1] + 10
            )

            cv2.rectangle(
                tampilan,
                (
                    x1,
                    posisi_y - ukuran[1] - 10
                ),
                (
                    x1 + ukuran[0] + 8,
                    posisi_y
                ),
                warna,
                -1
            )

            cv2.putText(
                tampilan,
                label,
                (
                    x1 + 4,
                    posisi_y - 5
                ),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                2
            )

        # Informasi gas simulasi
        cv2.putText(
            tampilan,
            f"SIMULATION THRUSTER: {gas:+.2f}",
            (15, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 255),
            2
        )

        # Konversi BGR ke RGB
        rgb = cv2.cvtColor(
            tampilan,
            cv2.COLOR_BGR2RGB
        )

        tinggi, lebar, kanal = rgb.shape
        bytes_per_line = kanal * lebar

        q_image = QImage(
            rgb.data,
            lebar,
            tinggi,
            bytes_per_line,
            QImage.Format.Format_RGB888
        ).copy()

        pixmap = QPixmap.fromImage(q_image)

        self.display_kamera.setPixmap(
            pixmap.scaled(
                self.display_kamera.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
        )

        # Update confidence
        self.status_merah.nilai.setText(
            f"{confidence_merah * 100:.1f}%"
        )

        self.status_hijau.nilai.setText(
            f"{confidence_hijau * 100:.1f}%"
        )

        self.status_thruster.nilai.setText(
            f"{gas:+.2f}"
        )

        # Menentukan status deteksi
        if ada_merah and not ada_hijau:
            status = "BUOY MERAH TERDETEKSI | PERINTAH MUNDUR"

        elif ada_hijau and not ada_merah:
            status = "BUOY HIJAU TERDETEKSI | PERINTAH MAJU"

        elif ada_merah and ada_hijau:
            status = "BUOY MERAH DAN HIJAU | BERHENTI"

        else:
            status = "TIDAK ADA BUOY | BERHENTI"

        self.status_program.setText(
            "STATUS: " + status
        )

        # Mengirim data hasil YOLO
        self.kirim_data(
            confidence_merah,
            confidence_hijau,
            gas,
            status
        )


    # ==================================================
    # MENUTUP GUI
    # ==================================================

    def closeEvent(self, event):

        self.timer.stop()

        if self.kamera is not None:
            self.kamera.release()

        if self.ws is not None:
            try:
                self.ws.close()
            except Exception:
                pass

        event.accept()


# ==================================================
# MENJALANKAN PROGRAM
# ==================================================

if __name__ == "__main__":

    app = QApplication(sys.argv)

    try:
        window = BuoyGUI()
        window.show()

        sys.exit(app.exec())

    except Exception as error:
        print("ERROR:", error)
        sys.exit(1)
