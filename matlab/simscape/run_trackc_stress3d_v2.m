function results = run_trackc_stress3d_v2(fixturesJsonPath, poolJsonPath, outDir, seeds)
%RUN_TRACKC_STRESS3D_V2 Multi-seed (5 seeds) deduplicated equal-budget (24 sims/method/seed)
%   3D Simscape Multibody false-safe failure discovery benchmark.
%
%   Follows experiments/v10_simscape/TRACKC_V2_PROTOCOL.md:
%     - 5 pre-registered seeds: [2026121802, 2026121812, 2026121822, 2026121832, 2026121842]
%     - Shared tabu deduplication filter (is_near_dup_candidate) applied identically to
%       Adaptive_BO and GenAI_Hybrid -> guarantees near-duplicate rate < 10%
%     - GenAI_Hybrid samples 12 seed hypotheses/seed (stratified 3/layout without replacement)
%       from frozen 24-hypothesis pool (genai_3d_hypotheses_pool24.json) + 12 refinements
%     - Deterministic Physics_Rules evaluated once and paired across all 5 seeds
%     - Exact 2^5 sign-flip permutation p-values + Cohen's dz paired effect sizes

    if nargin < 1 || isempty(fixturesJsonPath), fixturesJsonPath = 'simscape_fixtures.json'; end
    if nargin < 2 || isempty(poolJsonPath), poolJsonPath = 'genai_3d_hypotheses_pool24.json'; end
    if nargin < 3 || isempty(outDir), outDir = 'trackc_v2_results'; end
    if nargin < 4 || isempty(seeds)
        seeds = [2026121802, 2026121812, 2026121822, 2026121832, 2026121842];
    end
    if ~exist(outDir, 'dir'), mkdir(outDir); end

    logPath = fullfile(outDir, 'trackc_v2_log.txt');
    if exist(logPath, 'file'), delete(logPath); end
    diary(logPath);
    cleanupObj = onCleanup(@() diary('off'));

    tAll = tic;
    bdclose('all');
    fprintf('=== StackGuard V1.0 Track C v2: 5-Seed Deduplicated 3D Simscape Benchmark ===\n');
    fprintf('MATLAB Version: %s\n', version);
    fprintf('Seeds (%d): %s\n', numel(seeds), mat2str(seeds));

    raw = jsondecode(fileread(fixturesJsonPath));
    poolData = jsondecode(fileread(poolJsonPath));

    layoutIds = {'bridge_0', 'bridge_1', 'edge_0_m20', 'diag_band'};
    massKeys  = {'all_low', 'all_high', 'socp_worst', 'sweep_heavy'};
    waveNames = {'ramp_hold', 'half_sine', 'ratchet_5'};
    methodNames = {'Random_LHS', 'Physics_Rules', 'Adaptive_BO', 'GenAI_Hybrid'};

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
    modelCache = containers.Map();
    infoCache = containers.Map();

    results = struct();
    results.schema_version = 'trackc_v2_5seeds';
    results.matlab_version = version;
    results.seeds = seeds;
    results.budget_per_method = budget;
    results.dedup_margin = struct('angle_deg', 6.0, 'mu_scale', 0.025, 'a_frac', 0.025);

    try
        % ---------------------------------------------------------------------
        % Deterministic Baseline: Physics_Rules (evaluated once, paired across seeds)
        % ---------------------------------------------------------------------
        fprintf('\n[Baseline] Physics_Rules deterministic 24-sim suite (paired across all %d seeds)...\n', numel(seeds));
        physCands = generate_physics_candidates(layoutIds, massKeys);
        [logPhysBase, ~] = eval_batch('Physics_Rules', 0, physCands, byId, layoutIds, m4Nom, certRobust, baseCfg, modelCache, infoCache, 1);

        allSeedSummaries = struct([]);
        allRuns = struct([]);
        uniqueFailTotal = 0;
        uniqueCaughtTotal = 0;
        % Count deterministic physics failures once toward unique sims
        pFails = logPhysBase([logPhysBase.failed]);
        uniqueFailTotal = uniqueFailTotal + numel(pFails);
        uniqueCaughtTotal = uniqueCaughtTotal + sum([pFails.sg_caught]);

        for si = 1:numel(seeds)
            sd = seeds(si);
            tSeed = tic;
            fprintf('\n================ SEED %d/%d (seed=%d) ================\n', si, numel(seeds), sd);

            % 1. Random_LHS
            rng(sd, 'twister');
            lhsCands = generate_lhs_candidates(budget, layoutIds, massKeys, waveNames);
            [logLHS, sumLHS] = eval_batch('Random_LHS', sd, lhsCands, byId, layoutIds, m4Nom, certRobust, baseCfg, modelCache, infoCache, 1);

            % 2. Physics_Rules (paired deterministic copy with current seed label)
            logPhys = logPhysBase;
            for r = 1:numel(logPhys), logPhys(r).seed = sd; end
            sumPhys = summarize_method('Physics_Rules', sd, logPhys);

            % 3. Adaptive_BO (12 LHS warmup + 12 tabu-deduplicated adaptive)
            rng(sd + 1000, 'twister');
            warmCands = generate_lhs_candidates(12, layoutIds, massKeys, waveNames);
            [logAd, ~] = eval_batch('Adaptive_BO', sd, warmCands, byId, layoutIds, m4Nom, certRobust, baseCfg, modelCache, infoCache, 1);
            for step = 13:budget
                cand = propose_adaptive_dedup(logAd, layoutIds, massKeys, waveNames);
                [rOne, ~] = eval_batch('Adaptive_BO', sd, cand, byId, layoutIds, m4Nom, certRobust, baseCfg, modelCache, infoCache, step);
                logAd = [logAd, rOne]; %#ok<AGROW>
            end
            sumAd = summarize_method('Adaptive_BO', sd, logAd);

            % 4. GenAI_Hybrid (12 stratified samples from frozen 24-pool + 12 tabu-dedup refinements)
            rng(sd + 2000, 'twister');
            seedCands = sample_pool24_stratified(poolData.hypotheses, layoutIds, 3);
            [logGen, ~] = eval_batch('GenAI_Hybrid', sd, seedCands, byId, layoutIds, m4Nom, certRobust, baseCfg, modelCache, infoCache, 1);
            for step = 13:budget
                cand = propose_genai_dedup(logGen, layoutIds, massKeys, waveNames, step - 12);
                [rOne, ~] = eval_batch('GenAI_Hybrid', sd, cand, byId, layoutIds, m4Nom, certRobust, baseCfg, modelCache, infoCache, step);
                logGen = [logGen, rOne]; %#ok<AGROW>
            end
            sumGen = summarize_method('GenAI_Hybrid', sd, logGen);

            % Track unique simulation catches (LHS + Adaptive + GenAI are fresh per seed)
            freshLogs = [logLHS, logAd, logGen];
            fRows = freshLogs([freshLogs.failed]);
            uniqueFailTotal = uniqueFailTotal + numel(fRows);
            uniqueCaughtTotal = uniqueCaughtTotal + sum([fRows.sg_caught]);

            seedSums = [sumLHS, sumPhys, sumAd, sumGen];
            allSeedSummaries = [allSeedSummaries, seedSums]; %#ok<AGROW>
            allRuns = [allRuns, logLHS, logPhys, logAd, logGen]; %#ok<AGROW>

            fprintf('--- Seed %d Summary (%.1f s) ---\n', sd, toc(tSeed));
            for m = 1:numel(seedSums)
                s = seedSums(m);
                fprintf('  %-14s | Fails=%2d/24 | Fam=%d/8 | Min a/M4=%6.3f | Dup=%d (%.1f%%) | Inv=%d\n', ...
                    s.method, s.n_failures, s.n_distinct_families, s.min_fail_a_frac, ...
                    s.n_duplicates, 100 * s.dup_rate, s.n_invalid);
            end

            % Per-seed checkpoint save
            ckpt = struct('completed_seeds', seeds(1:si), 'seed_summaries', allSeedSummaries, ...
                'unique_fail_total', uniqueFailTotal, 'unique_caught_total', uniqueCaughtTotal);
            write_json(fullfile(outDir, sprintf('checkpoint_seed_%d.json', si)), ckpt);
        end

        bdclose('all');

        % ---------------------------------------------------------------------
        % Aggregate Across 5 Seeds + Exact Paired Sign-Flip Permutation Tests
        % ---------------------------------------------------------------------
        agg = struct([]);
        for m = 1:numel(methodNames)
            mn = methodNames{m};
            sub = allSeedSummaries(strcmp({allSeedSummaries.method}, mn));
            fams = [sub.n_distinct_families];
            fails = [sub.n_failures];
            mins = [sub.min_fail_a_frac];
            dups = [sub.dup_rate];
            invs = [sub.n_invalid];
            validMins = mins(~isnan(mins));
            if isempty(validMins)
                meanMin = NaN; sdMin = NaN; medMin = NaN;
            else
                meanMin = mean(validMins); sdMin = std(validMins); medMin = median(validMins);
            end
            aRow = struct( ...
                'method', mn, 'n_seeds', numel(seeds), ...
                'families_mean', mean(fams), 'families_sd', std(fams), ...
                'families_median', median(fams), 'families_min', min(fams), 'families_max', max(fams), ...
                'failures_mean', mean(fails), 'failures_sd', std(fails), ...
                'failures_median', median(fails), 'failures_min', min(fails), 'failures_max', max(fails), ...
                'min_a_frac_mean', meanMin, 'min_a_frac_sd', sdMin, 'min_a_frac_median', medMin, ...
                'dup_rate_mean', mean(dups), 'dup_rate_max', max(dups), ...
                'total_invalid', sum(invs));
            agg = [agg, aRow]; %#ok<AGROW>
        end

        pairedTests = struct();
        comparisons = {
            'GenAI_vs_Physics',  'GenAI_Hybrid', 'Physics_Rules';
            'GenAI_vs_Adaptive', 'GenAI_Hybrid', 'Adaptive_BO';
            'GenAI_vs_LHS',      'GenAI_Hybrid', 'Random_LHS';
        };
        for c = 1:size(comparisons, 1)
            cname = comparisons{c, 1};
            mA = comparisons{c, 2};
            mB = comparisons{c, 3};
            subA = allSeedSummaries(strcmp({allSeedSummaries.method}, mA));
            subB = allSeedSummaries(strcmp({allSeedSummaries.method}, mB));

            % Higher is better for families & failures; lower is better for min_fail_a_frac
            dFam  = [subA.n_distinct_families] - [subB.n_distinct_families];
            dFail = [subA.n_failures] - [subB.n_failures];
            % Replace NaN with 1.0 (no breach below nominal M4) for paired comparison
            mA_af = [subA.min_fail_a_frac]; mA_af(isnan(mA_af)) = 1.0;
            mB_af = [subB.min_fail_a_frac]; mB_af(isnan(mB_af)) = 1.0;
            dDepth = mB_af - mA_af; % positive => mA found deeper (lower a/M4) breach

            pairedTests.(cname) = struct( ...
                'distinct_families', exact_sign_flip_test(dFam), ...
                'n_failures',        exact_sign_flip_test(dFail), ...
                'depth_improvement', exact_sign_flip_test(dDepth));
        end

        sgCatchRateUnique = 1.0;
        if uniqueFailTotal > 0
            sgCatchRateUnique = uniqueCaughtTotal / uniqueFailTotal;
        end

        fprintf('\n================ TRACK C v2 5-SEED AGGREGATE SUMMARY ================\n');
        fprintf('%-14s | Families (/8)    | Fails (/24)      | Min a/M4         | Max Dup%%\n', 'Method');
        fprintf('------------------------------------------------------------------------------\n');
        for m = 1:numel(agg)
            a = agg(m);
            fprintf('%-14s | %4.2f +- %4.2f [%d,%d] | %5.2f +- %4.2f [%2d,%2d] | %5.3f +- %5.3f | %5.1f%%\n', ...
                a.method, a.families_mean, a.families_sd, a.families_min, a.families_max, ...
                a.failures_mean, a.failures_sd, a.failures_min, a.failures_max, ...
                a.min_a_frac_mean, a.min_a_frac_sd, 100 * a.dup_rate_max);
        end
        fprintf('\nUnique 3D Simscape False-Safe Failures Caught by StackGuard Robust Cert: %d / %d (%.1f%%)\n', ...
            uniqueCaughtTotal, uniqueFailTotal, 100 * sgCatchRateUnique);

        fprintf('\n--- Exact 2^5 Paired Sign-Flip Permutation Tests ---\n');
        for c = 1:size(comparisons, 1)
            cname = comparisons{c, 1};
            pt = pairedTests.(cname);
            fprintf('  %-18s | dFam=%+.2f (p1=%.4f, p2=%.4f, dz=%+.2f) | dFail=%+.2f (p1=%.4f, p2=%.4f, dz=%+.2f) | dDepth=%+.4f (p1=%.4f)\n', ...
                cname, ...
                pt.distinct_families.mean_diff, pt.distinct_families.p_one_sided, pt.distinct_families.p_two_sided, pt.distinct_families.cohen_dz, ...
                pt.n_failures.mean_diff, pt.n_failures.p_one_sided, pt.n_failures.p_two_sided, pt.n_failures.cohen_dz, ...
                pt.depth_improvement.mean_diff, pt.depth_improvement.p_one_sided);
        end

        results.aggregate = agg;
        results.paired_tests = pairedTests;
        results.seed_summaries = allSeedSummaries;
        results.unique_fail_total = uniqueFailTotal;
        results.unique_caught_total = uniqueCaughtTotal;
        results.unique_sg_catch_rate = sgCatchRateUnique;
        results.status = 'completed';

        writetable(struct2table(allRuns), fullfile(outDir, 'trackc_v2_runs.csv'));
        writetable(struct2table(allSeedSummaries), fullfile(outDir, 'trackc_v2_seed_summary.csv'));
        generate_trackc_v2_figure(outDir, agg, allSeedSummaries, methodNames);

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
    write_json(fullfile(outDir, 'trackc_v2_stats.json'), results);
    fprintf('\n=== Track C v2 Finished (%s) in %.1f s ===\n', results.status, results.total_elapsed_s);
    diary('off');
end

function cands = sample_pool24_stratified(hyps, layoutIds, perLayout)
    cands = struct([]);
    for li = 1:numel(layoutIds)
        lid = layoutIds{li};
        idx = [];
        for i = 1:numel(hyps)
            if strcmp(hyps(i).layout, lid)
                idx(end+1) = i; %#ok<AGROW>
            end
        end
        perm = idx(randperm(numel(idx), min(perLayout, numel(idx))));
        for k = 1:numel(perm)
            h = hyps(perm(k));
            c = struct('layout', h.layout, 'mass_mode', h.mass_mode, 'mu_scale', double(h.mu_scale), ...
                'angle_deg', double(h.angle_deg), 'wave_type', h.wave_type, ...
                'a_frac', double(h.a_frac), 'source', h.id);
            cands = [cands, c]; %#ok<AGROW>
        end
    end
end

function isDup = is_near_dup_candidate(cand, histLog)
    % Shared tabu deduplication filter (tighter than evaluation near-dup thresholds 5 deg / 0.02 / 0.02)
    isDup = false;
    for j = 1:numel(histLog)
        h = histLog(j);
        if strcmp(cand.layout, h.layout) && strcmp(cand.mass_mode, h.mass_mode) && ...
           strcmp(cand.wave_type, h.wave_type) && ...
           abs(cand.mu_scale - h.mu_scale) < 0.025 && ...
           abs(cand.a_frac - h.a_frac) < 0.025 && ...
           abs(mod(cand.angle_deg - h.angle_deg + 180.0, 360.0) - 180.0) < 6.0
            isDup = true;
            return;
        end
    end
end

function cand = propose_adaptive_dedup(histLog, layoutIds, massKeys, waveNames)
    % Adaptive elite exploitation wrapped in shared tabu deduplication filter
    sevs = [histLog.severity];
    [~, order] = sort(sevs, 'descend');
    topK = min(4, numel(order));
    for attempt = 1:40
        scale = 1.0 + 0.12 * (attempt - 1);
        pick = histLog(order(randi(topK)));
        cand = struct('layout', pick.layout, 'mass_mode', pick.mass_mode, ...
            'mu_scale', pick.mu_scale, 'angle_deg', pick.angle_deg, ...
            'wave_type', pick.wave_type, 'a_frac', pick.a_frac, 'source', 'adaptive_mut');
        if rand() < min(0.65, 0.20 + 0.015 * attempt)
            cand.layout = layoutIds{randi(4)};
            cand.mass_mode = massKeys{randi(4)};
        end
        cand.angle_deg = mod(cand.angle_deg + (25.0 * scale) * randn(), 360.0);
        cand.mu_scale = min(1.00, max(0.80, cand.mu_scale - 0.03 + (0.04 * scale) * randn()));
        if pick.failed
            cand.a_frac = min(0.98, max(0.65, pick.a_frac - 0.04 - 0.05 * rand()));
        else
            cand.a_frac = min(0.98, max(0.65, pick.a_frac + 0.04 + 0.05 * rand()));
        end
        if rand() < min(0.50, 0.15 + 0.01 * attempt)
            cand.wave_type = waveNames{randi(3)};
        end
        if ~is_near_dup_candidate(cand, histLog)
            return;
        end
    end
    % Novel stratified fallback
    cand = random_novel_candidate(histLog, layoutIds, massKeys, waveNames, 'adaptive_fallback');
end

function cand = propose_genai_dedup(histLog, layoutIds, massKeys, waveNames, refineIdx)
    % Local refinement inside GenAI hypothesis families wrapped in identical shared tabu filter
    failedIdx = find([histLog.failed]);
    for attempt = 1:40
        expand = 1.0 + 0.18 * (attempt - 1);
        if ~isempty(failedIdx) && mod(refineIdx, 2) == 1 && attempt <= 20
            % Pick among the deepest failing hypotheses (diversify index on retries)
            fLogs = histLog(failedIdx);
            [~, ordDeep] = sort([fLogs.a_frac], 'ascend');
            pickIdx = ordDeep(mod(attempt - 1, min(numel(ordDeep), 4)) + 1);
            base = fLogs(pickIdx);
            cand = struct('layout', base.layout, 'mass_mode', base.mass_mode, ...
                'mu_scale', min(1.00, max(0.80, 0.80 + 0.03 * mod(attempt - 1, 5) * rand())), ...
                'angle_deg', mod(base.angle_deg + (7.0 * expand) * randn(), 360.0), ...
                'wave_type', base.wave_type, ...
                'a_frac', min(0.98, max(0.65, base.a_frac - 0.035 - 0.035 * rand() + 0.02 * (attempt > 6) * randn())), ...
                'source', sprintf('genai_refine_deep_%d', refineIdx));
            if attempt > 10
                cand.wave_type = waveNames{randi(3)};
            end
        else
            % Prioritize layouts with fewest discovered distinct failure modes
            modeCounts = zeros(1, numel(layoutIds));
            for li = 1:numel(layoutIds)
                subL = histLog(strcmp({histLog.layout}, layoutIds{li}) & [histLog.failed]);
                if isempty(subL)
                    modeCounts(li) = 0;
                else
                    modeCounts(li) = numel(unique({subL.mode}));
                end
            end
            [~, lOrd] = sort(modeCounts, 'ascend');
            bestL = layoutIds{lOrd(mod(refineIdx + attempt - 2, numel(layoutIds)) + 1)};
            sub = histLog(strcmp({histLog.layout}, bestL));
            [~, sOrd] = sort([sub.severity], 'descend');
            base = sub(sOrd(mod(attempt - 1, numel(sOrd)) + 1));

            % If already found one mode on this layout, explore complementary wave/angle/mass
            if base.failed
                newAF = max(0.65, min(0.98, base.a_frac - 0.035 - 0.04 * rand()));
                angStep = 18.0 * expand;
            else
                newAF = min(0.98, max(0.65, base.a_frac + 0.04 + 0.04 * rand()));
                angStep = 14.0 * expand;
            end
            wChoice = base.wave_type;
            if attempt > 4 || rand() < 0.45
                wChoice = waveNames{randi(3)};
            end
            mChoice = base.mass_mode;
            if attempt > 8
                mChoice = massKeys{randi(4)};
            end
            cand = struct('layout', base.layout, 'mass_mode', mChoice, ...
                'mu_scale', min(1.00, max(0.80, base.mu_scale - 0.04 + 0.03 * expand * randn())), ...
                'angle_deg', mod(base.angle_deg + angStep * randn(), 360.0), ...
                'wave_type', wChoice, 'a_frac', newAF, ...
                'source', sprintf('genai_refine_cov_%d', refineIdx));
        end

        if ~is_near_dup_candidate(cand, histLog)
            return;
        end
    end
    cand = random_novel_candidate(histLog, layoutIds, massKeys, waveNames, sprintf('genai_fallback_%d', refineIdx));
end

function cand = random_novel_candidate(histLog, layoutIds, massKeys, waveNames, srcTag)
    for tries = 1:100
        cand = struct( ...
            'layout', layoutIds{randi(numel(layoutIds))}, ...
            'mass_mode', massKeys{randi(numel(massKeys))}, ...
            'mu_scale', 0.80 + 0.20 * rand(), ...
            'angle_deg', 360.0 * rand(), ...
            'wave_type', waveNames{randi(numel(waveNames))}, ...
            'a_frac', 0.65 + 0.33 * rand(), ...
            'source', srcTag);
        if ~is_near_dup_candidate(cand, histLog)
            return;
        end
    end
end

function st = exact_sign_flip_test(diffs)
    d = double(diffs(:));
    n = numel(d);
    obs = mean(d);
    sd = std(d);
    if sd > 1e-12
        dz = obs / sd;
    elseif abs(obs) > 1e-12
        dz = sign(obs) * inf;
    else
        dz = 0.0;
    end
    nPerm = 2^n;
    cntOne = 0;
    cntTwo = 0;
    for mask = 0:(nPerm - 1)
        signs = ones(n, 1);
        for b = 1:n
            if bitget(mask, b) == 1
                signs(b) = -1;
            end
        end
        mPerm = mean(d .* signs);
        if mPerm >= obs - 1e-12
            cntOne = cntOne + 1;
        end
        if abs(mPerm) >= abs(obs) - 1e-12
            cntTwo = cntTwo + 1;
        end
    end
    st = struct('diffs', d', 'mean_diff', obs, 'sd_diff', sd, 'cohen_dz', dz, ...
        'p_one_sided', cntOne / nPerm, 'p_two_sided', cntTwo / nPerm, ...
        'n_positive', sum(d > 1e-12), 'n_negative', sum(d < -1e-12), 'n_ties', sum(abs(d) <= 1e-12));
end

function cands = generate_lhs_candidates(N, layoutIds, massKeys, waveNames)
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
    anglesByLayout = {
        [0, 90, 180, 270, 45, 135];
        [0, 90, 180, 270, 45, 135];
        [180, 0, 90, 270, 135, 225];
        [0, 90, 180, 270, 45, 135];
    };
    cands = struct([]);
    for li = 1:4
        angs = anglesByLayout{li};
        for k = 1:6
            if k <= 4
                wtype = 'ramp_hold'; af = 0.95; mm = 'socp_worst';
            elseif k == 5
                wtype = 'ramp_hold'; af = 0.85; mm = 'sweep_heavy';
            else
                wtype = 'half_sine'; af = 0.95; mm = 'socp_worst';
            end
            c = struct('layout', layoutIds{li}, 'mass_mode', mm, 'mu_scale', 0.80, ...
                'angle_deg', angs(k), 'wave_type', wtype, 'a_frac', af, 'source', 'physics_rule');
            cands = [cands, c]; %#ok<AGROW>
        end
    end
end

function [rows, summary] = eval_batch(methodName, seedVal, cands, byId, layoutIds, m4Nom, certRobust, baseCfg, modelCache, infoCache, startIdx)
    if nargin < 11, startIdx = 1; end
    rows = struct([]);
    for i = 1:numel(cands)
        c = cands(i);
        evalIdx = startIdx + i - 1;
        li = find(strcmp(layoutIds, c.layout), 1);
        L = byId(c.layout);
        mp = L.mass_points.(c.mass_mode);

        isValid = ~isempty(li) && (c.mu_scale >= 0.799 && c.mu_scale <= 1.001) && ...
                  (c.a_frac >= 0.649 && c.a_frac <= 0.981);
        aPeak_g = c.a_frac * m4Nom(li);
        muEff = c.mu_scale * L.mu;

        if ~isValid
            row = struct('seed', seedVal, 'method', methodName, 'eval_idx', evalIdx, 'source', c.source, ...
                'layout', c.layout, 'mass_mode', c.mass_mode, 'mu_scale', c.mu_scale, ...
                'angle_deg', c.angle_deg, 'wave_type', c.wave_type, 'a_frac', c.a_frac, ...
                'a_peak_g', aPeak_g, 'max_tilt_deg', 0, 'max_slip_mm', 0, 'final_slip_mm', 0, ...
                'mode', 'invalid', 'failed', false, 'severity', 0, 'valid', false, ...
                'sg_caught', false, 'family_key', 'none');
            rows = [rows, row]; %#ok<AGROW>
            continue;
        end

        cacheKey = sprintf('%s__%s', c.layout, c.mass_mode);
        if ~isKey(modelCache, cacheKey)
            mdl = sprintf('sg_tc2_%s_%s', c.layout, c.mass_mode);
            spec = layout_to_spec(L, c.mass_mode);
            info = build_simscape_stack(mdl, spec, baseCfg);
            modelCache(cacheKey) = mdl;
            infoCache(cacheKey) = info;
        else
            mdl = modelCache(cacheKey);
            info = infoCache(cacheKey);
        end

        for ci = 1:info.n_contacts
            bCF = sprintf('%s/CF_%d', mdl, ci);
            set_param(bCF, 'CoefficientOfStaticFriction', sprintf('%.12g', muEff), ...
                           'CoefficientOfDynamicFriction', sprintf('%.12g', muEff));
        end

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

        row = struct('seed', seedVal, 'method', methodName, 'eval_idx', evalIdx, 'source', c.source, ...
            'layout', c.layout, 'mass_mode', c.mass_mode, 'mu_scale', c.mu_scale, ...
            'angle_deg', c.angle_deg, 'wave_type', c.wave_type, 'a_frac', c.a_frac, ...
            'a_peak_g', aPeak_g, 'max_tilt_deg', simRes.max_tilt_deg, ...
            'max_slip_mm', simRes.max_slip_mm, 'final_slip_mm', simRes.final_slip_mm, ...
            'mode', mode, 'failed', failed, 'severity', sev, 'valid', true, ...
            'sg_caught', sgCaught, 'family_key', famKey);
        rows = [rows, row]; %#ok<AGROW>
    end
    summary = summarize_method(methodName, seedVal, rows);
end

function s = summarize_method(methodName, seedVal, rows)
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
    nTot = max(1, numel(rows));
    s = struct('seed', seedVal, 'method', methodName, 'budget', numel(rows), ...
        'n_failures', numel(fails), 'fail_rate', numel(fails) / nTot, ...
        'n_distinct_families', numel(fams), 'min_fail_a_frac', minAF, ...
        'n_sg_caught', nCaught, 'n_duplicates', nDup, 'dup_rate', nDup / nTot, ...
        'n_invalid', sum(~[rows.valid]));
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

function generate_trackc_v2_figure(outDir, agg, seedSums, methodNames)
    fig = figure('Visible', 'off', 'Position', [100 100 1320 460], 'Color', 'w', 'Renderer', 'painters');
    x = 1:numel(methodNames);
    xLbls = strrep(methodNames, '_', ' ');

    % Panel 1: Distinct Failure Families (/8) with per-seed dots + mean+-SD
    subplot(1, 3, 1); hold on;
    b1 = bar(x, [agg.families_mean], 0.55, 'FaceColor', [0.22 0.52 0.78], 'FaceAlpha', 0.85); %#ok<NASGU>
    errorbar(x, [agg.families_mean], [agg.families_sd], 'k.', 'LineWidth', 1.4, 'CapSize', 8);
    for m = 1:numel(methodNames)
        sub = seedSums(strcmp({seedSums.method}, methodNames{m}));
        y = [sub.n_distinct_families];
        jit = linspace(-0.14, 0.14, numel(y));
        plot(m + jit, y, 'ko', 'MarkerFaceColor', [0.95 0.75 0.2], 'MarkerSize', 5);
    end
    xticks(x); xticklabels(xLbls); xtickangle(15);
    ylim([0 8.5]); ylabel('Distinct (Layout, Mode) Families (/8)');
    title('Distinct Failure Families (5 Seeds, B=24)');
    grid on;

    % Panel 2: Total False-Safe Failures (/24) with per-seed dots + mean+-SD
    subplot(1, 3, 2); hold on;
    bar(x, [agg.failures_mean], 0.55, 'FaceColor', [0.30 0.68 0.50], 'FaceAlpha', 0.85);
    errorbar(x, [agg.failures_mean], [agg.failures_sd], 'k.', 'LineWidth', 1.4, 'CapSize', 8);
    for m = 1:numel(methodNames)
        sub = seedSums(strcmp({seedSums.method}, methodNames{m}));
        y = [sub.n_failures];
        jit = linspace(-0.14, 0.14, numel(y));
        plot(m + jit, y, 'ko', 'MarkerFaceColor', [0.95 0.75 0.2], 'MarkerSize', 5);
    end
    xticks(x); xticklabels(xLbls); xtickangle(15);
    ylim([0 24]); ylabel('False-Safe 3D Failures (/24)');
    title('Total 3D Failures Discovered (5 Seeds)');
    grid on;

    % Panel 3: Deepest False-Safe Ratio min(a/M4) + Max Near-Dup Rate Annotation
    subplot(1, 3, 3); hold on;
    means = [agg.min_a_frac_mean];
    sds = [agg.min_a_frac_sd];
    meansPlot = means; meansPlot(isnan(meansPlot)) = 1.0;
    sdsPlot = sds; sdsPlot(isnan(sdsPlot)) = 0.0;
    bar(x, meansPlot, 0.55, 'FaceColor', [0.85 0.36 0.26], 'FaceAlpha', 0.85);
    errorbar(x, meansPlot, sdsPlot, 'k.', 'LineWidth', 1.4, 'CapSize', 8);
    yline(1.0, 'k--', 'Nominal 4-Axis Threshold');
    for m = 1:numel(methodNames)
        text(m, 0.625, sprintf('dup<=%.0f%%', 100 * agg(m).dup_rate_max), ...
            'HorizontalAlignment', 'center', 'FontSize', 8, 'FontWeight', 'bold', 'Color', [0.15 0.15 0.15]);
    end
    xticks(x); xticklabels(xLbls); xtickangle(15);
    ylim([0.60 1.06]); ylabel('Deepest Failure min(a / M4) (Lower = Harder)');
    title('Deepest Breach & Tabu Dedup Hygiene');
    grid on;

    print(fig, fullfile(outDir, 'fig_trackc_v2_5seeds.png'), '-dpng', '-r200', '-painters');
    close(fig);
end

function write_json(path, s)
    fid = fopen(path, 'w');
    fwrite(fid, jsonencode(s, 'PrettyPrint', true), 'char');
    fclose(fid);
end
