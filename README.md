# Dell Movie Modes

A small Windows launcher for the Dell U4025QW and MPC-HC. Switch between managed Display P3 and sRGB for everyday playback, or open an HDR10 movie and return to SDR when the player exits.

<img src='preview.svg' width='455' alt='Movie Modes interface preview with Display P3, sRGB, HDR10, grayscale tests and help shortcuts'>

## Setup

Tested on Windows 11 25H2 with a single U4025QW over DisplayPort, an RTX 4090, Python 3.10 with Tk, MPC-HC 2.6.2 x64 from K-Lite and MPC Video Renderer 0.9.19. Other hardware and versions are untested.

1. Install the Dell monitor driver with its Display P3 and sRGB ICM files. Enable DDC/CI and Smart HDR. Start with Windows HDR off.
2. In MPC-HC, select MPC Video Renderer under Options > Playback > Output. Close MPC-HC. Check the player path in MovieModes.pyw if your K-Lite installation is elsewhere.
3. Download and extract this repository. Run `python -I MovieModes.pyw` from its folder. Optionally run Install-shortcuts.ps1 in PowerShell to add desktop and Start menu shortcuts.

Keep both silent, generated HEVC test clips and the [playback guide](Playback-guide.txt) alongside the script.

| Key | Action |
| --- | --- |
| 1 / 2 | Display P3 with Windows automatic color management / sRGB |
| 3 | Open an HDR10-compatible movie |
| 4 | SDR video levels |
| 5 / 6 | Same PQ test rendered in SDR / HDR10 |
| F1 / F2 / F3 | Guide / app folder / repository |

## What changes

The SDR buttons write monitor presets over DDC/CI, select a Windows color profile, set automatic color management and configure MPC Video Renderer. These changes persist. HDR playback requests Windows HDR, uses the HDR10 base layer and resets the renderer to the app's SDR defaults when MPC-HC exits. This does not restore arbitrary previous renderer preferences. Save those before first use. Use one launcher and one player instance at a time.

HDR10 passthrough does not provide native Dolby Vision or HDR10+ dynamic metadata output. See the guide for limitations and recovery after interruption.

## Development

No third-party runtime packages are required. Run `python -m unittest -v` on Windows. Tests mock hardware changes and player launches. Real display testing requires the monitor and interrupts the desktop.

