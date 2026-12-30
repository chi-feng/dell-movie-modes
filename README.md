# Dell Movie Modes

Set a playback policy once, close Movie Modes and open files normally in MPC-HC. For a gaming and movie PC, start with **Always HDR**. For a desktop that spends most of its time in SDR, choose **Auto**.

<img src="preview.jpg" width="415" alt="Movie Modes showing Always HDR, Auto, Display P3, four tests and help shortcuts">

| Key | What happens |
| --- | --- |
| 1 · Always HDR | Windows stays in HDR after MPC closes. Games can use Windows HDR too. |
| 2 · Auto | Start in managed Display P3 SDR. MPC Video Renderer turns on HDR for compatible HDR playback and restores the prior signal on normal teardown. SDR movies stay SDR. |
| 3 · Display P3 | Keep managed SDR and let MPC tone map HDR into SDR. |
| O | Open a file paused. Normal file associations work independently. |
| 4–7 | Check SDR blacks, HDR steps, HDR reds or browser reds in the current mode. |
| F1 / F2 / F3 | Open the [guide](Playback-guide.txt), app folder or GitHub. |

## Setup

Tested with one Dell U4025QW over DisplayPort, Windows 11 25H2, RTX 4090, MPC-HC 2.6.2 x64 from K-Lite, MPC Video Renderer 0.9.19 and Python 3.10 with Tk. The monitor commands are model-specific. Other versions are untested.

1. Install Dell’s monitor driver and associate Dell_U4025QW_DisplayP3_V2.icm and Dell_U4025QW_HDR_v4_MHC2.icm with the display in Windows using per-user profiles. Note your previous defaults and renderer settings before changing them.
2. Enable DDC/CI. In the Dell menu choose **Smart HDR → Movie HDR** once. The monitor remembers its HDR preset. The app switches the signal and chooses the factory HDR profile for modes 1 and 2. It cannot force or identify the HDR picture preset. Recheck it after changing inputs or resetting the monitor.
3. In MPC-HC select **Options → Playback → Output → MPC Video Renderer**. Close MPC. If you use another install location, edit the player path in MovieModes.pyw.
4. Extract the repo and run <code>python -I MovieModes.pyw</code> on Windows. Optionally run Install-shortcuts.ps1 to install Desktop and Start shortcuts and **Ctrl+Alt+M**. Keep the included test files together.
5. Close MPC before selecting a mode. A brief blank screen is normal during a signal change. Use a single player instance. If a crash leaves Windows in the wrong mode, close MPC and reapply the desired mode.

## Why can the same movie look crushed or too red?

The renderer decides whether to convert the video to SDR or pass HDR through. Windows chooses the output signal and applies display color management. The Dell then maps brightness and color using its own picture preset. A Windows profile and a Dell preset are separate controls. Changing both at once makes a comparison hard to interpret.

A dark grade, a range mismatch and a tone curve that hides near-black detail can all look similar. If a black staircase is visible but lights look dull, raising black level can wash out shadows without fixing highlights. Try the same PQ steps in modes 1 and 3. Movie HDR can make shadows easier to see while bright reds still look intense. It is a viewing preference, not a measured calibration.

If all three [browser patches](Red-check.html) look identical, you cannot tell from that alone whether the browser, Windows, display mapping or simply the viewing conditions hid the difference. The page uses CSS colors. Test 6 uses actual PQ video and varies saturation at several intensities. See the [test guide](Playback-guide.txt).

A supported MacBook Pro integrates the panel and display pipeline. An external Windows setup gives the player, OS, graphics driver and monitor independent controls. See [Windows Advanced Color](https://learn.microsoft.com/windows/win32/direct3darticles/high-dynamic-range) and [HDR playback on Mac](https://support.apple.com/en-gb/102205).

## Scope and recovery

Changes persist. Modes 2 and 3 select Display P3 over DDC/CI and enable Windows automatic color management. All modes enable D3D11 and SDR fallback with a 90 nit renderer setting, disable renderer RTX video HDR and super resolution, and prefer the HDR10 base where available. Modes 1 and 2 enable passthrough. Only mode 2 enables the renderer’s [automatic switch](https://github.com/Aleksoid1978/VideoRenderer/blob/0.9.19/Source/DX11VideoProcessor.cpp#L1478-L1546) and relies on its [cleanup](https://github.com/Aleksoid1978/VideoRenderer/blob/0.9.19/Source/DX11VideoProcessor.cpp#L445-L462). No watcher or file association changes are needed.

This setup targets HDR10-compatible sources. It does not guarantee native Dolby Vision or HDR10+ dynamic metadata. Dolby Vision-only files may need another playback path. Windows Auto HDR for games is independent. To undo customizations, restore your previous profile defaults, monitor preset and renderer preferences manually. Removing shortcuts leaves settings intact.

## Development

Python standard library only. Run <code>python -m unittest -v</code> on Windows for mocked tests. Live checks interrupt the desktop. Test the HDR and SDR clips in Auto, check the signal during playback and again after closing MPC, then restore the preferred mode.
