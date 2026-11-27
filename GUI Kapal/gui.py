
import tkinter as tk
from telemetri import Kapal

REFRESH_MS = 500

BARIS = [
    ("armed", "Status motor", ""),
    ("mode", "Mode", ""),
    ("arah", "Arah kapal", "derajat"),
    ("kecepatan", "Kecepatan", "m/s"),
    ("baterai_volt", "Tegangan baterai", "V"),
    ("baterai_persen", "Sisa baterai", "%"),
    ("gps_fix", "GPS fix", ""),
    ("satelit", "Jumlah satelit", ""),
    ("lat", "Lintang", ""),
    ("lon", "Bujur", ""),
    ("motor1", "Motor 1 (kanan)", "PWM"),
    ("motor2", "Motor 2 (kiri)", "PWM"),
    ("pesan", "Pesan Pixhawk", ""),
]


def tulis(kunci, nilai, satuan):
    if nilai is None:
        return "-"

    if kunci == "armed":
        return "ARM (aktif)" if nilai else "DISARM (mati)"

    # Koordinat GPS menggunakan 6 angka desimal
    if kunci in ("lat", "lon"):
        return f"{nilai:.6f}"

    if isinstance(nilai, float):
        hasil = f"{nilai:.2f}"
    else:
        hasil = str(nilai)

    return f"{hasil} {satuan}".strip()


class AplikasiKapal:

    def __init__(self, jendela):
        self.jendela = jendela
        self.kapal = Kapal()

        self.jendela.title("GUI KAPAL - ASV")
        self.jendela.geometry("750x850")
        self.jendela.configure(bg="#17212b")

        tk.Label(
            jendela,
            text="ASV SHIP CONTROL PANEL",
            font=("Arial", 22, "bold"),
            fg="white",
            bg="#17212b"
        ).pack(pady=20)

        self.status = tk.Label(
            jendela,
            text="MODE SIMULASI",
            font=("Arial", 14, "bold"),
            fg="#00e676",
            bg="#17212b"
        )
        self.status.pack(pady=10)

        frame = tk.Frame(jendela, bg="#243447")
        frame.pack(fill="both", expand=True, padx=20, pady=10)

        self.nilai = {}

        for kunci, nama, satuan in BARIS:
            baris = tk.Frame(frame, bg="#243447")
            baris.pack(fill="x", padx=15, pady=8)

            tk.Label(
                baris,
                text=nama + ":",
                font=("Arial", 11),
                fg="white",
                bg="#243447",
                width=25,
                anchor="w"
            ).pack(side="left")

            label = tk.Label(
                baris,
                text="-",
                font=("Arial", 11, "bold"),
                fg="#00e5ff",
                bg="#243447"
            )
            label.pack(side="left")

            self.nilai[kunci] = label

        tk.Label(
            jendela,
            text="Baca Parameter:",
            fg="white",
            bg="#17212b"
        ).pack(pady=5)

        self.isian = tk.Entry(jendela, width=30)
        self.isian.pack()

        tk.Button(
            jendela,
            text="BACA",
            command=self.baca_parameter,
            bg="#2196f3",
            fg="white",
            width=15
        ).pack(pady=8)

        self.hasil_parameter = tk.Label(
            jendela,
            text="",
            fg="#00e676",
            bg="#17212b"
        )
        self.hasil_parameter.pack()

        tk.Button(
            jendela,
            text="DISARM DARURAT (SIMULASI)",
            command=self.disarm,
            bg="red",
            fg="white",
            font=("Arial", 11, "bold"),
            width=28
        ).pack(pady=15)

        tk.Label(
            jendela,
            text="SIMULASI - BELUM TERHUBUNG KE PIXHAWK",
            fg="#ffca28",
            bg="#17212b"
        ).pack(pady=10)

        self.perbarui()
        self.jendela.protocol("WM_DELETE_WINDOW", self.tutup)

    def baca_parameter(self):
        nama = self.isian.get().strip().upper()

        if not nama:
            self.hasil_parameter.config(
                text="Masukkan nama parameter terlebih dahulu"
            )
            return

        self.kapal.minta_parameter(nama)
        nilai = self.kapal.parameter.get(nama)

        self.hasil_parameter.config(
            text=f"{nama} = {nilai}"
        )

    def disarm(self):
        self.kapal.disarm()
        self.perbarui()

    def perbarui(self):
        self.kapal.perbarui()
        data = self.kapal.data

        self.status.config(
            text="MODE SIMULASI - TIDAK TERHUBUNG",
            fg="#ffca28"
        )

        for kunci, nama, satuan in BARIS:
            self.nilai[kunci].config(
                text=tulis(kunci, data.get(kunci), satuan)
            )

        self.jendela.after(REFRESH_MS, self.perbarui)

    def tutup(self):
        self.kapal.tutup()
        self.jendela.destroy()


if __name__ == "__main__":
    jendela = tk.Tk()
    aplikasi = AplikasiKapal(jendela)
    jendela.mainloop()
