#!/usr/bin/env python3
"""Build a visual-only PDF from already validated slide PNG files."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


PAGE_NUMBER_RE = re.compile(r"(\d+)$")


def page_number(path: Path) -> int:
    match = PAGE_NUMBER_RE.search(path.stem)
    if not match:
        raise SystemExit(
            f"Page filename must end in a number before .png: {path.name}"
        )
    return int(match.group(1))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Create an image-based PDF from validated slide PNGs. "
            "Use only for visual preview; the PDF is not editable."
        )
    )
    parser.add_argument("input_dir", type=Path, help="Directory containing slide PNG files")
    parser.add_argument("output_pdf", type=Path, help="Output PDF path")
    parser.add_argument("--pattern", default="*.png", help="Input glob pattern (default: *.png)")
    parser.add_argument(
        "--expected-count",
        type=int,
        required=True,
        help="Required page count; filenames must end in consecutive numbers 1..N",
    )
    parser.add_argument("--width", type=float, default=960, help="PDF page width in points")
    parser.add_argument("--height", type=float, default=540, help="PDF page height in points")
    parser.add_argument("--title", default="PPT visual preview", help="PDF title metadata")
    parser.add_argument(
        "--aspect-tolerance",
        type=float,
        default=0.01,
        help="Maximum relative aspect-ratio deviation from the PDF page (default: 0.01)",
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        help="Optional JSON manifest path (default: <output_pdf>.manifest.json)",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Allow replacement of an existing PDF or manifest",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    try:
        from reportlab.lib.utils import ImageReader
        from reportlab.pdfgen import canvas
    except ImportError as exc:
        raise SystemExit("reportlab is required to build the PDF") from exc

    if not args.input_dir.is_dir():
        raise SystemExit(f"Input directory does not exist: {args.input_dir}")
    if args.expected_count < 1:
        raise SystemExit("--expected-count must be positive")
    if args.width <= 0 or args.height <= 0:
        raise SystemExit("--width and --height must be positive")
    if args.aspect_tolerance < 0:
        raise SystemExit("--aspect-tolerance cannot be negative")

    candidates = sorted(args.input_dir.glob(args.pattern))
    if not candidates:
        raise SystemExit(f"No images matching {args.pattern!r} in {args.input_dir}")

    numbered_pages: dict[int, Path] = {}
    for page in candidates:
        number = page_number(page)
        if number in numbered_pages:
            raise SystemExit(
                f"Duplicate page number {number}: "
                f"{numbered_pages[number].name}, {page.name}"
            )
        numbered_pages[number] = page

    expected_numbers = list(range(1, args.expected_count + 1))
    actual_numbers = sorted(numbered_pages)
    if actual_numbers != expected_numbers:
        missing = sorted(set(expected_numbers) - set(actual_numbers))
        unexpected = sorted(set(actual_numbers) - set(expected_numbers))
        raise SystemExit(
            "Page sequence mismatch. "
            f"Missing={missing or 'none'}; unexpected={unexpected or 'none'}"
        )
    pages = [numbered_pages[number] for number in expected_numbers]

    manifest_path = args.manifest or args.output_pdf.with_suffix(
        args.output_pdf.suffix + ".manifest.json"
    )
    existing = [path for path in (args.output_pdf, manifest_path) if path.exists()]
    if existing and not args.overwrite:
        raise SystemExit(
            "Refusing to overwrite existing output; pass --overwrite: "
            + ", ".join(str(path) for path in existing)
        )

    target_ratio = args.width / args.height
    page_records = []
    hashes: dict[str, list[int]] = {}
    for number, page in enumerate(pages, start=1):
        reader = ImageReader(str(page))
        image_width, image_height = reader.getSize()
        image_ratio = image_width / image_height
        relative_error = abs(image_ratio - target_ratio) / target_ratio
        if relative_error > args.aspect_tolerance:
            raise SystemExit(
                f"Aspect ratio mismatch on page {number} ({page.name}): "
                f"{image_width}x{image_height}, expected ratio {target_ratio:.6f}"
            )
        digest = sha256(page)
        hashes.setdefault(digest, []).append(number)
        page_records.append(
            {
                "page": number,
                "file": page.name,
                "width": image_width,
                "height": image_height,
                "sha256": digest,
            }
        )

    duplicates = [numbers for numbers in hashes.values() if len(numbers) > 1]
    combined_digest = hashlib.sha256(
        "\n".join(
            f"{record['page']}:{record['file']}:{record['sha256']}"
            for record in page_records
        ).encode("utf-8")
    ).hexdigest()

    args.output_pdf.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    temp_pdf = args.output_pdf.with_suffix(args.output_pdf.suffix + ".tmp")
    temp_manifest = manifest_path.with_suffix(manifest_path.suffix + ".tmp")
    page_size = (args.width, args.height)
    pdf = canvas.Canvas(str(temp_pdf), pagesize=page_size, pageCompression=1)
    pdf.setTitle(args.title)
    for page in pages:
        pdf.drawImage(
            ImageReader(str(page)),
            0,
            0,
            width=args.width,
            height=args.height,
            preserveAspectRatio=True,
            anchor="c",
            mask="auto",
        )
        pdf.showPage()
    pdf.save()

    manifest = {
        "title": args.title,
        "page_count": len(page_records),
        "page_size_points": [args.width, args.height],
        "combined_sha256": combined_digest,
        "duplicate_content_pages": duplicates,
        "pages": page_records,
    }
    temp_manifest.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    temp_pdf.replace(args.output_pdf)
    temp_manifest.replace(manifest_path)
    print(f"Wrote {len(pages)} pages to {args.output_pdf}")
    print(f"Manifest: {manifest_path} ({combined_digest})")
    if duplicates:
        print(f"Warning: byte-identical page images found at {duplicates}")


if __name__ == "__main__":
    main()
