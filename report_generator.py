from pathlib import Path

from reportlab.lib.pagesizes import A4

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer
)

from reportlab.lib.styles import getSampleStyleSheet

from reportlab.lib import colors


BASE_DIR = Path(__file__).resolve().parent

REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(exist_ok=True)


def generate_pdf(
    candidate_name,
    job_title,
    report_text,
    score
):

    safe_name = "".join(
        character
        for character in candidate_name
        if character.isalnum() or character in " _-"
    )

    file_name = f"{safe_name}_interview_report.pdf"

    file_path = REPORT_DIR / file_name


    document = SimpleDocTemplate(
        str(file_path),

        pagesize=A4,

        rightMargin=40,

        leftMargin=40,

        topMargin=50,

        bottomMargin=50
    )


    styles = getSampleStyleSheet()

    story = []


    story.append(
        Paragraph(
            "AI INTERVIEW REPORT",
            styles["Title"]
        )
    )

    story.append(
        Spacer(1, 20)
    )


    story.append(
        Paragraph(
            f"<b>Candidate Name:</b> {candidate_name}",
            styles["Normal"]
        )
    )

    story.append(
        Paragraph(
            f"<b>Job Role:</b> {job_title}",
            styles["Normal"]
        )
    )

    story.append(
        Paragraph(
            f"<b>Overall Score:</b> {score:.2f}/10",
            styles["Normal"]
        )
    )

    story.append(
        Spacer(1, 20)
    )


    for line in report_text.split("\n"):

        line = line.strip()

        if not line:

            story.append(
                Spacer(1, 8)
            )

            continue


        safe_line = (
            line.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )


        story.append(
            Paragraph(
                safe_line,
                styles["BodyText"]
            )
        )

        story.append(
            Spacer(1, 8)
        )


    document.build(story)

    return str(file_path)