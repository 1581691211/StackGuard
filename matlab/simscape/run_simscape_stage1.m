function results = run_simscape_stage1(fixturesJsonPath, outDir)
%RUN_SIMSCAPE_STAGE1 Stage 1 Simscape Multibody R2026b self-checks & 4-fixture settling gate.
%
%   Usage in MATLAB Online:
%     run_simscape_stage1('simscape_fixtures.json', 'stage1_results')

    if nargin < 1 || isempty(fixturesJsonPath)
        fixturesJsonPath = 'simscape_fixtures.json';
    end
    if nargin < 2 || isempty(outDir)
        outDir = 'stage1_results';
    end
    if ~exist(outDir, 'dir')
        mkdir(outDir);
    end

    logPath = fullfile(outDir, 'stage1_log.txt');
    if exist(logPath, 'file'), delete(logPath); end
    diary(logPath);
    cleanupObj = onCleanup(@() diary('off'));

    tStartAll = tic;
    fprintf('=== StackGuard V1.0 Simscape Multibody Stage 1 ===\n');
    fprintf('MATLAB Version: %s\n', version);

    results = struct();
    results.matlab_version = version;

    % -------------------------------------------------------------------------
    % Step 0: R2026b Block & Robotics Toolbox Probe
    % -------------------------------------------------------------------------
    fprintf('\n[Step 0] Probing R2026b Simscape Multibody blocks & UR10e...\n');
    probe = sm_util.probe_r2026b_env();
    results.probe = probe;
    write_json(fullfile(outDir, 'r2026b_probe.json'), probe);
    fprintf('  UR10e available: %d\n', probe.robotics.ur10e_ok);

    % Base solver/contact config
    baseCfg = struct( ...
        'g', 9.81, ...
        'k', 1e6, ...
        'zeta', 0.4, ...
        'v_th', 1e-4, ...
        'w_tr', 1e-4, ...
        'solver', 'ode23t', ...
        'rel_tol', 1e-6, ...
        'abs_tol', 1e-8, ...
        'max_step', 2e-4, ...
        't_settle', 0.25, ...
        't_load', 1.4, ...
        'a_peak_g', 0.70, ...
        'angle_deg', 0.0, ...
        'wave_type', 'ramp', ...
        'stop_time', 1.80);

    try
    % -------------------------------------------------------------------------
    % Step 1 (SC1): Single-Box Coulomb Sliding + k & v_th Invariance
    % -------------------------------------------------------------------------
    fprintf('\n[Step 1 / SC1] Single-box Coulomb sliding (0.6x0.6x0.3m, 30kg, mu=0.50)...\n');
    sc1Spec = make_single_box_spec([0.60, 0.60, 0.30], 30.0, 0.50, 0.003);
    sc1Runs = struct([]);
    sweeps = {
        'k1e5_v1e4',  1e5, 1e-4;
        'k1e6_v1e4',  1e6, 1e-4;
        'k1e7_v1e4',  1e7, 1e-4;
        'k1e6_v1e5',  1e6, 1e-5;
        'k1e6_v1e3',  1e6, 1e-3;
    };
    onsets_g = zeros(1, size(sweeps, 1));
    for s = 1:size(sweeps, 1)
        cfg = baseCfg;
        cfg.k = sweeps{s, 2};
        cfg.v_th = sweeps{s, 3};
        if cfg.k >= 1e7, cfg.max_step = 1e-4; end
        mdl = sprintf('sg_sc1_%s', sweeps{s, 1});
        simRes = run_single_sim(mdl, sc1Spec, cfg, false);
        % Measure lag-free onset via horizontal slip speed exceeding max(5e-3 m/s, 5*v_th)
        vThresh = max(5e-3, 5.0 * cfg.v_th);
        [aOn_g, tOn] = find_vel_onset(simRes, cfg.t_settle, vThresh, cfg.g);
        onsets_g(s) = aOn_g;
        row = struct('label', sweeps{s, 1}, 'k', cfg.k, 'v_th', cfg.v_th, ...
            'v_thresh_m_s', vThresh, 'onset_t_s', tOn, 'onset_a_g', aOn_g, ...
            'err_pct', 100 * (aOn_g - 0.50) / 0.50, ...
            'max_slip_mm', simRes.max_slip_mm, 'theory_slip_mm', 133.25, ...
            'slip_err_pct', 100 * (simRes.max_slip_mm - 133.25) / 133.25, ...
            'max_tilt_deg', simRes.max_tilt_deg, 'elapsed_s', simRes.elapsed_s);
        sc1Runs = [sc1Runs, row]; %#ok<AGROW>
        fprintf('  %-10s | onset=%.4f g (err=%+.2f%%) | slip=%.2f mm (theory 133.25, %+.2f%%) | %.2fs\n', ...
            row.label, row.onset_a_g, row.err_pct, row.max_slip_mm, row.slip_err_pct, row.elapsed_s);
    end
    sc1SpreadPct = 100 * (max(onsets_g) - min(onsets_g)) / 0.50;
    results.sc1 = struct('theory_g', 0.50, 'theory_slip_mm', 133.25, 'spread_pct', sc1SpreadPct, 'runs', sc1Runs);
    fprintf('  SC1 spread across k & v_th: %.2f%%\n', sc1SpreadPct);

    % -------------------------------------------------------------------------
    % Step 2 (SC2): Tall Block (0.15x0.15x0.60m, 2kg, mu=0.50)
    % -------------------------------------------------------------------------
    fprintf('\n[Step 2 / SC2] Tall block overturning, Housner 2-deg rocking & impulse...\n');
    sc2Spec = make_single_box_spec([0.15, 0.15, 0.60], 2.0, 0.50, 0.002);

    % SC2a: Quasi-static overturning threshold via lag-free ramp_hold bisection (theory = 0.2500 g)
    aLo = 0.20; aHi = 0.30;
    sc2aIters = struct([]);
    for it = 1:7
        aMid = 0.5 * (aLo + aHi);
        cfg2a = baseCfg;
        cfg2a.wave_type = 'ramp_hold';
        cfg2a.t_settle = 0.15;
        cfg2a.t_load = 0.60;
        cfg2a.a_peak_g = aMid;
        cfg2a.stop_time = 1.60;
        sim2a = run_single_sim(sprintf('sg_sc2a_it%d', it), sc2Spec, cfg2a, false);
        tipped = sim2a.max_tilt_deg > 1.5;
        sc2aIters = [sc2aIters, struct('iter', it, 'a_peak_g', aMid, 'max_tilt_deg', sim2a.max_tilt_deg, 'tipped', tipped)]; %#ok<AGROW>
        if tipped
            aHi = aMid;
        else
            aLo = aMid;
        end
    end
    aTipEst = 0.5 * (aLo + aHi);
    fprintf('  SC2a quasi-static tipping: a*=%.4f g [%.4f, %.4f] (theory=0.2500 g, err=%+.2f%%)\n', ...
        aTipEst, aLo, aHi, 100 * (aTipEst - 0.25) / 0.25);
    results.sc2a = struct('theory_g', 0.25, 'a_lo_g', aLo, 'a_hi_g', aHi, 'a_est_g', aTipEst, ...
        'err_pct', 100 * (aTipEst - 0.25) / 0.25, 'iters', sc2aIters);

    % SC2b: Free rocking from 2.0 deg tilt (exact nonlinear Housner t_1/4 = 0.11706 s)
    sc2bSpec = sc2Spec;
    sc2bSpec.init_tilt_deg = 2.0;
    sc2bRuns = struct([]);
    kList2b = [1e6, 1e7];
    kNames2b = {'k1e6', 'k1e7'};
    for ki = 1:numel(kList2b)
        kVal = kList2b(ki);
        cfg2b = baseCfg;
        cfg2b.k = kVal;
        cfg2b.zeta = 0.15;
        cfg2b.wave_type = 'none';
        cfg2b.t_settle = 0.0;
        cfg2b.stop_time = 0.35;
        cfg2b.max_step = 1e-4;
        sim2b = run_single_sim(['sg_sc2b_' kNames2b{ki}], sc2bSpec, cfg2b, false);
        % Find time of first minimum tilt (< 0.15 deg) after t=0.02s
        tVec = sim2b.t;
        thVec = sim2b.box_tilt_deg{1};
        mask = tVec > 0.02;
        idxHit = find(mask & thVec < 0.15, 1);
        if isempty(idxHit)
            [~, idxMin] = min(thVec(mask));
            tSub = tVec(mask);
            tQuarter = tSub(idxMin);
        else
            tQuarter = tVec(idxHit);
        end
        r2b = struct('k', kVal, 't_quarter_s', tQuarter, 'theory_s', 0.11706, ...
            'err_pct', 100 * (tQuarter - 0.11706) / 0.11706, 'init_tilt_deg', thVec(1), 'elapsed_s', sim2b.elapsed_s);
        sc2bRuns = [sc2bRuns, r2b]; %#ok<AGROW>
        fprintf('  SC2b Housner 2-deg (k=%.0e): t_1/4=%.5f s (theory=0.11706 s, err=%+.2f%%) | %.2fs\n', ...
            kVal, tQuarter, r2b.err_pct, sim2b.elapsed_s);
    end
    results.sc2b = sc2bRuns;

    % SC2c: Short half-sine pulse (t_p = 0.04 s) impulse bisection (theory dv_c = 0.5066 m/s)
    % For half-sine a(t) = A*sin(pi*t/tp), dv = (2/pi)*A*tp -> A_g = (pi/2)*dv/(tp*g)
    tp = 0.04;
    dvLo = 0.35; dvHi = 0.70;
    bisectLog = struct([]);
    for iter = 1:7
        dvMid = 0.5 * (dvLo + dvHi);
        aPeak_g = (pi / 2.0) * dvMid / (tp * baseCfg.g);
        cfg2c = baseCfg;
        cfg2c.wave_type = 'half_sine';
        cfg2c.t_settle = 0.15;
        cfg2c.t_load = tp;
        cfg2c.a_peak_g = aPeak_g;
        cfg2c.stop_time = 1.20;
        sim2c = run_single_sim(sprintf('sg_sc2c_it%d', iter), sc2Spec, cfg2c, false);
        toppled = sim2c.max_tilt_deg > 18.0;
        bisectLog = [bisectLog, struct('iter', iter, 'dv_m_s', dvMid, 'a_peak_g', aPeak_g, ...
            'max_tilt_deg', sim2c.max_tilt_deg, 'toppled', toppled)]; %#ok<AGROW>
        if toppled
            dvHi = dvMid;
        else
            dvLo = dvMid;
        end
    end
    dvEst = 0.5 * (dvLo + dvHi);
    fprintf('  SC2c impulse overturning (tp=0.04s): dv_c=%.4f m/s [%.4f, %.4f] (theory=0.5066, err=%+.2f%%)\n', ...
        dvEst, dvLo, dvHi, 100 * (dvEst - 0.5066) / 0.5066);
    results.sc2c = struct('theory_dv_m_s', 0.5066, 'dv_lo', dvLo, 'dv_hi', dvHi, 'dv_est', dvEst, ...
        'err_pct', 100 * (dvEst - 0.5066) / 0.5066, 'iters', bisectLog);

    % -------------------------------------------------------------------------
    % Step 3 (SC3): 4-Fixture Multi-Box Static Gravity Settling (0.30 s)
    % -------------------------------------------------------------------------
    fprintf('\n[Step 3 / SC3] 4-fixture 3D multi-box static settling (0.30 s, a=0)...\n');
    raw = jsondecode(fileread(fixturesJsonPath));
    layouts = raw.layouts;
    sc3Runs = struct([]);
    diagSpec = [];
    for idx = 1:numel(layouts)
        L = layouts(idx);
        if L.marginal
            continue;
        end
        spec = layout_to_spec(L, 'socp_worst');
        if strcmp(L.id, 'diag_band')
            diagSpec = spec;
        end
        cfg3 = baseCfg;
        cfg3.wave_type = 'none';
        cfg3.t_settle = 0.0;
        cfg3.stop_time = 0.30;
        mdl = sprintf('sg_settle_%s', L.id);
        saveMdl = strcmp(L.id, 'diag_band') || strcmp(L.id, 'bridge_1');
        sim3 = run_single_sim(mdl, spec, cfg3, saveMdl, outDir);
        pass = (sim3.max_dz_mm < 0.5) && (sim3.max_slip_mm < 0.2) && (sim3.max_tilt_deg < 0.15);
        r3 = struct('id', L.id, 'n_boxes', numel(spec.masses), 'n_contacts', 4 * numel(spec.patches), ...
            'max_dz_mm', sim3.max_dz_mm, 'max_slip_mm', sim3.max_slip_mm, ...
            'max_tilt_deg', sim3.max_tilt_deg, 'pass', pass, 'elapsed_s', sim3.elapsed_s);
        sc3Runs = [sc3Runs, r3]; %#ok<AGROW>
        fprintf('  %-11s | dz=%.3f mm | slip=%.3f mm | tilt=%.4f deg | pass=%d | %.2fs\n', ...
            r3.id, r3.max_dz_mm, r3.max_slip_mm, r3.max_tilt_deg, r3.pass, r3.elapsed_s);
    end
    results.sc3 = sc3Runs;

    % -------------------------------------------------------------------------
    % Step 4 (SC4): Headline Smoke Proof on diag_band (0 deg vs 315 deg @ 0.23 g)
    % -------------------------------------------------------------------------
    fprintf('\n[Step 4 / SC4] Headline diag_band 3D proof @ 0.23 g (4-axis says 0.2625 g SAFE; SOCP 315 deg = 0.1945 g)...\n');
    sc4Runs = struct([]);
    if ~isempty(diagSpec)
        for ang = [0.0, 315.0]
            cfg4 = baseCfg;
            cfg4.wave_type = 'ramp_hold';
            cfg4.t_settle = 0.20;
            cfg4.t_load = 0.60;
            cfg4.a_peak_g = 0.23;
            cfg4.angle_deg = ang;
            cfg4.stop_time = 1.60;
            mdl = sprintf('sg_diag_%.0fdeg', ang);
            sim4 = run_single_sim(mdl, diagSpec, cfg4, true, outDir);
            toppled = sim4.max_tilt_deg > 10.0;
            r4 = struct('angle_deg', ang, 'a_peak_g', 0.23, 'max_slip_mm', sim4.max_slip_mm, ...
                'max_tilt_deg', sim4.max_tilt_deg, 'toppled', toppled, 'elapsed_s', sim4.elapsed_s);
            sc4Runs = [sc4Runs, r4]; %#ok<AGROW>
            fprintf('  diag_band @ %3.0f deg (0.23 g): max_tilt=%6.2f deg | max_slip=%6.1f mm | toppled=%d | %.2fs\n', ...
                ang, r4.max_tilt_deg, r4.max_slip_mm, r4.toppled, r4.elapsed_s);
        end
    end
    results.sc4_diag_smoke = sc4Runs;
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
    results.total_elapsed_s = toc(tStartAll);

    write_json(fullfile(outDir, 'stage1_results.json'), results);
    fprintf('\n=== Stage 1 Finished (%s) in %.1f s ===\n', results.status, results.total_elapsed_s);
    diary('off');

    % Bundle outputs into a single zip for easy download
    zipPath = fullfile(pwd, 'stage1_outputs.zip');
    if exist(zipPath, 'file'), delete(zipPath); end
    zip(zipPath, outDir);
    fprintf('Bundled outputs -> %s\n', zipPath);
end

function spec = make_single_box_spec(dims, mass, mu, rSph)
    lx = dims(1); ly = dims(2); lz = dims(3);
    boxes = zeros(1, 2, 3);
    boxes(1, 1, :) = [-lx/2, -ly/2, 0.0];
    boxes(1, 2, :) = [ lx/2,  ly/2, lz];
    corners = [-lx/2, -ly/2, 0.0; lx/2, -ly/2, 0.0; lx/2, ly/2, 0.0; -lx/2, ly/2, 0.0];
    patch = struct('upper', 0, 'lower', -1, 'x0', -lx/2, 'y0', -ly/2, 'x1', lx/2, 'y1', ly/2, ...
        'z', 0.0, 'dx', lx, 'dy', ly, 'corners', corners);
    spec = struct('boxes', boxes, 'masses', mass, 'mu', mu, 'patches', patch, ...
        'sphere_radius', rSph, 'init_tilt_deg', 0.0);
end

function spec = layout_to_spec(L, massKey)
    bRaw = L.boxes;
    if iscell(bRaw)
        n = numel(bRaw);
        boxes = zeros(n, 2, 3);
        for i = 1:n
            bi = bRaw{i};
            boxes(i, 1, :) = bi(1, :);
            boxes(i, 2, :) = bi(2, :);
        end
    else
        boxes = double(bRaw);
    end
    mp = L.mass_points.(massKey);
    spec = struct('boxes', boxes, 'masses', double(mp.masses(:))', 'mu', double(L.mu), ...
        'patches', L.patches, 'sphere_radius', double(L.contact_sphere_radius_m), 'init_tilt_deg', 0.0);
end

function out = run_single_sim(mdlName, spec, cfg, saveModel, outDir)
    if nargin < 5, outDir = ''; end
    t0 = tic;
    info = build_simscape_stack(mdlName, spec, cfg);
    if saveModel && ~isempty(outDir)
        save_system(mdlName, fullfile(outDir, [mdlName '.slx']));
    end
    simOut = sim(mdlName, 'ReturnWorkspaceOutputs', 'on');
    elapsed = toc(t0);

    aTs = simOut.get('sim_accel_xy');
    t = aTs.Time(:);
    aXY = squeeze(aTs.Data);
    if size(aXY, 1) == 2 && size(aXY, 2) == numel(t)
        aXY = aXY';
    end
    aMag = hypot(aXY(:, 1), aXY(:, 2));

    nB = info.n_boxes;
    maxSlip = 0; maxDz = 0; maxTilt = 0;
    slipSeries = cell(1, nB);
    tiltSeries = cell(1, nB);
    for i = 1:nB
        ts = simOut.get(sprintf('sim_box_%d', i));
        D = squeeze(ts.Data);
        if size(D, 1) == 7 && size(D, 2) == numel(ts.Time)
            D = D';
        end
        xyz = D(:, 1:3);
        q = D(:, 4:7);
        % Exact tilt angle between box local Z and World Z: R33 = 1 - 2*(qx^2 + qy^2)
        r33 = max(-1.0, min(1.0, 1.0 - 2.0 * (q(:, 2).^2 + q(:, 3).^2)));
        tiltDeg = acosd(r33);
        % Reference position at start of loading (or t=0 if no settling)
        idxRef = find(ts.Time >= max(0.0, cfg.t_settle - 1e-4), 1);
        if isempty(idxRef), idxRef = 1; end
        dxy = hypot(xyz(:, 1) - xyz(idxRef, 1), xyz(:, 2) - xyz(idxRef, 2));
        dz = abs(xyz(:, 3) - info.box_centers(i, 3));
        maxSlip = max(maxSlip, max(dxy) * 1e3);
        maxDz = max(maxDz, max(dz) * 1e3);
        maxTilt = max(maxTilt, max(tiltDeg));
        slipSeries{i} = dxy;
        tiltSeries{i} = tiltDeg;
    end

    close_system(mdlName, 0);
    out = struct('t', t, 'a_mag', aMag, 'box_slip_m', {slipSeries}, 'box_tilt_deg', {tiltSeries}, ...
        'max_slip_mm', maxSlip, 'max_dz_mm', maxDz, 'max_tilt_deg', maxTilt, 'elapsed_s', elapsed);
end

function [aOn_g, tOn] = find_vel_onset(simRes, tSettle, vThresh, g)
    t = simRes.t(:);
    s = simRes.box_slip_m{1}(:);
    dt = diff(t);
    ds = diff(s);
    v = zeros(size(t));
    good = dt > 1e-12;
    v_mid = zeros(size(dt));
    v_mid(good) = ds(good) ./ dt(good);
    v(2:end) = v_mid;
    idx = find((t > tSettle + 0.02) & (v > vThresh), 1);
    if isempty(idx)
        aOn_g = NaN; tOn = NaN;
    else
        tOn = t(idx);
        aOn_g = simRes.a_mag(idx) / g;
    end
end

function [aOn_g, tOn] = find_tilt_onset(simRes, tSettle, threshDeg, g)
    idx = find((simRes.t > tSettle) & (simRes.box_tilt_deg{1} > threshDeg), 1);
    if isempty(idx)
        aOn_g = NaN; tOn = NaN;
    else
        tOn = simRes.t(idx);
        aOn_g = simRes.a_mag(idx) / g;
    end
end

function write_json(path, s)
    fid = fopen(path, 'w');
    fwrite(fid, jsonencode(s, 'PrettyPrint', true), 'char');
    fclose(fid);
end
