"""Optional PaddleOCR adapter for page text and bounding-box extraction.

The dependency is loaded lazily so the API can start when OCR is not installed.
In that case processing must report an unavailable provider; it must never
fall back to fabricated transcripts.
"""
from __future__ import annotations

import re
from threading import Lock
from pathlib import Path
from typing import Any

from app.providers.llm_provider import RegionDetection, RegionDetector


class OcrUnavailableError(RuntimeError):
    pass


class PaddleRegionDetector(RegionDetector):
    """Extract recognized lines and normalized boxes using PaddleOCR 3.x."""

    def __init__(self, language: str = "en") -> None:
        try:
            from paddleocr import PaddleOCR
        except ImportError as exc:
            raise OcrUnavailableError(
                "PaddleOCR is not installed. Install the documented OCR extra and retry processing."
            ) from exc
        self._engine = PaddleOCR(
            lang=language,
            text_detection_model_name="PP-OCRv5_mobile_det",
            text_recognition_model_name="PP-OCRv5_mobile_rec",
            text_det_limit_side_len=1600,
            text_det_limit_type="max",
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False,
        )
        # Paddle predictors are not shared concurrently across uploads.
        self._predict_lock = Lock()

    def detect_regions(self, page_image_path: str, page_number: int) -> list[RegionDetection]:
        path = Path(page_image_path)
        if not path.is_file():
            raise OcrUnavailableError(f"Rendered page image is missing: {path.name}")
        from PIL import Image

        with Image.open(path) as image:
            width, height = image.size
        with self._predict_lock:
            results = self._engine.predict(str(path))
        detections: list[RegionDetection] = []
        for result in results or []:
            data: dict[str, Any] = getattr(result, "json", result)
            if callable(data):
                data = data()
            if isinstance(data, dict) and "res" in data:
                data = data["res"]
            texts = data.get("rec_texts", []) if isinstance(data, dict) else []
            scores = data.get("rec_scores", []) if isinstance(data, dict) else []
            polygons = data.get("rec_polys", data.get("dt_polys", [])) if isinstance(data, dict) else []
            for index, (text, polygon) in enumerate(zip(texts, polygons)):
                text = str(text).strip()
                if not text:
                    continue
                points = [(float(p[0]), float(p[1])) for p in polygon]
                if not points:
                    continue
                x0 = max(0.0, min(x for x, _ in points)); y0 = max(0.0, min(y for _, y in points))
                x1 = min(float(width), max(x for x, _ in points)); y1 = min(float(height), max(y for _, y in points))
                # Answer booklets commonly label responses as "Ans. 1 (a)"
                # or "Answer 1(b)", while printed papers use "Q1(a)". Parse
                # both forms so these headings route the OCR text to the right
                # outline question and page 1 is not mistaken for a cover.
                label_match = re.match(
                    r"^\s*(?:(Q(?:uestion)?|Ans(?:wer)?)\s*(?:No\.?\s*)?[.:#\-]?\s*(\d+)\s*(?:\(\s*([a-z0-9ivx]+)\s*\))?|"
                    r"(\d+)\s*\(\s*([a-z0-9ivx]+)\s*\))\s*(?=[:.)\-\s]|$)",
                    text, re.I,
                )
                if label_match:
                    number = label_match.group(2) or label_match.group(4)
                    subpart = label_match.group(3) or label_match.group(5)
                    label = f"Q{number}{f'({subpart})' if subpart else ''}".upper()
                else:
                    label = None
                confidence = float(scores[index]) if index < len(scores) else 0.0
                detections.append(RegionDetection(
                    bbox_x=x0 / width, bbox_y=y0 / height,
                    bbox_w=max(0.0, x1 - x0) / width, bbox_h=max(0.0, y1 - y0) / height,
                    question_label=label,
                    status="active" if confidence >= 0.55 else "uninterpretable",
                    transcribed_text=text,
                ))
        # OCR confidence identifies hard-to-read text. Admissibility cues such
        # as cross-outs still require a separate validated classifier/review.
        return detections
