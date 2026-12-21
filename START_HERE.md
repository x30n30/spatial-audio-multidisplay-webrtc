# Listening Room 2 • Development preview

This branch is separate from the hand-in. Use **Start_Research.bat** in the extracted folder for the self-service version. Start_Pilot.bat is the earlier short rehearsal. The original loopback experiment is separate.

## A Windows rehearsal

1. Install Python 3.11+ with the python command available. Extract the whole ZIP. Double-click Start_Research.bat. Allow internet access for the first dependency and FaceMesh downloads. Keep the console open.
2. Open http://127.0.0.1:7380/experiment/ in Chrome or Edge. Try the demo. Check both ears, tick the confirmation and switch between samples. Demo mode makes no participant record. Use the fixed-head preview only for checking sounds.
3. For the complete development flow, open http://127.0.0.1:7380/experiment/admin/ in a second tab. Enter the random key shown in your terminal. Keep it private. Open Development, create an invitation and copy only the characters after the bullet. The key stays in the admin tab's memory. Lock it afterwards.
4. On the participant page choose Facilitator invitation and enter that one-use invitation. Use synthetic information. Select equipment, check the development notice and test both ears. With a webcam, verify positive yaw on a right turn. Centre your head and calibrate. An ID such as D0001 is assigned automatically at that point.
5. Keep the private recovery key. Submit a page, leave and resume from the welcome screen using the key. A partially filled page will be repeated. Finish the three location trials, three conversations and preference task. Compare samples with headphones.
6. In the dashboard select Development and refresh. Review the record and test both exports. Use Ctrl+C to stop the service. Saved state stays in platform2/local-study.sqlite3. The next local launch generates a fresh researcher key. Never commit or share the database or real exports.

## Scope

Remote and lab registration are disabled without a configured study information sheet. See platform2/DEPLOY.md before hosting. The public demo is available while enrolment is paused. Local QR images point to localhost and cannot be used from another device. Do not distribute recruitment posters before HTTPS checks and approval.
