# Red Bear: Certification Engine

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
- The library maintains itself: it detects and applies changes to vendors, exams, and objectives over time, rather than relying on manual upkeep.

## Status

- Project created.
- Requirements captured (above). No code yet.

## Open questions

- Source of truth for the library: which vendor sites or feeds to pull from, and how changes get detected and reviewed before they go live.
- How often the library refreshes, and how exam or objective changes reach users already in the app.
- Target stack for mobile (for example, cross-platform framework versus native), and the backend, if one is needed.
- Content for preparation: where study material comes from, and any licensing constraints on vendor exam content.
- Monetisation details beyond a one-off paid app, such as in-app purchases or subscriptions for library updates.
