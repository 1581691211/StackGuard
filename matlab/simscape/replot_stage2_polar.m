function replot_stage2_polar(jsonPath, outPng)
    s2 = jsondecode(fileread(jsonPath));
    pDiag = s2.partB_polar.diag_band;
    pB1 = s2.partB_polar.bridge_1;
    fig = figure('Visible', 'off', 'Position', [100 100 1200 540], 'Color', 'w');
    thF = linspace(0, 2*pi, 181);

    pax1 = polaraxes(fig, 'Position', [0.05 0.18 0.41 0.72]);
    th = deg2rad([pDiag.ramp_angles_deg(:)', pDiag.ramp_angles_deg(1)]);
    polarplot(pax1, thF, pDiag.axis4_min_g * ones(size(thF)), 'r--', 'LineWidth', 1.6); hold(pax1, 'on');
    polarplot(pax1, thF, pDiag.disk_lower_g * ones(size(thF)), 'b:', 'LineWidth', 1.8);
    polarplot(pax1, th, [pDiag.socp_ramp_g(:)', pDiag.socp_ramp_g(1)], 'b-', 'LineWidth', 2.0);
    polarplot(pax1, th, [pDiag.sim_ramp_g(:)', pDiag.sim_ramp_g(1)], 'go-', 'LineWidth', 1.6, 'MarkerFaceColor', 'g', 'MarkerSize', 5);
    thP = deg2rad([pDiag.pulse_angles_deg(:)', pDiag.pulse_angles_deg(1)]);
    polarplot(pax1, thP, [pDiag.sim_pulse_g(:)', pDiag.sim_pulse_g(1)], '^--', 'Color', [0.9 0.45 0.05], 'LineWidth', 1.4, 'MarkerFaceColor', [0.9 0.45 0.05], 'MarkerSize', 6);
    title(pax1, 'diag\_band (16-dir): 4-Axis Overestimate vs 3D Simscape', 'FontSize', 11);
    legend(pax1, {'4-Axis Score (0.263 g)', 'SOCP Certified Disk (0.195 g)', 'SOCP Boundary', ...
        'Simscape 3D Ramp', 'Simscape 3D 0.2s Pulse'}, 'Location', 'southoutside', 'FontSize', 8);

    pax2 = polaraxes(fig, 'Position', [0.54 0.18 0.41 0.72]);
    th2 = deg2rad([pB1.ramp_angles_deg(:)', pB1.ramp_angles_deg(1)]);
    polarplot(pax2, thF, pB1.disk_lower_g * ones(size(thF)), 'b:', 'LineWidth', 1.8); hold(pax2, 'on');
    polarplot(pax2, th2, [pB1.socp_ramp_g(:)', pB1.socp_ramp_g(1)], 'b-', 'LineWidth', 2.0);
    polarplot(pax2, th2, [pB1.sim_ramp_g(:)', pB1.sim_ramp_g(1)], 'go-', 'LineWidth', 1.8, 'MarkerFaceColor', 'g', 'MarkerSize', 6);
    title(pax2, 'bridge\_1 (8-dir): Anisotropic Bridge SOCP vs 3D Simscape', 'FontSize', 11);
    legend(pax2, {'SOCP Certified Disk (0.652 g)', 'SOCP Boundary', 'Simscape 3D Ramp'}, ...
        'Location', 'southoutside', 'FontSize', 8);

    print(fig, outPng, '-dpng', '-r200');
    close(fig);
    fprintf('Saved polar calibration figure -> %s\n', outPng);
end
