MORSEDECODER AI

A local, offline Python utility that turns your Spacebar into a telegraph key. By utilizing framing patterns similar to UART data communication, the app dynamically frames incoming manual inputs into Morse Code dots (.), dashes (-), and distinct spaces. Translated payloads are transmitted to a local LLM, mapped to an intelligent response, and converted back into continuous Morse logic.

--------------------------------------------------------------------------------
KEY FEATURES
--------------------------------------------------------------------------------
* Auto-Baud Initialization: On startup, the script captures your first 5 quick taps (dots) to establish a baseline (base_unit). All thresholds for dashes, letter-gaps, and word-gaps automatically scale to match your physical tapping speed.
* Continuous UART-Style Framing: Measures pulse widths (KeyDown to KeyUp) and gap lengths (KeyUp to KeyDown) to distinctively isolate characters and append words. 
* Zero-Freeze Concurrency: Uses parallel thread management allowing 'rich' dashboard rendering, 'pynput' interrupt hooks, and local API requests to execute simultaneously.
* Visual Dashboards: Complete 'rich' console pipeline output featuring side-by-side terminal windows.

--------------------------------------------------------------------------------
TECH STACK
--------------------------------------------------------------------------------
* pynput: Captures raw keyboard spacebar events (KeyDown / KeyUp).
* Ollama: Runs local LLMs (like llama3) for zero-latency, offline AI inference.
* Rich: Provides the real-time split-panel terminal UI and styling.
* time & threading: Built-in Python modules for pulse-width timing and non-blocking background execution.

--------------------------------------------------------------------------------
PREREQUISITES & SETUP
--------------------------------------------------------------------------------
1. Install Dependencies:
   pip install pynput ollama rich

2. Local LLM: Ensure Ollama is installed and running locally. Pull the llama3 model:
   ollama run llama3

3. Permissions: 
   * Mac: System Settings -> Privacy & Security -> Accessibility -> Add your Terminal (e.g., iTerm, Terminal.app, VSCode).
   * Linux: Running 'pynput' may require 'sudo'. If 'pynput' fails to hook, swap it for the 'keyboard' module (pip install keyboard).

--------------------------------------------------------------------------------
HOW TO USE
--------------------------------------------------------------------------------
1. Run the script:
   python morse_decoder.py

2. Calibration Phase: Tap the spacebar 5 times quickly. These should be your standard "dots". The system will average their duration to set your baseline speed (baud rate).

3. Listening Phase: Tap your message in Morse code.
   * Dot (.): Short tap (less than 2x baseline).
   * Dash (-): Long tap (greater than 2x baseline).
   * Letter Gap: Pause for ~3x baseline.
   * Word Gap: Pause for ~7x baseline.

4. Transmit: Stop typing for about 2.5 seconds (or 15x baseline). The app will automatically submit your decoded text to the LLM.

5. Response: The LLM's text response will appear on the right panel, along with its Morse-encoded equivalent. Tap spacebar again to start a new transmission.

--------------------------------------------------------------------------------
ADJUSTING & TROUBLESHOOTING
--------------------------------------------------------------------------------
* Letters mesh together? Try tapping slightly faster, or consciously pausing longer between letters. The app strictly enforces standard Morse scale ratios (Letter gap = 3x dot duration).
* Only reading dots? Your calibration was likely too slow. Rerun the script and ensure your first 5 calibration taps are quick, sharp strokes representing what your fastest "." feels like. Try aiming for ~100-200ms per tap.
* Permissions error? If the app doesn't register spacebar presses, ensure your terminal application has Accessibility/Input Monitoring permissions.