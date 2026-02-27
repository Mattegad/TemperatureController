import serial
from time import sleep


class TC300B:
    """
    Driver TC300B via USB (Virtual COM).
    Gère un prompt éventuel '>' et ignore les lignes vides.
    """

    def __init__(self, port="COM4", baudrate=115200, timeout_s=2.0, term="\r\n"):
        self.port = port
        self.baudrate = baudrate
        self.timeout_s = timeout_s
        self.term = term

        self.ser = serial.Serial(
            port=self.port,
            baudrate=self.baudrate,
            timeout=self.timeout_s,
            write_timeout=self.timeout_s,
            bytesize=serial.EIGHTBITS,
            parity=serial.PARITY_NONE,
            stopbits=serial.STOPBITS_ONE,
        )
        sleep(0.2)
        self.flush()

    def flush(self):
        try:
            self.ser.reset_input_buffer()
            self.ser.reset_output_buffer()
        except Exception:
            pass

    def close(self):
        try:
            self.ser.close()
        except Exception:
            pass

    def write(self, cmd: str):
        msg = (cmd.strip() + self.term).encode("ascii", errors="ignore")
        self.ser.write(msg)
        self.ser.flush()

    def _readline(self) -> str:
        return self.ser.readline().decode("ascii", errors="ignore").strip()

    @staticmethod
    def _clean_reply(s: str) -> str:
        # enlève prompt/artefacts typiques
        return s.replace(">", "").strip()

    def query(self, cmd: str, max_lines: int = 10) -> str:
        """
        Envoie cmd puis lit jusqu'à obtenir une ligne non vide (hors prompt).
        Retourne '' si rien reçu.
        """
        self.flush()
        self.write(cmd)

        for _ in range(max_lines):
            line = self._readline()
            if not line:
                continue
            cleaned = self._clean_reply(line)
            if not cleaned:
                continue
            return cleaned
        return ""

    # -------- Commandes utiles --------
    def enable_output(self, ch: int, enable: bool = True):
        self.write(f"EN{ch}={1 if enable else 0}")

    def set_temperature(self, ch: int, temp_c: float):
        # consigne en dixièmes de °C
        n = int(round(temp_c * 10))
        self.write(f"TSET{ch}={n}")

    def get_actual_temperature(self, ch: int) -> float:
        resp = self.query(f"TACT{ch}?")
        if resp == "":
            raise RuntimeError("Aucune réponse à TACT?. Vérifie COM/baud/terminaison.")
        try:
            return float(resp)
        except ValueError as e:
            raise RuntimeError(f"Réponse TACT non numérique: {resp!r}") from e

    def get_set_temperature(self, ch: int) -> float:
        resp = self.query(f"TSET{ch}?")
        if resp == "":
            raise RuntimeError("Aucune réponse à TSET?.")
        try:
            return float(resp)
        except ValueError as e:
            raise RuntimeError(f"Réponse TSET non numérique: {resp!r}") from e


# ===========================
# ===== PETIT TEST ==========
# ===========================
if __name__ == "__main__":
    CHANNEL = 1
    TARGET_TEMP_C = 50.0

    tc = TC300B(port="COM4", baudrate=115200, timeout_s=2.0, term="\r\n")

    try:
        print(f"Activation canal {CHANNEL}")
        tc.enable_output(CHANNEL, True)
        sleep(0.2)

        print(f"Impose {TARGET_TEMP_C:.1f} °C")
        tc.set_temperature(CHANNEL, TARGET_TEMP_C)
        sleep(0.5)

        print("Lecture température actuelle :")
        for i in range(10):
            T = tc.get_actual_temperature(CHANNEL)
            print(f"[{i:02d}] TACT = {T:.3f} °C")
            sleep(1)

    finally:
        # Optionnel: couper la boucle TEC à la fin
        # tc.enable_output(CHANNEL, False)
        tc.close()
        print("Done.")