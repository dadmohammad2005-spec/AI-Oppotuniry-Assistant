# AI Opportunity Assistant

> ## COMPLETE EDITION v1.2 - definitive version, sab kuch ek hi ZIP mein
>
> **Chalana sab se asaan hai: purane folder delete karein, is ZIP ko
> Extract karein, folder `opportunity-assistant-complete` khol kar
> `RUN.bat` par double-click karein. Bas.** Pehli dafa setup hoga
> (environment, packages, database, 12 verified opportunities), phir
> browser khud khul jayega: http://127.0.0.1:8000 -
> `START_HERE.txt` mein bhi yehi short Roman Urdu guide hai.
>
> **Sahi version ki pehchan:** login page aur left menu ke neeche sabz
> badge **"Complete Edition v1.2"**, left menu mein alag sections
> **Scholarships | Internships | Jobs | All Opportunities** (har ek ke
> saath count), har page ke neeche right corner par bara sabz
> **Call Assistant** button, aur garam rang (cream, emerald, amber,
> rose, violet) - har jagah blue nahi.
>
> **Complete Edition mein naya:**
> - **Alag sections:** Scholarships, Internships aur Jobs ke apne
>   pages (official link, match %, deadline, Prepare & Submit button),
>   Dashboard ke cards bhi seedha unhi sections mein le jate hain.
> - **Awaz wali notification:** nayi verified scholarship/internship/job
>   par, site khuli ho to, pleasant chime bajta hai, awaz mein elan hota
>   hai ("New Scholarship: ...") aur toast popup aata hai View link ke
>   saath. Upar **Sound / Voice** switches hain (choice yaad rehti hai),
>   Notifications page par **Test sound & voice** button hai, aur
>   browser notification ki ijazat bhi wahi se milti hai. Har 30 second
>   mein khud check hota hai, page refresh nahi karna parta.
> - **Call Agent har jagah:** left menu ke upar aur har page par
>   floating sabz **Call Assistant** button - bol kar masla batayein,
>   jawab awaz mein milega (Chrome/Edge, mic ki ijazat chahiye).
> - Baaki sab pehle wala complete hai: documents ke 9 khane,
>   Prepare & Submit CNIC consent ke saath, chat + Send button,
>   verification queue, deadline calendar, Telegram mobile
>   notifications page.
>
> **Agar RUN.bat na chale to commands line by line (VS Code terminal):**
>
> py -m venv venv
> .\venv\Scripts\Activate.ps1
> pip install -r requirements.txt
> python manage.py migrate
> python manage.py seed_opportunities
> python manage.py runserver
>
> Phir browser mein http://127.0.0.1:8000 kholein aur
> "Complete Edition v1.2" badge check karein.


> ## FINAL VERSION - one ZIP, everything complete
>
> **Chalana sab se asaan hai: `RUN.bat` par double-click karein. Bas.**
> Pehli dafa setup hoga (environment, packages, database, 12 verified
> opportunities), phir browser khud khul jayega:
> http://127.0.0.1:8000 - `START_HERE.txt` mein bhi yehi short guide hai.
>
> **Final version mein naya:**
> - **Document slots** - CV, Transcript, Degree, CNIC, Passport, Photo,
>   IELTS, Recommendation, Other. Har slot par Uploaded/Missing, View,
>   Download, Replace, Delete. PDF/JPG/PNG/DOC/DOCX, max 10 MB.
>   Dashboard aur Profile par document completeness %.
> - **Prepare & Submit flow** - har opportunity par bara button.
>   Step 1 profile + eligibility checklist, Step 2 required/recommended
>   documents (missing par Upload link), Step 3 editable cover letter,
>   Step 4 CNIC/passport consent checkbox (sirf is opportunity/institution
>   ke liye, default unticked) aur bara **Submit Application** button.
>   Submit par application tracker mein Submitted + date/time record hota
>   hai, complete pack (.zip: pack text, cover letter, selected documents)
>   download hota hai, aur success page par official website ka button
>   milta hai. Duplicate submission blocked hai.
> - **Honest rule:** external portals par aap ka apna account aur aakhri
>   click chahiye hota hai, is liye system wahan khud chupke se submit
>   nahi karta aur CNIC/passport kabhi auto-upload nahi hota.
>
> **Demo steps:** Register -> Profile complete karein -> Documents page
> par CV + Transcript upload karein -> koi scholarship kholein ->
> **Prepare & Submit** -> sab check karein -> **Submit Application** ->
> pack download karein -> official website par final step complete karein.
>
> **Agar RUN.bat na chale to commands line by line (VS Code terminal):**
>
> py -m venv venv
> .\venv\Scripts\Activate.ps1
> pip install -r requirements.txt
> python manage.py migrate
> python manage.py seed_opportunities
> python manage.py runserver
>
> Phir browser mein http://127.0.0.1:8000 kholein.

> **Phase 2.2 - Voice Call + easy Telegram mobile notifications.**
> A big green **Call Assistant** button (sidebar, top bar and chat page)
> opens a real call screen: pulsing avatar, Listening / Thinking /
> Speaking status, live transcript with official links, mute and End
> Call. Speak your problem, the assistant answers by voice and keeps
> listening. New **Mobile Notifications** page shows Telegram status
> and has **Send test notification** and **Send pending notifications
> now** buttons, with step-by-step setup inside the page. Preview
> images are in the `screenshots/` folder.
>
> **Phase 2.2 chalanay ke steps (Roman Urdu):** purana server Ctrl+C se
> band karo. `opportunity-assistant-phase2-2.zip` ko `AI opportunity`
> folder mein Extract karo. Purane folder se `db.sqlite3` (aur `media`
> agar hai) copy karke `opportunity-assistant-phase2-2` mein daalo.
> VS Code mein File > Open Folder se `opportunity-assistant-phase2-2`
> kholo (left side `manage.py` nazar aana chahiye). Terminal mein
> line by line:
>
> ..\venv\Scripts\activate
> pip install -r requirements.txt
> python manage.py migrate
> python manage.py seed_opportunities
> python manage.py runserver
>
> Phir Chrome mein http://127.0.0.1:8000 kholo aur Ctrl+F5 dabao.
> Left side par sab se upar sabz (green) **Call Assistant** button
> nazar aayega - usi par click karke call shuru karo. Mobile
> notifications ke liye left menu mein **Mobile Notifications** page
> kholo, wahan saaray steps likhay hain.

**A verified scholarship, internship and job assistant for students -
with match scoring, deadline alerts, application packs and a chat that
answers only from verified data.**

Final-year Software Engineering project (in progress). Built with
Python and Django. Designed for students in Pakistan who are tired of
fake scholarship posts, missed deadlines and scattered documents.

## Why I built this

Every week, students see dozens of scholarship and job posts on social
media. Many are expired, incomplete or simply fake - and real
opportunities are missed because deadlines are buried in screenshots
and group chats. I wanted one place where every opportunity is checked
against its official source before a student ever sees it.

## Key features

- **Verified opportunities only** - scholarships, internships and jobs
  with official links, deadlines, funding type (fully vs partially
  funded shown separately) and eligibility.
- **Verification Queue** - new leads stay hidden until a human checks
  the official university/government/employer page. Blog and social
  links are treated as leads, never as proof. Duplicate detection included.
- **Explainable match scoring** - every opportunity shows a match % with
  reasons (skills, interests, funding, location, deadline), so students
  know *why* something is recommended.
- **Application Pack generator** - one click creates an eligibility
  checklist, required-documents list, step-by-step apply guide and an
  editable cover-letter draft, downloadable as a text file.
- **Chat assistant** - ask "best matches for me", "deadlines this
  month" or "fully funded scholarships". Answers come only from the
  verified database, always with official links. Voice input and
  spoken answers included. Optional local Ollama model can rephrase
  answers without changing facts or links.
- **Voice Call mode** - tap **Call Assistant** and talk like a real
  phone call: speak your problem (English or Urdu), hear the answer,
  see the live transcript with official links. Browser Web Speech
  API, no paid service.
- **Deadline calendar + mobile notifications** - opportunities
  grouped by month, 30/14/7-day deadline alerts, and Telegram alerts
  straight to the student's mobile, with an in-app setup page and
  test button.
- **Document vault with consent rules** - CV, transcript, CNIC and
  passport stored once. CNIC/passport are always "restricted" and are
  never uploaded automatically.
- **Assisted apply, not auto-apply** - the system prepares and tracks;
  the student always reviews and presses the final Submit themselves.

## Screenshots

> Screenshots coming soon: dashboard, opportunities, chat assistant,
> application pack and deadline calendar. (Add images in a
> `screenshots/` folder and link them here before posting publicly.)

## Tech stack

- Python, Django 5, SQLite (PostgreSQL-ready)
- HTML, CSS, vanilla JavaScript (Web Speech API for voice)
- Rule-based grounded chat + optional local Ollama (`qwen2.5-coder:3b`)
- Telegram Bot API for mobile notifications (standard library only)
- No paid APIs - runs on a student laptop (8 GB RAM) at zero cost

## How to run

```
py -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_opportunities
python manage.py runserver
```

Then open http://127.0.0.1:8000 and register. Full step-by-step setup
(in Roman Urdu) is in the guide below.

## Safety & privacy design

- **Verified sources first:** an opportunity is trusted only after its
  official page is checked. Unverified leads never reach students.
- **CNIC consent:** identity documents are restricted by design. The
  system asks for separate permission before every use, showing the
  organisation, official website and purpose. No silent uploads, ever.
- **Assisted apply:** automation prepares, the human decides. The final
  Submit is always pressed by the student on the official website.
- **Honest funding labels:** fully funded and partially funded are
  never mixed up, so students can plan real costs.

## Roadmap

- [x] Verified opportunity database, match scoring, deadline alerts
- [x] Application packs, verification queue, deadline calendar
- [x] Voice chat + optional local LLM rephrasing (Ollama)
- [ ] Automatic discovery from selected official sources (with the
      same human verification queue)
- [ ] Free cloud hosting for 24/7 notifications
- [ ] Document encryption at rest

---

# AI Opportunity Assistant - Phase 2

Phase 2 mein naya (sab kuch chalta hua, test kiya hua):

1. **Light, bright professional design** - halka roshan background, safed
   cards, neelay/jamni/cyan rangon walay gradient, har stat card ka apna
   rang, khoobsurat hero section. Design 100% local CSS hai - koi internet,
   font ya image download nahi hoti, slow net par bhi foran khulta hai.
2. **Site ke andar sab kuch sirf English mein hai** - chat ke jawab bhi
   English mein aate hain. Chat tumhare Roman Urdu aur Urdu sawal samajh
   leti hai, jawab English mein deti hai.
3. **Chat mein bara saaf "Send" button** - input ke saath hamesha nazar
   aata hai, desktop aur mobile dono par. Enter dabane se bhi message
   chala jata hai.
4. **Application Pack generator** - kisi bhi opportunity par
   "Generate Application Pack" dabao: eligibility checklist (OK / Missing /
   Check), documents list, step-by-step apply steps official link ke saath,
   aur tumhari profile se bana cover-letter draft jo tum edit kar sakte ho.
   Pack `.txt` file mein download bhi hota hai. CNIC/passport kabhi
   khud-ba-khud upload nahi hota, final Submit hamesha tum khud dabate ho.
5. **Verification Queue** - nayi opportunity ka lead add karo, wo
   "pending verification" mein chhupa rehta hai (Opportunities, Chat aur
   Notifications mein nazar nahi aata) jab tak tum official page khol kar
   khud check karke Verify na kar do. Blog/social link sirf lead hai,
   verify nahi ho sakta. Duplicate par warning aati hai.
6. **Smarter chat** - naye sawal samajhti hai: "best matches for me",
   "what is new today?", "how many scholarships are there?",
   "scholarships in Germany", "deadlines this month",
   "fully funded vs partially funded difference", "how do I apply?"
   (Roman Urdu mein bhi: "mere liye best", "aaj kya naya hai",
   "kitni scholarships hain", "apply kaise karoon").
7. **Deadline Calendar page** - mahine ke hisab se deadlines, rang walay
   "days left" nishan ke saath.
8. **Profile completeness meter** dashboard par - kitni profile mukammal
   hai aur kya baqi hai, taake match score behtar ho.
9. **Ollama-ready chat (optional, baad mein)** - agar kabhi Ollama install
   karo to chat jawab ko local model se behtar alfaz mein likh sakti hai.
   Na ho to koi masla nahi, jawab waisa hi aata hai. Neeche guide hai.

**Telegram wala setup sab se aakhir mein aaram se kar sakte ho** - abhi
Telegram download karne ki zaroorat nahi. Guide is file ke aakhir mein hai.

## Phase 2 upgrade - Roman Urdu steps (account aur data mehfooz rahega)

Tumhare laptop par bahar wala folder `AI opportunity` hai (jis mein `venv`
hai) aur andar code wala folder hai. Upgrade is tarah karo, commands
line by line:

1. Agar server chal raha hai to terminal mein **Ctrl + C** daba kar band karo.
2. Nayi ZIP `opportunity-assistant-phase2.zip` ko `AI opportunity` folder
   mein rakho aur **Extract All** karo. Naya folder
   `opportunity-assistant-phase2` ban jayega.
3. Purane code walay folder se ye cheezein copy karke naye folder
   `opportunity-assistant-phase2` mein paste karo (replace poochhe to
   haan kehna):
   - `db.sqlite3`  (isi mein tumhara account, profile aur data hai)
   - `media` folder (agar hai to; upload ki hui documents)
4. VS Code mein **File > Open Folder** se naya folder
   `opportunity-assistant-phase2` kholo. Left side par `manage.py`
   nazar aana chahiye.
5. **Terminal > New Terminal** kholo aur ye commands ek ek karke chalao,
   har command ke baad Enter dabao:

   ```
   ..\venv\Scripts\activate
   pip install -r requirements.txt
   python manage.py migrate
   python manage.py seed_opportunities
   python manage.py runserver
   ```

   Agar `..\venv` wali command error de, to naya venv bana lo, line by line:

   ```
   py -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   python manage.py migrate
   python manage.py seed_opportunities
   python manage.py runserver
   ```

6. Chrome mein http://127.0.0.1:8000 kholo aur apne purane
   username/password se **Login** karo. Naya light bright design samne hoga.

## Phase 2 ki nayi cheezein test karo (ek ek karke)

1. **Design + Send button:** Dashboard dekho - halka roshan design, rang
   walay cards. Phir **Chat Assistant** kholo: input ke saath bara **Send**
   button nazar aana chahiye. Sawal likh kar Send dabao, phir Enter se bhi
   try karo. Roman Urdu mein poochho "mere liye best kya hai?" - jawab
   English mein aayega.
2. **Application Pack:** **Opportunities** mein kisi scholarship ko kholo,
   **Generate Application Pack** dabao. Checklist, documents, steps aur
   cover letter dekho. Cover letter mein kuch likh kar **Save cover
   letter** dabao, phir **Download pack (.txt)** se file download karo.
3. **Verification Queue:** Sidebar mein **Verification Queue** kholo.
   Ek test lead add karo (koi bhi https official link). Dekho ke wo
   **Opportunities** list mein nazar nahi aata. Phir queue mein wapas aa
   kar **Verify** dabao - ab wo list aur chat mein nazar aayega.
   Ek blog/facebook link wala lead bhi try karo - wo verify nahi hoga,
   system kahega ye sirf lead hai.
4. **Deadline Calendar:** Sidebar mein **Deadline Calendar** kholo.
   Mahine ke hisab se deadlines aur rang walay days-left nishan dekho.
   Type filter bhi try karo.
5. **Profile meter:** Dashboard par "Profile completeness" dekho. Jo
   fields baqi hain (masalan CGPA) wo **Profile** mein bharo, meter 100%
   ho jayega.
6. **Chat ke naye sawal:** "what is new today?", "how many scholarships
   are there?", "scholarships in Germany", "deadlines this month",
   "fully funded vs partially funded difference", "how do I apply?"

## Ollama chat (optional - ye baad mein, aaram se)

Abhi zaroori nahi hai. Jab Ollama download/install ho jaye:

1. Model download karo (ek dafa, takreeban 1.9 GB - slow net par waqt lagega):

   ```
   ollama pull qwen2.5-coder:3b
   ```

2. VS Code terminal mein server chalane se pehle ye do commands chalao:

   ```
   $env:OLLAMA_URL="http://127.0.0.1:11434"
   $env:OLLAMA_MODEL="qwen2.5-coder:3b"
   python manage.py runserver
   ```

3. Chat ab jawab ko local model se behtar alfaz mein likhegi, lekin facts
   aur official links wohi rahenge jo database mein hain. Ollama band ho
   ya model na ho to chat khud-ba-khud purane tareeqay se jawab degi -
   kabhi rukegi nahi.

---

## Project ki bunyadi maloomat

Final-year project: scholarships, internships and jobs with verified
official links, match scores, notifications, a document vault with CNIC
consent rules, an application tracker and packs, a verification queue,
and a chat that answers from the database. Assisted apply only: the
system prepares and tracks, **you** press the final Submit on the
official website.

Seed data = 12 real opportunities reported on 20-21 Dec 2026 with their
official links (EDISS, Qatar University, Stipendium Hungaricum, Google
Summer of Code, DEAI, Oxford Clarendon, CERN openlab, TechAbout, AISS,
DESY, CERN Summer, ContentStudio). Always re-check the official page
before applying; deadlines and rules can change.

### Safety rules built in

- Only **verified** opportunities (checked against the official page)
  appear in the list, chat, calendar and notifications. Leads wait in
  the Verification Queue.
- CNIC/passport are always **Restricted** in the vault and are never
  auto-uploaded. Every application needs your separate permission.
- The system never submits an application. Marking "Submitted by me"
  requires your explicit confirmation tick.
- Fully funded and partially funded are always shown separately.
- Never pay anyone for a scholarship, internship or job.

### Honest limits (sachi baat)

- Abhi live scraping nahi hai - nayi opportunities Verification Queue
  se manually add/verify hoti hain. Ye jaan boojh kar safe tareeqa hai:
  jhooti opportunity kabhi khud se andar nahi aati.
- Cover letter ek draft hai - submit karne se pehle parh kar apne
  alfaz mein theek karna lazmi hai.
- Chat database ke verified data se jawab deti hai; Ollama sirf alfaz
  behtar karta hai, nayi maloomat nahi banata.
- Mobile notifications (Telegram) tab jati hain jab laptop on ho aur
  command schedule par chale. 24/7 ke liye aage free hosting lagegi.

---

## Telegram mobile notifications - ab app ke andar bhi hai

Phase 2.2 mein left menu mein **Mobile Notifications** page hai. Wahan
status, saaray steps aur test button milta hai. Neeche walay steps bhi
wahi hain, jo asan lage wo karo.

## 4. Mobile par notifications - free Telegram bot (ek dafa setup)

Ye bilkul free hai. Sirf ek dafa 5 minute lagenge:

1. Mobile par Telegram kholo aur **@BotFather** search karo.
2. BotFather ko `/newbot` bhejo. Bot ka naam rakho, phir username rakho jo
   `bot` par khatam ho (masalan `my_opportunity_bot`).
3. BotFather tumhein ek **token** dega (lambi si key). Ye token sirf tumhara
   hai - **kisi chat mein paste mat karna**, mujhe bhi nahi.
4. Telegram mein apne naye bot ko kholo aur **Start** dabao (koi bhi message
   bhej do). Ye lazmi hai, warna bot tumhein message nahi bhej sakta.
5. Apni **chat id** maloom karo: Telegram mein **@userinfobot** ko message
   karo, wo tumhari id bata dega (sirf numbers honge).

Phir laptop par, project folder ke terminal (PowerShell) mein ye chalao.
Token aur chat id apni wali likhna:

```
$env:TELEGRAM_BOT_TOKEN="yahan-apna-token"
$env:TELEGRAM_CHAT_ID="yahan-apni-chat-id"
python manage.py test_telegram
```

Mobile par test message aa jaye to setup ho gaya. Phir asal notifications
bhejne ke liye:

```
python manage.py send_notifications
```

Ye command nayi opportunities aur 30/14/7 din wali deadline alerts mobile par
bhejti hai. Jo alert ek dafa bhej diya, wo dobara nahi bhejti.

### Rozana automatic bhejna (Windows Task Scheduler)

1. Pehle token/chat id ko permanent karo taake har terminal aur scheduler
   unhein dekh sake. PowerShell mein ek dafa chalao, phir terminal band karke
   dobara kholo:

   ```
   setx TELEGRAM_BOT_TOKEN "yahan-apna-token"
   setx TELEGRAM_CHAT_ID "yahan-apni-chat-id"
   ```

2. Windows mein **Task Scheduler** kholo > **Create Basic Task** > naam rakho
   `Opportunity Notifications` > **Daily** select karo > waqt rakho
   (masalan subah 9:40) > **Start a program** select karo.
3. Program/script mein apne venv ka python do, masalan:
   `C:\Users\TumharaNaam\Desktop\AI opportunity\venv\Scripts\python.exe`
4. "Add arguments" mein likho: `manage.py send_notifications`
5. "Start in" mein project folder ka path do, masalan:
   `C:\Users\TumharaNaam\Desktop\AI opportunity\opportunity-assistant-phase1-2`
6. Finish karo. Ab rozana us waqt command khud chalegi aur nayi alerts mobile
   par aa jayengi.

**Sachai wali baat:** notifications sirf tab bheji jayengi jab laptop on ho
aur command chale (manually ya Task Scheduler se). Laptop band ho to us din
ki notification agle dafa command chalne par aa jayegi, gum nahi hogi.
Asli 24/7 system (laptop band ho tab bhi) ke liye app ko online free hosting
par dalna hoga - ye Phase 2 mein karein ge.

## 5. Laptop par browser notifications

Notifications page par **"Browser notifications on karo"** button hai.
Dabao, browser ijazat maange to **Allow** karo. Phir jab bhi notifications
page kholo ge aur nayi alerts hongi, laptop par popup notification aayegi.
Ye bhi Chrome/Edge mein behtar chalta hai.


---

# Phase 2.2 - Voice Call + Mobile Notifications (Roman Urdu guide)

## 1. Upgrade karo (account aur data mehfooz rahega)

Purana server Ctrl+C se band karo. Nayi ZIP `AI opportunity` folder mein
Extract karo. Purane folder se `db.sqlite3` (aur `media` agar hai) copy
karke `opportunity-assistant-phase2-2` folder mein daalo. VS Code mein
File > Open Folder se `opportunity-assistant-phase2-2` kholo. Terminal
mein line by line:

..\venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_opportunities
python manage.py runserver

Phir Chrome mein http://127.0.0.1:8000 kholo aur Ctrl+F5 dabao.

## 2. Voice Call test karo (call wala button)

1. Left menu ke sab se upar sabz **Call Assistant** button dabao.
   (Yehi button upar wali patti aur Chat page par bhi hai.)
2. **Start Call** dabao. Chrome microphone ki ijazat mangay ga - **Allow** dabao.
3. Jab screen par **Listening...** aaye, bol kar sawal poochho, masalan:
   "nearest deadlines" ya "jobs in Pakistan".
4. Assistant **Thinking...** ke baad **Speaking...** mein awaz se jawab
   degi, aur jawab neeche transcript mein official links ke saath bhi
   nazar aayega.
5. Jawab ke baad wo khud dobara sunna shuru kar degi. Jitni dafa chaho
   sawal poochho. Khatam karne ke liye **End Call** dabao.
6. **Mute** button se microphone band/chalu hota hai. Upar se language
   English ya Urdu (Pakistan) select kar sakte ho. Call ke darmiyan
   neeche likh kar bhi sawal bhej sakte ho.

**Sachi baat:** call ki awaz Chrome/Edge ke andar walay system se aati
hai, is liye awaz ki quality browser par hai. Firefox mein voice call
nahi chalegi - Chrome ya Edge use karo. Jawab hamesha English mein
hoga aur sirf verified data se hoga, official links ke saath.

## 3. Telegram mobile notifications setup (line by line)

Pehle mobile mein Telegram download karke sign in karo. Phir:

1. Telegram mein **@BotFather** search karke kholo, `/newbot` bhejo.
2. Bot ka naam rakho, phir username rakho jo `bot` par khatam ho.
3. BotFather ek **token** dega. Ye secret hai - **kisi chat mein paste
   mat karna, mujhe bhi nahi.** Sirf apne laptop mein lagana hai.
4. Apne naye bot ko khol kar **Start** dabao.
5. **@userinfobot** ko message karo, wo tumhari **chat ID** bata dega.
6. Laptop par VS Code ke Terminal mein ye do commands line by line
   chalao (apna token aur chat ID likhna):

setx TELEGRAM_BOT_TOKEN "yahan-apna-token"
setx TELEGRAM_CHAT_ID "yahan-apni-chat-id"

7. VS Code band karke dobara kholo (taake nayi settings load hon),
   server dobara chalao.
8. App mein left menu se **Mobile Notifications** page kholo. Upar
   **Connected** likha aana chahiye. **Send test notification** dabao -
   mobile par Telegram message aa jayega.
9. Phir **Send pending notifications now** dabao, saari nayi alerts
   mobile par chali jayengi.

Rozana automatic bhejne ke liye Windows Task Scheduler wala tareeqa
upar "Rozana automatic bhejna" mein likha hai, wahi use karo. Command
yehi hai:

python manage.py send_notifications

**Sachi baat:** notification sirf tab jayegi jab laptop on ho aur
command chale ya tum button dabao. Laptop band ho to alerts gum nahi
hotay, agli dafa bhej diye jatay hain. Asli 24/7 ke liye aage free
hosting lagegi. Token kabhi kisi ke saath share mat karna.
