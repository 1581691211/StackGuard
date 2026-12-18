function out = run_trackc_and_figs()
%RUN_TRACKC_AND_FIGS Run Track C (equal-budget 3D stress benchmark) + Track B figures via print -dpng.
    addpath(pwd);
    t0 = tic;
    out = struct();
    fprintf('=== PART 1: Track B (regenerate clean PNG figures via print -dpng) ===\n');
    out.trackb = run_trackb_ur10e('simscape_fixtures.json', 'trackb_results');
    fprintf('\n=== PART 2: Track C (Equal-Budget 3D Simscape Failure Discovery) ===\n');
    out.trackc = run_trackc_stress3d('simscape_fixtures.json', 'genai_3d_hypotheses.json', 'trackc_results');

    zipPath = fullfile(pwd, 'trackc_and_figs_outputs.zip');
    if exist(zipPath, 'file'), delete(zipPath); end
    zip(zipPath, {'trackc_results', 'trackb_results/fig_trackb_ur10e_pallet.png', 'trackb_results/fig_hero_diag_replan.png'});
    fprintf('\nALL DONE in %.1f s! Download -> %s\n', toc(t0), zipPath);
end
