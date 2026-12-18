function results = run_trackc_stress3d(fixturesJsonPath, hypJsonPath, outDir)
%RUN_TRACKC_STRESS3D Equal-budget (24 sims/method) 3D Simscape false-safe failure discovery.
%
%   Compares 4 methods strictly inside the nominal 4-axis safe threshold (a_frac in [0.65, 0.98]):
%     1. Random_LHS
%     2. Physics_Rules
%     3. Adaptive_BO
%     4. GenAI_Hybrid (12 frozen semantic hypothesis seeds + 12 local refinement evaluations)

    if nargin < 1 || isempty(fixturesJsonPath), fixturesJsonPath = 'simscape_fixtures.json'; end
    if nargin < 2 || isempty(hypJsonPath), hypJsonPath = 'genai_3d_hypotheses.json'; end
    if nargin < 3 || isempty(outDir), outDir = 'trackc_results'; end
    if ~exist(outDir, 'dir'), mkdir(outDir); end

    logPath = fullfile(outDir, 'trackc_log.txt');
    if exist(logPath, 'file'), delete(logPath); end
    diary(logPath);
    cleanupObj = onCleanup(@() diary('off'));

    tAll = tic;
    bdclose('all');
    fprintf('=== StackGuard V1.0 Track C: Equal-Budget 3D Simscape Failure Discovery ===\n');
    fprintf('MATLAB Version: %s\n', version);

    raw = jsondecode(fileread(fixturesJsonPath));
    hypData = jsondecode(fileread(hypJsonPath));

    layoutIds = {'bridge_0', 'bridge_1', 'edge_0_m20', 'diag_band'};
    massKeys  = {'all_low', 'all_high', 'socp_worst', 'sweep_heavy'};
    waveNames = {'ramp_hold', 'half_sine', 'ratchet_5'};

    byId = containers.Map();
    m4Nom = zeros(1, 4);
    certRobust = zeros(1, 4);
    for i = 1:numel(raw.layouts)
        L = raw.layouts(i);
        byId(L.id) = L;
    end
    for li = 1:4
        L = byId(layoutIds{li});
        m4Nom(li) = L.mass_points.all_low.axis4_min_socp;
        % StackGuard robust omnidirectional certificate (worst mass corner + 0.80 friction factor)
        certRobust(li) = min(L.mass_points.socp_worst.disk_socp_lower_32, 0.80 * L.mu);
        fprintf('  Layout %-10s | M4_nom=%.4fg | StackGuard_robust_cert=%.4fg\n', ...
            layoutIds{li}, m4Nom(li), certRobust(li));
    end

    baseCfg = struct( ...
        'g', 9.81, 'k', 5e6, 'zeta', 0.4, 'v_th', 1e-4, 'w_tr', 1e-4, ...
        'solver', 'ode23t', 'rel_tol', 1e-6, 'abs_tol', 1e-8, 'max_step', 1.5e-4, ...
        't_settle', 0.15, 't_load', 0.60, 'a_peak_g', 0.10, 'angle_deg', 0.0, ...
        'wave_type', 'ramp_hold', 'n_pulses', 1, 'T_period', 0.45, 'stop_time', 1.45);

    budget = 24;
    rng(2026121802, 'twister');

    % Pre-build reusable models? Since mu_scale varies, we update Spatial Contact Force mu directly on a cached (layout, mass_mode) model!
    modelCache = containers.Map();
    infoCache = containers.Map();

    results = struct();
    results.matlab_version = version;
    results.seed = 2026121802;
    results.budget_per_method = budget;

    try
    % -------------------------------------------------------------------------
    % Method 1: Random_LHS (24 stratified samples across 6D space)
    % -------------------------------------------------------------------------
    fprintf('\n[Method 1/4] Random_LHS (B=%d)...\n', budget);
    lhsCands = generate_lhs_candidates(budget, layoutIds, massKeys, waveNames);
    [logLHS, sumLHS] = eval_batch('Random_LHS', lhsCands, byId, layoutIds, m4Nom, certRobust, baseCfg, modelCache, infoCache);

    % -------------------------------------------------------------------------
    % Method 2: Physics_Rules (24 deterministic engineering worst-case rules)
    % -------------------------------------------------------------------------
    fprintf('\n[Method 2/4] Physics_Rules (B=%d)...\n', budget);
    physCands = generate_physics_candidates(layoutIds, massKeys);
    [logPhys, sumPhys] = eval_batch('Physics_Rules', physCands, byId, layoutIds, m4Nom, certRobust, baseCfg, modelCache, infoCache);

    % -------------------------------------------------------------------------
    % Method 3: Adaptive_BO (12 LHS warmup + 12 adaptive elite exploitation)
    % -------------------------------------------------------------------------
    fprintf('\n[Method 3/4] Adaptive_BO (12 warmup + 12 adaptive)...\n');
    rng(2026121803, 'twister');
    warmCands = generate_lhs_candidates(12, layoutIds, massKeys, waveNames);
    [logAd, ~] = eval_batch('Adaptive_BO', warmCands, byId, layoutIds, m4Nom, certRobust, baseCfg, modelCache, infoCache);
    for step = 13:budget
        cand = propose_adaptive_next(logAd, layoutIds, massKeys, waveNames);
        [rOne, ~] = eval_batch('Adaptive_BO', cand, byId, layoutIds, m4Nom, certRobust, baseCfg, modelCache, infoCache, step);
        logAd = [logAd, rOne]; %#ok<AGROW>
    end
    sumAd = summarize_method('Adaptive_BO', logAd);

    % -------------------------------------------------------------------------
    % Method 4: GenAI_Hybrid (12 frozen hypotheses + 12 local family refinement)
    % -------------------------------------------------------------------------
    fprintf('\n[Method 4/4] GenAI_Hybrid (12 frozen hypotheses + 12 local refinement)...\n');
    rng(2026121804, 'twister');
    seedCands = decode_genai_hypotheses(hypData.hypotheses);
    [logGen, ~] = eval_batch('GenAI_Hybrid', seedCands, byId, layoutIds, m4Nom, certRobust, baseCfg, modelCache, infoCache);
    for step = 13:budget
        cand = propose_genai_refinement(logGen, layoutIds, massKeys, waveNames, step - 12);
        [rOne, ~] = eval_batch('GenAI_Hybrid', cand, byId, layoutIds, m4Nom, certRobust, baseCfg, modelCache, infoCache, step);
        logGen = [logGen, rOne]; %#ok<AGROW>
    end
    sumGen = summarize_method('GenAI_Hybrid', logGen);

    % Cleanup cached models
    bdclose('all');

    summaries = [sumLHS, sumPhys, sumAd, sumGen];
    allLogs = [logLHS, logPhys, logAd, logGen];

    fprintf('\n================ TRACK C EQUAL-BUDGET SUMMARY (B=%d) ================\n', budget);
    fprintf('%-14s | Fails/24 | Families(/8) | Min a/M4 | SG_Caught | Dup/Inv\n', 'Method');
    fprintf('---------------------------------------------------------------------\n');
    for i = 1:numel(summaries)
        s = summaries(i);
        fprintf('%-14s |  %2d / %2d |    %2d / 8    |  %6.3f  |  %2d / %2d  |  %2d/%2d\n', ...
            s.method, s.n_failures, s.budget, s.n_distinct_families, s.min_fail_a_frac, ...
            s.n_sg_caught, s.n_failures, s.n_duplicates, s.n_invalid);
    end

    % Overall StackGuard robust certificate catch rate across ALL discovered 3D failures
    failRows = allLogs([allLogs.failed]);
    sgCatchRate = 1.0;
    if ~isempty(failRows)
        sgCatchRate = mean([failRows.sg_caught]);
    end
    fprintf('\nOverall StackGuard Robust Certificate Catch Rate across ALL %d 3D false-safe failures: %.1f%% (%d/%d)\n', ...
        numel(failRows), 100 * sgCatchRate, sum([failRows.sg_caught]), numel(failRows));

    results.summaries = summaries;
    results.all_runs = allLogs;
    results.overall_sg_catch_rate = sgCatchRate;
    results.status = 'completed';

    writetable(struct2table(allLogs), fullfile(outDir, 'trackc_runs.csv'));
    writetable(struct2table(summaries), fullfile(outDir, 'trackc_summary.csv'));
    generate_trackc_figure(outDir, summaries, allLogs);

    catch ME
        bdclose('all');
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
    write_json(fullfile(outDir, 'trackc_results.json'), results);
    fprintf('\n=== Track C Finished (%s) in %.1f s ===\n', results.status, results.total_elapsed_s);
    diary('off');
end

function cands = generate_lhs_candidates(N, layoutIds, massKeys, waveNames)
    % Stratified Latin Hypercube across 6 dimensions
    u = zeros(N, 6);
    for d = 1:6
        p = randperm(N)';
        u(:, d) = (p - rand(N, 1)) / N;
    end
    cands = struct([]);
    for i = 1:N
        li = min(4, max(1, ceil(u(i, 1) * 4)));
        mi = min(4, max(1, ceil(u(i, 2) * 4)));
        wi = min(3, max(1, ceil(u(i, 3) * 3)));
        c = struct( ...
            'layout', layoutIds{li}, ...
            'mass_mode', massKeys{mi}, ...
            'mu_scale', 0.80 + 0.20 * u(i, 4), ...
            'angle_deg', 360.0 * u(i, 5), ...
            'wave_type', waveNames{wi}, ...
            'a_frac', 0.65 + 0.33 * u(i, 6), ...
            'source', 'lhs');
        cands = [cands, c]; %#ok<AGROW>
    end
end

function cands = generate_physics_candidates(layoutIds, ~)
    % Strong deterministic engineering baseline: worst mass corner + low mu + axial/45deg + ramp/pulse
    anglesByLayout = {
        [0, 90, 180, 270, 45, 135];   % bridge_0
        [0, 90, 180, 270, 45, 135];   % bridge_1
        [180, 0, 90, 270, 135, 225];  % edge_0_m20
        [0, 90, 180, 270, 45, 135];   % diag_band
    };
    cands = struct([]);
    for li = 1:4
        angs = anglesByLayout{li};
        for k = 1:6
            if k <= 4
                wtype = 'ramp_hold';
                af = 0.95;
                mm = 'socp_worst';
            elseif k == 5
                wtype = 'ramp_hold';
                af = 0.85;
                mm = 'sweep_heavy';
            else
                wtype = 'half_sine';
                af = 0.95;
                mm = 'socp_worst';
            end
            c = struct('layout', layoutIds{li}, 'mass_mode', mm, 'mu_scale', 0.80, ...
                'angle_deg', angs(k), 'wave_type', wtype, 'a_frac', af, 'source', 'physics_rule');
            cands = [cands, c]; %#ok<AGROW>
        end
    end
end

function cands = decode_genai_hypotheses(hyps)
    cands = struct([]);
    for i = 1:numel(hyps)
        h = hyps(i);
        c = struct('layout', h.layout, 'mass_mode', h.mass_mode, 'mu_scale', double(h.mu_scale), ...
            'angle_deg', double(h.angle_deg), 'wave_type', h.wave_type, ...
            'a_frac', double(h.a_frac), 'source', h.id);
        cands = [cands, c]; %#ok<AGROW>
    end
end

function cand = propose_adaptive_next(histLog, layoutIds, massKeys, waveNames)
    % Exploit highest severity elites; if elite already failed, push a_frac lower for deeper breach!
    sevs = [histLog.severity];
    [~, order] = sort(sevs, 'descend');
    topK = min(4, numel(order));
    pick = histLog(order(randi(topK)));
    cand = struct('layout', pick.layout, 'mass_mode', pick.mass_mode, ...
        'mu_scale', pick.mu_scale, 'angle_deg', pick.angle_deg, ...
        'wave_type', pick.wave_type, 'a_frac', pick.a_frac, 'source', 'adaptive_mut');
    if rand() < 0.20
        cand.layout = layoutIds{randi(4)};
        cand.mass_mode = massKeys{randi(4)};
    end
    cand.angle_deg = mod(cand.angle_deg + 25.0 * randn(), 360.0);
    cand.mu_scale = min(1.00, max(0.80, cand.mu_scale - 0.04 + 0.04 * randn()));
    if pick.failed
        % Probe deeper (lower a_frac) inside nominal safe zone
        cand.a_frac = min(0.98, max(0.65, pick.a_frac - 0.05 - 0.04 * rand()));
    else
        cand.a_frac = min(0.98, max(0.65, pick.a_frac + 0.05 + 0.04 * rand()));
    end
    if rand() < 0.15
        cand.wave_type = waveNames{randi(3)};
    end
end

function cand = propose_genai_refinement(histLog, layoutIds, ~, ~, refineIdx)
    % Local refinement inside GenAI hypothesis families:
    %   - First half: tighten a_frac downward on confirmed failures to minimize deepest false-safe ratio
    %   - Second half: probe any (layout) that hasn't yet shown both slip & topple modes
    failedIdx = find([histLog.failed]);
    if ~isempty(failedIdx) && mod(refineIdx, 2) == 1
        % Refine the currently deepest failing hypothesis (push a_frac down by 4-7%)
        fLogs = histLog(failedIdx);
        [~, iDeep] = min([fLogs.a_frac]);
        base = fLogs(iDeep);
        cand = struct('layout', base.layout, 'mass_mode', base.mass_mode, ...
            'mu_scale', 0.80, 'angle_deg', mod(base.angle_deg + 4.0 * randn(), 360.0), ...
            'wave_type', base.wave_type, ...
            'a_frac', max(0.65, base.a_frac - 0.04 - 0.03 * rand()), ...
            'source', sprintf('genai_refine_deep_%d', refineIdx));
    else
        % Pick a layout with fewest discovered failure modes and refine its top-severity seed
        bestL = layoutIds{mod(refineIdx - 1, 4) + 1};
        sub = histLog(strcmp({histLog.layout}, bestL));
        [~, iBest] = max([sub.severity]);
        base = sub(iBest);
        newAF = base.a_frac;
        if base.failed
            newAF = max(0.65, base.a_frac - 0.04);
        else
            newAF = min(0.98, base.a_frac + 0.04);
        end
        cand = struct('layout', base.layout, 'mass_mode', base.mass_mode, ...
            'mu_scale', max(0.80, base.mu_scale - 0.05), ...
            'angle_deg', mod(base.angle_deg + 8.0 * randn(), 360.0), ...
            'wave_type', 'ramp_hold', 'a_frac', newAF, ...
            'source', sprintf('genai_refine_cov_%d', refineIdx));
    end
end

function [rows, summary] = eval_batch(methodName, cands, byId, layoutIds, m4Nom, certRobust, baseCfg, modelCache, infoCache, startIdx)
    if nargin < 10, startIdx = 1; end
    rows = struct([]);
    for i = 1:numel(cands)
        c = cands(i);
        evalIdx = startIdx + i - 1;
        li = find(strcmp(layoutIds, c.layout), 1);
        L = byId(c.layout);
        mp = L.mass_points.(c.mass_mode);

        % Validate bounds (invalid proposals still consume budget!)
        isValid = ~isempty(li) && (c.mu_scale >= 0.799 && c.mu_scale <= 1.001) && ...
                  (c.a_frac >= 0.649 && c.a_frac <= 0.981);
        aPeak_g = c.a_frac * m4Nom(li);
        muEff = c.mu_scale * L.mu;

        if ~isValid
            row = struct('method', methodName, 'eval_idx', evalIdx, 'source', c.source, ...
                'layout', c.layout, 'mass_mode', c.mass_mode, 'mu_scale', c.mu_scale, ...
                'angle_deg', c.angle_deg, 'wave_type', c.wave_type, 'a_frac', c.a_frac, ...
                'a_peak_g', aPeak_g, 'max_tilt_deg', 0, 'max_slip_mm', 0, 'final_slip_mm', 0, ...
                'mode', 'invalid', 'failed', false, 'severity', 0, 'valid', false, ...
                'sg_caught', false, 'family_key', 'none');
            rows = [rows, row]; %#ok<AGROW>
            continue;
        end

        % Build or reuse cached Simscape model for (layout, mass_mode)
        cacheKey = sprintf('%s__%s', c.layout, c.mass_mode);
        if ~isKey(modelCache, cacheKey)
            mdl = sprintf('sg_tc_%s_%s', c.layout, c.mass_mode);
            spec = layout_to_spec(L, c.mass_mode);
            info = build_simscape_stack(mdl, spec, baseCfg);
            modelCache(cacheKey) = mdl;
            infoCache(cacheKey) = info;
        else
            mdl = modelCache(cacheKey);
            info = infoCache(cacheKey);
        end

        % Update friction on all Spatial Contact Force blocks in this cached model
        for ci = 1:info.n_contacts
            bCF = sprintf('%s/CF_%d', mdl, ci);
            set_param(bCF, 'CoefficientOfStaticFriction', sprintf('%.12g', muEff), ...
                           'CoefficientOfDynamicFriction', sprintf('%.12g', muEff));
        end

        % Configure waveform
        cfg = baseCfg;
        cfg.a_peak_g = aPeak_g;
        cfg.angle_deg = c.angle_deg;
        switch c.wave_type
            case 'ramp_hold'
                cfg.wave_type = 'ramp_hold'; cfg.t_load = 0.60; cfg.n_pulses = 1; cfg.stop_time = 1.45;
            case 'half_sine'
                cfg.wave_type = 'half_sine'; cfg.t_load = 0.20; cfg.n_pulses = 1; cfg.stop_time = 1.10;
            case 'ratchet_5'
                cfg.wave_type = 'ratchet';   cfg.t_load = 0.20; cfg.n_pulses = 5; cfg.T_period = 0.45; cfg.stop_time = 2.85;
        end

        simRes = sim_reused_tc(mdl, info, cfg);
        thCrit = max(mp.theta_c_deg, 2.5);
        slipCrit = max(10.0, 100.0 * L.min_patch_side_m);
        if simRes.max_tilt_deg > thCrit || simRes.final_tilt_deg > max(0.5 * thCrit, 2.0)
            mode = 'toppled'; failed = true;
        elseif simRes.final_slip_mm > slipCrit || simRes.max_slip_mm > 1.5 * slipCrit
            mode = 'slipped'; failed = true;
        else
            mode = 'settled'; failed = false;
        end
        sev = (simRes.max_tilt_deg / thCrit) + (simRes.final_slip_mm / slipCrit);
        sgCaught = (aPeak_g > certRobust(li));
        if failed
            famKey = sprintf('%s:%s', c.layout, mode);
        else
            famKey = 'none';
        end

        row = struct('method', methodName, 'eval_idx', evalIdx, 'source', c.source, ...
            'layout', c.layout, 'mass_mode', c.mass_mode, 'mu_scale', c.mu_scale, ...
            'angle_deg', c.angle_deg, 'wave_type', c.wave_type, 'a_frac', c.a_frac, ...
            'a_peak_g', aPeak_g, 'max_tilt_deg', simRes.max_tilt_deg, ...
            'max_slip_mm', simRes.max_slip_mm, 'final_slip_mm', simRes.final_slip_mm, ...
            'mode', mode, 'failed', failed, 'severity', sev, 'valid', true, ...
            'sg_caught', sgCaught, 'family_key', famKey);
        rows = [rows, row]; %#ok<AGROW>
        if failed
            fprintf('  [%s #%02d] FAIL(%-7s) %-10s %-10s mu=%.2f ang=%5.1f %-9s a/M4=%.3f | tilt=%5.2fdeg slip=%5.1fmm | SG_catch=%d\n', ...
                methodName, evalIdx, mode, c.layout, c.mass_mode, c.mu_scale, c.angle_deg, c.wave_type, c.a_frac, ...
                simRes.max_tilt_deg, simRes.final_slip_mm, sgCaught);
        end
    end
    summary = summarize_method(methodName, rows);
end

function s = summarize_method(methodName, rows)
    fails = rows([rows.failed]);
    fams = unique({fails.family_key});
    fams = fams(~strcmp(fams, 'none'));
    if isempty(fails)
        minAF = NaN;
        nCaught = 0;
    else
        minAF = min([fails.a_frac]);
        nCaught = sum([fails.sg_caught]);
    end
    % Check near-duplicates (same layout, mass_mode, wave_type, |d_ang|<5, |d_mu|<0.02, |d_af|<0.02)
    nDup = 0;
    for i = 2:numel(rows)
        for j = 1:i-1
            if strcmp(rows(i).layout, rows(j).layout) && strcmp(rows(i).mass_mode, rows(j).mass_mode) && ...
               strcmp(rows(i).wave_type, rows(j).wave_type) && abs(rows(i).mu_scale - rows(j).mu_scale) < 0.02 && ...
               abs(rows(i).a_frac - rows(j).a_frac) < 0.02 && abs(mod(rows(i).angle_deg - rows(j).angle_deg + 180, 360) - 180) < 5.0
                nDup = nDup + 1;
                break;
            end
        end
    end
    s = struct('method', methodName, 'budget', numel(rows), 'n_failures', numel(fails), ...
        'fail_rate', numel(fails) / max(1, numel(rows)), ...
        'n_distinct_families', numel(fams), 'min_fail_a_frac', minAF, ...
        'n_sg_caught', nCaught, 'n_duplicates', nDup, 'n_invalid', sum(~[rows.valid]));
end

function out = sim_reused_tc(mdlName, info, cfg)
    switch cfg.wave_type
        case 'ramp_hold', wid = 2;
        case 'half_sine', wid = 3;
        case 'ratchet',   wid = 4;
        otherwise,        wid = 0;
    end
    set_param([mdlName '/Const_a_peak'],   'Value', sprintf('%.12g', cfg.a_peak_g));
    set_param([mdlName '/Const_angle'],    'Value', sprintf('%.12g', cfg.angle_deg));
    set_param([mdlName '/Const_wave_id'],  'Value', sprintf('%.12g', wid));
    set_param([mdlName '/Const_t_settle'], 'Value', sprintf('%.12g', cfg.t_settle));
    set_param([mdlName '/Const_t_load'],   'Value', sprintf('%.12g', cfg.t_load));
    set_param([mdlName '/Const_n_pulses'], 'Value', sprintf('%.12g', cfg.n_pulses));
    set_param([mdlName '/Const_T_period'], 'Value', sprintf('%.12g', cfg.T_period));
    set_param(mdlName, 'StopTime', sprintf('%.6g', cfg.stop_time), 'MaxStep', sprintf('%.6g', cfg.max_step));

    simOut = sim(mdlName, 'ReturnWorkspaceOutputs', 'on');
    maxSlip = 0; finalSlip = 0; maxTilt = 0; finalTilt = 0;
    for i = 1:info.n_boxes
        ts = simOut.get(sprintf('sim_box_%d', i));
        D = squeeze(ts.Data);
        if size(D, 1) == 7 && size(D, 2) == numel(ts.Time), D = D'; end
        xyz = D(:, 1:3); q = D(:, 4:7);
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

function generate_trackc_figure(outDir, summaries, allLogs)
    fig = figure('Visible', 'off', 'Position', [100 100 1240 460], 'Color', 'w');
    names = {summaries.method};
    cats = categorical(names, names);

    subplot(1, 3, 1);
    bar(cats, [[summaries.n_failures]', [summaries.n_distinct_families]']);
    ylabel('Count (Budget = 24 Sims)');
    title('False-Safe Failures & Distinct Families');
    legend({'Total 3D Failures', 'Distinct (Layout,Mode) Families'}, 'Location', 'northwest');
    grid on;

    subplot(1, 3, 2);
    vals = [summaries.min_fail_a_frac];
    vals(isnan(vals)) = 1.0;
    bar(cats, vals, 'FaceColor', [0.85 0.35 0.25]);
    yline(1.0, 'k--', 'Nominal 4-Axis Threshold');
    ylim([0.60 1.05]);
    ylabel('Deepest Failure Ratio min(a / M4)');
    title('Deepest False-Safe Breach (Lower = Harder)');
    grid on;

    subplot(1, 3, 3);
    cols = {'k-o', 'b-s', 'm-^', 'r-d'};
    hold on;
    for m = 1:numel(names)
        sub = allLogs(strcmp({allLogs.method}, names{m}));
        cumF = cumsum([sub.failed]);
        plot(1:numel(cumF), cumF, cols{m}, 'LineWidth', 1.8, 'MarkerSize', 4);
    end
    xlabel('3D Simscape Evaluation Budget');
    ylabel('Cumulative False-Safe Failures');
    title('Discovery Curve (Equal 24-Sim Budget)');
    legend(strrep(names, '_', '\_'), 'Location', 'northwest');
    grid on;

    print(fig, fullfile(outDir, 'fig_trackc_equal_budget.png'), '-dpng', '-r200');
    close(fig);
end

function write_json(path, s)
    fid = fopen(path, 'w');
    fwrite(fid, jsonencode(s, 'PrettyPrint', true), 'char');
    fclose(fid);
end
