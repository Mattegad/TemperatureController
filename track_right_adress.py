"""Find the right serial port and settings to talk to the TC300B temperature controller."""

from time import sleep
import serial
from serial.tools import list_ports

CANDIDATE_BAUDS = [115200, 57600, 38400, 19200, 9600]
TERMS = ["\n", "\r\n", "\r"]


def try_query(port, baud, term, cmd, timeout=2.0):
    try:
        ser = serial.Serial(port=port, baudrate=baud, timeout=timeout, write_timeout=timeout)
        sleep(0.2)
        ser.reset_input_buffer()
        ser.reset_output_buffer()

        msg = (cmd + term).encode("ascii", errors="ignore")
        ser.write(msg)
        ser.flush()

        # Lire "ce qu'on peut" (pas seulement readline) pendant un court instant
        sleep(0.2)
        raw = ser.read(ser.in_waiting or 1)
        # puis tenter une ligne aussi
        line = ser.readline()

        ser.close()
        return raw, line
    except Exception as e:
        return None, f"ERROR: {e}".encode()


def main():
    ports = list(list_ports.comports())
    print("Ports détectés:")
    for p in ports:
        print(f"  {p.device} | {p.description} | {p.hwid}")

    print("\n=== PROBE *IDN? sur tous les ports/bauds/terminaisons ===")
    for p in ports:
        port = p.device
        for baud in CANDIDATE_BAUDS:
            for term in TERMS:
                raw, line = try_query(port, baud, term, "*IDN?")
                if raw is None:
                    continue
                raw_s = raw.decode("ascii", errors="ignore").strip()
                line_s = line.decode("ascii", errors="ignore").strip()
                if raw_s or line_s:
                    print("\n>>> RÉPONSE TROUVÉE !!!")
                    print(f"Port={port} baud={baud} term={repr(term)}")
                    print(f"raw : {repr(raw_s)}")
                    print(f"line: {repr(line_s)}")
                    return

    print("\nAucune réponse sur *IDN? (sur les combinaisons testées).")
    print("=> très probablement mauvais port, ou l'instrument ne répond pas à *IDN? avec ces paramètres,")
    print("   ou bien c'est un adaptateur USB/serial qui ne parle pas au TC300B.")

if __name__ == "__main__":
    main()