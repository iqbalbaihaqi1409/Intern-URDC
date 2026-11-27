
import asyncio
import json

from websockets.asyncio.server import broadcast, serve
from telemetri import Kapal

INTERVAL = 0.2
HOST = "127.0.0.1"
PORT_WS = 8765


async def kirim_data(kapal, klien):
    while True:
        kapal.perbarui()

        teks = json.dumps({
            **kapal.data,
            "parameter": kapal.parameter
        })

        if klien:
            broadcast(klien, teks)

        await asyncio.sleep(INTERVAL)


async def layani(websocket, kapal, klien):
    klien.add(websocket)
    print(f"GUI tersambung ({len(klien)} GUI).")

    try:
        async for teks in websocket:
            try:
                perintah = json.loads(teks)
                aksi = perintah.get("aksi")

            except (ValueError, AttributeError):
                continue

            # Menerima hasil deteksi YOLO
            if aksi == "update_deteksi":
                try:
                    merah = float(perintah.get("confidence_merah", 0))
                    hijau = float(perintah.get("confidence_hijau", 0))
                    gas = float(perintah.get("perintah_gas", 0))
                    status = str(perintah.get(
                        "status_deteksi",
                        "TIDAK ADA DETEKSI"
                    ))

                    kapal.perbarui_deteksi(
                        merah,
                        hijau,
                        gas,
                        status
                    )

                    print(
                        f"Deteksi diterima | "
                        f"Merah: {merah:.2f} | "
                        f"Hijau: {hijau:.2f} | "
                        f"Gas: {gas:.2f}"
                    )

                except (TypeError, ValueError):
                    print("Data deteksi tidak valid.")

            # Permintaan parameter
            elif aksi == "baca_parameter":
                nama = perintah.get("nama")

                if isinstance(nama, str):
                    nama = nama.strip().upper()[:16]

                    if nama:
                        kapal.minta_parameter(nama)
                        print(f"Permintaan parameter: {nama}")

            # DISARM simulasi
            elif aksi == "disarm":
                kapal.disarm()
                print("DISARM SIMULASI DITERIMA")

    finally:
        klien.discard(websocket)
        print(f"GUI terputus ({len(klien)} GUI).")


async def jalankan(kapal, host, port_ws):
    klien = set()

    async with serve(
        lambda websocket: layani(websocket, kapal, klien),
        host,
        port_ws
    ):
        print(f"Server berjalan di ws://{host}:{port_ws}")
        print("MODE SIMULASI - TIDAK TERHUBUNG KE PIXHAWK")

        await kirim_data(kapal, klien)


def main():
    kapal = Kapal()

    try:
        asyncio.run(jalankan(kapal, HOST, PORT_WS))

    except KeyboardInterrupt:
        print("\nServer dihentikan.")

    finally:
        kapal.tutup()


if __name__ == "__main__":
    main()
