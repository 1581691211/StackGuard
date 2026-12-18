function out = run_trackc_v2_and_trackb_figs()
%RUN_TRACKC_V2_AND_TRACKB_FIGS One-shot MATLAB Online runner for:
%   1. Track B native MATLAB painters figures (fig_hero_diag_replan.png & fig_trackb_ur10e_pallet.png)
%   2. Track C v2 5-seed deduplicated 3D Simscape benchmark (384 unique sims, <10% dup, exact 2^5 stats)
%   3. Auto-bundles outputs into trackc_v2_bundle.zip in pwd.

    t0 = tic;
    out = struct();

    fprintf('=== [Part 1/2] Regenerating Track B Native MATLAB Figures (Painters Renderer) ===\n');
    out.trackb = run_trackb_ur10e('simscape_fixtures.json', 'trackb_results_v2');

    fprintf('\n=== [Part 2/2] Running Track C v2 (5 Seeds, Shared Tabu Dedup < 10%%) ===\n');
    out.trackc_v2 = run_trackc_stress3d_v2('simscape_fixtures.json', 'genai_3d_hypotheses_pool24.json', 'trackc_v2_results');

    zipPath = fullfile(pwd, 'trackc_v2_bundle.zip');
    if exist(zipPath, 'file'), delete(zipPath); end
    zip(zipPath, {'trackb_results_v2', 'trackc_v2_results'});
    fprintf('\n=== ALL DONE in %.1f s | Bundled -> %s ===\n', toc(t0), zipPath);
end
