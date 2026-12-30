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
| 8 / 9 | Direct3D Display Lab / optional RTX video settings |
| F1 / F2 / F3 | Open the [guide](Playback-guide.txt), app folder or GitHub. |

## Display Lab · check HDR without a video player

Run **python -I DisplayLab.pyw** or press **8** in Movie Modes. This standalone Windows app uses Direct3D 11, DXGI and HLSL. It needs Python 3.10+ with Tk and a Direct3D feature level 11 GPU. No MPC, Dell tools, video decoder, graphics SDK or pip packages are required. Keep DisplayLab.pyw, dx11.py and lab.hlsl together.

![Display Lab showing chrome and painted spheres on water at sunset](display-lab.jpg)

The screenshot shows the interface. View the live app on an HDR screen to see highlights. Enable Windows HDR before opening it. The lab never changes your monitor, Windows HDR switch, profiles, driver or player settings.

### A two-minute check for games

1. Press **5** for white. Left is a Windows desktop white patch. Center is the Direct3D equivalent. Right is the demo’s paper white. **D** copies the current Windows SDR white level to the demo. Look for a continuous white area. A visible seam can indicate different processing paths. **R** returns the demo to 150 nits, 600 peak and 100% color.
2. Press **B** for a matched split scene. Both views share one HDR surface. The left compresses highlights toward paper white and the right has room up to the selected peak. The midtones below the shoulder are identical. Look at the chrome, water and sky. Press **P** to animate or pause. With desktop white near 480 nits and a 600-nit target the difference can be small. Try **R** again.
3. Press **Space** to alternate actual SDR and HDR app surfaces at the same camera angle. **S** sends 8-bit sRGB to the Windows compositor. **H** sends linear FP16 scRGB, where 1.0 represents 80 nits in HDR. Windows stays in its current output mode. Its SDR brightness control affects S, so the entire SDR scene can appear brighter. This differs from the controlled split. **F** toggles borderless fullscreen. **Esc** leaves fullscreen or exits.
4. Press **H**, then **2**. Compare adjacent near-black patches above and bright steps below. These patches bypass the scene curve. The values are source nits. A display may compress highlights or obscure steps in a bright room. In S mode, source values at or above the chosen paper white clip to white.
5. Press **3** for paired sRGB and Display P3 saturation ramps at the same calculated luminance. Look at the red and green ends. Blue uses the same primary in both spaces. The far left should be neutral. Return color to 100% for comparisons. The control is a demonstration, not a display calibration.
6. Press **4** to see the scene’s brightness curves. Orange shows the SDR reference and mint shows HDR. Raising paper white brightens ordinary materials. Raising peak permits brighter reflections. The plot shows the demo’s math, not a measurement of the panel.

For a game, first use its own peak brightness setup and check bright detail. Then adjust paper white for a comfortable HUD and midtones. A display’s marketing rating, Windows reported peak and a measured peak can differ. The lab reports [DXGI output information](https://learn.microsoft.com/windows/win32/api/dxgi1_6/ns-dxgi1_6-dxgi_output_desc1) and [Windows SDR white](https://learn.microsoft.com/windows/win32/api/wingdi/ns-wingdi-displayconfig_sdr_white_level). It cannot measure the screen or verify a particular game's rendering. See [Microsoft’s HDR rendering guide](https://learn.microsoft.com/windows/win32/direct3darticles/high-dynamic-range).

## Optional RTX video processing

**9** opens MPC Video Renderer settings for Super Resolution and RTX Video HDR requests. Only Save writes those two preferences. Display modes preserve them. The older launcher reset both to off. The lab bypasses both effects.

- For compressed 720p and 1080p playback on a high-resolution display, enable VSR in NVIDIA settings and choose **1080p** in the dialog. This selects a source-size ceiling, not a quality level. Start with RTX Video HDR off. Compare faces, subtitles, motion, fine edges and film grain at the same window size. Disable VSR if detail looks artificial.
- RTX Video HDR synthesizes HDR from SDR. Try it separately with Windows HDR on and mode 1. It may change faces, contrast and bright colors. Leave it off for reference checks. Native HDR sources already have highlight information and bypass this conversion in MPC Video Renderer 0.9.19.
- Close MPC before saving and reopen the same clip. Ctrl+J can show SuperResolution* or RTX Video HDR*. These indicate renderer requests. Driver support, format, scaling and source size affect activation. Check NVIDIA’s status while playing. Browser watermarks alone cannot establish what MPC is doing.

Sources include [NVIDIA’s RTX Video overview](https://developer.nvidia.com/rtx-video-sdk), [MPC-HC’s FAQ](https://github.com/clsid2/mpc-hc/issues/2869), the [Super Resolution guide](https://github.com/Aleksoid1978/VideoRenderer/wiki/Super-Resolution) and the [0.9.19 processing conditions](https://github.com/Aleksoid1978/VideoRenderer/blob/0.9.19/Source/DX11VideoProcessor.cpp#L1874-L1879).

## Movie Modes setup

Tested with one Dell U4025QW over DisplayPort, Windows 11 25H2, RTX 4090, MPC-HC 2.6.2 x64 from K-Lite, MPC Video Renderer 0.9.19 and Python 3.10 with Tk. The monitor commands are model-specific. Other versions are untested.

1. Install Dell’s monitor driver and associate Dell_U4025QW_DisplayP3_V2.icm and Dell_U4025QW_HDR_v4_MHC2.icm with the display in Windows using per-user profiles. Note your previous defaults and renderer settings before changing them.
2. Enable DDC/CI. In the Dell menu choose your preferred Smart HDR preset, such as DisplayHDR 600, Desktop or Movie HDR. The monitor remembers its HDR preset. The app switches the signal and chooses the factory HDR profile for modes 1 and 2. It cannot force or identify the HDR picture preset. Recheck it after changing inputs or resetting the monitor.
3. For Auto and renderer configuration, in MPC-HC select **Options → Playback → Output → MPC Video Renderer**. Close MPC. If you use another install location, edit the player path in MovieModes.pyw.
4. Extract the repo and run <code>python -I MovieModes.pyw</code> on Windows. Optionally run Install-shortcuts.ps1 to install Desktop and Start shortcuts and **Ctrl+Alt+M**. Keep the included test files together.
5. Close MPC before selecting a mode. A brief blank screen is normal during a signal change. Use a single player instance. If a crash leaves Windows in the wrong mode, close MPC and reapply the desired mode.

On a U4025QW with M3T106 firmware, DisplayHDR 600 with 10-bit RGB Full gave a good desktop match in our visual comparison. Desktop lifted shadows on this unit. Check the [NVIDIA RGB range](https://www.nvidia.com/content/Control-Panel-Help/vLatest/en-us/mergedProjects/Display/To_change_the_RGB_range.htm) after a driver or firmware change and match it to the display. The app leaves range and Smart HDR preset selection to you.

## Why can the same movie look crushed or too red?

The renderer decides whether to convert the video to SDR or pass HDR through. Windows chooses the output signal and applies display color management. The Dell then maps brightness and color using its own picture preset. A Windows profile and a Dell preset are separate controls. Changing both at once makes a comparison hard to interpret.

A dark grade, a range mismatch and a tone curve that hides near-black detail can all look similar. If a black staircase is visible but lights look dull, raising black level can wash out shadows without fixing highlights. Try the same PQ steps in modes 1 and 3. Movie HDR can make shadows easier to see while bright reds still look intense. It is a viewing preference, not a measured calibration.

If all three [browser patches](Red-check.html) look identical, you cannot tell from that alone whether the browser, Windows, display mapping or simply the viewing conditions hid the difference. The page uses CSS colors. Test 6 uses actual PQ video and varies saturation at several intensities. See the [test guide](Playback-guide.txt).

A supported MacBook Pro integrates the panel and display pipeline. An external Windows setup gives the player, OS, graphics driver and monitor independent controls. See [Windows Advanced Color](https://learn.microsoft.com/windows/win32/direct3darticles/high-dynamic-range) and [HDR playback on Mac](https://support.apple.com/en-gb/102205).

## Scope and recovery

Changes persist. Modes 2 and 3 select Display P3 over DDC/CI and enable Windows automatic color management. Without MPC Video Renderer selected, modes 1 and 3 only adjust display settings and the test clips open with the existing player configuration. Auto requires MPC Video Renderer. With it selected, all modes enable D3D11 and SDR fallback with a 90 nit renderer setting, and prefer the HDR10 base where available. Modes 1 and 2 enable passthrough. Only mode 2 enables the renderer’s [automatic switch](https://github.com/Aleksoid1978/VideoRenderer/blob/0.9.19/Source/DX11VideoProcessor.cpp#L1478-L1546) and relies on its [cleanup](https://github.com/Aleksoid1978/VideoRenderer/blob/0.9.19/Source/DX11VideoProcessor.cpp#L445-L462). No watcher or file association changes are needed.

This setup targets HDR10-compatible sources. It does not guarantee native Dolby Vision or HDR10+ dynamic metadata. Dolby Vision-only files may need another playback path. Windows Auto HDR for games is independent. To undo customizations, restore your previous profile defaults, monitor preset and renderer preferences manually. Removing shortcuts leaves settings intact.

## Development

Python standard library only. Run <code>python -m unittest -v</code> on Windows for mocked tests. Live checks interrupt the desktop. Test the HDR and SDR clips in Auto, check the signal during playback and again after closing MPC, then restore the preferred mode.

To run optional Direct3D tests in PowerShell, set <code>$env:LAB_GPU_TEST="1"</code> and run <code>python -m unittest -v</code>. These tests open small windows, compile the shader, and read the rendered pixels back from GPU memory before presentation. They do not change display settings.
