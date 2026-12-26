"""Aplicación de esteganografía LSB para ocultar y extraer TXT en PNG."""
__version__ = "1.0.0"
__author__ = "Pablo Galván García"

from pathlib import Path
import struct
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image

# Firma mágica de 4 bytes para identificar que la imagen contiene un payload generado aquí
MAGIC = b"STG1"


def _bytes_to_bits(data: bytes):
    """Genera los bits de `data` en orden MSB-first (del bit 7 al 0 de cada byte)."""
    for byte in data:
        for shift in range(7, -1, -1):
            yield (byte >> shift) & 1


def _bits_to_bytes(bits) -> bytes:
    """Agrupa un flujo de bits en bytes completos (descarta bits sobrantes < 8)."""
    out = bytearray()
    acc = 0
    count = 0
    for bit in bits:
        acc = (acc << 1) | bit
        count += 1
        if count == 8:
            out.append(acc)
            acc = 0
            count = 0
    return bytes(out)


def image_capacity_bytes(image_path: str) -> int:
    """Calcula cuántos bytes útiles de texto caben en la imagen usando 1 bit LSB por canal."""
    with Image.open(image_path) as img:
        w, h = img.size
    # 3 canales RGB * 1 bit por canal / 8 bits por byte, restando 8 bytes de cabecera (MAGIC + uint32)
    return max(0, (w * h * 3) // 8 - 8)


def hide_txt_in_image(cover_path: str, txt_path: str, output_png_path: str) -> None:
    """Incrusta el contenido binario de `txt_path` en el LSB de `cover_path` y guarda un PNG."""
    payload = Path(txt_path).read_bytes()
    # Cabecera de 8 bytes: 4 bytes MAGIC + longitud del payload en big-endian sin signo (>I)
    header = MAGIC + struct.pack(">I", len(payload))
    blob = header + payload

    # Normalizar a RGB para asegurar exactamente 3 canales por píxel
    with Image.open(cover_path) as raw_img:
        img = raw_img.convert("RGB")
        pixels = list(img.getdata())

    capacity_bits = len(pixels) * 3
    needed_bits = len(blob) * 8
    if needed_bits > capacity_bits:
        raise ValueError(
            f"La imagen no tiene espacio suficiente ({needed_bits // 8} bytes necesarios)."
        )

    bit_iter = _bytes_to_bits(blob)
    new_pixels = []
    done = False

    for r, g, b in pixels:
        if done:
            # Una vez escrito todo el payload, copiar el resto de píxeles sin tocar
            new_pixels.append((r, g, b))
            continue

        channels = []
        for c in (r, g, b):
            try:
                bit = next(bit_iter)
                # Limpia el bit menos significativo (~1) e inserta el nuevo bit
                channels.append((c & ~1) | bit)
            except StopIteration:
                channels.append(c)
                done = True
        new_pixels.append(tuple(channels))

    # Guardar sin compresión con pérdida ni optimizaciones agresivas que alteren canales
    out_img = Image.new("RGB", img.size)
    out_img.putdata(new_pixels)
    out_path = Path(output_png_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_img.save(out_path, format="PNG", optimize=False)


def extract_txt_from_image(stego_png_path: str, output_txt_path: str) -> None:
    """Extrae el archivo TXT oculto desde los LSB de una imagen PNG generada por este script."""
    with Image.open(stego_png_path) as raw_img:
        img = raw_img.convert("RGB")
        pixels = list(img.getdata())

    def channel_bits():
        # Lectura secuencial de los LSB en el mismo orden R, G, B usado al ocultar
        for r, g, b in pixels:
            yield r & 1
            yield g & 1
            yield b & 1

    bit_iter = channel_bits()

    # Leer y validar la cabecera de 64 bits (8 bytes)
    header = _bits_to_bytes(next(bit_iter) for _ in range(64))
    if header[:4] != MAGIC:
        raise ValueError("No se encontró una cabecera válida de esteganografía.")

    length = struct.unpack(">I", header[4:8])[0]
    max_bytes = (len(pixels) * 3) // 8 - 8
    if length > max_bytes:
        raise ValueError("La longitud declarada excede la capacidad de la imagen.")

    # Extraer exactamente `length` bytes y escribirlos preservando codificación/saltos de línea
    payload = _bits_to_bytes(next(bit_iter) for _ in range(length * 8))
    out_path = Path(output_txt_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(payload)


class StegoApp(tk.Tk):
    """Ventana principal de escritorio con pestañas para ocultar y extraer texto."""

    def __init__(self):
        super().__init__()
        self.title("Esteganografía LSB (TXT ↔ PNG)")
        self.geometry("620x300")
        self.resizable(False, False)

        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=10, pady=10)

        self.hide_tab = ttk.Frame(notebook, padding=12)
        self.extract_tab = ttk.Frame(notebook, padding=12)
        notebook.add(self.hide_tab, text="Ocultar TXT")
        notebook.add(self.extract_tab, text="Extraer TXT")

        self._build_hide_tab()
        self._build_extract_tab()

    def _build_hide_tab(self):
        """Construye los controles de la pestaña de ocultación."""
        self.cover_var = tk.StringVar()
        self.txt_var = tk.StringVar()
        self.out_png_var = tk.StringVar()
        self.cap_var = tk.StringVar(value="Capacidad: selecciona imagen y TXT")

        self._row(self.hide_tab, 0, "Imagen base:", self.cover_var, self._pick_cover)
        self._row(self.hide_tab, 1, "Archivo TXT:", self.txt_var, self._pick_txt)
        self._row(self.hide_tab, 2, "Salida PNG:", self.out_png_var, self._pick_out_png)

        ttk.Label(self.hide_tab, textvariable=self.cap_var).grid(
            row=3, column=0, columnspan=3, sticky="w", pady=(8, 12)
        )
        ttk.Button(self.hide_tab, text="Ocultar en PNG", command=self._on_hide).grid(
            row=4, column=1, sticky="e"
        )

    def _build_extract_tab(self):
        """Construye los controles de la pestaña de extracción."""
        self.stego_var = tk.StringVar()
        self.out_txt_var = tk.StringVar()

        self._row(self.extract_tab, 0, "Imagen PNG:", self.stego_var, self._pick_stego)
        self._row(self.extract_tab, 1, "Guardar TXT:", self.out_txt_var, self._pick_out_txt)

        ttk.Button(self.extract_tab, text="Extraer TXT", command=self._on_extract).grid(
            row=2, column=1, sticky="e", pady=(16, 0)
        )

    def _row(self, parent, row, label, var, cmd):
        """Crea una fila estándar etiqueta + campo de ruta + botón selector."""
        ttk.Label(parent, text=label, width=14).grid(row=row, column=0, sticky="w", pady=5)
        ttk.Entry(parent, textvariable=var, width=48).grid(row=row, column=1, padx=6)
        ttk.Button(parent, text="Buscar...", command=cmd).grid(row=row, column=2)

    def _update_capacity(self):
        """Refresca el indicador de capacidad comparando imagen base y tamaño del TXT."""
        cover = self.cover_var.get()
        txt = self.txt_var.get()
        if not cover:
            return
        try:
            cap = image_capacity_bytes(cover)
            if txt and Path(txt).is_file():
                size = Path(txt).stat().st_size
                estado = "OK" if size <= cap else "EXCEDE CAPACIDAD"
                self.cap_var.set(f"TXT: {size} B | Capacidad: {cap} B ({estado})")
            else:
                self.cap_var.set(f"Capacidad máxima: {cap} bytes")
        except Exception as exc:
            self.cap_var.set(f"Error al leer imagen: {exc}")

    def _pick_cover(self):
        path = filedialog.askopenfilename(
            filetypes=[("Imágenes", "*.png *.jpg *.jpeg *.bmp *.webp"), ("Todos", "*.*")]
        )
        if path:
            self.cover_var.set(path)
            # Sugerir un nombre de salida automático si el usuario aún no eligió uno
            if not self.out_png_var.get():
                self.out_png_var.set(str(Path(path).with_suffix(".stego.png")))
            self._update_capacity()

    def _pick_txt(self):
        path = filedialog.askopenfilename(
            filetypes=[("Texto", "*.txt *.env *.log *.md"), ("Todos", "*.*")]
        )
        if path:
            self.txt_var.set(path)
            self._update_capacity()

    def _pick_out_png(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".png", filetypes=[("PNG", "*.png")]
        )
        if path:
            self.out_png_var.set(path)

    def _pick_stego(self):
        path = filedialog.askopenfilename(filetypes=[("PNG", "*.png"), ("Todos", "*.*")])
        if path:
            self.stego_var.set(path)
            if not self.out_txt_var.get():
                self.out_txt_var.set(str(Path(path).with_suffix(".extraido.txt")))

    def _pick_out_txt(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".txt", filetypes=[("Texto", "*.txt")]
        )
        if path:
            self.out_txt_var.set(path)

    def _on_hide(self):
        """Ejecuta la ocultación desde la UI y muestra el resultado en un diálogo."""
        try:
            hide_txt_in_image(
                self.cover_var.get(), self.txt_var.get(), self.out_png_var.get()
            )
            messagebox.showinfo("Éxito", "Texto ocultado correctamente en la PNG.")
        except Exception as exc:
            messagebox.showerror("Error", str(exc))

    def _on_extract(self):
        """Ejecuta la extracción desde la UI y muestra el resultado en un diálogo."""
        try:
            extract_txt_from_image(self.stego_var.get(), self.out_txt_var.get())
            messagebox.showinfo("Éxito", "TXT recuperado correctamente.")
        except Exception as exc:
            messagebox.showerror("Error", str(exc))


if __name__ == "__main__":
    StegoApp().mainloop()
