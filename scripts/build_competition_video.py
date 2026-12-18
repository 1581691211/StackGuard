"""StackGuard — Automated 3-Minute 1080p/30fps Competition Video Builder.

Builds C:/Users/asus/Videos/StackGuard/StackGuard_GSC2026_3min.mp4 with:
  - Consistent deep-navy technical aesthetic matching hook_preview_frame.png
  - Real MATLAB Online R2026b recordings (0 deg vs 315 deg split-screen, front tilt detail,
    Simulink block diagram, UR10e 6-box + Box 5 rejection replay, Hero Before vs After AVI)
  - Archived MATLAB & Python figures (polar calibration, ratchet/mass, Track C v2 5-seed, BED-BPP)
  - Neural English narration (edge-tts en-US-AndrewNeural) + crisp burned-in English subtitles
  - Strict numeric fidelity audited against archived JSONs (commit 4ed60f1).
"""

import argparse
import asyncio
import json
import math
from pathlib import Path
import subprocess
import sys
import textwrap
import zipfile

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
VID_DIR = Path(r"C:\Users\asus\Videos\StackGuard")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

# Palette (matching hook_preview_frame.png)
BG = (11, 22, 38)
CARD = (25, 42, 66)
BORDER = (52, 74, 105)
WHITE = (244, 247, 252)
MUTED = (165, 180, 202)
ACCENT = (118, 178, 255)
GREEN = (74, 214, 148)
RED = (248, 108, 108)
AMBER = (248, 196, 78)
W, H = 1920, 1080
FPS = 30

FONT_B = r"C:\Windows\Fonts\segoeuib.ttf"
FONT_R = r"C:\Windows\Fonts\segoeui.ttf"
FONT_SL = r"C:\Windows\Fonts\segoeuisl.ttf"
FONT_MONO = r"C:\Windows\Fonts\consola.ttf"

SEGMENTS = [
    {
        "id": "seg1_hook",
        "tag": "STACKGUARD · PROJECT #254",
        "title": "Same load. Different direction.",
        "text": (
            "The same stack, the same 0.23 g braking ramp, two very different outcomes. "
            "At zero degrees, it survives. At 315 degrees, the simulated stack tilts more than ten degrees "
            "and slips 112 millimeters. Yet the four-axis score gives both directions a green light. "
            "StackGuard exposes this hidden directional weakness."
        ),
        "captions": [
            (0.00, 0.28, "Same stack, same 0.23 g braking ramp — two very different outcomes."),
            (0.28, 0.64, "At 0°, it survives (0.04°). At 315°, it tilts 10.21° and slips 111.7 mm."),
            (0.64, 1.00, "Four-axis scoring passes both (0.2625 g). StackGuard exposes the hidden weak direction."),
        ],
    },
    {
        "id": "seg2_math",
        "tag": "PILLAR 1 · CERTIFIED OMNIDIRECTIONAL GATE",
        "title": "From 4-axis blind spots to a certified disk.",
        "text": (
            "Four-direction sampling can overestimate a convex acceleration envelope by up to 41.4 percent in theory. "
            "We compute directional limits using equilibrium and inner friction cones, then inscribe a conservative disk. "
            "MATLAB's native linear program evaluates sixteen directions in 66 milliseconds on this layout, "
            "agreeing with the Python polyhedral reference to numerical precision."
        ),
        "captions": [
            (0.00, 0.34, "Four-axis sampling can overestimate a convex envelope by up to 41.4% in theory."),
            (0.34, 0.66, "Equilibrium LP + inner 16-ray friction cones inscribe a conservative disk M·cos(Δ/2)."),
            (0.66, 1.00, "Native MATLAB linprog: 16 directions in 66 ms, matching Python LP to ≈7.23×10⁻¹³ g."),
        ],
    },
    {
        "id": "seg3_simscape",
        "tag": "PILLAR 2 · SIMULINK & SIMSCAPE MULTIBODY",
        "title": "Compliant 3D contact calibration & honest gates.",
        "text": (
            "In Simscape Multibody, we model compliant four-corner contacts and apply direction-dependent loads. "
            "Analytical sliding and rocking checks precede four-layout calibration. "
            "Across these layouts, the order of the weakest ramp thresholds matches the quasi-static prediction. "
            "The largest step-halving change is about 1.02 percent. "
            "One preregistered directional ratio missed its target, and we retain that result."
        ),
        "captions": [
            (0.00, 0.28, "Simscape Multibody: 4-corner Spherical Solid contacts & TimeVarying apparent gravity."),
            (0.28, 0.56, "Analytic sliding/rocking self-checks precede 4-layout, 16-case calibration."),
            (0.56, 0.80, "Weakest-layout rank ρ = 1.000; MaxStep/2 max sensitivity ≈ 1.02% (< 5% gate)."),
            (0.80, 1.00, "Pre-registered E6 missed (1.240 < 1.25) and is retained transparently."),
        ],
    },
    {
        "id": "seg4_genai",
        "tag": "PILLAR 3 · GENAI EQUAL-BUDGET STRESS TESTING",
        "title": "5-seed deduplicated 3D failure discovery (Track C v2).",
        "text": (
            "Generative AI proposes structured, physically motivated stress tests combining contact topology, "
            "friction, mass, and load history, evaluated by the same Simscape backend with zero duplicates. "
            "Across five independent seeds and 384 unique 3D simulations, the hybrid matched physics rules on raw failure count, "
            "but beat every baseline on distinct failure-family coverage in all five seeds, "
            "averaging 4.4 versus 3.0 families, and probed deeper at 0.823 of the nominal margin. "
            "All 86 discovered failures exceeded our conservative robust gate."
        ),
        "captions": [
            (0.00, 0.30, "Frozen GenAI hypotheses target topology, mass corners, friction loss & 5-pulse ratchets."),
            (0.30, 0.58, "5 seeds × B=24 (384 unique 3D sims), shared tabu dedup -> 0.0% near-duplicates."),
            (0.58, 0.82, "Matched raw fails (10.4 vs 11.0), beat all baselines on families 5/5 seeds (4.4 vs 3.0, p1=0.0312)."),
            (0.82, 1.00, "86/86 failures exceeded the robust gate (193/298 non-failures also conservatively rejected)."),
        ],
    },
    {
        "id": "seg5_trackb",
        "tag": "PILLAR 4 · PROJECT #254 UR10e CLOSED-LOOP & HERO REPLAN",
        "title": "The certificate changes the robot's decision.",
        "text": (
            "Now the certificate changes a robot placement decision. "
            "In our six-box UR10e simulation, the first candidate for box five scores 0.154 g, below the 0.25 g requirement. "
            "The alternative scores 0.554 g and is selected. Sampled trajectory checks report no collision flags. "
            "In a separate diagonal test, replanning more than doubles the certificate. "
            "Under the same 315-degree, 0.23 g ramp, the simulated response changes from large tilt and slip to negligible motion."
        ),
        "captions": [
            (0.00, 0.32, "UR10e 6-box kinematic loop: Box 5 Candidate 1 rejected (0.1540 g < 0.25 g)."),
            (0.32, 0.54, "Certified alternative selected (0.5543 g); IK < 0.001 mm, 0 sampled collision flags."),
            (0.54, 0.78, "Separate diagonal hero test: replanning raises cert 2.06× (0.1907 → 0.3923 g)."),
            (0.78, 1.00, "Identical 315°, 0.23 g ramp-hold: tilt 6.64° → 0.002°, slip 72.4 → 0.028 mm."),
        ],
    },
    {
        "id": "seg6_closing",
        "tag": "ONLINE BENCHMARKS · BED-BPP & REPRODUCIBILITY",
        "title": "Verified boundaries. Fully reproducible workflow.",
        "text": (
            "On synthetic orders, the candidate improves the certificate's lower tail. "
            "On 64 projected BED-BPP order prefixes, it retains 26 completions and improves prefix fifth-percentile stability by 5.26 percent. "
            "These are simulation and dataset results, with no hardware validation yet. "
            "StackGuard connects mathematical bounds, AI stress testing, and adaptive placement in a reproducible MATLAB workflow."
        ),
        "captions": [
            (0.00, 0.30, "Synthetic 144 orders: 36/96 (69.2% of 52 ceiling), p05 +7.46% / OOD +13.26%."),
            (0.30, 0.62, "BED-BPP 64 prefixes: 26/64 done, 420/512 items, p05 +5.26% (13/64 < 0.25 g under stress)."),
            (0.62, 1.00, "Simulation & dataset evidence only (no hardware test). Full MATLAB & Python repo reproducible."),
        ],
    },
]


def fnt(path, size):
    return ImageFont.truetype(path, size)


def ffprobe_duration(path: Path) -> float:
    cmd = [FFMPEG, "-i", str(path)]
    p = subprocess.run(cmd, capture_output=True, text=True)
    for ln in p.stderr.splitlines():
        if "Duration:" in ln:
            ts = ln.split("Duration:")[1].split(",")[0].strip()
            hh, mm, ss = ts.split(":")
            return int(hh) * 3600 + int(mm) * 60 + float(ss)
    raise RuntimeError(f"Could not read duration for {path}")


async def gen_tts_all(audio_dir: Path, voice="en-US-AndrewNeural", rate="+4%"):
    import edge_tts

    audio_dir.mkdir(parents=True, exist_ok=True)
    durations = {}
    for seg in SEGMENTS:
        mp3 = audio_dir / f"{seg['id']}.mp3"
        wav = audio_dir / f"{seg['id']}.wav"
        comm = edge_tts.Communicate(seg["text"], voice=voice, rate=rate)
        await comm.save(str(mp3))
        # Pad 0.6s clean silence at tail for pacing
        subprocess.run(
            [FFMPEG, "-y", "-i", str(mp3), "-af", "apad=pad_dur=0.60", "-ar", "48000", "-ac", "2", str(wav)],
            check=True,
            capture_output=True,
        )
        durations[seg["id"]] = ffprobe_duration(wav)
    return durations


def draw_header(draw, tag, title, subtitle):
    draw.text((76, 36), tag, font=fnt(FONT_B, 22), fill=ACCENT)
    draw.text((76, 68), title, font=fnt(FONT_B, 46), fill=WHITE)
    draw.text((76, 126), subtitle, font=fnt(FONT_R, 24), fill=MUTED)


def draw_rounded_card(draw, box, fill=CARD, outline=BORDER, radius=18, width=2):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def paste_fit(canvas: Image.Image, img_path: Path, box, bg=(255, 255, 255), pad=12):
    im = Image.open(img_path).convert("RGB")
    x0, y0, x1, y1 = box
    tw, th = x1 - x0 - 2 * pad, y1 - y0 - 2 * pad
    scale = min(tw / im.width, th / im.height)
    nw, nh = max(1, int(im.width * scale)), max(1, int(im.height * scale))
    im_r = im.resize((nw, nh), Image.Resampling.LANCZOS)
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(box, radius=14, fill=bg)
    px = x0 + (x1 - x0 - nw) // 2
    py = y0 + (y1 - y0 - nh) // 2
    canvas.paste(im_r, (px, py))


def draw_caption_bar(canvas: Image.Image, caption: str):
    overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    bar_box = (90, H - 104, W - 90, H - 24)
    od.rounded_rectangle(bar_box, radius=14, fill=(8, 16, 28, 225), outline=(72, 102, 145, 220), width=2)
    font = fnt(FONT_R, 27)
    lines = textwrap.wrap(caption, width=88)
    total_h = len(lines) * 34
    cy = bar_box[1] + (bar_box[3] - bar_box[1] - total_h) // 2 - 2
    for ln in lines:
        bbox = od.textbbox((0, 0), ln, font=font)
        lw = bbox[2] - bbox[0]
        od.text(((W - lw) // 2, cy), ln, font=font, fill=(246, 249, 255, 255))
        cy += 34
    out = Image.alpha_composite(canvas.convert("RGBA"), overlay).convert("RGB")
    return out


def make_seg2_math_slide(out_png: Path):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    draw_header(d, SEGMENTS[1]["tag"], SEGMENTS[1]["title"],
                "Convex equilibrium LP + inner 16-ray friction cone vs 4-axis heuristic")

    # Left card: crisp geometric illustration of 4-axis square vs true diamond/convex envelope & inscribed disk
    draw_rounded_card(d, (76, 178, 940, 930))
    d.text((108, 202), "Why 4-Axis Sampling Misses 45° / 135° / 315° Weak Directions", font=fnt(FONT_B, 25), fill=WHITE)
    cx, cy, R = 508, 565, 250
    # Axes
    d.line((cx - R - 45, cy, cx + R + 45, cy), fill=(80, 100, 130), width=2)
    d.line((cx, cy - R - 45, cx, cy + R + 45), fill=(80, 100, 130), width=2)
    # 4-axis assumed circle (red dashed approx via segments)
    for deg in range(0, 360, 12):
        a1, a2 = math.radians(deg), math.radians(deg + 7)
        d.line((cx + R * math.cos(a1), cy - R * math.sin(a1),
                cx + R * math.cos(a2), cy - R * math.sin(a2)), fill=RED, width=4)
    # True convex diamond (blue) touching 4 axes at R, min radius R/sqrt(2) at 45 deg
    poly = [(cx + R, cy), (cx, cy - R), (cx - R, cy), (cx, cy + R)]
    d.polygon(poly, fill=(24, 58, 98), outline=ACCENT)
    for i in range(4):
        d.line((poly[i], poly[(i + 1) % 4]), fill=ACCENT, width=5)
    # Inscribed certified disk r = R / sqrt(2) (green)
    r_in = R / math.sqrt(2.0)
    d.ellipse((cx - r_in, cy - r_in, cx + r_in, cy + r_in), outline=GREEN, width=5)
    # 315 deg failure arrow
    a315 = math.radians(315)
    d.line((cx, cy, cx + R * math.cos(a315), cy - R * math.sin(a315)), fill=AMBER, width=4)
    d.ellipse((cx + r_in * math.cos(a315) - 7, cy - r_in * math.sin(a315) - 7,
               cx + r_in * math.cos(a315) + 7, cy - r_in * math.sin(a315) + 7), fill=GREEN)
    d.ellipse((cx + R * math.cos(a315) - 7, cy - R * math.sin(a315) - 7,
               cx + R * math.cos(a315) + 7, cy - R * math.sin(a315) + 7), fill=RED)
    d.text((cx + R + 12, cy - 14), "0°", font=fnt(FONT_B, 22), fill=MUTED)
    d.text((cx - 18, cy - R - 38), "90°", font=fnt(FONT_B, 22), fill=MUTED)
    d.text((cx - R - 58, cy - 14), "180°", font=fnt(FONT_B, 22), fill=MUTED)
    d.text((cx - 24, cy + R + 12), "270°", font=fnt(FONT_B, 22), fill=MUTED)
    d.text((cx + 150, cy + 178), "315° blind spot", font=fnt(FONT_B, 22), fill=AMBER)

    # Legend strip inside left card
    d.line((110, 882, 155, 882), fill=RED, width=4)
    d.text((165, 868), "4-Axis Assumed Circle", font=fnt(FONT_R, 20), fill=RED)
    d.line((415, 882, 460, 882), fill=ACCENT, width=5)
    d.text((470, 868), "Convex Feasible Set", font=fnt(FONT_R, 20), fill=ACCENT)
    d.line((695, 882, 740, 882), fill=GREEN, width=5)
    d.text((750, 868), "Certified Disk", font=fnt(FONT_R, 20), fill=GREEN)

    # Right side metric cards
    cards = [
        ("THEORETICAL WORST-CASE GAP", "+41.4%", "sec(45°) - 1 on convex acceleration sets", RED),
        ("DIAG_BAND ARCHIVED GAP", "+35.0% SOCP  |  +24.0% 3D Ramp", "4-axis 0.2625 g vs SOCP 0.1945 g vs 3D 0.2118 g", AMBER),
        ("CERTIFIED OMNIDIRECTIONAL LOWER BOUND", "a_cert = M · cos(Δ / 2)", "Inner 16-ray LP  <=  Circular SOCP  <=  Outer 16-ray LP", GREEN),
        ("NATIVE MATLAB linprog GATE", "66 ms (16 dirs)  |  ≈ 7.23×10⁻¹³ g", "MATLAB linprog vs Python identical polyhedral LP (bridge_1 82 ms)\n256 held-out direction/cone solves · 732 primal witnesses (≈8.88e-16)", ACCENT),
    ]
    cy0 = 178
    for lbl, big, sub, col in cards:
        h_c = 172 if "\n" not in sub else 196
        draw_rounded_card(d, (976, cy0, 1844, cy0 + h_c))
        d.text((1008, cy0 + 20), lbl, font=fnt(FONT_B, 20), fill=MUTED)
        d.text((1008, cy0 + 54), big, font=fnt(FONT_B, 38), fill=col)
        d.text((1008, cy0 + 112), sub, font=fnt(FONT_R, 22), fill=WHITE)
        cy0 += h_c + 20

    im.save(out_png)


def make_seg3_simscape_slides(assets_dir: Path, out_a: Path, out_b: Path):
    # Slide 3A: Simulink block diagram + analytical self-check card
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    draw_header(d, SEGMENTS[2]["tag"], SEGMENTS[2]["title"],
                "Programmatic Simscape Multibody R2026b model (4-corner Spherical Solid + Spatial Contact Force)")
    diag_png = assets_dir / "simulink_model_diagram.png"
    if diag_png.exists() and diag_png.stat().st_size > 5000:
        paste_fit(im, diag_png, (76, 180, 1260, 920), bg=(255, 255, 255), pad=14)
    else:
        paste_fit(im, ROOT / "matlab/simscape/stage2_results/fig_polar_calibration.png", (76, 180, 1260, 920))

    draw_rounded_card(d, (1294, 180, 1844, 920))
    items = [
        ("SOLVER & CONTACT PROXY", "ode23t · k = 5e6 N/m · ζ = 0.4", "4-corner Spherical Solid eliminates flat-face degeneracy\nTimeVarying apparent gravity [-ax; -ay; -g]", ACCENT),
        ("STAGE 1 ANALYTIC SELF-CHECKS", "SC1 0.62%  |  SC2a +1.72%", "SC2b Housner 2° quarter-period: 0.1127 s (0.04% k-spread)\nDisclosed: SC2c +10.38% slip; SC3 edge k=1e6 fail -> k=5e6", GREEN),
        ("STAGE 2 CALIBRATION GATES", "ρ = 1.000  |  MaxStep/2 ≈ 1.02%", "4 layouts · 16 matrix entries · E1 PASS (min ratio 1.000)\nE2: 16/16 executed [0.90,1.15] (13/16 literal protocol*)", WHITE),
        ("HONEST PRE-REGISTERED MISS", "E6: 1.240 < 1.25 (Retained)", "3.2 mm sphere proxy plausibly shifts ramp threshold;\nmeasured 3D anisotropy 1.350 matches exact SOCP 1.350", AMBER),
    ]
    y = 204
    for lbl, big, sub, col in items:
        d.text((1322, y), lbl, font=fnt(FONT_B, 18), fill=MUTED)
        d.text((1322, y + 26), big, font=fnt(FONT_B, 27), fill=col)
        d.text((1322, y + 66), sub, font=fnt(FONT_R, 19), fill=WHITE)
        y += 174
    im.save(out_a)

    # Slide 3B: Polar Calibration + Ratchet & Mass figures
    im2 = Image.new("RGB", (W, H), BG)
    d2 = ImageDraw.Draw(im2)
    draw_header(d2, SEGMENTS[2]["tag"], "360° Polar Calibration & Dynamic Reserve",
                "MATLAB R2026b Stage 2: 16-direction diag_band, 8-direction bridge_1, 0.2 s pulse & sub-uplift ratchet")
    paste_fit(im2, ROOT / "matlab/simscape/stage2_results/fig_polar_calibration.png", (76, 184, 1180, 920))
    paste_fit(im2, ROOT / "matlab/simscape/stage2_results/fig_ratchet_and_mass.png", (1208, 184, 1844, 650))
    draw_rounded_card(d2, (1208, 676, 1844, 920))
    d2.text((1236, 700), "STAGE 2 CALIBRATION VERDICT", font=fnt(FONT_B, 20), fill=ACCENT)
    d2.text((1236, 738), "E1 PASS  ·  E3 ρ = 1.000  ·  MaxStep/2 ≤ 1.03%", font=fnt(FONT_B, 24), fill=GREEN)
    d2.text((1236, 782), "• 16/16 within executed [0.90, 1.15]·SOCP (13/16 protocol*)\n• 10/10 sub-uplift (0.85·disk) ratchet runs settled\n• E6 = 1.240 < 1.25 preserved as honest miss", font=fnt(FONT_R, 20), fill=WHITE)
    im2.save(out_b)


def make_seg4_genai_slides(out_a: Path, out_b: Path):
    # Slide 4A: Frozen GenAI hypothesis JSON + mechanism rationale
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    draw_header(d, SEGMENTS[3]["tag"], "Frozen GenAI Stress-Test Hypotheses (Offline Pool24)",
                "Structured physical mechanisms frozen before MATLAB execution; identical tabu dedup filter across methods")
    draw_rounded_card(d, (76, 184, 1140, 924), fill=(16, 28, 46))
    d.text((108, 210), "experiments/v10_simscape/genai_3d_hypotheses_pool24.json (frozen_before_execution: true)", font=fnt(FONT_MONO, 19), fill=ACCENT)
    code_lines = [
        '{',
        '  "id": "P03",',
        '  "family": "diag_band_315_ratchet",',
        '  "layout": "diag_band",',
        '  "mass_mode": "socp_worst",',
        '  "mu_scale": 0.80,          // -20% humidity/surface friction loss',
        '  "angle_deg": 315.0,        // perpendicular to 45-225 deg narrow band',
        '  "wave_type": "ratchet_5",  // 5 x 0.20s start-stop pulses',
        '  "a_frac": 0.94,            // strictly INSIDE nominal 4-axis M4 safe zone',
        '  "rationale": "5 repeated diagonal pulses above uplift threshold',
        '               amplify rocking into near-complete capsize."',
        '}',
        '',
        '// Track C v2 Hardening (Pre-Registered):',
        '// - 5 independent seeds: [2026121802 .. 2026121842], B = 24 sims/method/seed',
        '// - Stratified 12/24 pool draw + 12 tabu-dedup local refinements',
        '// - Shared is_near_dup_candidate() applied identically to Adaptive & GenAI',
        '//   -> Achieved 0.0% near-duplicates & 0 invalid proposals across all 384 sims!',
    ]
    cy = 258
    for ln in code_lines:
        col = GREEN if ln.strip().startswith("//") else (AMBER if '"rationale"' in ln or '"family"' in ln else WHITE)
        d.text((108, cy), ln, font=fnt(FONT_MONO, 21), fill=col)
        cy += 34

    draw_rounded_card(d, (1176, 184, 1844, 924))
    blocks = [
        ("SEARCH SPACE & BUDGET", "384 Unique 3D Simscape Runs", "All tests strictly inside nominal M4 (0.65–0.98×M4)\n5 seeds × 24 sims (Physics_Rules paired once)", ACCENT),
        ("TABU DEDUP HYGIENE", "0.0% Near-Dup  |  0 Invalid", "Tightened from v1 (25%) to 0.0% across all 4 methods", GREEN),
        ("DISTINCT FAILURE FAMILIES", "4.40 ± 0.55 vs 3.00 (/8)", "GenAI beat Physics, Adaptive & LHS on 5/5 seeds\nExact 2^5 permutation: p1 = 0.0312, Cohen dz = +2.56", AMBER),
        ("HONEST RAW FAILURE RATE", "10.40 ± 2.97 vs 11.00 (Tied)", "Tied hand-tuned Physics Rules (p2 = 0.875); beat\nAdaptive (+7.00, 5/5) & LHS (+9.20, 5/5). Claim scoped\nto broader family coverage & deeper probing (0.823×M4).", WHITE),
    ]
    y = 208
    for lbl, big, sub, col in blocks:
        d.text((1206, y), lbl, font=fnt(FONT_B, 18), fill=MUTED)
        d.text((1206, y + 26), big, font=fnt(FONT_B, 30), fill=col)
        d.text((1206, y + 66), sub, font=fnt(FONT_R, 19), fill=WHITE)
        y += 176
    im.save(out_a)

    # Slide 4B: Actual MATLAB 5-seed figure + full 2x2 contingency table
    im2 = Image.new("RGB", (W, H), BG)
    d2 = ImageDraw.Draw(im2)
    draw_header(d2, SEGMENTS[3]["tag"], SEGMENTS[3]["title"],
                "Native MATLAB R2026b 5-seed results (1,018.7 s, 384 unique 3D runs) & full conservative gate contingency")
    paste_fit(im2, ROOT / "matlab/simscape/trackc_v2_results/fig_trackc_v2_5seeds.png", (76, 184, 1844, 718))
    draw_rounded_card(d2, (76, 742, 1844, 932))
    d2.text((110, 764), "FULL 384-SIM CONSERVATIVE GATE CONTINGENCY (min(SOCP_worst, 0.80·μ))", font=fnt(FONT_B, 21), fill=ACCENT)
    d2.text((110, 804), "Recall: 86 / 86 (100.0%)", font=fnt(FONT_B, 36), fill=GREEN)
    d2.text((110, 854), "61 toppled + 25 slipped · FN = 0", font=fnt(FONT_R, 21), fill=MUTED)
    d2.text((640, 804), "Non-Failure Rejections: 193 / 298 (64.8%)", font=fnt(FONT_B, 32), fill=AMBER)
    d2.text((640, 854), "TN = 105 · Explicit conservatism trade-off of worst-corner screening", font=fnt(FONT_R, 21), fill=MUTED)
    d2.text((1370, 804), "5/5 Seeds Deepest", font=fnt(FONT_B, 32), fill=WHITE)
    d2.text((1370, 854), "0.823 ± 0.003 vs 0.850 (p1 = 0.0312)", font=fnt(FONT_R, 21), fill=MUTED)
    im2.save(out_b)


def make_seg5_hero_curves_slide(assets_dir: Path, out_png: Path):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    draw_header(d, SEGMENTS[4]["tag"], "Hero Replan Verification: 315°, 0.23 g Identical Ramp-Hold",
                "Reordering heavy carton to base more than doubles certified capacity (0.1907 → 0.3923 g, +105.7%)")
    ts_path = assets_dir / "hero_timeseries.json"
    if ts_path.exists():
        ts = json.loads(ts_path.read_text(encoding="utf-8"))
        # Draw crisp 2-panel curves (Tilt & Displacement) directly via Pillow
        for pi, (title, y_b, y_a, ymax, unit) in enumerate([
            ("3D Simscape Peak Tilt Angle (deg)", ts["tilt_before"], ts["tilt_after"], 7.5, "deg"),
            ("3D Simscape Max Horizontal Displacement (mm)", ts["slip_before"], ts["slip_after"], 80.0, "mm"),
        ]):
            bx0 = 76 + pi * 900
            box = (bx0, 190, bx0 + 868, 760)
            draw_rounded_card(d, box)
            d.text((bx0 + 28, 212), title, font=fnt(FONT_B, 25), fill=WHITE)
            px0, py0, px1, py1 = bx0 + 84, 270, bx0 + 826, 690
            d.rectangle((px0, py0, px1, py1), fill=(15, 28, 46), outline=BORDER, width=2)
            for g in range(5):
                gy = py1 - int((py1 - py0) * g / 4)
                d.line((px0, gy, px1, gy), fill=(36, 54, 80), width=1)
                d.text((px0 - 66, gy - 11), f"{ymax * g / 4:.1f}", font=fnt(FONT_R, 18), fill=MUTED)
            tb, ta = ts["t_before"], ts["t_after"]
            tmax = max(tb[-1], ta[-1], 1.5)
            def to_pts(t_arr, y_arr):
                return [(px0 + (t / tmax) * (px1 - px0), py1 - min(1.0, max(0.0, y / ymax)) * (py1 - py0)) for t, y in zip(t_arr, y_arr)]
            d.line(to_pts(tb, y_b), fill=RED, width=5)
            d.line(to_pts(ta, y_a), fill=GREEN, width=5)
            d.text((px0 + 18, py0 + 16), f"Before Replan (cert 0.1907 g): peak {max(y_b):.2f} {unit}", font=fnt(FONT_B, 21), fill=RED)
            d.text((px0 + 18, py0 + 48), f"After Replan  (cert 0.3923 g): peak {max(y_a):.3f} {unit}", font=fnt(FONT_B, 21), fill=GREEN)
            d.text((px0 + (px1 - px0) // 2 - 42, py1 + 14), "Time (s)", font=fnt(FONT_R, 20), fill=MUTED)

    draw_rounded_card(d, (76, 788, 1844, 932))
    d.text((110, 814), "Track B 6-Box UR10e Summary: Box 5 Rejected 0.1540 g < 0.25 g → Selected 0.5543 g  |  Final 6-box 3D Simscape @ 0.25 g: 0.003° tilt, 0.03 mm slip (SURVIVED)",
           font=fnt(FONT_B, 22), fill=WHITE)
    d.text((110, 862), "Note: UR10e kinematic replay (IK < 0.001 mm, 0 sampled collision flags every 3rd waypoint); separate Simscape contact replay; no physical robot test.",
           font=fnt(FONT_R, 20), fill=MUTED)
    im.save(out_png)


def make_seg6_closing_slide(out_png: Path):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    draw_header(d, SEGMENTS[5]["tag"], SEGMENTS[5]["title"],
                "Paired online evaluation on 144 synthetic orders + 64 BED-BPP real warehouse order prefixes")

    # Left card: Synthetic 144 orders
    draw_rounded_card(d, (76, 184, 934, 710))
    d.text((110, 212), "SYNTHETIC PAIRED BENCHMARK (144 ORDERS)", font=fnt(FONT_B, 22), fill=ACCENT)
    d.text((110, 256), "36 / 96", font=fnt(FONT_B, 56), fill=WHITE)
    d.text((318, 274), "orders completed (37.5% abs · 69.2% of 52 ceiling)", font=fnt(FONT_R, 23), fill=MUTED)
    d.text((110, 348), "+7.46% p05 tail", font=fnt(FONT_B, 42), fill=GREEN)
    d.text((110, 404), "V0.9 96 orders: 0.17060 → 0.18333 g (484 vs 485 boxes)\nPaired mean +0.00631 g, 95% CI [+0.00156, +0.01280]", font=fnt(FONT_R, 22), fill=WHITE)
    d.text((110, 492), "+13.26% OOD p05 tail", font=fnt(FONT_B, 38), fill=GREEN)
    d.text((110, 544), "48 heavy-top orders: 0.16325 → 0.18489 g\nTrade-off: 11 vs 12 completions, 222 vs 224 items", font=fnt(FONT_R, 22), fill=WHITE)
    d.text((110, 636), "Strictly online: zero future item or order-length access.", font=fnt(FONT_R, 20), fill=MUTED)

    # Right card: BED-BPP 64 real-order prefixes + +-20% sensitivity
    draw_rounded_card(d, (976, 184, 1844, 710))
    d.text((1010, 212), "EXTERNAL BED-BPP (64 × 8 PROJECTED PREFIXES)", font=fnt(FONT_B, 22), fill=AMBER)
    d.text((1010, 256), "26 / 64", font=fnt(FONT_B, 56), fill=WHITE)
    d.text((1218, 274), "prefixes completed · 420 vs 421 / 512 items", font=fnt(FONT_R, 23), fill=MUTED)
    d.text((1010, 348), "+5.26% prefix p05  |  +7.31% stress p05", font=fnt(FONT_B, 34), fill=GREEN)
    d.text((1010, 404), "Nominal p05: 0.23294 → 0.24520 g (0.061 s/order, 11.6× vs Reserve)\nCombined stress (μ−20% + upper +20%): 0.21513 → 0.23086 g\n0 / 64 static rest instabilities across all 6 perturbation regimes", font=fnt(FONT_R, 21), fill=WHITE)
    d.text((1010, 526), "Regime Boundary Disclosed Honestly:", font=fnt(FONT_B, 22), fill=AMBER)
    d.text((1010, 560), "• 13/64 candidate stacks < 0.25 g under combined stress; CI includes 0\n• 0/64 material M4 overestimates on 200 mm projected grocery prefixes\n• Source: Kagerer et al., IJRR 2023 (cached externally, cited)", font=fnt(FONT_R, 20), fill=MUTED)

    # Bottom closing banner
    draw_rounded_card(d, (76, 738, 1844, 932), fill=(18, 36, 62), outline=ACCENT, width=2)
    d.text((112, 764), "StackGuard — MathWorks Global Student Challenge 2026  |  Project #254", font=fnt(FONT_B, 32), fill=WHITE)
    d.text((112, 814), "Reproducible MATLAB R2026b (.slx, linprog, Simscape, UR10e) + Python Regression Suite (3/3 PASS)", font=fnt(FONT_R, 24), fill=ACCENT)
    d.text((112, 862), "Simulation & dataset validation only (no physical hardware test yet)   ·   #GlobalStudentChallenge2026", font=fnt(FONT_R, 22), fill=MUTED)
    im.save(out_png)


def render_static_segment(slide_paths_and_weights, captions, wav_path: Path, out_mp4: Path, work_dir: Path):
    dur = ffprobe_duration(wav_path)
    # Build frame chunks per caption window for crisp burned-in subtitles
    chunk_mp4s = []
    for ci, (f0, f1, cap_txt) in enumerate(captions):
        c_dur = max(0.5, (f1 - f0) * dur)
        # Pick which slide belongs to midpoint of this caption
        mid = 0.5 * (f0 + f1)
        chosen = slide_paths_and_weights[-1][0]
        acc = 0.0
        for sp, w in slide_paths_and_weights:
            acc += w
            if mid <= acc + 1e-6:
                chosen = sp
                break
        base_im = Image.open(chosen).convert("RGB")
        framed = draw_caption_bar(base_im, cap_txt)
        frame_png = work_dir / f"{out_mp4.stem}_cap{ci}.png"
        framed.save(frame_png)
        c_mp4 = work_dir / f"{out_mp4.stem}_cap{ci}.mp4"
        subprocess.run(
            [FFMPEG, "-y", "-loop", "1", "-i", str(frame_png), "-t", f"{c_dur:.3f}",
             "-r", str(FPS), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "18", str(c_mp4)],
            check=True, capture_output=True,
        )
        chunk_mp4s.append(c_mp4)

    lst = work_dir / f"{out_mp4.stem}_list.txt"
    lst.write_text("\n".join(f"file '{p.as_posix()}'" for p in chunk_mp4s) + "\n", encoding="utf-8")
    raw_v = work_dir / f"{out_mp4.stem}_vid.mp4"
    subprocess.run(
        [FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(raw_v)],
        check=True, capture_output=True,
    )
    subprocess.run(
        [FFMPEG, "-y", "-i", str(raw_v), "-i", str(wav_path), "-map", "0:v:0", "-map", "1:a:0",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(out_mp4)],
        check=True, capture_output=True,
    )


def build_video_overlay_segment(bg_png: Path, video_inputs, filter_complex: str, captions, wav_path: Path, out_mp4: Path, work_dir: Path, loop_inputs: bool = False):
    """Composite live MATLAB video(s) onto a deep-navy card template, burn caption bar via Pillow PNG overlays."""
    dur = ffprobe_duration(wav_path)
    # First composite live video onto background card for full duration
    comp_mp4 = work_dir / f"{out_mp4.stem}_comp.mp4"
    cmd = [FFMPEG, "-y", "-loop", "1", "-i", str(bg_png)]
    for v_in in video_inputs:
        if loop_inputs:
            cmd += ["-stream_loop", "-1", "-i", str(v_in)]
        else:
            cmd += ["-i", str(v_in)]
    cmd += [
        "-filter_complex", filter_complex,
        "-map", "[vout]", "-t", f"{dur:.3f}", "-r", str(FPS),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "18", str(comp_mp4),
    ]
    subprocess.run(cmd, check=True, capture_output=True)

    # Overlay timed transparent caption PNGs
    cap_pngs = []
    for ci, (f0, f1, cap_txt) in enumerate(captions):
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        bar_box = (90, H - 104, W - 90, H - 24)
        od.rounded_rectangle(bar_box, radius=14, fill=(8, 16, 28, 225), outline=(72, 102, 145, 220), width=2)
        font = fnt(FONT_R, 27)
        lines = textwrap.wrap(cap_txt, width=88)
        total_h = len(lines) * 34
        cy = bar_box[1] + (bar_box[3] - bar_box[1] - total_h) // 2 - 2
        for ln in lines:
            bbox = od.textbbox((0, 0), ln, font=font)
            lw = bbox[2] - bbox[0]
            od.text(((W - lw) // 2, cy), ln, font=font, fill=(246, 249, 255, 255))
            cy += 34
        cp = work_dir / f"{out_mp4.stem}_ov{ci}.png"
        ov.save(cp)
        cap_pngs.append((f0 * dur, f1 * dur, cp))

    cmd2 = [FFMPEG, "-y", "-i", str(comp_mp4)]
    for _, _, cp in cap_pngs:
        cmd2 += ["-i", str(cp)]
    cmd2 += ["-i", str(wav_path)]
    fc = []
    prev = "[0:v]"
    for idx, (t0, t1, _) in enumerate(cap_pngs, start=1):
        nxt = f"[c{idx}]"
        fc.append(f"{prev}[{idx}:v]overlay=0:0:enable='between(t,{t0:.3f},{t1:.3f})'{nxt}")
        prev = nxt
    audio_idx = len(cap_pngs) + 1
    cmd2 += [
        "-filter_complex", ";".join(fc),
        "-map", prev, "-map", f"{audio_idx}:a:0",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "18",
        "-c:a", "aac", "-b:a", "192k", "-shortest", str(out_mp4),
    ]
    subprocess.run(cmd2, check=True, capture_output=True)


def make_hook_bg(out_png: Path):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    draw_header(d, SEGMENTS[0]["tag"], SEGMENTS[0]["title"],
                "Simscape Multibody R2026b  |  Identical 0.23 g ramp-hold  |  Archived 3D model replay")
    # Two clean side-by-side cards (left 0 deg, right 315 deg)
    draw_rounded_card(d, (68, 184, 938, 868))
    d.text((96, 204), "0°  |  SURVIVES", font=fnt(FONT_B, 30), fill=GREEN)
    d.text((96, 818), "Peak tilt: 0.04°   ·   Slip: 0.4 mm", font=fnt(FONT_B, 25), fill=WHITE)

    draw_rounded_card(d, (982, 184, 1852, 868))
    d.text((1010, 204), "315°  |  MODEL FAILURE (TOPPLED)", font=fnt(FONT_B, 30), fill=RED)
    d.text((1010, 818), "Peak tilt: 10.21°   ·   Slip: 111.7 mm", font=fnt(FONT_B, 25), fill=WHITE)

    d.text((76, 892), "4-Axis Score: 0.2625 g (green light both!)   ·   Quasi-Static SOCP Disk: 0.1945 g   ·   No hardware test",
           font=fnt(FONT_B, 25), fill=AMBER)
    im.save(out_png)


def make_ur10e_bg(out_png: Path):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    draw_header(d, SEGMENTS[4]["tag"], "UR10e 6-Box Adaptive Placement (Box 5 Gate Rejection)",
                "Robotics System Toolbox (universalUR10e) + native MATLAB LP gate (a_req = 0.25 g)")
    draw_rounded_card(d, (68, 184, 1340, 924))
    draw_rounded_card(d, (1374, 184, 1852, 924))
    items = [
        ("BOX 5 CANDIDATE 1", "REJECTED: 0.1540 g", "Below 0.25 g requirement\n(overhang tipping risk)", RED),
        ("BOX 5 CANDIDATE 2", "SELECTED: 0.5543 g", "Balanced bridge support\nCertified >= 0.25 g gate", GREEN),
        ("KINEMATIC METRICS", "IK < 0.001 mm", "0 sampled collision flags\nEE accel 0.034–0.064 g", ACCENT),
        ("FINAL 6-BOX SIMSCAPE", "0.003° / 0.03 mm", "Verified @ 0.25 g (270°)\nSURVIVED (ramp-hold)", WHITE),
    ]
    y = 212
    for lbl, big, sub, col in items:
        d.text((1404, y), lbl, font=fnt(FONT_B, 18), fill=MUTED)
        d.text((1404, y + 26), big, font=fnt(FONT_B, 30), fill=col)
        d.text((1404, y + 66), sub, font=fnt(FONT_R, 20), fill=WHITE)
        y += 174
    im.save(out_png)


def make_hero_split_bg(out_png: Path):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    draw_header(d, SEGMENTS[4]["tag"], "Hero Replan: Before vs After (315°, 0.23 g Ramp-Hold)",
                "Identical 3D Simscape Multibody excitation · Heavy box moved to pallet base (+105.7% certificate)")
    draw_rounded_card(d, (68, 184, 938, 868))
    d.text((96, 204), "BEFORE REPLAN  |  cert = 0.1907 g", font=fnt(FONT_B, 28), fill=RED)
    d.text((96, 818), "Peak tilt: 6.64°   ·   Slip: 72.4 mm  (TOPPLED)", font=fnt(FONT_B, 24), fill=RED)

    draw_rounded_card(d, (982, 184, 1852, 868))
    d.text((1010, 204), "AFTER REPLAN  |  cert = 0.3923 g (2.06×)", font=fnt(FONT_B, 28), fill=GREEN)
    d.text((1010, 818), "Peak tilt: 0.002°   ·   Slip: 0.028 mm  (SURVIVED)", font=fnt(FONT_B, 24), fill=GREEN)

    d.text((76, 892), "4-axis score falsely passed Before (0.2625 g > 0.23 g) · StackGuard rejected and replanned",
           font=fnt(FONT_B, 24), fill=AMBER)
    im.save(out_png)


def load_custom_voice_dir(voice_dir: Path, audio_dir: Path):
    """Normalize user-recorded 6 segment audio files (.m4a/.mp3/.wav/.aac/.flac) into 48kHz broadcast WAVs."""
    durations = {}
    exts = (".wav", ".m4a", ".mp3", ".aac", ".flac", ".ogg")
    for seg in SEGMENTS:
        sid = seg["id"]
        found = None
        for ext in exts:
            cand = voice_dir / f"{sid}{ext}"
            if cand.exists():
                found = cand
                break
        if found is None:
            # Also allow shorthand prefix like 1.m4a / seg1.m4a
            num = sid.split("_")[0].replace("seg", "")
            for pat in (f"seg{num}", num):
                for ext in exts:
                    cand = voice_dir / f"{pat}{ext}"
                    if cand.exists():
                        found = cand
                        break
                if found:
                    break
        if found is None:
            raise FileNotFoundError(f"Missing recorded voice file for {sid} in {voice_dir}")
        wav = audio_dir / f"{sid}.wav"
        subprocess.run(
            [FFMPEG, "-y", "-i", str(found),
             "-af", "highpass=f=80,afftdn=nf=-25,loudnorm=I=-16:TP=-1.5:LRA=11,apad=pad_dur=0.50",
             "-ar", "48000", "-ac", "2", str(wav)],
            check=True, capture_output=True,
        )
        durations[sid] = ffprobe_duration(wav)
    return durations


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tts-only", action="store_true", help="Only generate neural English TTS and report durations.")
    ap.add_argument("--reuse-tts", action="store_true", help="Reuse existing WAV voiceovers in build_work/audio.")
    ap.add_argument("--voice-dir", type=Path, default=None, help="Directory with human-recorded seg1..seg6 audio files.")
    ap.add_argument("--assets-zip", type=Path, default=None, help="Path to stackguard_video_assets.zip from MATLAB Online.")
    ap.add_argument("--out-mp4", type=Path, default=VID_DIR / "StackGuard_GSC2026_3min.mp4")
    args = ap.parse_args()

    work_dir = VID_DIR / "build_work"
    audio_dir = work_dir / "audio"
    slides_dir = work_dir / "slides"
    assets_dir = work_dir / "matlab_assets"
    for d in (work_dir, audio_dir, slides_dir, assets_dir):
        d.mkdir(parents=True, exist_ok=True)

    if args.voice_dir is not None:
        durations = load_custom_voice_dir(args.voice_dir, audio_dir)
    elif args.reuse_tts and all((audio_dir / f"{s['id']}.wav").exists() for s in SEGMENTS):
        durations = {s["id"]: ffprobe_duration(audio_dir / f"{s['id']}.wav") for s in SEGMENTS}
    else:
        durations = asyncio.run(gen_tts_all(audio_dir))
    total_s = sum(durations.values())
    print("=== NEURAL ENGLISH TTS DURATIONS ===")
    for k, v in durations.items():
        print(f"  {k:16s}: {v:5.2f} s")
    print(f"  TOTAL DURATION  : {total_s:5.2f} s ({total_s/60:.2f} min)")
    if args.tts_only:
        return

    if args.assets_zip and args.assets_zip.exists():
        with zipfile.ZipFile(args.assets_zip, "r") as zf:
            for member in zf.namelist():
                bn = Path(member).name
                if bn:
                    (assets_dir / bn).write_bytes(zf.read(member))
        print(f"Extracted MATLAB assets from {args.assets_zip} -> {assets_dir}")

    # Generate high-res deep-navy slides
    s1_bg = slides_dir / "seg1_hook_bg.png"; make_hook_bg(s1_bg)
    s2_png = slides_dir / "seg2_math.png"; make_seg2_math_slide(s2_png)
    s3a_png = slides_dir / "seg3a_simulink.png"; s3b_png = slides_dir / "seg3b_polar.png"
    make_seg3_simscape_slides(assets_dir, s3a_png, s3b_png)
    s4a_png = slides_dir / "seg4a_genai_json.png"; s4b_png = slides_dir / "seg4b_trackc_v2.png"
    make_seg4_genai_slides(s4a_png, s4b_png)
    s5_ur_bg = slides_dir / "seg5_ur10e_bg.png"; make_ur10e_bg(s5_ur_bg)
    s5_hero_bg = slides_dir / "seg5_hero_bg.png"; make_hero_split_bg(s5_hero_bg)
    s5_curves = slides_dir / "seg5_curves.png"; make_seg5_hero_curves_slide(assets_dir, s5_curves)
    s6_png = slides_dir / "seg6_closing.png"; make_seg6_closing_slide(s6_png)

    seg_mp4s = []

    # Seg 1: Prefer clean pre-cropped hook_opening_preview.mp4 (split-screen 0 vs 315 + front tilt detail)
    m1 = work_dir / "seg1_hook.mp4"
    hook_clean = VID_DIR / "hook_opening_preview.mp4"
    if hook_clean.exists():
        # Gently stretch hook_opening_preview (~17s) to fill seg1 audio (~22s) via clean last-frame hold + burn captions
        dur1 = durations["seg1_hook"]
        hook_dur = ffprobe_duration(hook_clean)
        pad_tail = max(0.0, dur1 - hook_dur + 0.5)
        fc1 = f"[1:v]scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=#0b1626,tpad=stop_mode=clone:stop_duration={pad_tail:.3f}[vout]"
        build_video_overlay_segment(s1_bg, [hook_clean], fc1, SEGMENTS[0]["captions"], audio_dir / "seg1_hook.wav", m1, work_dir)
    else:
        render_static_segment([(VID_DIR / "hook_preview_frame.png", 0.55), (VID_DIR / "hook_front_preview_frame.png", 0.45)],
                              SEGMENTS[0]["captions"], audio_dir / "seg1_hook.wav", m1, work_dir)
    seg_mp4s.append(m1)

    # Seg 2: Math & MATLAB LP Gate
    m2 = work_dir / "seg2_math.mp4"
    render_static_segment([(s2_png, 1.0)], SEGMENTS[1]["captions"], audio_dir / "seg2_math.wav", m2, work_dir)
    seg_mp4s.append(m2)

    # Seg 3: Simulink Diagram + Stage 2 Polar Calibration
    m3 = work_dir / "seg3_simscape.mp4"
    render_static_segment([(s3a_png, 0.45), (s3b_png, 0.55)], SEGMENTS[2]["captions"], audio_dir / "seg3_simscape.wav", m3, work_dir)
    seg_mp4s.append(m3)

    # Seg 4: GenAI Track C v2 (5-seed 0% dup)
    m4 = work_dir / "seg4_genai.mp4"
    render_static_segment([(s4a_png, 0.42), (s4b_png, 0.58)], SEGMENTS[3]["captions"], audio_dir / "seg4_genai.wav", m4, work_dir)
    seg_mp4s.append(m4)

    # Seg 5: Split audio cleanly into UR10e live replay + Hero Before/After live split-screen + Curves
    m5 = work_dir / "seg5_trackb.mp4"
    ur_avi = assets_dir / "ur10e_6box_replay.avi"
    hb_avi = assets_dir / "hero_before_front.avi"
    ha_avi = assets_dir / "hero_after_front.avi"
    dur5 = durations["seg5_trackb"]
    if ur_avi.exists() and hb_avi.exists() and ha_avi.exists():
        # Split seg5 into Part 5A (0..54% UR10e replay) and Part 5B (54..100% Hero Before vs After live AVI)
        t_split = dur5 * 0.54
        w5a = work_dir / "seg5a.wav"; w5b = work_dir / "seg5b.wav"
        subprocess.run([FFMPEG, "-y", "-i", str(audio_dir / "seg5_trackb.wav"), "-t", f"{t_split:.3f}", str(w5a)], check=True, capture_output=True)
        subprocess.run([FFMPEG, "-y", "-i", str(audio_dir / "seg5_trackb.wav"), "-ss", f"{t_split:.3f}", str(w5b)], check=True, capture_output=True)
        m5a = work_dir / "seg5a_ur10e.mp4"; m5b = work_dir / "seg5b_hero.mp4"
        fc5a = (
            "[1:v]setpts=1.80*PTS,scale=1232:700:force_original_aspect_ratio=decrease,"
            "pad=1232:700:(ow-iw)/2:(oh-ih)/2:color=white,tpad=stop_mode=clone:stop_duration=15[vU];"
            "[0:v][vU]overlay=88:204[vout]"
        )
        caps5a = [(0.0, 0.58, SEGMENTS[4]["captions"][0][2]), (0.58, 1.0, SEGMENTS[4]["captions"][1][2])]
        build_video_overlay_segment(s5_ur_bg, [ur_avi], fc5a, caps5a, w5a, m5a, work_dir, loop_inputs=False)

        fc5b = (
            "[1:v]setpts=1.65*PTS,scale=830:540:force_original_aspect_ratio=decrease,pad=830:540:(ow-iw)/2:(oh-ih)/2:color=white,tpad=stop_mode=clone:stop_duration=20[vB];"
            "[2:v]setpts=1.65*PTS,scale=830:540:force_original_aspect_ratio=decrease,pad=830:540:(ow-iw)/2:(oh-ih)/2:color=white,tpad=stop_mode=clone:stop_duration=20[vA];"
            "[0:v][vB]overlay=88:254[t1];[t1][vA]overlay=1002:254[vout]"
        )
        caps5b = [(0.0, 0.52, SEGMENTS[4]["captions"][2][2]), (0.52, 1.0, SEGMENTS[4]["captions"][3][2])]
        build_video_overlay_segment(s5_hero_bg, [hb_avi, ha_avi], fc5b, caps5b, w5b, m5b, work_dir, loop_inputs=False)
        seg_mp4s.extend([m5a, m5b])
    else:
        render_static_segment([(s5_curves, 1.0)], SEGMENTS[4]["captions"], audio_dir / "seg5_trackb.wav", m5, work_dir)
        seg_mp4s.append(m5)

    # Seg 6: Online + BED-BPP & Closing
    m6 = work_dir / "seg6_closing.mp4"
    render_static_segment([(s6_png, 1.0)], SEGMENTS[5]["captions"], audio_dir / "seg6_closing.wav", m6, work_dir)
    seg_mp4s.append(m6)

    # Concatenate all segments into final 1080p/30fps MP4
    concat_txt = work_dir / "final_concat.txt"
    concat_txt.write_text("\n".join(f"file '{p.as_posix()}'" for p in seg_mp4s) + "\n", encoding="utf-8")
    args.out_mp4.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "18",
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(args.out_mp4)],
        check=True, capture_output=True,
    )
    final_dur = ffprobe_duration(args.out_mp4)
    print(f"\n=== FINAL VIDEO BUILT: {args.out_mp4} ({args.out_mp4.stat().st_size/1e6:.2f} MB, {final_dur:.1f} s) ===")

    # Export 6 inspection frames across the final MP4
    for idx, frac in enumerate([0.05, 0.22, 0.42, 0.60, 0.80, 0.95], start=1):
        t_pt = final_dur * frac
        fp = work_dir / f"preview_seg{idx}.png"
        subprocess.run([FFMPEG, "-y", "-ss", f"{t_pt:.2f}", "-i", str(args.out_mp4), "-frames:v", "1", str(fp)],
                       check=True, capture_output=True)
    print(f"Exported 6 preview frames -> {work_dir}")


if __name__ == "__main__":
    main()
