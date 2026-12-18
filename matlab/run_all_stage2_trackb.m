function out = run_all_stage2_trackb()
%RUN_ALL_STAGE2_TRACKB Run Stage 2 (Simscape 3D Calibration) then Track B (UR10e #254 Closed-Loop).

    addpath(pwd);
    t0 = tic;
    out = struct();

    fprintf('==============================================================\n');
    fprintf('  PART 1 / 2 : SIMSCAPE MULTIBODY 3D STAGE 2 CALIBRATION\n');
    fprintf('==============================================================\n');
    out.stage2 = run_simscape_stage2('simscape_fixtures.json', 'stage2_results');

    fprintf('\n==============================================================\n');
    fprintf('  PART 2 / 2 : TRACK B (#254 UR10e ADAPTIVE PALLETIZING)\n');
    fprintf('==============================================================\n');
    out.trackb = run_trackb_ur10e('simscape_fixtures.json', 'trackb_results');

    zipPath = fullfile(pwd, 'stage2_trackb_outputs.zip');
    if exist(zipPath, 'file'), delete(zipPath); end
    zip(zipPath, {'stage2_results', 'trackb_results'});
    fprintf('\nALL DONE in %.1f s! Download -> %s\n', toc(t0), zipPath);
end
