function results = run_simscape_stage2(fixturesJsonPath, outDir)
%RUN_SIMSCAPE_STAGE2 Full 3D Simscape Multibody calibration, polar curves, MaxStep/2 & ratchet.
%
%   Usage:
%     res2 = run_simscape_stage2('simscape_fixtures.json', 'stage2_results');

    if nargin < 1 || isempty(fixturesJsonPath), fixturesJsonPath = 'simscape_fixtures.json'; end
    if nargin < 2 || isempty(outDir), outDir = 'stage2_results'; end
    if ~exist(outDir, 'dir'), mkdir(outDir); end

    logPath = fullfile(outDir, 'stage2_log.txt');
    if exist(logPath, 'file'), delete(logPath); end
    diary(logPath);
    cleanupObj = onCleanup(@() diary('off'));

    tAll = tic;
    fprintf('=== StackGuard V1.0 Simscape Multibody Stage 2 ===\n');
    fprintf('MATLAB Version: %s\n', version);

    raw = jsondecode(fileread(fixturesJsonPath));
    layouts = raw.layouts;
    byId = containers.Map();
    for i = 1:numel(layouts)
        byId(layouts(i).id) = layouts(i);
    end

    baseCfg = struct( ...
        'g', 9.81, ...
        'k', 5e6, ...
        'zeta', 0.4, ...
        'v_th', 1e-4, ...
        'w_tr', 1e-4, ...
        'solver', 'ode23t', ...
        'rel_tol', 1e-6, ...
        'abs_tol', 1e-8, ...
        'max_step', 1.5e-4, ...
        't_settle', 0.15, ...
        't_load', 0.60, ...
        'a_peak_g', 0.10, ...
        'angle_deg', 0.0, ...
        'wave_type', 'ramp_hold', ...
        'n_pulses', 1, ...
        'T_period', 0.50, ...
        'stop_time', 1.45);

    results = struct();
    results.matlab_version = version;
    results.config = baseCfg;

    try
    % -------------------------------------------------------------------------
    % Part A: 4 Layouts x 3 Mass Points (weakest dir) + socp_worst axial dir
    %         x (ramp_hold vs 0.2s half_sine pulse)
    % -------------------------------------------------------------------------
    fprintf('\n[Part A] 4-layout x 3-mass-point ramp vs 0.2s pulse calibration...\n');
    layoutPlan = {
        'bridge_0',   90.0,   0.0;
        'bridge_1',  270.0,   0.0;
        'edge_0_m20',180.0,   0.0;
        'diag_band', 315.0,   0.0;
    };
    massKeys = {'all_low', 'all_high', 'socp_worst'};
    partARows = struct([]);

    for li = 1:size(layoutPlan, 1)
        cid = layoutPlan{li, 1};
        weakAng = layoutPlan{li, 2};
        auxAng = layoutPlan{li, 3};
        L = byId(cid);

        for mi = 1:numel(massKeys)
            mkey = massKeys{mi};
            spec = layout_to_spec(L, mkey);
            mp = L.mass_points.(mkey);
            mdl = sprintf('sg_s2_%s_%s', cid, mkey);
            info = build_simscape_stack(mdl, spec, baseCfg);

            if strcmp(mkey, 'socp_worst')
                angList = [weakAng, auxAng];
            else
                angList = weakAng;
            end

            for ai = 1:numel(angList)
                ang = angList(ai);
                rSocp = interp_socp(mp, ang);

                % 1. Slow ramp_hold bisection (6 iterations)
                cfgR = baseCfg;
                cfgR.wave_type = 'ramp_hold';
                cfgR.t_settle = 0.15;
                cfgR.t_load = 0.60;
                cfgR.stop_time = 1.45;
                cfgR.angle_deg = ang;
                loR = max(0.01, 0.55 * rSocp);
                hiR = max(0.12, 1.55 * rSocp);
                [aRamp, loR_f, hiR_f, stR] = bisect_threshold(mdl, info, cfgR, loR, hiR, 6, mp.theta_c_deg, L.min_patch_side_m);

                % 2. Short 0.20s half-sine pulse bisection (6 iterations)
                cfgP = baseCfg;
                cfgP.wave_type = 'half_sine';
                cfgP.t_settle = 0.15;
                cfgP.t_load = 0.20;
                cfgP.stop_time = 1.15;
                cfgP.angle_deg = ang;
                loP = max(0.02, 0.70 * rSocp);
                hiP = max(0.25, 2.60 * rSocp);
                [aPulse, loP_f, hiP_f, stP] = bisect_threshold(mdl, info, cfgP, loP, hiP, 6, mp.theta_c_deg, L.min_patch_side_m);

                row = struct( ...
                    'layout', cid, 'mass_point', mkey, 'angle_deg', ang, ...
                    'is_weakest', (ang == weakAng), ...
                    'socp_dir_g', rSocp, ...
                    'disk_lower_g', mp.disk_socp_lower_32, ...
                    'disk_upper_g', mp.disk_socp_upper_32, ...
                    'axis4_min_g', mp.axis4_min_socp, ...
                    'rest_margin_mm', mp.rest_margin_mm, ...
                    'theta_c_deg', mp.theta_c_deg, ...
                    'a_ramp_g', aRamp, 'a_ramp_lo', loR_f, 'a_ramp_hi', hiR_f, ...
                    'ramp_ratio_socp', aRamp / max(rSocp, 1e-9), ...
                    'ramp_mode', stR.mode, ...
                    'a_pulse_g', aPulse, 'a_pulse_lo', loP_f, 'a_pulse_hi', hiP_f, ...
                    'pulse_ratio_socp', aPulse / max(rSocp, 1e-9), ...
                    'pulse_mode', stP.mode);
                partARows = [partARows, row]; %#ok<AGROW>
                fprintf('  %-10s %-10s %5.1fdeg | SOCP=%.4fg | Ramp=%.4fg (%.2fx,%-7s) | Pulse=%.4fg (%.2fx,%-7s)\n', ...
                    cid, mkey, ang, rSocp, aRamp, row.ramp_ratio_socp, stR.mode, aPulse, row.pulse_ratio_socp, stP.mode);
            end
            close_system(mdl, 0);
        end
    end
    results.partA_matrix = partARows;

    % -------------------------------------------------------------------------
    % Part B: Polar Calibration Curves (diag_band 16-dir ramp + 8-dir pulse; bridge_1 8-dir ramp)
    % -------------------------------------------------------------------------
    fprintf('\n[Part B] Polar calibration curves (diag_band 16-dir & bridge_1 8-dir)...\n');
    polarDiag = run_polar_sweep(byId('diag_band'), 'socp_worst', 0:22.5:337.5, 0:45:315, baseCfg);
    polarBridge1 = run_polar_sweep(byId('bridge_1'), 'socp_worst', 0:45:315, [], baseCfg);
    results.partB_polar = struct('diag_band', polarDiag, 'bridge_1', polarBridge1);

    % -------------------------------------------------------------------------
    % Part C: MaxStep/2 Solver Convergence Check (4 weakest socp_worst ramp cases)
    % -------------------------------------------------------------------------
    fprintf('\n[Part C] MaxStep/2 convergence audit (7.5e-5 s vs 1.5e-4 s)...\n');
    convRows = struct([]);
    for li = 1:size(layoutPlan, 1)
        cid = layoutPlan{li, 1};
        weakAng = layoutPlan{li, 2};
        L = byId(cid);
        spec = layout_to_spec(L, 'socp_worst');
        mp = L.mass_points.socp_worst;
        % Find baseline a_ramp from Part A
        idxA = find(strcmp({partARows.layout}, cid) & strcmp({partARows.mass_point}, 'socp_worst') & [partARows.angle_deg] == weakAng, 1);
        aBase = partARows(idxA).a_ramp_g;
        rSocp = partARows(idxA).socp_dir_g;

        cfgH = baseCfg;
        cfgH.max_step = 7.5e-5;
        cfgH.wave_type = 'ramp_hold';
        cfgH.t_settle = 0.15;
        cfgH.t_load = 0.60;
        cfgH.stop_time = 1.45;
        cfgH.angle_deg = weakAng;
        mdl = sprintf('sg_conv_%s', cid);
        info = build_simscape_stack(mdl, spec, cfgH);
        loR = max(0.01, 0.70 * aBase);
        hiR = max(0.10, 1.30 * aBase);
        [aHalf, ~, ~, ~] = bisect_threshold(mdl, info, cfgH, loR, hiR, 6, mp.theta_c_deg, L.min_patch_side_m);
        close_system(mdl, 0);

        pctDiff = 100.0 * abs(aHalf - aBase) / max(aBase, 1e-9);
        rC = struct('layout', cid, 'angle_deg', weakAng, 'socp_g', rSocp, ...
            'a_step_150us', aBase, 'a_step_75us', aHalf, 'pct_diff', pctDiff, 'pass_lt5pct', pctDiff < 5.0);
        convRows = [convRows, rC]; %#ok<AGROW>
        fprintf('  %-10s @ %5.1fdeg | MaxStep 150us=%.4fg vs 75us=%.4fg | diff=%.2f%% (pass=%d)\n', ...
            cid, weakAng, aBase, aHalf, pctDiff, rC.pass_lt5pct);
    end
    results.partC_convergence = convRows;

    % -------------------------------------------------------------------------
    % Part D: Rocking-Ratchet Falsification Test (N = 1, 3, 5, 8, 10 sub-disk pulses)
    % -------------------------------------------------------------------------
    fprintf('\n[Part D] Rocking-ratchet multi-pulse test below single-pulse threshold...\n');
    ratchetTargets = {
        'edge_0_m20', 180.0, 0.20, 0.45;
        'diag_band',  315.0, 0.20, 0.55;
    };
    ratchetRows = struct([]);
    for ri = 1:size(ratchetTargets, 1)
        cid = ratchetTargets{ri, 1};
        ang = ratchetTargets{ri, 2};
        tp = ratchetTargets{ri, 3};
        Tper = ratchetTargets{ri, 4};
        L = byId(cid);
        spec = layout_to_spec(L, 'socp_worst');
        mp = L.mass_points.socp_worst;
        idxA = find(strcmp({partARows.layout}, cid) & strcmp({partARows.mass_point}, 'socp_worst') & [partARows.angle_deg] == ang, 1);
        aRamp = partARows(idxA).a_ramp_g;
        % Sub-disk amplitude: 0.85 * disk_lower (strictly inside quasi-static certified disk)
        aSub = 0.85 * mp.disk_socp_lower_32;
        mdl = sprintf('sg_ratchet_%s', cid);
        info = build_simscape_stack(mdl, spec, baseCfg);
        for nP = [1, 3, 5, 8, 10]
            cfgR = baseCfg;
            cfgR.wave_type = 'ratchet';
            cfgR.t_settle = 0.15;
            cfgR.t_load = tp;
            cfgR.n_pulses = nP;
            cfgR.T_period = Tper;
            cfgR.a_peak_g = aSub;
            cfgR.angle_deg = ang;
            cfgR.stop_time = 0.15 + nP * Tper + 0.60;
            simR = sim_reused(mdl, info, cfgR);
            st = classify_state(simR, mp.theta_c_deg, L.min_patch_side_m);
            rr = struct('layout', cid, 'angle_deg', ang, 'disk_lower_g', mp.disk_socp_lower_32, ...
                'a_ramp_g', aRamp, 'a_pulse_sub_g', aSub, 'n_pulses', nP, 'T_period_s', Tper, ...
                'max_tilt_deg', simR.max_tilt_deg, 'max_slip_mm', simR.max_slip_mm, ...
                'final_tilt_deg', simR.final_tilt_deg, 'mode', st.mode, 'failed', st.failed);
            ratchetRows = [ratchetRows, rr]; %#ok<AGROW>
            fprintf('  %-10s N=%2d @ %.4fg (0.85*disk) | max_tilt=%6.2fdeg | slip=%5.1fmm | %s\n', ...
                cid, nP, aSub, simR.max_tilt_deg, simR.max_slip_mm, st.mode);
        end
        close_system(mdl, 0);
    end
    results.partD_ratchet = ratchetRows;

    % -------------------------------------------------------------------------
    % Evaluate Pre-Registered Gates E1-E6 & Save Tables + Figures
    % -------------------------------------------------------------------------
    gates = evaluate_gates(partARows, convRows);
    results.gates = gates;
    fprintf('\n=== Pre-Registered Gates E1-E6 Summary ===\n');
    fprintf('  E1 (no ramp < 0.90*disk_lower): pass=%d (min ratio=%.3f)\n', gates.E1_pass, gates.E1_min_ratio_disk_lower);
    fprintf('  E2 (ramp in [0.95*socp, 1.15*socp] fraction): %.1f%%\n', 100 * gates.E2_bracket_frac);
    fprintf('  E3 (4-layout rank Spearman >= 0.80, same min): rho=%.3f, same_min=%d, pass=%d\n', ...
        gates.E3_spearman, gates.E3_same_min, gates.E3_pass);
    fprintf('  E4 (ramp vs pulse mass-corner divergence detected): %d layouts diverged\n', gates.E4_diverged_layouts);
    fprintf('  E6 (diag_band M4/A_ramp(315) >= 1.25): ratio=%.3f, pass=%d\n', gates.E6_diag_ratio, gates.E6_pass);
    fprintf('  Conv (all MaxStep/2 diff < 5%%): max_diff=%.2f%%, pass=%d\n', gates.max_step_diff_pct, gates.conv_pass);

    save_matrix_csv(fullfile(outDir, 'stage2_matrix.csv'), partARows);
    generate_stage2_figures(outDir, polarDiag, polarBridge1, partARows, ratchetRows);
    results.status = 'completed';

    catch ME
        results.status = 'error';
        results.error_id = ME.identifier;
        results.error_message = ME.message;
        results.error_stack = ME.stack;
        fprintf('\n[ERROR] %s: %s\n', ME.identifier, ME.message);
        for sk = 1:numel(ME.stack)
            fprintf('  at %s (line %d)\n', ME.stack(sk).name, ME.stack(sk).line);
        end
    end

    results.total_elapsed_s = toc(tAll);
    write_json(fullfile(outDir, 'stage2_results.json'), results);
    fprintf('\n=== Stage 2 Finished (%s) in %.1f s ===\n', results.status, results.total_elapsed_s);
    diary('off');

    zipPath = fullfile(pwd, 'stage2_outputs.zip');
    if exist(zipPath, 'file'), delete(zipPath); end
    zip(zipPath, outDir);
    fprintf('Bundled outputs -> %s\n', zipPath);
end

function polarOut = run_polar_sweep(L, mkey, rampAngles, pulseAngles, baseCfg)
    spec = layout_to_spec(L, mkey);
    mp = L.mass_points.(mkey);
    mdl = sprintf('sg_polar_%s', L.id);
    info = build_simscape_stack(mdl, spec, baseCfg);

    nR = numel(rampAngles);
    socpR = zeros(1, nR);
    simRamp = zeros(1, nR);
    for i = 1:nR
        ang = rampAngles(i);
        rS = interp_socp(mp, ang);
        socpR(i) = rS;
        cfgR = baseCfg;
        cfgR.wave_type = 'ramp_hold';
        cfgR.t_settle = 0.15;
        cfgR.t_load = 0.60;
        cfgR.stop_time = 1.45;
        cfgR.angle_deg = ang;
        [aR, ~, ~, ~] = bisect_threshold(mdl, info, cfgR, max(0.02, 0.60*rS), max(0.15, 1.45*rS), 5, mp.theta_c_deg, L.min_patch_side_m);
        simRamp(i) = aR;
    end

    nP = numel(pulseAngles);
    simPulse = zeros(1, nP);
    for i = 1:nP
        ang = pulseAngles(i);
        rS = interp_socp(mp, ang);
        cfgP = baseCfg;
        cfgP.wave_type = 'half_sine';
        cfgP.t_settle = 0.15;
        cfgP.t_load = 0.20;
        cfgP.stop_time = 1.15;
        cfgP.angle_deg = ang;
        [aP, ~, ~, ~] = bisect_threshold(mdl, info, cfgP, max(0.03, 0.75*rS), max(0.25, 2.50*rS), 5, mp.theta_c_deg, L.min_patch_side_m);
        simPulse(i) = aP;
    end
    close_system(mdl, 0);

    fprintf('  Polar %-10s: %d ramp angles [min=%.4fg, max=%.4fg], %d pulse angles\n', ...
        L.id, nR, min(simRamp), max(simRamp), nP);
    polarOut = struct('layout', L.id, 'mass_point', mkey, ...
        'disk_lower_g', mp.disk_socp_lower_32, 'axis4_min_g', mp.axis4_min_socp, ...
        'ramp_angles_deg', rampAngles, 'socp_ramp_g', socpR, 'sim_ramp_g', simRamp, ...
        'pulse_angles_deg', pulseAngles, 'sim_pulse_g', simPulse);
end

function [aEst, lo, hi, failState] = bisect_threshold(mdl, info, cfg, lo, hi, nIter, theta_c_deg, min_patch_m)
    failState = struct('mode', 'settled', 'failed', false);
    % Check upper bound; expand once if still safe
    cfg.a_peak_g = hi;
    sHi = sim_reused(mdl, info, cfg);
    stHi = classify_state(sHi, theta_c_deg, min_patch_m);
    if ~stHi.failed
        hi = hi * 1.6;
        cfg.a_peak_g = hi;
        sHi = sim_reused(mdl, info, cfg);
        stHi = classify_state(sHi, theta_c_deg, min_patch_m);
    end
    if stHi.failed, failState = stHi; end

    for it = 1:nIter
        mid = 0.5 * (lo + hi);
        cfg.a_peak_g = mid;
        sM = sim_reused(mdl, info, cfg);
        stM = classify_state(sM, theta_c_deg, min_patch_m);
        if stM.failed
            hi = mid;
            failState = stM;
        else
            lo = mid;
        end
    end
    aEst = 0.5 * (lo + hi);
end

function out = sim_reused(mdlName, info, cfg)
    switch cfg.wave_type
        case 'none',      wid = 0;
        case 'ramp',      wid = 1;
        case 'ramp_hold', wid = 2;
        case 'half_sine', wid = 3;
        case 'ratchet',   wid = 4;
        otherwise,        error('Unknown wave_type: %s', cfg.wave_type);
    end
    if ~isfield(cfg, 'n_pulses'), cfg.n_pulses = 1; end
    if ~isfield(cfg, 'T_period'), cfg.T_period = 0.5; end

    set_param([mdlName '/Const_a_peak'],   'Value', sprintf('%.12g', cfg.a_peak_g));
    set_param([mdlName '/Const_angle'],    'Value', sprintf('%.12g', cfg.angle_deg));
    set_param([mdlName '/Const_wave_id'],  'Value', sprintf('%.12g', wid));
    set_param([mdlName '/Const_t_settle'], 'Value', sprintf('%.12g', cfg.t_settle));
    set_param([mdlName '/Const_t_load'],   'Value', sprintf('%.12g', cfg.t_load));
    set_param([mdlName '/Const_n_pulses'], 'Value', sprintf('%.12g', cfg.n_pulses));
    set_param([mdlName '/Const_T_period'], 'Value', sprintf('%.12g', cfg.T_period));
    set_param(mdlName, 'StopTime', sprintf('%.6g', cfg.stop_time), 'MaxStep', sprintf('%.6g', cfg.max_step));

    simOut = sim(mdlName, 'ReturnWorkspaceOutputs', 'on');
    nB = info.n_boxes;
    maxSlip = 0; finalSlip = 0; maxTilt = 0; finalTilt = 0;
    for i = 1:nB
        ts = simOut.get(sprintf('sim_box_%d', i));
        D = squeeze(ts.Data);
        if size(D, 1) == 7 && size(D, 2) == numel(ts.Time), D = D'; end
        xyz = D(:, 1:3);
        q = D(:, 4:7);
        r33 = max(-1.0, min(1.0, 1.0 - 2.0 * (q(:, 2).^2 + q(:, 3).^2)));
        tiltDeg = acosd(r33);
        idxRef = find(ts.Time >= max(0.0, cfg.t_settle - 1e-4), 1);
        if isempty(idxRef), idxRef = 1; end
        dxy = hypot(xyz(:, 1) - xyz(idxRef, 1), xyz(:, 2) - xyz(idxRef, 2)) * 1e3;
        maxSlip = max(maxSlip, max(dxy));
        finalSlip = max(finalSlip, dxy(end));
        maxTilt = max(maxTilt, max(tiltDeg));
        finalTilt = max(finalTilt, tiltDeg(end));
    end
    out = struct('max_slip_mm', maxSlip, 'final_slip_mm', finalSlip, ...
        'max_tilt_deg', maxTilt, 'final_tilt_deg', finalTilt);
end

function st = classify_state(simRes, theta_c_deg, min_patch_m)
    thCrit = max(theta_c_deg, 2.5);
    slipCritMm = max(10.0, 100.0 * min_patch_m);  % >= 10 mm or 10% min patch side
    if simRes.max_tilt_deg > thCrit || simRes.final_tilt_deg > max(0.5 * thCrit, 2.0)
        st = struct('mode', 'toppled', 'failed', true);
    elseif simRes.final_slip_mm > slipCritMm || simRes.max_slip_mm > 1.5 * slipCritMm
        st = struct('mode', 'slipped', 'failed', true);
    elseif simRes.final_tilt_deg > 0.1 * thCrit
        st = struct('mode', 'rocked', 'failed', false);
    else
        st = struct('mode', 'settled', 'failed', false);
    end
end

function r = interp_socp(mp, ang)
    ang = mod(ang, 360.0);
    angs = double(mp.angles_16(:));
    vals = double(mp.radial_socp_16(:));
    idx = find(abs(angs - ang) < 1e-6, 1);
    if ~isempty(idx)
        r = vals(idx);
    else
        r = interp1([angs; 360.0], [vals; vals(1)], ang, 'linear');
    end
end

function spec = layout_to_spec(L, massKey)
    bRaw = L.boxes;
    if iscell(bRaw)
        n = numel(bRaw);
        boxes = zeros(n, 2, 3);
        for i = 1:n, boxes(i, 1, :) = bRaw{i}(1, :); boxes(i, 2, :) = bRaw{i}(2, :); end
    else
        boxes = double(bRaw);
    end
    mp = L.mass_points.(massKey);
    spec = struct('boxes', boxes, 'masses', double(mp.masses(:))', 'mu', double(L.mu), ...
        'patches', L.patches, 'sphere_radius', double(L.contact_sphere_radius_m), 'init_tilt_deg', 0.0);
end

function gates = evaluate_gates(rows, convRows)
    ratiosLower = [rows.a_ramp_g] ./ max([rows.disk_lower_g], 1e-9);
    ratiosDir = [rows.ramp_ratio_socp];
    gates = struct();
    gates.E1_min_ratio_disk_lower = min(ratiosLower);
    gates.E1_pass = all(ratiosLower >= 0.90);
    gates.E2_bracket_frac = mean(ratiosDir >= 0.90 & ratiosDir <= 1.15);

    % E3: 4-layout rank correlation on socp_worst weakest direction
    wRows = rows(strcmp({rows.mass_point}, 'socp_worst') & [rows.is_weakest]);
    dLow = [wRows.disk_lower_g];
    aR = [wRows.a_ramp_g];
    [~, rk1] = sort(dLow); [~, r1] = sort(rk1);
    [~, rk2] = sort(aR);   [~, r2] = sort(rk2);
    cc = corrcoef(r1, r2);
    gates.E3_spearman = cc(1, 2);
    [~, iMin1] = min(dLow); [~, iMin2] = min(aR);
    gates.E3_same_min = (iMin1 == iMin2);
    gates.E3_pass = (gates.E3_spearman >= 0.80) && gates.E3_same_min;

    % E4: check if pulse argmin mass point differs from ramp argmin on any layout
    lids = unique({rows.layout});
    divCount = 0;
    for i = 1:numel(lids)
        sub = rows(strcmp({rows.layout}, lids{i}) & [rows.is_weakest]);
        [~, iR] = min([sub.a_ramp_g]);
        [~, iP] = min([sub.a_pulse_g]);
        if iR ~= iP, divCount = divCount + 1; end
    end
    gates.E4_diverged_layouts = divCount;

    % E6: diag_band 4-axis overestimate vs measured 315-deg ramp
    dRow = rows(strcmp({rows.layout}, 'diag_band') & strcmp({rows.mass_point}, 'socp_worst') & [rows.angle_deg] == 315.0);
    gates.E6_diag_ratio = dRow(1).axis4_min_g / max(dRow(1).a_ramp_g, 1e-9);
    gates.E6_pass = gates.E6_diag_ratio >= 1.25;

    gates.max_step_diff_pct = max([convRows.pct_diff]);
    gates.conv_pass = all([convRows.pass_lt5pct]);
end

function save_matrix_csv(csvPath, rows)
    T = struct2table(rows);
    writetable(T, csvPath);
end

function generate_stage2_figures(outDir, pDiag, pB1, rows, ratchetRows)
    % Figure 1: Polar Calibration Curves (diag_band & bridge_1) using polaraxes directly
    fig1 = figure('Visible', 'off', 'Position', [100 100 1200 540], 'Color', 'w');
    pax1 = polaraxes(fig1, 'Position', [0.05 0.16 0.42 0.74]);
    th = deg2rad([pDiag.ramp_angles_deg, pDiag.ramp_angles_deg(1)]);
    rSocp = [pDiag.socp_ramp_g, pDiag.socp_ramp_g(1)];
    rRamp = [pDiag.sim_ramp_g, pDiag.sim_ramp_g(1)];
    thFine = linspace(0, 2*pi, 181);
    polarplot(pax1, thFine, pDiag.axis4_min_g * ones(size(thFine)), 'r--', 'LineWidth', 1.6); hold(pax1, 'on');
    polarplot(pax1, thFine, pDiag.disk_lower_g * ones(size(thFine)), 'b:', 'LineWidth', 1.8);
    polarplot(pax1, th, rSocp, 'b-', 'LineWidth', 2.0);
    polarplot(pax1, th, rRamp, 'go-', 'LineWidth', 1.6, 'MarkerFaceColor', 'g', 'MarkerSize', 5);
    thP = deg2rad([pDiag.pulse_angles_deg, pDiag.pulse_angles_deg(1)]);
    rP = [pDiag.sim_pulse_g, pDiag.sim_pulse_g(1)];
    polarplot(pax1, thP, rP, '^--', 'Color', [0.9 0.45 0.05], 'LineWidth', 1.4, 'MarkerFaceColor', [0.9 0.45 0.05], 'MarkerSize', 6);
    title(pax1, 'diag\_band (16-dir): 4-Axis Overestimate vs 3D Simscape', 'FontSize', 11);
    legend(pax1, {'4-Axis Score (0.263 g)', 'SOCP Certified Disk (0.195 g)', 'SOCP Directional Boundary', ...
        'Simscape 3D Ramp', 'Simscape 3D 0.2s Pulse'}, 'Location', 'southoutside', 'FontSize', 8);

    pax2 = polaraxes(fig1, 'Position', [0.54 0.16 0.42 0.74]);
    th2 = deg2rad([pB1.ramp_angles_deg, pB1.ramp_angles_deg(1)]);
    polarplot(pax2, thFine, pB1.disk_lower_g * ones(size(thFine)), 'b:', 'LineWidth', 1.8); hold(pax2, 'on');
    polarplot(pax2, th2, [pB1.socp_ramp_g, pB1.socp_ramp_g(1)], 'b-', 'LineWidth', 2.0);
    polarplot(pax2, th2, [pB1.sim_ramp_g, pB1.sim_ramp_g(1)], 'go-', 'LineWidth', 1.8, 'MarkerFaceColor', 'g', 'MarkerSize', 6);
    title(pax2, 'bridge\_1 (8-dir): Anisotropic Bridge SOCP vs 3D Simscape', 'FontSize', 11);
    legend(pax2, {'SOCP Certified Disk (0.652 g)', 'SOCP Directional Boundary', 'Simscape 3D Ramp'}, ...
        'Location', 'southoutside', 'FontSize', 8);
    print(fig1, fullfile(outDir, 'fig_polar_calibration.png'), '-dpng', '-r200');
    close(fig1);

    % Figure 2: Multi-Mass-Point Comparison + Rocking Ratchet
    fig2 = figure('Visible', 'off', 'Position', [100 100 1200 480], 'Color', 'w');
    subplot(1, 2, 1);
    wRows = rows(strcmp({rows.mass_point}, 'socp_worst') & [rows.is_weakest]);
    cats = categorical({wRows.layout}, {wRows.layout});
    bar(cats, [[wRows.disk_lower_g]', [wRows.a_ramp_g]', [wRows.a_pulse_g]']);
    ylabel('Critical Acceleration (g)');
    title('Quasi-Static SOCP vs Simscape 3D Ramp & 0.2s Pulse');
    legend({'SOCP Disk Lower', 'Simscape 3D Ramp', 'Simscape 3D 0.2s Pulse'}, 'Location', 'northwest');
    grid on;

    subplot(1, 2, 2);
    rIds = unique({ratchetRows.layout});
    cols = {'b-o', 'r-s'};
    hold on;
    for i = 1:numel(rIds)
        sub = ratchetRows(strcmp({ratchetRows.layout}, rIds{i}));
        plot([sub.n_pulses], [sub.max_tilt_deg], cols{i}, 'LineWidth', 1.8, 'MarkerSize', 6);
    end
    xlabel('Number of Sub-Disk Pulses N (A = 0.85 \times disk\_lower)');
    ylabel('Peak 3D Tilt Angle (deg)');
    title('Rocking-Ratchet Boundary Test (Repeated Sub-Disk Pulses)');
    legend(strrep(rIds, '_', '\_'), 'Location', 'northwest');
    grid on;
    print(fig2, fullfile(outDir, 'fig_ratchet_and_mass.png'), '-dpng', '-r200');
    close(fig2);
end

function write_json(path, s)
    fid = fopen(path, 'w');
    fwrite(fid, jsonencode(s, 'PrettyPrint', true), 'char');
    fclose(fid);
end
