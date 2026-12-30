"""Narración en español con Piper, en local y sin coste. Voz: davefx (es_ES), entrenada con datos CC0."""
import os
import re
import urllib.request
import wave
from pathlib import Path

VOZ = "es_ES-davefx-medium"
URL = f"https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/es/es_ES/davefx/medium/{VOZ}.onnx"
CARPETA = Path(os.environ.get("VOZ_DIR", Path.home() / ".cache" / "gitenalza"))
PAUSA = 0.28  # segundos de silencio entre frases

# Cómo se escribe -> cómo hay que leerlo. Añade aquí lo que suene mal.
PRONUNCIA = {
    "GitHub": "Guítjab", "README": "ridmi", "open source": "código abierto", "Windows": "Güindous",
    "Linux": "Línux", "Mac": "Mac", "PDF": "pe de efe", "PDFs": "pe de efes", "API": "a pe i", "IA": "i a", "Docker": "Dóker",
    "Python": "Páiton", "Darkline": "Dárklain", "online": "onláin", "app": "ap",
}


def leer(texto):
    """Texto listo para la voz: siglas y nombres en inglés tal como suenan."""
    for escrito, dicho in sorted(PRONUNCIA.items(), key=lambda p: -len(p[0])):
        texto = re.sub(rf"(?<!\w){re.escape(escrito)}(?!\w)", dicho, texto)
    return re.sub(r"https?://\S+|[*_`#]", "", texto)


def frases(texto):
    return [f.strip() for f in re.split(r"(?<=[.!?:])\s+", texto.strip()) if f.strip()]


def _modelo():
    CARPETA.mkdir(parents=True, exist_ok=True)
    onnx = CARPETA / f"{VOZ}.onnx"
    for destino, url in ((onnx, URL), (Path(f"{onnx}.json"), f"{URL}.json")):
        if not destino.exists():
            parcial = destino.with_suffix(".parcial")
            urllib.request.urlretrieve(url, parcial)
            parcial.rename(destino)
    return onnx


class Narrador:
    def __init__(self):
        from piper import PiperVoice
        self.voz = PiperVoice.load(str(_modelo()))

    def narrar(self, texto, salida: Path):
        """Escribe el WAV y devuelve [(frase, inicio, fin)] y la duración total, en segundos."""
        rate = self.voz.config.sample_rate
        audio, tramos = b"", []
        for frase in frases(texto):
            pcm = b"".join(c.audio_int16_bytes for c in self.voz.synthesize(leer(frase)))
            inicio = len(audio) / 2 / rate
            audio += pcm
            tramos.append((frase, inicio, len(audio) / 2 / rate))
            audio += bytes(2 * int(PAUSA * rate))
        with wave.open(str(salida), "wb") as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(rate)
            f.writeframes(audio)
        return tramos, len(audio) / 2 / rate
