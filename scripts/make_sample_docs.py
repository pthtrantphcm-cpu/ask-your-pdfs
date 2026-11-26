"""Generate the demo PDFs for a fictional company, so the repo ships with documents that are safe to publish.

Run:  python scripts/make_sample_docs.py
"""
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer

OUT = Path(__file__).resolve().parent.parent / "sample_docs"
COMPANY = "Northwind Example Co. (fictional company for demo purposes)"

DOCS = {
    "employee_handbook.pdf": ("Employee Handbook", [
        ("Working hours", [
            "Standard working hours are 8:30 to 17:30, Monday to Friday, with a one-hour lunch break.",
            "Core hours, when everyone must be reachable, are 10:00 to 15:00. Outside core hours, staff may "
            "start up to one hour earlier or later with their manager's agreement.",
        ]),
        ("Annual leave", [
            "Full-time employees receive 15 days of paid annual leave per calendar year. After five years of "
            "service this increases to 18 days.",
            "Leave requests of three days or more must be submitted in the HR portal at least 10 working days "
            "in advance. Shorter requests need two working days' notice.",
            "Up to 5 unused days may be carried over to the next year and must be used before 31 March. "
            "Days beyond that are forfeited and are not paid out.",
        ]),
        ("Sick leave", [
            "Employees may take up to 30 days of paid sick leave per year. For absences longer than two "
            "consecutive days, a medical certificate must be uploaded to the HR portal within five days of returning.",
        ]),
        ("Remote work", [
            "Employees who have completed probation may work remotely up to two days per week. Remote days are "
            "agreed with the line manager and recorded in the team calendar.",
            "Fully remote arrangements require approval from the department head and HR, and are reviewed every six months.",
        ]),
        ("Probation", [
            "The probation period is 60 days for all roles. A review meeting is held in the final week of "
            "probation, and the outcome is confirmed in writing.",
        ]),
    ]),
    "expense_and_travel_policy.pdf": ("Expense and Travel Policy", [
        ("Approval limits", [
            "Expenses up to 2,000,000 VND per claim can be approved by the line manager. Claims between "
            "2,000,000 and 10,000,000 VND need the department head. Anything above 10,000,000 VND needs the finance director.",
        ]),
        ("Receipts and deadlines", [
            "Claims must be submitted within 30 days of the expense, with a VAT invoice or receipt for every item. "
            "Claims older than 60 days are not reimbursed.",
            "Lost receipts may be replaced by a signed declaration for items under 200,000 VND, no more than twice per year.",
        ]),
        ("Business travel", [
            "Domestic flights must be booked in economy class through the company travel agent at least seven days ahead.",
            "The daily allowance for domestic travel is 400,000 VND for meals and incidentals. Hotels are "
            "reimbursed up to 1,500,000 VND per night in Hanoi and Ho Chi Minh City, and 1,000,000 VND elsewhere.",
            "International travel requires approval from the CEO before booking.",
        ]),
        ("Mileage", [
            "Use of a personal car for business is reimbursed at 5,000 VND per kilometre, based on the shortest route.",
        ]),
    ]),
    "it_security_policy.pdf": ("IT Security Policy", [
        ("Passwords and sign-in", [
            "Passwords must be at least 14 characters long. Multi-factor authentication is required for email, "
            "VPN and every system that holds customer data.",
            "Passwords must never be shared, written down, or reused across systems. Use the company password manager.",
        ]),
        ("Devices", [
            "Company laptops must have full-disk encryption and automatic screen lock after 5 minutes of inactivity.",
            "Personal devices may access email only through the approved mobile app, and must have a screen lock enabled.",
        ]),
        ("Reporting incidents", [
            "Suspected phishing emails must be reported with the Report button in the mail client, not forwarded.",
            "Lost or stolen devices must be reported to the IT helpdesk within one hour, by phone at extension 1234 "
            "or by email to it-help@northwind.example.",
        ]),
        ("Data handling", [
            "Customer data must not be copied to USB drives or personal cloud storage. Files containing personal "
            "data are shared only through the company document system, with access limited to named people.",
        ]),
    ]),
}


def main() -> None:
    OUT.mkdir(exist_ok=True)
    styles = getSampleStyleSheet()
    for name, (title, sections) in DOCS.items():
        story = [Paragraph(title, styles["Title"]), Paragraph(COMPANY, styles["Italic"]), Spacer(1, 18)]
        for i, (heading, paras) in enumerate(sections):
            if i and i % 2 == 0:
                story.append(PageBreak())   # spread sections over pages so citations show real page numbers
            story.append(Paragraph(heading, styles["Heading2"]))
            story += [Paragraph(p, styles["BodyText"]) for p in paras]
            story.append(Spacer(1, 12))
        SimpleDocTemplate(str(OUT / name), pagesize=A4, title=title).build(story)
        print("wrote", OUT / name)


if __name__ == "__main__":
    main()
