# Frontend Rules and Development Standards

## 1. Scope rules
1. Build frontend interfaces only: HTML, CSS, JavaScript and Bootstrap.
2. Do not implement Flask routes, PostgreSQL schemas, SQLAlchemy models or backend business logic.
3. Do not claim that a frontend-only action has persisted unless the API confirms it.
4. Treat the supplied PDF as the functional scope source and screenshots as visual references.
5. Treat screenshot names, counts, dates and percentages as sample data.

## 2. Architecture rules
- Keep Student, Teacher and Super Admin pages logically separated.
- Reuse shared components, CSS tokens and utility functions.
- Keep API communication in a dedicated module.
- Avoid duplicating header, navigation, cards, status badges and form behaviour.
- Use clear, descriptive filenames and functions.

## 3. UI rules
- Follow the navy, blue, white and pale-blue visual direction.
- Use consistent spacing, typography, border radius and card treatment.
- Maintain a responsive mobile-first layout.
- Use the same attendance status wording everywhere.
- Distinguish Cancelled/Not Conducted from Absent.
- Include loading, empty, error and success states for data-driven screens.
- Every visible button, link, tab, filter and menu item must work or be clearly marked as a non-functional prototype element.

## 4. Data and attendance presentation rules
- Attendance is associated with a class session, not merely a date or subject label.
- Display authoritative counts and percentages returned by the backend.
- Do not calculate an authoritative attendance percentage from incomplete client-side data.
- Cancelled/not-conducted sessions must not be presented as absences.
- Display timestamps in the institution's configured timezone; initial project timezone is Asia/Kolkata.
- Display sample/mock data clearly in development mode.

## 5. Security and privacy rules
- UI visibility is not authorization; backend permissions are authoritative.
- Student screens must request and show only the signed-in student's records.
- Do not put names, phone numbers or sensitive details into QR payloads.
- Do not hardcode API keys, passwords or secrets.
- Do not store sensitive authentication tokens in local storage.
- Do not log passwords, session tokens or sensitive QR values.
- Render untrusted text safely; avoid inserting untrusted content through `innerHTML`.
- Use HTTPS in deployed environments, especially for camera access.

## 6. Forms and interaction rules
- Every input must have a visible or accessible label.
- Validate required fields and basic formats in the browser for usability.
- Show field-level error messages.
- Disable submit while a request is pending.
- Confirm destructive actions.
- Preserve user input when a recoverable API error occurs.
- Provide clear feedback when camera permission is denied or unavailable.
- Require a reason in the not-conducted form.

## 7. Code quality rules
- Use semantic HTML elements.
- Prefer CSS classes over inline styles.
- Use CSS variables for design tokens.
- Use `const` by default and `let` when reassignment is required.
- Use event listeners and small reusable functions.
- Keep functions focused and name them by intent.
- Avoid unexplained magic values.
- Do not commit generated build output, secrets or local environment files.

## 8. Accessibility rules
- All interactive controls must be keyboard operable.
- Show visible focus states.
- Use meaningful button text and link labels.
- Do not rely on colour alone to communicate status.
- Use appropriate table headers and form labels.
- Ensure dialogs can be closed accessibly and return focus appropriately.
- Provide text alternatives for meaningful images and charts.

## 9. Git and review rules
- Use small, descriptive commits.
- Review changes at mobile and desktop widths.
- Do not merge a feature if its primary interaction is broken.
- Update the relevant documentation when routes, screens or shared components change.
