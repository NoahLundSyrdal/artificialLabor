from datetime import date
from pathlib import Path
import random
import textwrap

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def write_pdf(path, title, pages):
    pdf = canvas.Canvas(str(path), pagesize=A4, invariant=1)
    pdf.setTitle(title)
    pdf.setAuthor("Mallow Bend Reading Room")
    width, height = A4
    margin = 58
    font, size, leading = "Helvetica", 11, 16

    for paragraphs in pages:
        text = pdf.beginText(margin, height - margin)
        text.setFont(font, size)
        text.setLeading(leading)
        for paragraph in paragraphs:
            lines = textwrap.wrap(paragraph, width=82) or [""]
            for line in lines:
                if (text.getY() < margin or
                        pdf.stringWidth(line, font, size) > width - 2 * margin):
                    raise ValueError(f"Text does not fit in {path.name}: {line}")
                text.textLine(line)
        pdf.drawText(text)
        pdf.showPage()
    pdf.save()


def main():
    rng = random.Random(27041)
    out = Path("inputs")
    out.mkdir(parents=True, exist_ok=True)

    # Fictional staff names and internally consistent details across the packet.
    clerk, reviewer = rng.sample(["Tavi Neral", "Miri Valen", "Leni Toval"], 2)
    meeting = date(2025, 2, rng.choice([11, 12, 13]))
    opening = date(2025, 3, rng.choice([10, 12, 14]))
    estimate = rng.choice([1250, 1340, 1480])
    paid = estimate - rng.choice([40, 60, 80])
    ref = f"MBR/{meeting:%y}/{rng.randint(10, 39):03d}"
    long_date = lambda d: f"{d.day} {d:%B %Y}"

    docs = [
        ("Reading room - planning note.pdf", "Planning note", [[
            "Mallow Bend Reading Room",
            "Planning note",
            long_date(meeting),
            "",
            f"File reference: {ref}",
            f"Note taken by {clerk}.",
            "",
            "The small room beside the returns desk will be used for the first "
            "paperback exchange. The larger room is to stay open for quiet reading.",
            "",
            f"{reviewer} asked whether the exchange could start on {opening:%d/%m/%y}. "
            "The desk agreed to try that date, provided the loose shelf had been "
            "collected by the previous evening.",
            "",
            f"The allowance for shelf labels and two book crates is Rs. {estimate:,}. "
            "Do not place a second order if the delivery slip is missing. Ask at "
            "the side entrance first.",
            "",
            "The spare key stays at the desk.",
            "The spare key stays at the desk.",
            "",
            "The time for the next review was left open."
        ]]),
        ("Exchange Notice (desk copy).pdf", "Exchange notice", [[
            "A note for readers",
            "",
            f"The paperback exchange opens on {long_date(opening)} at ten in the "
            "morning. Bring one clean copy of a book you have finished and choose "
            "another from the low shelf beside the returns desk.",
            "",
            "You do not need a ticket. If you have not brought a book this time, "
            "you are still welcome to browse. Please leave the narrow aisle clear "
            "for readers going through to the back room.",
            "",
            "Write the title on a slip before leaving your copy. Please do not "
            "write your adress or telephone number on the slip.",
            "",
            "Books with loose pages can be left in the repair tray. They should "
            "not be put back on the exchange shelf until the paste has dried.",
            "",
            f"Questions on the day can be left with {clerk} at the returns desk."
        ]]),
        ("MBR Handover 02.pdf", "Exchange handover", [[
            "Exchange handover",
            f"Morning entry, {opening:%d.%m.%Y}",
            "",
            f"I found both crates under the notice board. The folded receipt showed "
            f"Rs {paid}.00 paid against the label and crate allowance. I have put "
            "the receipt inside the blue cover, not in the cash drawer.",
            "",
            "Receipt number:",
            "",
            "There was no number in the corner of the receipt. The space above "
            "has been left empty until the supplier sends a copy.",
            "",
            "One crate was marked RETURN in pencil. That crate is for damaged "
            "copies only. The plain crate is for the afternoon exchange.",
            "",
            f"Morning desk: {clerk}"
        ], [
            "Exchange handover",
            f"Closing entry, {opening:%d %b %Y}",
            "",
            "The plain crate was full by half past four. Two readers left notes "
            "asking for a later session, but neither could stay to discuss a time.",
            "",
            f"I checked the blue cover against file {ref}. The unused balance is "
            f"Rs. {estimate - paid}. No further supplies have been requested.",
            "",
            "Leave the plain crate by the low shelf.",
            "Leave the repair crate by the high shelf.",
            "",
            "The loose shelf mentioned in the planning note has been collected. "
            "Only the small packet of unused labels remains behind the desk.",
            "",
            f"Closing desk: {reviewer}"
        ]])
    ]

    for filename, title, pages in docs:
        path = out / filename
        write_pdf(path, title, pages)
        print(path)


if __name__ == "__main__":
    main()
