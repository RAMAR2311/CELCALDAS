import os
from PIL import Image
import numpy as np


def _crop_to_content(arr, row_start=0, row_end=None, pad=24):
    """Recorta los bordes blancos alrededor del contenido dentro de un rango vertical."""
    if row_end is None:
        row_end = arr.shape[0]
    sub = arr[row_start:row_end]
    mask_fg = np.any(sub[:, :, :3] < 245, axis=2)
    coords = np.argwhere(mask_fg)
    if len(coords) == 0:
        return Image.fromarray(sub)
    y0, x0 = coords.min(axis=0)
    y1, x1 = coords.max(axis=0)
    crop_x0 = max(0, int(x0) - pad)
    crop_y0 = max(0, int(y0) - pad)
    crop_x1 = min(sub.shape[1], int(x1) + pad + 1)
    crop_y1 = min(sub.shape[0], int(y1) + pad + 1)
    return Image.fromarray(sub[crop_y0:crop_y1, crop_x0:crop_x1])


def generate_all_icons(source_path='static/img/Gemini_Generated_Image_39xlrr39xlrr39xl.jpg'):
    if not os.path.exists(source_path):
        print(f"No se encontró imagen fuente: {source_path}")
        return

    img = Image.open(source_path).convert('RGBA')
    arr = np.array(img)

    # Limpiar posibles artefactos en los bordes extremos de la imagen (ej. línea negra en borde derecho)
    margin_edge = max(10, int(arr.shape[1] * 0.015))
    arr[:, :margin_edge] = [255, 255, 255, 255]
    arr[:, -margin_edge:] = [255, 255, 255, 255]
    arr[:margin_edge, :] = [255, 255, 255, 255]
    arr[-margin_edge:, :] = [255, 255, 255, 255]

    # Normalizar el fondo a blanco puro (#FFFFFF)
    rgb = arr[:, :, :3]
    mask_bg = np.all(rgb >= 245, axis=2)
    arr[mask_bg, 0] = 255
    arr[mask_bg, 1] = 255
    arr[mask_bg, 2] = 255
    arr[mask_bg, 3] = 255

    # Detectar el primer gran hueco vertical para separar el isotipo (smartphone + circuitos + C) del wordmark
    mask_fg_rows = np.any(arr[:, :, :3] < 245, axis=(1, 2))
    fg_rows = np.where(mask_fg_rows)[0]
    iso_end = arr.shape[0]
    if len(fg_rows) > 0:
        diffs = np.diff(fg_rows)
        big_gaps = np.where(diffs > 40)[0]
        if len(big_gaps) > 0:
            iso_end = int(fg_rows[big_gaps[0]]) + 20

    full_cropped = _crop_to_content(arr, 0, arr.shape[0], pad=32)
    iso_cropped = _crop_to_content(arr, 0, iso_end, pad=20)

    # Crear lienzo cuadrado blanco puro (#FFFFFF) para el isotipo PWA
    w, h = iso_cropped.size
    max_dim = max(w, h)
    target_dim = int(max_dim / (1 - 2 * 0.10))
    square_iso = Image.new('RGBA', (target_dim, target_dim), (255, 255, 255, 255))
    offset_x = (target_dim - w) // 2
    offset_y = (target_dim - h) // 2
    square_iso.paste(iso_cropped, (offset_x, offset_y), iso_cropped)

    os.makedirs("static/img/icons", exist_ok=True)

    full_cropped.save("static/img/celcaldas_wide.png")
    square_iso.save("static/img/celcaldas_isotipo.png")

    square_iso.resize((512, 512), Image.Resampling.LANCZOS).save("static/img/icons/icon-512x512.png")
    square_iso.resize((192, 192), Image.Resampling.LANCZOS).save("static/img/icons/icon-192x192.png")
    square_iso.resize((180, 180), Image.Resampling.LANCZOS).save("static/img/icons/apple-touch-icon.png")
    square_iso.resize((48, 48), Image.Resampling.LANCZOS).save("static/img/icons/favicon-48x48.png")
    square_iso.resize((32, 32), Image.Resampling.LANCZOS).save("static/img/icons/favicon-32x32.png")
    square_iso.resize((16, 16), Image.Resampling.LANCZOS).save("static/img/icons/favicon-16x16.png")

    square_iso.save("static/favicon.ico", format='ICO', sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])
    print(f"Iconos PWA e Isotipo CEL CALDAS generados con éxito desde {source_path}.")


if __name__ == "__main__":
    generate_all_icons()
