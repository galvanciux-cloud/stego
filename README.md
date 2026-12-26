# Esteganografía LSB (TXT ↔ PNG)
![Captura de la interfaz de StegoApp](assets/esteo.png)

Aplicación de escritorio en Python con interfaz gráfica (`tkinter`) que permite ocultar archivos de texto (`.txt`, `.env`, `.log`, `.md`) dentro de imágenes PNG mediante esteganografía **LSB (Least Significant Bit)**, así como realizar el proceso inverso para recuperar el archivo original.

## Características

* **Ocultación sin pérdida:** Inserta los bits del archivo en los canales RGB de la imagen y guarda el resultado en formato `PNG`.
* **Validación de cabecera:** Utiliza una firma mágica (`STG1`) y una cabecera de longitud de 4 bytes para detectar si la imagen contiene datos válidos.
* **Interfaz gráfica sencilla:** Dos pestañas (*Ocultar TXT* y *Extraer TXT*) con cálculo en tiempo real de la capacidad máxima de la imagen frente al tamaño del archivo.
* **Soporte UTF-8 y binario:** Lee y escribe el contenido como bytes sin alterar saltos de línea ni caracteres especiales.

## Requisitos (`requirements.txt`)

* Python 3.8 o superior
* `Pillow` (para lectura y escritura de imágenes)
* `tkinter` (incluido por defecto en la mayoría de instalaciones de Python; en Linux puede requerir `python3-tk`)

Para crear tu archivo `requirements.txt`, añade la siguiente línea:

```txt
Pillow>=10.0.0
```

## Instalación

1. Clona este repositorio:

   ```bash
   git clone https://github.com/tu-usuario/tu-repositorio.git
   cd tu-repositorio
   ```

2. (Opcional) Crea y activa un entorno virtual:

   ```bash
   python -m venv venv
   source venv/bin/activate  # En Windows: venv\Scripts\activate
   ```

3. Instala las dependencias:

   ```bash
   pip install -r requirements.txt
   ```

   > **Nota para Linux (Debian/Ubuntu):** Si recibes un error de importación de `tkinter`, ejecuta `sudo apt-get install python3-tk`.

## Uso

Ejecuta la aplicación con:

```bash
python stego_gui.py
```

### Ocultar un archivo TXT

1. Ve a la pestaña **Ocultar TXT**.
2. Selecciona una imagen base (`.png`, `.jpg`, `.jpeg`, `.bmp`, `.webp`).
3. Selecciona el archivo de texto que deseas ocultar.
4. Verifica en la etiqueta inferior que el estado indique **OK** (no excede la capacidad).
5. Elige la ruta de salida `.png` y pulsa **Ocultar en PNG**.

### Extraer un archivo TXT

1. Ve a la pestaña **Extraer TXT**.
2. Selecciona la imagen `.png` generada previamente.
3. Elige dónde guardar el archivo `.txt` recuperado y pulsa **Extraer TXT**.

## Advertencias de seguridad

* **No recomprimas la imagen:** Si envías el PNG por aplicaciones que comprimen imágenes (por ejemplo, WhatsApp sin enviarlo como documento), los bits ocultos se destruirán. Compártelo siempre como archivo/documento o dentro de un `.zip`.
* **Ofuscación ≠ Cifrado:** La esteganografía LSB oculta la existencia del mensaje, pero no lo cifra. Si vas a guardar claves o datos sensibles, cifra el archivo antes de ocultarlo.
