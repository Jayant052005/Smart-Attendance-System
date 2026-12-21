# Frontend Testing Plan

## 1. Purpose
Verify that the Student, Teacher and Super Admin interfaces are usable, responsive, accessible and correctly connected to backend-confirmed data. This plan covers frontend testing; backend authorization and data-integrity tests remain the backend team's responsibility.

## 2. Test environments
- Latest supported Chrome, Firefox, Edge and Safari versions where available.
- Android and iOS mobile browsers for responsive and camera checks.
- Desktop, tablet and mobile viewport sizes.
- Development environment with mock data.
- Integrated environment with backend test accounts and test data.
- HTTPS environment for camera permission and QR scanning tests.

## 3. Shared UI tests
- [x] Header, logo, profile menu and notifications render correctly.
- [x] Correct navigation is shown for each role.
- [x] Active navigation state is visible.
- [x] All navigation destinations open the correct page.
- [x] Cards, tables, badges and forms use consistent styling.
- [ ] Loading indicators appear while data is being fetched.
- [x] Empty states appear when no records exist.
- [ ] API errors show readable feedback.
- [x] Success messages appear only after confirmed success.
- [x] No page-level horizontal overflow at supported viewport widths.

## 4. Student portal tests
- [x] Dashboard displays the signed-in student's summary.
- [x] Attendance totals and percentage match the API response.
- [x] Present, Absent and Not Marked are distinguishable.
- [x] Timetable displays subject, teacher, time and room when available.
- [x] Weekend/holiday/no-class states are clear.
- [x] Cancelled sessions are not labelled Absent.
- [x] Date, month, subject and semester filters work.
- [x] Changing filters refreshes the displayed records.
- [x] Only the student's own records are rendered.
- [ ] Print/download control handles success and failure.
- [x] Profile details render and editable fields validate where applicable.

## 5. Teacher portal tests
- [x] Dashboard shows only assigned class/period information returned by the API.
- [x] Student search filters the roster correctly.
- [x] Pagination changes the visible roster page.
- [x] Attendance status controls update the local draft.
- [x] Draft present/absent/not-marked counts update correctly.
- [x] Camera permission is requested only after the scan action.
- [ ] Camera denied, unsupported and unavailable states are understandable.
- [x] A valid scan is matched to a roster entry through the approved integration.
- [x] Duplicate scans are visibly flagged and do not create duplicate UI entries.
- [x] Manual attendance can be reviewed before submission.
- [ ] Submit is disabled while the request is pending.
- [x] The UI shows attendance as saved only after server confirmation.
- [x] Not-conducted submission requires a reason.  
- [x] A cancelled session is displayed separately from an absent student.
- [x] Correction UI requests a reason and displays the confirmed result.

## 6. Super Admin portal tests
- [x] Dashboard metrics match the API response.
- [x] Attendance chart updates when its period filter changes.
- [x] Student search, pagination and forms work.
- [x] Teacher search, pagination and forms work.
- [x] Class/batch forms validate required fields.
- [x] Subject/semester forms validate required fields.
- [x] Assignment forms display the selected class, teacher and subject clearly.
- [x] Timetable form validates day, start time and end time.
- [x] Holiday and exception forms display saved values correctly.
- [x] Reports support the available filters.
- [ ] Export controls handle unavailable, loading, success and failure states.
- [x] Destructive actions require confirmation.

## 7. Responsive tests
- [x] Mobile cards stack without clipping.
- [x] Mobile navigation does not cover important content.
- [x] Tables are scrollable or transform into readable row cards.
- [x] Forms fit narrow screens.
- [ ] Dialogs fit within the viewport and remain usable.
- [x] Charts resize and keep labels legible.
- [x] Touch targets are large enough for practical use.
- [x] Tablet and desktop layouts use available space appropriately.

## 8. Accessibility tests
- [ ] All inputs have labels.
- [ ] All interactive controls can be reached by keyboard.
- [ ] Focus indicators are visible.
- [ ] Menus and dialogs support keyboard interaction.
- [ ] Table headers are meaningful.
- [ ] Status is communicated through text/icon as well as colour.
- [ ] Images have suitable alt text or are marked decorative.
- [ ] Text remains readable at browser zoom.
- [ ] Contrast is checked for text, controls and status indicators.

## 9. API and error-state tests
- [ ] Network timeout shows an error and retry path where appropriate.
- [ ] 401 response triggers the approved session-expired flow.
- [ ] 403 response displays an access-denied state.
- [ ] Validation errors are associated with the relevant fields.
- [ ] 5xx response does not display a false success state.
- [ ] Repeated clicks do not trigger accidental duplicate submissions.
- [ ] Empty API arrays render a proper empty state.
- [ ] Unexpected/missing fields do not crash the page.

## 10. Privacy and security UI checks
- [x] No API key, password or secret is present in frontend source.
- [x] Sensitive tokens are not written to local storage.
- [ ] QR display does not reveal student personal details.
- [x] Student-facing screens do not display other students' records.
- [x] Untrusted text is rendered safely.
- [ ] Production camera workflow is tested on HTTPS.

## 11. Acceptance criteria
The frontend is ready for review when:
1. All three role portals have their agreed initial-release screens.
2. Core navigation and visible interactions work.
3. Attendance states are consistently and accurately represented.
4. QR and manual attendance UI states are testable with the agreed integration.
5. Student, teacher and admin data views handle loading, empty and error cases.
6. Responsive and basic accessibility checks pass.
7. No critical frontend defects or exposed secrets remain.

## 12. Defect severity guide
- **Critical:** exposes another user's private data, falsely confirms attendance submission, or blocks a core workflow for all users.
- **High:** breaks a core workflow for one role or causes materially misleading attendance presentation.
- **Medium:** major layout, filtering, navigation or validation defect with a workaround.
- **Low:** cosmetic inconsistency or minor usability issue.
