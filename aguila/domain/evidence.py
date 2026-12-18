"""Bóveda de evidencia comprimida (<150 KB) y control de nitidez/brillo on-device."""

from __future__ import annotations

import io
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image

from aguila.domain.models import PhotoQualityResult

SAFE_FILE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{4,100}$")


def evaluate_photo_quality(
    image_bytes: bytes,
    min_sharpness: float = 25.0,
    min_brightness: float = 30.0,
    max_brightness: float = 245.0,
) -> PhotoQualityResult:
    """Evalúa nitidez (varianza del Laplaciano 2D) e iluminación media."""
    with Image.open(io.BytesIO(image_bytes)) as img:
        gray = img.convert("L")
        arr = np.asarray(gray, dtype=np.float64)

    brightness = float(np.mean(arr))
    if arr.shape[0] < 3 or arr.shape[1] < 3:
        sharpness = 0.0
    else:
        laplacian = (
            arr[:-2, 1:-1]
            + arr[2:, 1:-1]
            + arr[1:-1, :-2]
            + arr[1:-1, 2:]
            - 4.0 * arr[1:-1, 1:-1]
        )
        sharpness = float(np.var(laplacian))

    issues: list[str] = []
    if sharpness < min_sharpness:
        issues.append(
            f"Foto con baja nitidez ({sharpness:.1f} < {min_sharpness:.1f}); "
            "estabiliza el celular antes de subir."
        )
    if brightness < min_brightness:
        issues.append(
            f"Foto subexpuesta ({brightness:.1f} < {min_brightness:.1f}); "
            "enciende el flash o mejora iluminación."
        )
    if brightness > max_brightness:
        issues.append(
            f"Foto sobreexpuesta ({brightness:.1f} > {max_brightness:.1f}); "
            "evita reflejo directo."
        )

    return PhotoQualityResult(
        is_acceptable=not issues,
        sharpness_laplacian=round(sharpness, 2),
        mean_brightness=round(brightness, 2),
        issues=issues,
    )


@dataclass(frozen=True)
class SavedEvidence:
    """Resultado de almacenamiento seguro de una fotografía."""

    file_id: str
    path: Path
    relative_url: str
    size_bytes: int


class EvidenceVault:
    """Almacena fotos antes/después comprimidas en JPEG dentro de un directorio acotado."""

    def __init__(self, evidence_dir: Path, max_bytes: int = 153_600) -> None:
        """Inicializa la bóveda de evidencia.

        Args:
            evidence_dir: Carpeta raíz autorizada.
            max_bytes: Tamaño máximo por fotografía JPEG (150 KB por defecto).
        """
        self.evidence_dir = evidence_dir.resolve()
        self.evidence_dir.mkdir(parents=True, exist_ok=True)
        self.max_bytes = max_bytes

    def resolve_safe_path(self, file_id: str) -> Path:
        """Resuelve ``<file_id>.jpg`` impidiendo cualquier path traversal."""
        if not SAFE_FILE_ID_RE.match(file_id):
            raise ValueError(f"Identificador de evidencia inválido: {file_id!r}")
        target = (self.evidence_dir / f"{file_id}.jpg").resolve()
        if self.evidence_dir not in target.parents:
            raise ValueError("Ruta fuera del directorio autorizado de evidencia.")
        return target

    def _compress_jpeg(self, image: Image.Image) -> bytes:
        """Re-codifica reduciendo calidad y escala hasta caber en ``max_bytes``."""
        rgb = image.convert("RGB")
        for quality in (82, 70, 58, 46, 34, 24):
            buf = io.BytesIO()
            rgb.save(buf, format="JPEG", quality=quality, optimize=True)
            data = buf.getvalue()
            if len(data) <= self.max_bytes:
                return data
        for scale in (0.75, 0.5, 0.35):
            resized = rgb.resize(
                (max(1, int(rgb.width * scale)), max(1, int(rgb.height * scale)))
            )
            buf = io.BytesIO()
            resized.save(buf, format="JPEG", quality=35, optimize=True)
            data = buf.getvalue()
            if len(data) <= self.max_bytes:
                return data
        raise RuntimeError(
            f"No fue posible comprimir la evidencia por debajo de {self.max_bytes} bytes."
        )

    def save_jpeg(self, file_id: str, image_bytes: bytes) -> SavedEvidence:
        """Comprime y guarda una fotografía verificando ruta y límite de tamaño."""
        target = self.resolve_safe_path(file_id)
        with Image.open(io.BytesIO(image_bytes)) as img:
            compressed = self._compress_jpeg(img)
        target.write_bytes(compressed)
        return SavedEvidence(
            file_id=file_id,
            path=target,
            relative_url=f"/api/v1/evidence/{file_id}.jpg",
            size_bytes=len(compressed),
        )
