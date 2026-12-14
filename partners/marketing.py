"""Partner marketing helpers: QR artwork in PNG/SVG/PDF, printable standees.

These generate print-ready artwork on demand. The destination URL encoded in
the QR is permanent; regenerating the artwork never changes where it resolves.
"""

from io import BytesIO

import qrcode
from qrcode.image.svg import SvgImage


def qr_svg_bytes(destination, box_size=10):
    """Return SVG bytes for a QR encoding `destination`."""
    qr = qrcode.QRCode(image_factory=SvgImage, box_size=box_size, border=2)
    qr.add_data(destination)
    qr.make(fit=True)
    img = qr.make_image()
    data = img.to_string()
    if isinstance(data, str):
        data = data.encode('utf-8')
    return data


def qr_pdf_bytes(destination, label='', partner_id=''):
    """Return PDF bytes containing a print-ready QR standee using reportlab."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas
    from reportlab.graphics.barcode import qr as rl_qr
    from reportlab.graphics.shapes import Drawing
    from reportlab.graphics import renderPDF

    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4
    # Header band.
    c.setFillColorRGB(1.0, 0.48, 0.0)
    c.rect(0, h - 60 * mm, w, 60 * mm, fill=1, stroke=0)
    c.setFillColorRGB(1, 1, 1)
    c.setFont('Helvetica-Bold', 26)
    c.drawCentredString(w / 2, h - 28 * mm, 'FuelConnect')
    c.setFont('Helvetica', 12)
    c.drawCentredString(w / 2, h - 40 * mm, 'Scan to open this pump marketplace')
    # QR code, scaled to ~140mm via a Drawing transform.
    qr = rl_qr.QrCodeWidget(destination)
    bounds = qr.getBounds()
    bw = bounds[2] - bounds[0]
    bh = bounds[3] - bounds[1]
    size = 140 * mm
    d = Drawing(size, size, transform=[size / bw, 0, 0, size / bh, 0, 0])
    d.add(qr)
    renderPDF.draw(d, c, (w - size) / 2, 70 * mm)
    # Caption.
    c.setFillColorRGB(0.12, 0.16, 0.22)
    c.setFont('Helvetica-Bold', 16)
    c.drawCentredString(w / 2, 55 * mm, label or 'Scan & Save')
    c.setFont('Helvetica', 11)
    c.drawCentredString(w / 2, 45 * mm, f'Partner ID: {partner_id}' if partner_id else '')
    c.setFont('Helvetica-Oblique', 9)
    c.drawCentredString(w / 2, 20 * mm,
                        'Every scan is tracked and attributed. Not affiliated with any oil marketing company.')
    c.showPage()
    c.save()
    return buf.getvalue()
