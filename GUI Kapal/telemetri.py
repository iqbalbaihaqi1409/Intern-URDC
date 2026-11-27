
class Kapal:
    def __init__(self):
        self.data = {
            # Telemetri kapal
            "terhubung": False,
            "armed": False,
            "mode": "MANUAL",
            "arah": 0.0,
            "kecepatan": 0.0,
            "baterai_volt": 12.4,
            "baterai_persen": 100,
            "gps_fix": "3D Fix",
            "satelit": 12,
            "lat": -6.9932,
            "lon": 110.4203,
            "motor1": 1000,
            "motor2": 1000,
            "pesan": "SIMULASI AKTIF",

            # Data deteksi YOLO
            "buoy_merah": False,
            "confidence_merah": 0.0,
            "buoy_hijau": False,
            "confidence_hijau": 0.0,
            "perintah_gas": 0.0,
            "status_deteksi": "MENUNGGU DETEKSI"
        }

        self.parameter = {}

    def perbarui(self):
        pass

    def perbarui_deteksi(
        self,
        confidence_merah,
        confidence_hijau,
        perintah_gas,
        status_deteksi
    ):
        self.data["buoy_merah"] = confidence_merah > 0
        self.data["confidence_merah"] = float(confidence_merah)

        self.data["buoy_hijau"] = confidence_hijau > 0
        self.data["confidence_hijau"] = float(confidence_hijau)

        self.data["perintah_gas"] = float(perintah_gas)
        self.data["status_deteksi"] = status_deteksi

    def minta_parameter(self, nama):
        self.parameter[nama] = "DATA SIMULASI"

    def disarm(self):
        self.data["armed"] = False
        self.data["pesan"] = "DISARM SIMULASI"

    def tutup(self):
        pass


if __name__ == "__main__":
    kapal = Kapal()

    print("=== TES TELEMETRI KAPAL ===")

    for nama, nilai in kapal.data.items():
        print(f"{nama}: {nilai}")

    print("\n=== TES DATA YOLO ===")

    kapal.perbarui_deteksi(
        0.92,
        0.85,
        0.0,
        "BUOY MERAH DAN HIJAU | BERHENTI"
    )

    for nama in [
        "buoy_merah",
        "confidence_merah",
        "buoy_hijau",
        "confidence_hijau",
        "perintah_gas",
        "status_deteksi"
    ]:
        print(f"{nama}: {kapal.data[nama]}")

    print("\nTelemetri dan simulasi YOLO berhasil.")
