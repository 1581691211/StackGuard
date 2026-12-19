%% Run_StackGuard_Demo.m — 3-Second Judge Quickstart Demo (MATLAB R2026b / Optimization Toolbox)
%  MathWorks Global Student Challenge 2026 — Project #254 (Adaptive Palletizing)
%
%  Demonstrates in < 5 seconds without running the 20-minute full Simscape suite:
%    1. Native MATLAB linprog omnidirectional stability gate (stackguard_gate_lp.m)
%       on the frozen diag_band counterexample (exposing the 35.0% 4-axis blind spot)
%    2. Parity verification vs Python 16-ray polyhedral LP reference (~3e-13 g)
%    3. Live Project #254 UR10e Box 5 gate decision (Candidate 1 rejected 0.1540 g < 0.25 g
%       -> Candidate 2 accepted 0.5543 g)
%    4. Opt-in V1.1 joint mass-friction uncertainty gate on the 3-box exact counterexample
%       (mu_0 = 1.5 -> mu_1 = 1.2) and 8-corner diag_band mass-friction box
%    5. Polar envelope plot comparing 4-axis heuristic vs StackGuard certified disk.

clc;
fprintf('======================================================================\n');
fprintf('  StackGuard Quickstart Demo — MathWorks GSC 2026 (Project #254)\n');
fprintf('======================================================================\n\n');

rootDir = fileparts(mfilename('fullpath'));
addpath(fullfile(rootDir, 'matlab'), ...
        fullfile(rootDir, 'matlab', 'simscape'), ...
        fullfile(rootDir, 'matlab', 'trackb'));

%% 1. Load frozen diag_band counterexample and evaluate 16-direction MATLAB linprog gate
fixPath = fullfile(rootDir, 'experiments', 'v10_simscape', 'simscape_fixtures.json');
raw = jsondecode(fileread(fixPath));
diagL = raw.layouts(strcmp({raw.layouts.id}, 'diag_band'));

bRaw = diagL.boxes;
if iscell(bRaw)
    nB = numel(bRaw); boxes = zeros(nB, 2, 3);
    for i = 1:nB, boxes(i, 1, :) = bRaw{i}(1, :); boxes(i, 2, :) = bRaw{i}(2, :); end
else
    boxes = double(bRaw);
end
mp = diagL.mass_points.socp_worst;
masses = double(mp.masses(:))';
mu = double(diagL.mu);

gate = stackguard_gate_lp(boxes, masses, mu, 0:22.5:337.5, 16, false);
pyRef = double(mp.radial_inner16(:))';
maxParityDiff = max(abs(gate.radial_g - pyRef));

fprintf('[1] Frozen diag_band Counterexample (16 directions, native MATLAB linprog)\n');
fprintf('    Naive 4-axis score (0/90/180/270 deg) : %.4f g  (passes 0.23 g!)\n', gate.axis4_min_g);
fprintf('    Weakest direction (%.1f deg)         : %.4f g  (FAILS 0.23 g!)\n', gate.weakest_angle_deg, gate.min_sampled_g);
fprintf('    Certified omnidirectional disk        : %.4f g  (M * cos(11.25 deg))\n', gate.cert_lower_g);
fprintf('    MATLAB vs Python polyhedral LP parity : %.2e g  (runtime %.3f s)\n\n', maxParityDiff, gate.elapsed_s);

%% 2. Live Project #254 Box 5 Gate Decision (a_req = 0.25 g)
fprintf('[2] Live Project #254 UR10e Box 5 Stability Gate Decision (a_req = 0.25 g)\n');
palOrigin = [0.30, -0.25, 0.0];
baseBoxes = zeros(4, 2, 3);
bOffsets = [0.00 0.00 0.00; 0.30 0.00 0.00; 0.00 0.25 0.00; 0.30 0.25 0.00];
for k = 1:4
    lo = palOrigin + bOffsets(k, :);
    baseBoxes(k, 1, :) = lo;
    baseBoxes(k, 2, :) = lo + [0.30, 0.25, 0.16];
end
baseMasses = [6.0, 5.5, 5.0, 4.5];
b5Dims = [0.24, 0.20, 0.24];
b5Mass = 7.5;
cands = {[-0.10, 0.02, 0.16], [0.18, 0.03, 0.16]};
aReq = 0.25;

for ci = 1:2
    lo = palOrigin + cands{ci};
    testB = cat(1, baseBoxes, reshape([lo; lo + b5Dims], 1, 2, 3));
    g5 = stackguard_gate_lp(testB, [baseMasses, b5Mass], 0.60, 0:45:315, 16, false);
    status = 'REJECTED -> Replanning';
    if g5.feasible_rest && g5.cert_lower_g >= aReq
        status = 'CERTIFIED & SELECTED';
    end
    fprintf('    Box 5 Candidate %d | cert = %.4f g (weak=%.0f deg) | %s\n', ...
        ci, g5.cert_lower_g, g5.weakest_angle_deg, status);
end

%% 3. Opt-In V1.1 Joint Mass-Friction Gate (3-Box Counterexample + 8-Corner diag_band)
fprintf('\n[3] Opt-In V1.1 Joint Mass-Friction Gate (native MATLAB linprog)\n');
ceBoxes = zeros(3, 2, 3);
ceBoxes(1, :, :) = [0.0, 0.0, 0.0; 1.0, 4.0, 1.0];
ceBoxes(2, :, :) = [1.3, 0.0, 0.0; 2.3, 4.0, 1.0];
ceBoxes(3, :, :) = [0.0, 0.0, 1.0; 2.0, 4.0, 2.0];
ceMasses = [1.0, 4.0, 4.0];
ceAng = 0:11.25:348.75;
gNom = stackguard_gate_lp(ceBoxes, ceMasses, 1.5, ceAng, 32, false);
gRedIn = stackguard_gate_lp(ceBoxes, ceMasses, 1.5, ceAng, 32, false, ...
    struct('enabled', true, 'mu_min', 1.2));
gRedOut = stackguard_gate_lp(ceBoxes, ceMasses, 1.5, ceAng, 32, true, ...
    struct('enabled', true, 'mu_min', 1.2));
shortcutVal = min(gNom.cert_lower_g, 1.2);
fprintf('    3-box counterexample (mu: 1.5 -> 1.2) : nominal cert = %.4f g (exact >= 7/10 = 0.7000 g)\n', gNom.cert_lower_g);
fprintf('      Naive shortcut min(M_nom, mu_1)     : %.4f g  > reduced outer upper %.4f g (exact <= 9/13 = 0.6923 g)\n', ...
    shortcutVal, gRedOut.min_sampled_g);
fprintf('      V1.1 joint gate at mu_min = 1.2     : %.4f g  (certified inner hull lower)\n', gRedIn.cert_lower_g);

if iscell(diagL.intervals)
    diagIntervals = zeros(numel(diagL.intervals), 2);
    for ii = 1:numel(diagL.intervals), diagIntervals(ii, :) = double(diagL.intervals{ii}(:))'; end
else
    diagIntervals = double(diagL.intervals);
end
gJointDiag = stackguard_gate_lp(boxes, masses, mu, ceAng, 32, false, ...
    struct('enabled', true, 'mu_scale', 0.8, 'mass_intervals', diagIntervals));
fprintf('    diag_band joint (%d mass corners, 0.8*mu) : %.4f g (weak=%.1f deg, runtime %.3f s)\n', ...
    gJointDiag.joint_uncertainty.n_corners, gJointDiag.cert_lower_g, ...
    gJointDiag.weakest_angle_deg, gJointDiag.elapsed_s);

%% 4. Polar Visualization (4-Axis Blind Spot vs StackGuard Certified Disk)
if usejava('desktop')
    figure('Name', 'StackGuard Quickstart: Omnidirectional Certificate vs 4-Axis', 'Color', 'w', 'Position', [120 120 720 620]);
    th = deg2rad([gate.angles_deg, 360.0]);
    rLP = [gate.radial_g, gate.radial_g(1)];
    thFine = linspace(0, 2*pi, 361);
    polarplot(th, rLP, 'b-o', 'LineWidth', 2.0, 'MarkerSize', 5); hold on;
    polarplot(thFine, gate.axis4_min_g * ones(size(thFine)), 'r--', 'LineWidth', 1.8);
    polarplot(thFine, gate.cert_lower_g * ones(size(thFine)), 'g-', 'LineWidth', 2.2);
    polarplot(thFine, 0.23 * ones(size(thFine)), 'k:', 'LineWidth', 1.5);
    title('diag\_band: Naive 4-Axis (0.2625 g) Overestimates 135^\circ/315^\circ Weak Axis', 'FontSize', 11);
    legend({'16-Dir Equilibrium LP', 'Naive 4-Axis Circle (0.2625 g)', ...
            sprintf('StackGuard Certified Disk (%.4f g)', gate.cert_lower_g), '0.23 g Test Load'}, ...
           'Location', 'southoutside');
end
fprintf('\nDemo finished! For full 3D Simscape & Track C v2 suites, see README.md.\n');
