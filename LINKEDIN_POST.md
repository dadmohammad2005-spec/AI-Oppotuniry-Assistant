# LinkedIn Post - AI Opportunity Assistant (ready to copy)

Honest wording: this is a final-year project in progress. It does not
claim live users or full automation. Copy, adjust the first line if you
like, attach 3-4 screenshots (dashboard, chat, application pack,
calendar), and post.

---

## Main post

Most scholarship posts students see on social media are expired,
incomplete - or fake. And real deadlines get buried in screenshots and
group chats.

So for my final-year project, I am building the AI Opportunity
Assistant: one place where students find verified scholarships,
internships and jobs - checked against the official source before they
ever see them.

What it does:

✅ Verified opportunities only - official links, deadlines, and fully
funded vs partially funded shown separately, never mixed up
✅ A Verification Queue - new leads stay hidden until a human checks
the official university/government/employer page. Blog and social
posts are leads, not proof
✅ Explainable match scoring - every opportunity shows a match % with
reasons, so you know why it fits your profile
✅ Application Pack generator - one click creates an eligibility
checklist, documents list, step-by-step apply guide and a cover-letter
draft you can edit
✅ Chat assistant - ask "best matches for me" or "deadlines this
month" and get answers only from verified data, with official links.
Voice input and spoken answers included
✅ Deadline calendar + alerts, so no deadline is missed quietly

Two design rules I care about most:

🔒 CNIC/passport consent: identity documents are never uploaded
automatically. The system asks for separate permission every time,
showing the organisation, official website and purpose.
🧑‍🎓 Assisted apply, not auto-apply: the system prepares and tracks -
the student always reviews and presses the final Submit themselves.

Built with Python and Django, SQLite, vanilla JavaScript (Web Speech
API for voice), an optional local Ollama model for chat, and the
Telegram Bot API for mobile alerts. No paid APIs - it runs on my
student laptop at zero cost.

What I have learned so far: grounding an assistant in verified data
matters more than making it sound smart, and safety rules belong in
the data model, not just in the UI.

This is my final-year project in progress. Next steps: automatic
discovery from selected official sources (with the same human
verification), free cloud hosting for 24/7 alerts, and document
encryption.

I would love feedback from students and developers: what would make a
tool like this genuinely useful for you?

#SoftwareEngineering #Django #Python #FinalYearProject #EdTech
#Scholarships #WebDevelopment #BuildInPublic #Pakistan

---

## Shorter version

For my final-year project, I am building the AI Opportunity Assistant -
verified scholarships, internships and jobs for students, checked
against official sources before they are ever shown.

It includes explainable match scoring, one-click application packs
(checklist, documents, steps, cover-letter draft), a chat assistant
that answers only from verified data with official links, voice
support, a deadline calendar and mobile alerts.

Two rules by design: CNIC/passport are never uploaded automatically
(separate permission every time), and it is assisted apply - the
student always presses the final Submit themselves.

Built with Python + Django, zero paid APIs, running on a student
laptop. Feedback welcome!

#Django #Python #FinalYearProject #EdTech #Scholarships
#BuildInPublic
