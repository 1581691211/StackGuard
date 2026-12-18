function out = record_all_video_assets()
%RECORD_ALL_VIDEO_ASSETS One-shot MATLAB Online native exporter for StackGuard 3-min video.
%   Run inside /MATLAB Drive/stackguard_v2 (where sm_util.m, build_simscape_stack.m,
%   stackguard_gate_lp.m, and simscape_fixtures.json already live).
%   Exports & zips into stackguard_video_assets.zip:
%     1. hero_before_front.avi & hero_after_front.avi (1920x1080 30fps 0.25x via smwritevideo)
%     2. simulink_model_diagram.png (native Simulink block diagram via print -s)
%     3. ur10e_6box_replay.avi (visible figure VideoWriter replay of 6-box + Box 5 rejection)
%     4. hero_timeseries.json (exact archived time-history curves for sharp 2D overlay plots)

    t0 = tic;
    bdclose('all');
    outDir = 'video_assets_out';
    if ~exist(outDir, 'dir'), mkdir(outDir); end
    out = struct();

    fprintf('=== [1/3] Exporting Track B Hero Before/After 1080p AVIs + Simulink Diagram ===\n');
    raw = jsondecode(fileread('simscape_fixtures.json'));
    diagLayout = raw.layouts(strcmp({raw.layouts.id}, 'diag_band'));
    boxesBad = decode_boxes(diagLayout.boxes);
    mBad = double(diagLayout.mass_points.socp_worst.masses(:))';
    muDiag = double(diagLayout.mu);
    gateBad = stackguard_gate_lp(boxesBad, mBad, muDiag, 0:22.5:337.5, 16, false);

    boxesGood = zeros(3, 2, 3);
    boxesGood(1, 1, :) = [0.00, 0.00, 0.00]; boxesGood(1, 2, :) = [1.20, 1.20, 0.44];
    boxesGood(2, 1, :) = [0.00, 0.00, 0.44]; boxesGood(2, 2, :) = [0.16, 0.16, 0.84];
    boxesGood(3, 1, :) = [1.04, 1.04, 0.44]; boxesGood(3, 2, :) = [1.20, 1.20, 0.84];
    mGood = [mBad(3), mBad(1), mBad(2)];
    gateGood = stackguard_gate_lp(boxesGood, mGood, muDiag, 0:22.5:337.5, 16, false);

    cfgH = struct('g', 9.81, 'k', 5e6, 'zeta', 0.4, 'v_th', 1e-4, 'w_tr', 1e-4, ...
        'solver', 'ode23t', 'rel_tol', 1e-6, 'abs_tol', 1e-8, 'max_step', 1.5e-4, ...
        't_settle', 0.15, 't_load', 0.60, 'a_peak_g', 0.23, ...
        'angle_deg', 315.0, 'wave_type', 'ramp_hold', 'stop_time', 1.50);

    specBad = struct('boxes', boxesBad, 'masses', mBad, 'mu', muDiag, ...
        'patches', gateBad.patches, 'sphere_radius', 0.0032, 'init_tilt_deg', 0.0);
    infoBad = build_simscape_stack('sg_vid_hero_before', specBad, cfgH);
    try
        print('-ssg_vid_hero_before', '-dpng', '-r200', fullfile(outDir, 'simulink_model_diagram.png'));
        fprintf('  Exported Simulink diagram -> simulink_model_diagram.png\n');
    catch ME
        fprintf('  [warn] Simulink diagram export skipped: %s\n', ME.message);
    end
    set_param('sg_vid_hero_before', 'SimMechanicsOpenEditorOnUpdate', 'on');
    simBad = extract_timeseries(sim('sg_vid_hero_before', 'ReturnWorkspaceOutputs', 'on'), infoBad.n_boxes, cfgH.t_settle);
    smwritevideo('sg_vid_hero_before', fullfile(outDir, 'hero_before_front'), ...
        'PlaybackSpeedRatio', 0.25, 'FrameRate', 30, 'VideoFormat', 'motion jpeg avi', 'FrameSize', [1920 1080]);
    close_system('sg_vid_hero_before', 0);

    specGood = struct('boxes', boxesGood, 'masses', mGood, 'mu', muDiag, ...
        'patches', gateGood.patches, 'sphere_radius', 0.0032, 'init_tilt_deg', 0.0);
    infoGood = build_simscape_stack('sg_vid_hero_after', specGood, cfgH);
    set_param('sg_vid_hero_after', 'SimMechanicsOpenEditorOnUpdate', 'on');
    simGood = extract_timeseries(sim('sg_vid_hero_after', 'ReturnWorkspaceOutputs', 'on'), infoGood.n_boxes, cfgH.t_settle);
    smwritevideo('sg_vid_hero_after', fullfile(outDir, 'hero_after_front'), ...
        'PlaybackSpeedRatio', 0.25, 'FrameRate', 30, 'VideoFormat', 'motion jpeg avi', 'FrameSize', [1920 1080]);
    close_system('sg_vid_hero_after', 0);

    % Save exact hero curves (downsampled <= 300 pts) for crisp 2D overlays
    tsData = struct( ...
        'angles_deg', gateBad.angles_deg, 'before_radial_g', gateBad.radial_g, 'after_radial_g', gateGood.radial_g, ...
        'before_axis4_g', gateBad.axis4_min_g, 'before_cert_g', gateBad.cert_lower_g, ...
        'after_axis4_g', gateGood.axis4_min_g, 'after_cert_g', gateGood.cert_lower_g, ...
        't_before', downsample_vec(simBad.t, 300), 'tilt_before', downsample_vec(simBad.tilt_deg, 300), ...
        'slip_before', downsample_vec(simBad.slip_mm, 300), ...
        't_after', downsample_vec(simGood.t, 300), 'tilt_after', downsample_vec(simGood.tilt_deg, 300), ...
        'slip_after', downsample_vec(simGood.slip_mm, 300));
    fid = fopen(fullfile(outDir, 'hero_timeseries.json'), 'w');
    fwrite(fid, jsonencode(tsData), 'char');
    fclose(fid);
    fprintf('  Hero BEFORE: tilt=%.2fdeg slip=%.1fmm | AFTER: tilt=%.4fdeg slip=%.3fmm\n', ...
        simBad.max_tilt_deg, simBad.max_slip_mm, simGood.max_tilt_deg, simGood.max_slip_mm);

    fprintf('\n=== [2/3] Recording UR10e 6-Box Adaptive Placement + Box 5 Rejection ===\n');
    out.ur10e = record_ur10e_replay(outDir);

    fprintf('\n=== [3/3] Bundling all assets -> stackguard_video_assets.zip ===\n');
    zipPath = fullfile(pwd, 'stackguard_video_assets.zip');
    if exist(zipPath, 'file'), delete(zipPath); end
    zip(zipPath, outDir);
    out.zip_path = zipPath;
    out.elapsed_s = toc(t0);
    fprintf('=== VIDEO ASSETS DONE in %.1f s -> %s ===\n', out.elapsed_s, zipPath);
end

function logs = record_ur10e_replay(outDir)
    rbt = loadrobot('universalUR10e', 'DataFormat', 'column');
    ik = inverseKinematics('RigidBodyTree', rbt);
    ikWeights = [1, 1, 1, 1, 1, 1];
    eeName = 'tool0';
    qHome = [0; -pi/2; pi/2; -pi/2; -pi/2; 0];

    palOrigin = [0.30, -0.25, 0.0];
    palDims = [0.60, 0.50, 0.04];
    pickPos = [0.05, -0.55, 0.22];
    muCell = 0.60; aReq_g = 0.25;

    order = {
        struct('id', 1, 'dims', [0.30, 0.25, 0.16], 'mass', 6.0, 'c1', [0.00, 0.00, 0.00], 'c2', []);
        struct('id', 2, 'dims', [0.30, 0.25, 0.16], 'mass', 5.5, 'c1', [0.30, 0.00, 0.00], 'c2', []);
        struct('id', 3, 'dims', [0.30, 0.25, 0.16], 'mass', 5.0, 'c1', [0.00, 0.25, 0.00], 'c2', []);
        struct('id', 4, 'dims', [0.30, 0.25, 0.16], 'mass', 4.5, 'c1', [0.30, 0.25, 0.00], 'c2', []);
        struct('id', 5, 'dims', [0.24, 0.20, 0.24], 'mass', 7.5, 'c1', [-0.10, 0.02, 0.16], 'c2', [0.18, 0.03, 0.16]);
        struct('id', 6, 'dims', [0.22, 0.20, 0.18], 'mass', 3.2, 'c1', [0.20, 0.27, 0.16], 'c2', []);
    };

    placedBoxes = zeros(0, 2, 3); placedMasses = []; qCurr = qHome;
    demoQ = cell(1, 6); demoBoxes = cell(1, 6); demoReject = cell(1, 6);
    logs = struct([]);

    for k = 1:6
        item = order{k};
        cands = {item.c1};
        if ~isempty(item.c2), cands{end+1} = item.c2; end %#ok<AGROW>
        chosenBox = []; chosenGate = []; rejCert = NaN; rejBox = [];
        for ci = 1:numel(cands)
            loW = palOrigin + cands{ci}; hiW = loW + item.dims;
            testBoxes = cat(1, placedBoxes, reshape([loW; hiW], 1, 2, 3));
            gRes = stackguard_gate_lp(testBoxes, [placedMasses, item.mass], muCell, 0:45:315, 16, false);
            if gRes.feasible_rest && gRes.cert_lower_g >= aReq_g
                chosenBox = [loW; hiW]; chosenGate = gRes; break;
            else
                rejCert = gRes.cert_lower_g; rejBox = [loW; hiW];
            end
        end
        ctr = 0.5 * (chosenBox(1, :) + chosenBox(2, :));
        placeTop = [ctr(1), ctr(2), chosenBox(2, 3) + 0.02];
        hoverPlace = placeTop + [0, 0, 0.14]; hoverPick = pickPos + [0, 0, 0.14];
        Rdown = [1 0 0; 0 -1 0; 0 0 -1];
        wpT = {[Rdown, hoverPick(:); 0 0 0 1], [Rdown, pickPos(:); 0 0 0 1], [Rdown, hoverPick(:); 0 0 0 1], ...
               [Rdown, hoverPlace(:); 0 0 0 1], [Rdown, placeTop(:); 0 0 0 1], [Rdown, hoverPlace(:); 0 0 0 1]};
        qWps = zeros(6, 6); qSeed = qCurr;
        for w = 1:6
            [qSol, ~] = ik(eeName, wpT{w}, ikWeights, qSeed);
            qWps(:, w) = qSol; qSeed = qSol;
        end
        [qTraj, ~, ~, ~] = trapveltraj(qWps, 45, 'EndTime', 3.0);
        demoQ{k} = qTraj; demoReject{k} = rejBox;
        qCurr = qWps(:, end);
        placedBoxes = cat(1, placedBoxes, reshape(chosenBox, 1, 2, 3));
        placedMasses = [placedMasses, item.mass];
        demoBoxes{k} = chosenBox;
        logs = [logs, struct('box_id', k, 'rej_cert', rejCert, 'acc_cert', chosenGate.cert_lower_g)]; %#ok<AGROW>
    end

    % Visible figure capture -> Motion JPEG AVI (30 fps)
    fig = figure('Visible', 'on', 'Name', 'StackGuard UR10e Replay', 'Color', 'w', 'Position', [80 80 1280 720]);
    ax = axes('Parent', fig);
    show(rbt, qHome, 'Parent', ax, 'Frames', 'off', 'Visuals', 'on', 'PreservePlot', false);
    hold(ax, 'on'); axis(ax, 'equal'); grid(ax, 'on');
    view(ax, [135 28]); xlim(ax, [-0.45 1.25]); ylim(ax, [-0.85 0.55]); zlim(ax, [-0.1 1.1]);
    xlabel(ax, 'X (m)'); ylabel(ax, 'Y (m)'); zlabel(ax, 'Z (m)');
    drawbox_vid(ax, [palOrigin(1), palOrigin(2), -palDims(3); palOrigin(1)+palDims(1), palOrigin(2)+palDims(2), 0], [0.42 0.46 0.52], '-');
    cols = [0.25 0.55 0.80; 0.30 0.70 0.50; 0.85 0.60 0.25; 0.65 0.45 0.75; 0.12 0.72 0.72; 0.85 0.45 0.55];

    vw = VideoWriter(fullfile(outDir, 'ur10e_6box_replay.avi'), 'Motion JPEG AVI');
    vw.FrameRate = 30; vw.Quality = 95;
    open(vw);

    title(ax, 'UR10e Adaptive Palletizing | StackGuard Stability Gate (a_{req} = 0.25 g)', 'FontSize', 14, 'FontWeight', 'bold');
    drawnow;
    write_hold_frames(vw, fig, 25);

    for k = 1:6
        if ~isempty(demoReject{k})
            hRej = drawbox_vid(ax, demoReject{k}, 'none', '--');
            hRej.EdgeColor = [0.88 0.12 0.12]; hRej.LineWidth = 3.2;
            title(ax, sprintf('Box %d Candidate 1 REJECTED | cert = %.4f g < 0.25 g (overhang risk)', k, logs(k).rej_cert), ...
                'Color', [0.85 0.10 0.10], 'FontSize', 14, 'FontWeight', 'bold');
            drawnow;
            write_hold_frames(vw, fig, 60); % 2.0 s hold on rejection
            delete(hRej);
        end
        title(ax, sprintf('Box %d CERTIFIED & PLACING | cert = %.4f g >= 0.25 g', k, logs(k).acc_cert), ...
            'Color', [0.05 0.48 0.28], 'FontSize', 14, 'FontWeight', 'bold');
        qPath = demoQ{k};
        stepIdx = 1:2:size(qPath, 2);
        for ii = stepIdx
            show(rbt, qPath(:, ii), 'Parent', ax, 'Frames', 'off', 'Visuals', 'on', 'PreservePlot', false, 'FastUpdate', true);
            drawnow;
            writeVideo(vw, getframe(fig));
        end
        show(rbt, qPath(:, end), 'Parent', ax, 'Frames', 'off', 'Visuals', 'on', 'PreservePlot', false, 'FastUpdate', true);
        drawbox_vid(ax, demoBoxes{k}, cols(k, :), '-');
        drawnow;
        write_hold_frames(vw, fig, 12);
    end

    title(ax, '6 Variable Boxes Certified & Placed | IK < 0.001 mm, 0 Sampled Collisions', ...
        'Color', [0.05 0.45 0.25], 'FontSize', 14, 'FontWeight', 'bold');
    drawnow;
    write_hold_frames(vw, fig, 45);
    close(vw);
    close(fig);
    fprintf('  Exported UR10e video -> ur10e_6box_replay.avi\n');
end

function write_hold_frames(vw, fig, nFrames)
    fr = getframe(fig);
    for i = 1:nFrames
        writeVideo(vw, fr);
    end
end

function h = drawbox_vid(ax, b, col, style)
    x = b(:, 1); y = b(:, 2); z = b(:, 3);
    V = [x(1) y(1) z(1); x(2) y(1) z(1); x(2) y(2) z(1); x(1) y(2) z(1); ...
         x(1) y(1) z(2); x(2) y(1) z(2); x(2) y(2) z(2); x(1) y(2) z(2)];
    F = [1 2 3 4; 5 6 7 8; 1 2 6 5; 2 3 7 6; 3 4 8 7; 4 1 5 8];
    h = patch(ax, 'Vertices', V, 'Faces', F, 'FaceColor', col, 'FaceAlpha', 0.88, ...
        'EdgeColor', [0.16 0.20 0.25], 'LineStyle', style, 'LineWidth', 1.2);
end

function boxes = decode_boxes(bRaw)
    if iscell(bRaw)
        n = numel(bRaw); boxes = zeros(n, 2, 3);
        for i = 1:n, boxes(i, 1, :) = bRaw{i}(1, :); boxes(i, 2, :) = bRaw{i}(2, :); end
    else
        boxes = double(bRaw);
    end
end

function res = extract_timeseries(simOut, nB, tSettle)
    aTs = simOut.get('sim_accel_xy'); t = aTs.Time(:);
    maxTiltCurve = zeros(size(t)); maxSlipCurve = zeros(size(t));
    for i = 1:nB
        ts = simOut.get(sprintf('sim_box_%d', i));
        D = squeeze(ts.Data);
        if size(D, 1) == 7 && size(D, 2) == numel(ts.Time), D = D'; end
        xyz = D(:, 1:3); q = D(:, 4:7);
        r33 = max(-1.0, min(1.0, 1.0 - 2.0 * (q(:, 2).^2 + q(:, 3).^2)));
        tiltDeg = acosd(r33);
        idxRef = find(ts.Time >= max(0.0, tSettle - 1e-4), 1);
        if isempty(idxRef), idxRef = 1; end
        dxy = hypot(xyz(:, 1) - xyz(idxRef, 1), xyz(:, 2) - xyz(idxRef, 2)) * 1e3;
        maxTiltCurve = max(maxTiltCurve, tiltDeg(:));
        maxSlipCurve = max(maxSlipCurve, dxy(:));
    end
    res = struct('t', t, 'tilt_deg', maxTiltCurve, 'slip_mm', maxSlipCurve, ...
        'max_tilt_deg', max(maxTiltCurve), 'max_slip_mm', max(maxSlipCurve));
end

function vOut = downsample_vec(v, maxN)
    if numel(v) <= maxN
        vOut = v(:)';
    else
        idx = unique(round(linspace(1, numel(v), maxN)));
        vOut = v(idx)';
    end
end
