# Guest tuning room

Run Start_Research.bat and visit /experiment/tune/ on the displayed host. No researcher login is needed. Use stereo headphones. Presets are local to the browser. The story and the 80 ms impulse response are public. The researcher routes still require the protected deployment configuration.

From platform2 run python test_guest.py with Playwright, Chromium and the study dependencies installed. Set CHROME to your Chromium executable if needed. The test uses simulated camera input.

For an existing frozen AAU deployment only, use bash deploy/guest.sh. It expects unchanged production source at a94d0e5 and restarts the Listening Room. Do not rerun deploy/install.sh on an existing site. The original clean installer expects the frozen tree on aau-deploy.
