import textwrap
from datetime import date


def _pdf_escape(value):
    """Escape text for a standard PDF Latin-1 literal string."""
    safe = (
        str(value or "")
        .replace("\u20b9", "Rs.")
        .replace("\u2013", "-")
        .replace("\u2014", "-")
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
    )
    safe = safe.encode("latin-1", "replace").decode("latin-1")
    return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _build_lines(checklist, business_profile=None):
    summary = checklist.get_completion_summary()
    lines = [
        ("F2", 16, "Vyapaar Sahayak - Document Checklist"),
        ("F2", 12, checklist.service.name),
        ("F1", 9, f"Official Portal: {checklist.service.official_portal_url}"),
    ]

    if business_profile:
        lines.append(
            (
                "F1",
                9,
                f"Business: {business_profile.business_name} | "
                f"{business_profile.district}, {business_profile.state}",
            )
        )

    lines.append(
        (
            "F1",
            9,
            f"Generated: {date.today().isoformat()} | Progress: "
            f"{summary['completed_count']}/{summary['total_count']} completed "
            f"({summary['completion_percentage']}%)",
        )
    )
    lines.append(("F1", 9, "-" * 86))

    for idx, item in enumerate(checklist.items.all(), start=1):
        check = "[X]" if item.is_completed else "[ ]"
        req_type = item.requirement_type.upper()
        sensitive = " | OFFICIAL PORTAL ONLY" if item.is_sensitive else ""
        header = f"{check} {idx}. {item.name} ({req_type}{sensitive})"
        for wrapped in textwrap.wrap(header, width=82):
            lines.append(("F2", 10, wrapped))

        for wrapped in textwrap.wrap(f"Reason: {item.reason}", width=92):
            lines.append(("F1", 9, f"   {wrapped}"))

        if item.condition_description:
            for wrapped in textwrap.wrap(
                f"When required: {item.condition_description}", width=92
            ):
                lines.append(("F1", 9, f"   {wrapped}"))

        if item.accepted_formats:
            for wrapped in textwrap.wrap(
                f"Accepted format: {item.accepted_formats}", width=92
            ):
                lines.append(("F1", 9, f"   {wrapped}"))

        if item.instructions:
            for wrapped in textwrap.wrap(
                f"Note: {item.instructions}", width=92
            ):
                lines.append(("F1", 9, f"   {wrapped}"))

        if item.notes:
            for wrapped in textwrap.wrap(f"Your note: {item.notes}", width=92):
                lines.append(("F1", 9, f"   {wrapped}"))

        lines.append(("F1", 6, ""))

    lines.append(("F1", 8, "-" * 86))
    for wrapped in textwrap.wrap(
        "Disclaimer: This checklist is preparation guidance only, not legal advice. "
        "Always verify requirements on official government portals and never share "
        "Aadhaar numbers, OTPs, passwords, or bank credentials in AI chat.",
        width=95,
    ):
        lines.append(("F1", 8, wrapped))

    return lines


def generate_checklist_pdf(checklist, business_profile=None):
    """Build a valid multi-page PDF 1.4 byte string with zero external dependencies."""
    lines = _build_lines(checklist, business_profile)

    page_width = 595  # A4 width (pt)
    page_height = 842  # A4 height (pt)
    margin_left = 48
    start_y = 795
    min_y = 52

    pages = []
    current_ops = []
    y = start_y

    for font, size, text in lines:
        line_height = size + 5
        if y - line_height < min_y:
            pages.append("\n".join(current_ops))
            current_ops = []
            y = start_y

        escaped = _pdf_escape(text)
        current_ops.append(
            f"BT /{font} {size} Tf {margin_left} {y} Td ({escaped}) Tj ET"
        )
        y -= line_height

    if current_ops or not pages:
        pages.append("\n".join(current_ops))

    # Assemble PDF objects
    objects = []

    def add_object(body):
        objects.append(body)
        return len(objects)

    catalog_id = add_object("")  # placeholder 1
    pages_id = add_object("")  # placeholder 2
    font1_id = add_object("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    font2_id = add_object("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>")

    page_ids = []
    for content_stream in pages:
        stream_bytes = content_stream.encode("latin-1", "replace")
        content_id = add_object(
            f"<< /Length {len(stream_bytes)} >>\nstream\n"
            f"{content_stream}\nendstream"
        )
        page_id = add_object(
            f"<< /Type /Page /Parent {pages_id} 0 R "
            f"/MediaBox [0 0 {page_width} {page_height}] "
            f"/Resources << /Font << /F1 {font1_id} 0 R /F2 {font2_id} 0 R >> >> "
            f"/Contents {content_id} 0 R >>"
        )
        page_ids.append(page_id)

    kids_str = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects[catalog_id - 1] = f"<< /Type /Catalog /Pages {pages_id} 0 R >>"
    objects[pages_id - 1] = f"<< /Type /Pages /Kids [{kids_str}] /Count {len(page_ids)} >>"

    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]

    for idx, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out.extend(f"{idx} 0 obj\n{body}\nendobj\n".encode("latin-1", "replace"))

    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objects) + 1}\n".encode("latin-1"))
    out.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        out.extend(f"{offset:010d} 00000 n \n".encode("latin-1"))

    out.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("latin-1")
    )

    return bytes(out)
