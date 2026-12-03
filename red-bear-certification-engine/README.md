# Red Bear AI Digital Academy: Certification Engine

A mobile app for tablets and smartphones that guides users through preparing for technical certifications from major vendors and certification bodies.

Customers buy the app through Google Play and the Apple App Store.

## Requirements

### Product

- Native-quality app for Android and iOS, supporting both phones and tablets.
- Guides a user through preparation for a chosen certification, step by step.
- Distributed as a paid app via Google Play and the Apple App Store.

### Certification library

- Covers vendors and bodies including: Microsoft, Amazon (AWS), Google, Cisco, ISEB, ISACA, Anthropic, OpenAI, TOGAF (The Open Group), and the Python Institute.
- For each vendor, holds the list of exams offered.
- For each exam, holds its exam objectives.
- Maintained automatically: a monthly job re-reads each vendor's website and flags:
  - new certifications and exams,
  - exams whose titles or objectives have changed,
  - announced retirements,
  - exams that have dropped off the vendor's list.

### Admin portal (planned)

- A web portal for the admin team to oversee and manage the catalogue.
- Review flags raised by the monthly refresh and acknowledge or act on them.
- Browse vendors, exams, and objectives, and correct data where the scraper is wrong.
- Enable or disable vendors and sources, and trigger a manual refresh.
- Requires sign-in restricted to admin staff. Authentication approach and hosting still to be decided.

## Authentication and access

Every user must be authenticated. There are no anonymous or shared-password accounts.

| User | Identity provider | Access |
| --- | --- | --- |
| System admins | Microsoft Entra ID (internal tenant) | Admin portal: catalogue, flags, manual refresh, system settings |
| Course developers | Microsoft Entra ID (internal tenant) | Course developer portal: research, drafts, review, pathways, publish for sign-off |
| Students | Customer identity (Entra External ID, see below). Sign in with a Microsoft, Apple, Google or Facebook account | Student app only |

- Admins and developers sign in with their internal Entra ID account. Access is granted by Entra ID app roles (`SystemAdmin`, `CourseDeveloper`), not by email lists in the code.
- Portal sign-in uses the OpenID Connect authorization code flow with PKCE. Tokens are validated server-side for issuer, audience, expiry and role claims.
- Sign-out ends the portal session and clears local data for that device. Drafts and decisions stay on the server.
- Backend: the manual refresh endpoint (`POST /api/refresh`) currently uses a function key. It should accept only callers with the `SystemAdmin` app role, using Entra ID authentication on the Function App. The monthly timer does not need a user.
- Students authenticate through a customer identity tenant. They choose one of: Microsoft account, Apple ID, Google account or Facebook account. The student app receives tokens from the same tenant, so one student account works across phone and tablet.
  - Use Microsoft Entra External ID. Azure AD B2C is no longer offered to new customers, so it should not be used for a new build. Confirm the tenant setup and that each social provider is supported there before building.
  - Facebook sign-in needs a Meta app and its review process. Apple sign-in needs an Apple developer account and a Sign in with Apple service ID. Plan for both before release.
  - Students do not get staff app roles. Their access is set by the student app's own entitlement check, based on which packs they have bought.
- Do not store passwords for students. Account recovery and social account linking are handled by the identity provider.
- Prototype: the portal mockup simulates Entra ID sign-in with a role picker. No real tokens are issued.

## Student subscriptions and billing

Students pay through Stripe. Access to training and practice exams depends on an active subscription.

### Plans

| Plan | Price | Billing |
| --- | --- | --- |
| Monthly | USD 15 per month | Renews every month until cancelled |
| Annual | USD 99 prepaid | One payment, covers 12 months, does not renew automatically |

### What a subscription includes

- Both plans give access to all vendors and all courses. There are no per-vendor or per-course purchases.
- Access is the same for monthly and annual plans. The only difference is billing.

### Access rules

- A student's identity (from the customer tenant) is linked to a Stripe customer. Access to modules, quizzes and practice exams is granted only while the subscription is active.
- Stripe webhooks are the source of truth. The app and server check the entitlement on every request, not only at sign-in.
- When a subscription expires, access to training and practice exams ends immediately.
- Cancelling a monthly plan keeps access until the end of the paid period, then ends it.
- Annual access ends 12 months after payment unless the student pays again.

### Certificates of completion

Students who complete the practice exams can get a certificate of completion as a PDF, using the Red Bear AI Digital Academy certificate template.

- **Price:** USD 5 per certificate for monthly subscribers. Paid once through Stripe, then downloaded from the student's account.
- **Annual subscribers:** certificates download free while the annual plan is active.
- **Upgrade choice:** a monthly subscriber who buys a certificate is offered the annual plan. The choice is shown at checkout, not forced. Whether the USD 5 paid is credited against the annual price is not decided.
- **Content:** student name, course or exam title, completion date, and a unique certificate ID with a public verification page.
- **Not a vendor certification.** The certificate must state that it is issued by Red Bear AI Digital Academy and is not issued or endorsed by the vendor. It must not use vendor logos or wording that implies vendor certification.

Open items for certificates:
- Define "complete the practice tests". The current proposal is that all three full practice exams have been taken. Decide whether a pass score is also required.
- Decide whether the student must still have an active subscription to download a certificate they already bought, or whether it stays available for life.
- Decide whether certificates are deleted with the other data after 30 days, or kept.
- Decide whether USD 5 certificates are charged per exam or per completion of all practice exams.
- Confirm the certificate template design with the Red Bear AI Digital Academy brand owner.

### Data retention

- After access ends, the student's data is kept for 30 days. This includes progress, quiz scores, and practice exam results.
- If the student renews within the 30 days, the data is restored and access resumes.
- After 30 days with no renewal, the student's data is deleted, except certificate records (see below).

### Emails to students

| When | Email |
| --- | --- |
| At subscription setup | Confirmation that the subscription is active, with the plan, price and end or renewal date |
| 7 days before the subscription ends | Reminder that access ends in 7 days, with a renewal link |
| 1 day before the subscription ends | Reminder that access ends tomorrow, with a renewal link |
| When the subscription ends (day 0) | Access has ended. Data is kept for 30 days, then deleted unless renewed. This is also the "30 days before deletion" notice |

Assumption to confirm: the deletion notice is sent on the day access ends (day 0), because deletion happens 30 days later. If you want a notice nearer deletion, for example on day 29, tell me and I will add it.

### Open items

- Choose the email provider. Azure Communication Services is the likely option, to confirm.
- Decide how the scheduler runs the reminder and deletion checks. A daily job is planned.
- Confirm Stripe's handling of annual plans: whether a one-time price with a 365-day expiry is used, or a subscription with a yearly interval and no renewal.
- Confirm tax and refund rules for each plan.
- Entitlement data (who is subscribed and until when) is stored server-side only.

## Daily study reminder (student app)

The mobile app can send one reminder per day, at a time the student chooses, asking them to complete their next training activity.

- **Opt-in:** off by default. The student turns it on in settings and grants the device notification permission.
- **Once per day:** at most one reminder per calendar day, at the chosen local time.
- **Time choice:** any time the student sets, shown in their device's time zone. Changing the time replaces the existing reminder.
- **Content:** names the next activity in the student's path, for example "Continue: Module 4, Storage tiers (12 min)". It does not show scores or other personal data on the lock screen.
- **Skipped when done:** if the student has already completed an activity that day, the reminder for that day is not shown.
- **Stops when access ends:** no reminders are sent once the subscription has expired. The reminder resumes if the student renews.
- **Delivery:** scheduled on the device as a local notification (iOS and Android). No server push is needed for this feature, so it works without the backend.
- **Consent:** this is a service message. It is separate from any marketing email preferences.

Open items:
- Decide whether the reminder should wait until the student's chosen time even if the app has not been opened since the last reminder.
- Decide the lock-screen wording and whether the activity name is shown there.

## Certificate code (`backend/certificates/`)

Built so far, with tests. Not yet wired to Azure Functions, Table, Blob or Stripe in production.

| Module | Purpose |
| --- | --- |
| `eligibility.py` | Completion: exactly three full practice exams, average of 75% or more |
| `pricing.py` | USD 5 (500 cents) for monthly plans; free for annual; no subscription refused |
| `pdf.py` | Renders the certificate PDF with reportlab. Placeholder layout until the official template is supplied |
| `service.py` | Issue, checkout, mark paid, download. Owner check returns "not found" for other students' certificates |
| `stripe_gateway.py` | Stripe Checkout for one-off payments, webhook signature check, and paid-session parsing |

Certificate rules in the code:
- One student can hold many certificates. Each certificate belongs to exactly one student, and its ID is never reused.
- Two styles, `modern` and `academic`, chosen when the certificate is issued. Both show a QR code linking to `https://www.redbearai.net/verify/<certificate id>`, which shows only the name, course, completion date and issuer.
- Certificate records are kept after a student's other data is deleted. The register is therefore the company's permanent record of who completed what, and the deletion job must skip certificate records.
- Kept on a certificate record: certificate ID, student ID (an internal ID, not an email or login), student name as printed, course title, average score, completion date, plan, style, price, and paid status.
- Deleted with the rest of the student's data: progress, quiz and practice exam answers, contact details, sign-in links, and reminder settings. Payment records stay with Stripe under its own rules.
- The student name is personal data and stays because it is printed on the certificate and the verification page shows it. The privacy policy must cover this, and the legal basis needs confirming.

Assumptions to confirm:
- Monthly buyers can download a certificate they have paid for, even after the subscription ends. The earlier open question is still unanswered; this build allows it.
- Annual certificates are downloadable only while the annual plan is active.
- Certificates are rendered on download, not stored as files, so the PDF always matches the record.
- Wording follows the Red Bear AI Academy templates in the Teams site (Red Bear Products, Academy Certificate Templates): "I hereby certify that", "was awarded the certificate of", "on [date]", certificate number, "Verify at redbearai.net/verify", signatures from Cindy CM Haast (CEO) and Dan Oliver (CTO), and the tagline "Empower. Trust. Verify.".
- The layout and colours are still placeholders. The templates were read as text only, so the visual design needs a preview image or a check against the PDFs.
- The line "Not issued, sponsored or endorsed by any certification vendor." is not on the templates. It is added to meet the non-endorsement rule. Confirm it can go on the official template.
- The verification address on the templates is redbearai.net/verify. The QR code and the printed link should use that address.

## Employer verification

- **Page:** `web/verify/index.html`. Employers enter the certificate number or open the QR link, which goes to `redbearai.net/verify/<number>`. The page shows the holder's name, course, date and certificate number, and nothing else.
- **API:** `GET /api/certificates/verify/{cert_id}` on the Function App. Anonymous, returns only public fields, and gives the same answer for an unknown number whatever the cause.
- **Not done:** deploying the page to the website (the site's build isn't in this repo); setting `API_BASE` in the page; allowing `https://redbearai.net` in the Function App's CORS settings; rate limiting on the API; revoking certificates (there is no revoked status yet).

## Decisions log

| Topic | Decision |
| --- | --- |
| Mobile framework | React Native, one codebase for iOS and Android |
| Data storage | Table Storage for records (progress, scores, catalogue). Blob Storage for files (certificate PDFs). Deletion must cover both |
| Environments | Dev and prod |
| Request approval | Course developers approve requests for their own vendors. System admins handle the rest. AI research starts only after approval |
| Stripe | Existing live account. Stripe Tax for VAT or sales tax. 14-day refund window |
| Student sign-in | Entra External ID customer tenant ready. Apple developer account, Google client and Meta app still to be set up |
| Email | Azure Communication Services, needs a verified sending domain |
| Claude API key | Azure Key Vault, read through the Function App's managed identity. Monthly spending cap |
| Legal | Company is the data controller. Privacy policy still to be written |
| Certificate completion | All three full practice exams taken, and the average score reaches 75% |

Still open: vendor and course logos from the website (see the product name section), and the privacy policy text.

## Backend (`backend/`)

Python Azure Function App, with Azure Table Storage for the catalogue and flags.

| Path | Purpose |
| --- | --- |
| `function_app.py` | Monthly timer (1st of each month, 06:00 UTC) and `POST /api/refresh` for manual runs |
| `catalogue/models.py` | Exam, change, and vendor source types |
| `catalogue/diff.py` | Change detection. Exams are flagged as retired only after missing from the vendor list for 2 consecutive runs. An empty scrape never marks anything retired |
| `catalogue/refresh.py` | One run across all vendors. A failure in one vendor does not stop the others |
| `catalogue/fetch.py` | HTTP fetch with a bot user agent and robots.txt checks |
| `catalogue/sources.py` | Vendor list. Catalogue URLs are not set yet |
| `catalogue/parsers.py` | Per-vendor parser registry. No parsers written yet |
| `catalogue/storage.py` | Table Storage layout (Exams, VendorState, Flags, Courses), with an in-memory version for tests |
| `catalogue/training.py` | Training status (available, not available, pending refresh, retired) and AI course drafting via the Claude API |
| `catalogue/research.py` | Course creation step one: Claude with web search researches the exam (title, vendor exam code, totals, objectives), then the course is drafted from that profile |
| `infra/main.bicep` | Storage account and Function App (not yet validated) |

### Course creation flow

1. **Research.** Claude searches the web, preferring vendor pages, and returns the exam title, vendor exam code, total questions, duration, passing score, numbered objectives and source URLs.
2. **Draft.** Claude (Opus 5.5, adaptive thinking) writes a course against those objectives. Every objective must be cited by at least one lesson. Gaps are sent back to the model, up to three rounds.
3. **Store.** The course records a hash of the objectives it was built against. If the vendor later changes the objectives, the course's status becomes "pending refresh".

| `catalogue/questions.py` | Original practice questions drafted from public documentation and objectives, each tagged to objectives and citing a source. Pool capped at 3 × questions per exam |

Practice questions are original. Engineers write or generate them from public vendor documentation and the objectives. They do not use brain dumps or recall real exam items. Packaging into PDF or exam-simulator files is not built yet.

Tests: `cd backend && PYTHONPATH=. python -m pytest tests` (44 passing). The Claude calls are faked in tests, so the suite makes no API requests.

### Not done yet

- Catalogue URLs and per-vendor parsers. Until these exist, every vendor reports as skipped or as "no parser registered" and stores nothing.
- Table Storage implementation is not yet tested against a real account.
- Bicep has not been validated with `az bicep build` or deployed.
- Sign-in and access control for the admin portal.
- Contact URL for the bot user agent.

## Status

- Project created.
- Requirements captured.
- Backend scaffold with change detection and tests.

## Open questions

- Source of truth for the library: which vendor pages to read for each vendor, and how flagged changes are reviewed before they go live. The admin portal covers the review step.
- Target stack for the mobile app (cross-platform framework or native), and the admin portal's hosting and identity provider.
- Study content: where study material comes from, and any licensing constraints on vendor exam content.
- Monetisation beyond a one-off paid app, such as in-app purchases or subscriptions for library updates.

## Student learning engine (`backend/learning/`)

Engine behind the student course. Each subscribed course runs in this order:

1. **Exam overview** (optional): level, prerequisites, qualification, technologies, formats, question types, where to sit, question count and duration.
2. **Exam briefing** (optional): formats, venues, question types and how each works.
3. **Modules**, one per vendor objective. Each module has:
   - an overview of its scope,
   - 15-minute chunks, tracked as completed or skipped,
   - a practice quiz drawn from every question tagged to the objective,
   - suggested reading for the objectives the student got wrong,
   - key facts to review, and a per-objective score.
   A module is complete on a passing quiz (default 80%) or when the student chooses to move on.
4. **Three full practice exams** (default pass mark 75%). Each question appears in exactly one exam, and the questions for each objective are dealt as evenly as possible across the three. Results give an overall grade and a letter grade per objective.

Grades: A ≥ 90, B ≥ 80, C ≥ 70, D ≥ 60, F below 60.

Built: course structure, chunk length check (15 minutes max), pool splitting, quiz and full-exam grading, suggested reading, progress tracking.

Module content is generated by `learning/content.py`. Claude uses web search restricted to the vendor's own domains and writes 15-minute chunks, each with an analogy, a real-world example and cited vendor documentation, plus 3 to 8 key facts per module. The content covers concepts and principles only, with no exam tips or question patterns. Each chunk without a source, analogy or example is rejected and regenerated. Generated content is a draft: a human reviewer approves it before students see it. Review workflow and approval storage are not built yet.

Learning pathways are generated by `learning/pathway.py`. Claude orders the modules and sets prerequisites between them, with a one-line rationale for each step. The result is checked: every module appears exactly once, prerequisites name real modules, and there are no cycles. Developers can review the pathway before it is published.

Not built yet:
- Human review and approval of generated content.
- Per-option explanations of why each wrong answer is wrong. The question model currently holds only the rationale for the correct answer.
- Course-developer portal (screens that call the generators above). Identity and hosting decisions are still needed.
- Student-facing screens, and storage of student progress.
