# Listening Room • v1.2.0 research candidate

The main branch preserves the previous release. Use **Start_Research.bat** in the extracted folder for the self-service version. Start_Pilot.bat is the earlier short rehearsal. The original loopback experiment is separate.

## A Windows rehearsal

1. Install Python 3.11+ with the python command available. Extract the whole ZIP. Double-click Start_Research.bat. Allow internet access for the first dependency and FaceMesh downloads. Keep the console open.
2. Open http://127.0.0.1:7380/experiment/ in Chrome or Edge. Try the demo. Check both ears, tick the confirmation and switch between samples. Demo mode makes no participant record. Use the fixed-head preview only for checking sounds.
3. For the complete development flow, open http://127.0.0.1:7380/experiment/admin/ in a second tab. Enter the random key shown in your terminal. Keep it private. Open Development, create an invitation and use Copy code. The key stays in the admin tab's memory. Lock it afterwards.
4. On the participant page choose Facilitator invitation and enter that one-use invitation. Use synthetic information. Select equipment, check the development notice and test both ears. With a webcam, verify positive yaw on a right turn. Centre your head and calibrate. An ID such as D0001 is assigned automatically at that point.
5. Keep the private recovery key. Submit a page, leave and resume from the welcome screen using the key. A partially filled page will be repeated. Finish the three location trials, three conversations and preference task. Compare samples with headphones.
6. In the dashboard select Development and refresh. Review the record and test both exports. Use Ctrl+C to stop the service. Saved state stays in platform2/local-study.sqlite3. The next local launch generates a fresh researcher key. Never commit or share the database or real exports.

## Scope

Remote and lab registration are disabled without a configured study information sheet. See platform2/DEPLOY.md before hosting. The public demo is available while enrolment is paused. Local QR images point to localhost and cannot be used from another device. Do not distribute recruitment posters before HTTPS checks and approval.

## Tuning and meeting presets

Open Tuning room from the researcher dashboard. Start the chapter, enable the camera and set centre while looking forward. Study defaults restore the nominal 50 cm, 40 ms and 5% mix. The participant protocol always uses the fixed A, B and C conditions. Changes in this room do not change participant settings.

Save a named preset with an optional personal rating and notes. Apply a preset, change its name and save as new to duplicate it. Select a second preset with matching tracking and mirror options to compare with the labels hidden. Comparison uses the current target for both. The reveal discards the choice. This is a private audition, not a participant trial.

The browser stores presets locally. Across different origins, export JSON from the tuning room and import it in the meeting. Remove private notes before sharing files. Duplicate names are rejected. The meeting applies the selected profile to local reception and keeps peer positions. Select Study defaults and Apply to return. Tracking off fixes audio orientation but does not stop camera capture for the call.

## Reproduction from the repository root

Install the dependencies in platform2/requirements.txt plus Python Playwright, install Chromium with python -m playwright install chromium or set CHROME to its executable. Python 3.11+ is required. The supplied article used Chromium 131.0.6778.0. Newer browser versions may yield different results.

    python platform2/bench.py bench-output
    python platform2/test_api.py
    python platform2/test_ui.py
    python platform2/test_dashboard.py
    python platform2/test_tuning.py
    python platform2/test_meeting.py
    python mesh_check.py --negotiation-only

Set FIG to an existing absolute directory to save synthetic screenshots during the three browser interface checks. The optional PostgreSQL test is documented in platform2/DEPLOY.md. Run tests individually. They use generated fixtures. The bench writes neural.csv, yaw.csv and filters.csv. Audio renders are an offline reconstruction with static gains and a 200 ms tail. The filter and response selection functions are shared with the tuning room. The archive includes the generated chapter and its text. Regeneration optionally uses Kokoro ONNX with am_michael, a compatible model.onnx and voices.bin in the working directory.
