"""Seed real opportunities reported to the user on 2026-12-20/21.

Every entry below comes from the Scholarship and Jobs assistant's seen
list, with the official link recorded there. Nothing here is invented.
Always re-check the official page before applying, because deadlines
and rules can change. Run:  python manage.py seed_opportunities
"""
import datetime

from django.core.management.base import BaseCommand

from core.models import Opportunity

D = datetime.date
CHECK = "Check full eligibility, funding and language requirements on the official page before applying."

SEED = [
    dict(kind="scholarship", title="EDISS Erasmus Mundus Joint Master (Engineering of Data-intensive Intelligent Software Systems), 7th intake",
         organisation="EDISS consortium (Abo Akademi University)", country="Europe",
         deadline=D(2027, 1, 12), funding_type="fully",
         funding_detail="Erasmus Mundus full scholarship. " + CHECK,
         eligibility="Master's programme in data-intensive intelligent software systems. " + CHECK,
         official_link="https://www.master-ediss.eu/admission/",
         source="Official programme page, reported 2026-12-20", last_verified=D(2026, 12, 20)),
    dict(kind="scholarship", title="Qatar University Full Scholarship Package, Fall 2027 (MSc in Computing)",
         organisation="Qatar University", country="Qatar",
         deadline=D(2027, 2, 28), funding_type="fully",
         funding_detail="Full Scholarship Package. " + CHECK,
         eligibility="MSc in Computing. " + CHECK,
         official_link="https://www.qu.edu.qa/en-us/newsroom/newsdetails/33938",
         source="Official university page, reported 2026-12-20", last_verified=D(2026, 12, 20)),
    dict(kind="scholarship", title="Stipendium Hungaricum Scholarship Programme 2027/2028",
         organisation="Tempus Public Foundation", country="Hungary",
         deadline=D(2027, 1, 15), funding_type="partially",
         funding_detail="Tuition covered; living stipend is a contribution, not full living costs. " + CHECK,
         eligibility="Hungarian government scholarship programme. " + CHECK,
         official_link="https://stipendiumhungaricum.hu/news/apply-for-the-2027-2028-stipendium-hungaricum-scholarship-programme/",
         source="Official programme page, reported 2026-12-20", last_verified=D(2026, 12, 20)),
    dict(kind="internship", title="Google Summer of Code 2027 (paid contributor programme)",
         organisation="Google", country="Remote / Global",
         deadline=D(2027, 3, 30), funding_type="paid",
         funding_detail="Paid open-source contributor programme; proposals 15-30 March 2027. " + CHECK,
         eligibility="Students and beginners in open source; Python and web skills are useful. " + CHECK,
         official_link="https://summerofcode.withgoogle.com/programs/2027",
         source="Official programme page, reported 2026-12-20", last_verified=D(2026, 12, 20)),
    dict(kind="scholarship", title="DEAI Erasmus Mundus Joint Master in Data Engineering and Artificial Intelligence 2027-2029",
         organisation="DEAI consortium (ULB-led)", country="Europe (Belgium, Spain, Austria, Italy, France)",
         deadline=D(2027, 1, 18), funding_type="fully",
         funding_detail="Erasmus Mundus full scholarship. " + CHECK,
         eligibility="Data Engineering and Artificial Intelligence master's. " + CHECK,
         official_link="https://deai.ulb.be/home/students/admission/",
         source="Official programme page, reported 2026-12-20", last_verified=D(2026, 12, 20)),
    dict(kind="scholarship", title="Clarendon Fund Scholarships via MSc in Advanced Computer Science 2027-28",
         organisation="University of Oxford", country="United Kingdom",
         deadline=D(2027, 1, 6), funding_type="fully",
         funding_detail="Clarendon Fund graduate scholarship. " + CHECK,
         eligibility="MSc in Advanced Computer Science applicants. " + CHECK,
         official_link="https://www.ox.ac.uk/admissions/graduate/courses/msc-advanced-computer-science",
         source="Official university page, reported 2026-12-20", last_verified=D(2026, 12, 20)),
    dict(kind="internship", title="CERN openlab Summer Student Programme 2027 (paid internship)",
         organisation="CERN", country="Switzerland (Geneva)",
         deadline=D(2027, 1, 21), funding_type="paid",
         funding_detail="Paid summer internship. " + CHECK,
         eligibility="Computing students; Python and web development skills relevant. " + CHECK,
         official_link="https://careers.cern/jobs/cern-openlab-summer-student-programme-2027",
         source="Official CERN careers page, reported 2026-12-20", last_verified=D(2026, 12, 20)),
    dict(kind="job", title="Python Developer, TechAbout",
         organisation="TechAbout", country="Pakistan (DHA Lahore)",
         deadline=None, funding_type="paid",
         funding_detail="Job salary - see official page. Deadline not stated.",
         eligibility="Python developer role. " + CHECK,
         official_link="https://www.techabout.com/careers/python-developer",
         source="Official company careers page, reported 2026-12-20", last_verified=D(2026, 12, 20)),
    dict(kind="scholarship", title="AISS Erasmus Mundus Joint Master in Artificial Intelligence for Sustainable Societies, 2027 intake",
         organisation="Tallinn University / Lusofona University Porto / Tampere University",
         country="Estonia / Portugal / Finland",
         deadline=D(2027, 2, 2), funding_type="fully",
         funding_detail="Erasmus Mundus scholarships (10 scholarships reported). " + CHECK,
         eligibility="Artificial Intelligence master's programme. " + CHECK,
         official_link="https://www.tlu.ee/en/dt/aiss",
         source="Official university page, reported 2026-12-21", last_verified=D(2026, 12, 21)),
    dict(kind="internship", title="DESY Summer Student Programme 2027 (paid internship)",
         organisation="DESY", country="Germany (Hamburg and Zeuthen)",
         deadline=D(2027, 1, 31), funding_type="paid",
         funding_detail="Paid summer student programme; reference letter by 16 February 2027. " + CHECK,
         eligibility="Students in computing/science fields. " + CHECK,
         official_link="https://summerstudents.desy.de/",
         source="Official DESY page, reported 2026-12-21", last_verified=D(2026, 12, 21)),
    dict(kind="internship", title="CERN Summer Student Programme 2027 (Member and Non-Member State)",
         organisation="CERN", country="Switzerland (Geneva)",
         deadline=D(2027, 1, 21), funding_type="paid",
         funding_detail="Summer student programme with allowance. " + CHECK,
         eligibility="General CERN summer programme, distinct from CERN openlab. " + CHECK,
         official_link="https://careers.cern/jobs/cern-summer-student-programme-2026-member-and-non-member-state/",
         source="Official CERN careers page, reported 2026-12-21", last_verified=D(2026, 12, 21)),
    dict(kind="job", title="Junior Full Stack Developer, ContentStudio",
         organisation="ContentStudio", country="Pakistan (Bahria Town Phase 4, Rawalpindi)",
         deadline=None, funding_type="paid",
         funding_detail="On-site junior developer job. Deadline not stated.",
         eligibility="Full stack web development role. " + CHECK,
         official_link="https://careers.contentstudio.io/junior-developer-257894/",
         source="Official company careers page, reported 2026-12-21", last_verified=D(2026, 12, 21)),
]


class Command(BaseCommand):
    help = "Load the real opportunities reported on 2026-12-20/21 (safe to run again)."

    def handle(self, *args, **options):
        created = updated = 0
        for item in SEED:
            _, was_created = Opportunity.objects.update_or_create(
                title=item["title"], official_link=item["official_link"],
                defaults={**item, "verified": True},
            )
            created += int(was_created)
            updated += int(not was_created)
        self.stdout.write(self.style.SUCCESS(
            f"Seed complete: {created} created, {updated} updated, {len(SEED)} total."))
