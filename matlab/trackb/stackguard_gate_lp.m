function out = stackguard_gate_lp(boxes, masses, mu, angles_deg, sides, outer, jointOpts)
%STACKGUARD_GATE_LP Native MATLAB (Optimization Toolbox) 3D contact equilibrium certificate gate.
%   Exact port of contact3d.py using linprog with inner/outer polyhedral friction cone
%   and omnidirectional sampling lower bound M * cos(Delta/2).
%
%   Optional 7th argument `jointOpts` (default disabled / omitted) activates the
%   V1.1 joint mass-friction uncertainty certificate (reduction to (mu_min, mass
%   box vertices) from experiments/v11_joint_uncertainty/README.md) without
%   altering default nominal behavior.
%
%   boxes      : N x 2 x 3 double ([lo; hi] in meters)
%   masses     : 1 x N double (kg)
%   mu         : scalar friction coefficient
%   angles_deg : vector of azimuth angles (default 0:45:315)
%   sides      : friction cone polygon sides (default 16)
%   outer      : logical (default false = certified inner cone)
%   jointOpts  : optional struct for opt-in V1.1 joint uncertainty mode:
%                  .enabled        logical (default false unless mu_min/mu_scale/
%                                  mass_intervals/mass_rel_bound is supplied)
%                  .mu_min         scalar lower friction bound (overrides mu_scale)
%                  .mu_scale       scalar factor applied to mu (e.g. 0.8)
%                  .mass_intervals N x 2 double [lo, hi] per box (kg)
%                  .mass_rel_bound scalar relative +/- bound (e.g. 0.20)
%                  .max_corners    safety cap on enumerated vertices (default 1024)

    if nargin < 4 || isempty(angles_deg), angles_deg = 0:45:315; end
    if nargin < 5 || isempty(sides), sides = 16; end
    if nargin < 6 || isempty(outer), outer = false; end
    if nargin < 7, jointOpts = []; end

    t0 = tic;
    m = double(masses(:));
    n = numel(m);

    useJoint = is_joint_enabled(jointOpts);
    if ~useJoint
        [Wall, patches] = assemble_wrench_matrix(boxes, mu, sides, outer);
        out = solve_single_lp(Wall, patches, m, angles_deg, t0);
        return;
    end

    % Resolve V1.1 joint uncertainty parameters (mu_min, mass_intervals)
    if isfield(jointOpts, 'mu_min') && ~isempty(jointOpts.mu_min)
        muMin = double(jointOpts.mu_min);
    elseif isfield(jointOpts, 'mu_scale') && ~isempty(jointOpts.mu_scale)
        muMin = double(mu) * double(jointOpts.mu_scale);
    else
        muMin = double(mu);
    end
    if muMin < 0
        error('stackguard_gate_lp:InvalidMu', 'mu_min must be non-negative.');
    end

    if isfield(jointOpts, 'mass_intervals') && ~isempty(jointOpts.mass_intervals)
        intervals = double(jointOpts.mass_intervals);
        if size(intervals, 1) ~= n || size(intervals, 2) ~= 2
            error('stackguard_gate_lp:InvalidMassIntervals', ...
                'mass_intervals must be an %d x 2 matrix.', n);
        end
    elseif isfield(jointOpts, 'mass_rel_bound') && ~isempty(jointOpts.mass_rel_bound)
        r = double(jointOpts.mass_rel_bound);
        if r < 0 || r >= 1
            error('stackguard_gate_lp:InvalidMassRelBound', ...
                'mass_rel_bound must satisfy 0 <= r < 1.');
        end
        intervals = [m * (1.0 - r), m * (1.0 + r)];
    else
        intervals = [m, m];
    end

    maxCorners = 1024;
    if isfield(jointOpts, 'max_corners') && ~isempty(jointOpts.max_corners)
        maxCorners = double(jointOpts.max_corners);
    end
    corners = enumerate_mass_corners(intervals, maxCorners);
    nCorners = size(corners, 1);

    % Wrench matrix depends only on geometry and mu_min; build once for all corners.
    [Wall, patches] = assemble_wrench_matrix(boxes, muMin, sides, outer);
    nA = numel(angles_deg);
    if isempty(Wall)
        out = make_infeasible_output(angles_deg, patches, t0);
        out.joint_uncertainty = struct( ...
            'enabled', true, 'mu_nominal', double(mu), 'mu_min', muMin, ...
            'n_corners', nCorners, 'rest_counterexample_masses', corners(1, :), ...
            'worst_corner_masses', corners(1, :), 'cert_cos_lower_g', 0.0, ...
            'cert_hull_lower_g', 0.0, 'common_polygon_lower_g', 0.0, ...
            'outer_cone', logical(outer));
        return;
    end

    allRadial = zeros(nCorners, nA);
    cornerCosLower = zeros(nCorners, 1);
    cornerHullLower = zeros(nCorners, 1);
    maxGap = compute_max_angular_gap(angles_deg);

    for v = 1:nCorners
        mv = corners(v, :)';
        resV = solve_single_lp(Wall, patches, mv, angles_deg, t0);
        if ~resV.feasible_rest
            out = make_infeasible_output(angles_deg, patches, t0);
            out.joint_uncertainty = struct( ...
                'enabled', true, 'mu_nominal', double(mu), 'mu_min', muMin, ...
                'n_corners', nCorners, 'rest_counterexample_masses', mv', ...
                'worst_corner_masses', mv', 'cert_cos_lower_g', 0.0, ...
                'cert_hull_lower_g', 0.0, 'common_polygon_lower_g', 0.0, ...
                'outer_cone', logical(outer));
            return;
        end
        allRadial(v, :) = resV.radial_g;
        cornerCosLower(v) = resV.cert_lower_g;
        cornerHullLower(v) = compute_hull_radius(resV.radial_g, angles_deg);
    end

    radialWorst = min(allRadial, [], 1);
    [minR, idxMin] = min(radialWorst);
    jointCosLower = min(cornerCosLower);
    [jointHullLower, worstIdx] = min(cornerHullLower);
    commonPolyLower = compute_hull_radius(radialWorst, angles_deg);
    axis4Min = extract_axis4_min(radialWorst, angles_deg);

    % For inner-cone certification, every corner's convex hull contains the
    % disk of radius jointHullLower; by V1.1 convex interpolation, the entire
    % mass box at mu_min (and hence all mu >= mu_min) inherits this disk.
    out = struct( ...
        'feasible_rest', true, ...
        'angles_deg', angles_deg, ...
        'radial_g', radialWorst, ...
        'min_sampled_g', minR, ...
        'max_gap_deg', maxGap, ...
        'cert_lower_g', jointHullLower, ...
        'axis4_min_g', axis4Min, ...
        'weakest_angle_deg', angles_deg(idxMin), ...
        'patches', patches, ...
        'elapsed_s', toc(t0), ...
        'joint_uncertainty', struct( ...
            'enabled', true, ...
            'mu_nominal', double(mu), ...
            'mu_min', muMin, ...
            'n_corners', nCorners, ...
            'rest_counterexample_masses', [], ...
            'worst_corner_masses', corners(worstIdx, :), ...
            'cert_cos_lower_g', jointCosLower, ...
            'cert_hull_lower_g', jointHullLower, ...
            'common_polygon_lower_g', commonPolyLower, ...
            'outer_cone', logical(outer)));
end

function tf = is_joint_enabled(jointOpts)
    tf = false;
    if isempty(jointOpts) || ~isstruct(jointOpts)
        return;
    end
    if isfield(jointOpts, 'enabled')
        tf = logical(jointOpts.enabled);
        return;
    end
    tf = isfield(jointOpts, 'mu_min') || isfield(jointOpts, 'mu_scale') || ...
         isfield(jointOpts, 'mass_intervals') || isfield(jointOpts, 'mass_rel_bound');
end

function [Wall, patches] = assemble_wrench_matrix(boxes, mu, sides, outer)
    n = size(boxes, 1);
    low = reshape(double(boxes(:, 1, :)), n, 3);
    high = reshape(double(boxes(:, 2, :)), n, 3);
    centre = 0.5 * (low + high);

    phi = 2 * pi * ((0:sides-1) + 0.5 * double(outer)) / sides;
    if outer
        rad = mu / cos(pi / sides);
    else
        rad = mu;
    end
    rays = [rad * cos(phi); rad * sin(phi); ones(1, sides)]; % 3 x sides

    patches = struct('upper', {}, 'lower', {}, 'x0', {}, 'y0', {}, 'x1', {}, 'y1', {}, ...
        'z', {}, 'dx', {}, 'dy', {}, 'corners', {});
    Wblocks = {};
    for i = 1:n
        for j = 0:n  % 0 = pallet, 1..n = supporting box
            if i == j, continue; end
            if j == 0
                lo = low(i, :);
                hi = high(i, :);
                zRef = 0.0;
            else
                lo = max(low(i, :), low(j, :));
                hi = min(high(i, :), high(j, :));
                if all(hi - lo > 1e-9)
                    error('stackguard_gate_lp:Overlap', 'Boxes %d and %d overlap', i, j);
                end
                zRef = high(j, 3);
            end
            if abs(low(i, 3) - zRef) > 1e-8, continue; end
            if min(hi(1:2) - lo(1:2)) <= 1e-8, continue; end

            x0 = lo(1); y0 = lo(2); x1 = hi(1); y1 = hi(2); z = low(i, 3);
            corners = [x0 y0 z; x1 y0 z; x1 y1 z; x0 y1 z];
            patches(end+1) = struct('upper', i - 1, 'lower', j - 1, ...
                'x0', x0, 'y0', y0, 'x1', x1, 'y1', y1, 'z', z, ...
                'dx', x1 - x0, 'dy', y1 - y0, 'corners', corners); %#ok<AGROW>

            for c = 1:4
                pt = corners(c, :)';
                W = zeros(6 * n, sides);
                % Upper box i (+1)
                rIdx = 6*(i - 1) + (1:6);
                W(rIdx(1:3), :) = rays;
                relI = repmat(pt - centre(i, :)', 1, sides);
                W(rIdx(4:6), :) = cross(relI, rays, 1);
                % Lower box j (-1) if j >= 1
                if j >= 1
                    rIdxJ = 6*(j - 1) + (1:6);
                    W(rIdxJ(1:3), :) = -rays;
                    relJ = repmat(pt - centre(j, :)', 1, sides);
                    W(rIdxJ(4:6), :) = -cross(relJ, rays, 1);
                end
                Wblocks{end+1} = W; %#ok<AGROW>
            end
        end
    end

    if isempty(Wblocks)
        Wall = [];
    else
        Wall = cell2mat(Wblocks);
    end
end

function out = solve_single_lp(Wall, patches, m, angles_deg, t0)
    if isempty(Wall)
        out = make_infeasible_output(angles_deg, patches, t0);
        return;
    end

    n = numel(m);
    nVar = size(Wall, 2);
    bEq = zeros(6 * n, 1);
    for i = 1:n
        bEq(6*(i - 1) + 3) = m(i);
    end

    opts = optimoptions('linprog', 'Algorithm', 'dual-simplex', 'Display', 'off', ...
        'ConstraintTolerance', 1e-9, 'OptimalityTolerance', 1e-9);

    % 1. Rest equilibrium feasibility check (a = 0)
    [~, ~, efRest] = linprog(zeros(nVar, 1), [], [], Wall, bEq, zeros(nVar, 1), [], opts);
    if efRest ~= 1
        out = make_infeasible_output(angles_deg, patches, t0);
        return;
    end

    % 2. Directional peak capacity LP for each azimuth angle
    nA = numel(angles_deg);
    radial = zeros(1, nA);
    fObj = [zeros(nVar, 1); -1.0];
    lb = zeros(nVar + 1, 1);

    for k = 1:nA
        th = deg2rad(angles_deg(k));
        aCol = zeros(6 * n, 1);
        for i = 1:n
            aCol(6*(i - 1) + 1) = -m(i) * cos(th);
            aCol(6*(i - 1) + 2) = -m(i) * sin(th);
        end
        [xSol, ~, ef] = linprog(fObj, [], [], [Wall, aCol], bEq, lb, [], opts);
        if ef == 1
            radial(k) = max(0.0, xSol(end));
        else
            radial(k) = 0.0;
        end
    end

    maxGap = compute_max_angular_gap(angles_deg);
    [minR, idxMin] = min(radial);
    certLower = minR * cosd(maxGap / 2.0);
    axis4Min = extract_axis4_min(radial, angles_deg);

    out = struct( ...
        'feasible_rest', true, ...
        'angles_deg', angles_deg, ...
        'radial_g', radial, ...
        'min_sampled_g', minR, ...
        'max_gap_deg', maxGap, ...
        'cert_lower_g', certLower, ...
        'axis4_min_g', axis4Min, ...
        'weakest_angle_deg', angles_deg(idxMin), ...
        'patches', patches, ...
        'elapsed_s', toc(t0));
end

function out = make_infeasible_output(angles_deg, patches, t0)
    out = struct('feasible_rest', false, 'radial_g', zeros(size(angles_deg)), ...
        'min_sampled_g', 0, 'cert_lower_g', 0, 'axis4_min_g', 0, ...
        'weakest_angle_deg', NaN, 'patches', patches, 'elapsed_s', toc(t0));
end

function maxGap = compute_max_angular_gap(angles_deg)
    sortedAng = sort(mod(angles_deg(:), 360.0));
    if numel(sortedAng) >= 2
        gaps = [diff(sortedAng); 360.0 - sortedAng(end) + sortedAng(1)];
        maxGap = max(gaps);
    else
        maxGap = 360.0;
    end
end

function axis4Min = extract_axis4_min(radial, angles_deg)
    axis4Vals = [];
    for a4 = [0, 90, 180, 270]
        idx4 = find(abs(mod(angles_deg, 360) - a4) < 1e-6, 1);
        if ~isempty(idx4), axis4Vals(end+1) = radial(idx4); end %#ok<AGROW>
    end
    if numel(axis4Vals) == 4
        axis4Min = min(axis4Vals);
    else
        axis4Min = NaN;
    end
end

function corners = enumerate_mass_corners(intervals, maxCorners)
    n = size(intervals, 1);
    optsCell = cell(1, n);
    total = 1;
    for i = 1:n
        lo = intervals(i, 1);
        hi = intervals(i, 2);
        if lo <= 0 || hi < lo
            error('stackguard_gate_lp:InvalidMassInterval', ...
                'Mass interval for box %d must satisfy 0 < lo <= hi.', i);
        end
        if abs(hi - lo) <= 1e-15
            optsCell{i} = lo;
        else
            optsCell{i} = [lo, hi];
        end
        total = total * numel(optsCell{i});
        if total > maxCorners
            error('stackguard_gate_lp:TooManyCorners', ...
                'Joint uncertainty corner count exceeds max_corners (%d).', maxCorners);
        end
    end
    corners = zeros(total, n);
    repEach = total;
    for i = 1:n
        vals = optsCell{i};
        nv = numel(vals);
        repEach = repEach / nv;
        col = repmat(repelem(vals(:), repEach), total / (nv * repEach), 1);
        corners(:, i) = col;
    end
end

function rho = compute_hull_radius(radial, angles_deg)
    % Exact inradius around the origin of conv({r_k * (cos th_k, sin th_k)} U {0}),
    % matching experiments/v11_joint_uncertainty/audit_joint_bounds.py::hull_radius.
    r = radial(:);
    th = deg2rad(angles_deg(:));
    pts = [r .* cos(th), r .* sin(th); 0.0, 0.0];
    if size(pts, 1) < 3 || rank(pts, 1e-10) < 2
        rho = 0.0;
        return;
    end
    K = convhull(pts(:, 1), pts(:, 2));
    x1 = pts(K(1:end-1), 1); y1 = pts(K(1:end-1), 2);
    x2 = pts(K(2:end), 1);   y2 = pts(K(2:end), 2);
    crossZ = x1 .* y2 - y1 .* x2;
    if sum(crossZ) < 0
        K = flipud(K);
        x1 = pts(K(1:end-1), 1); y1 = pts(K(1:end-1), 2);
        x2 = pts(K(2:end), 1);   y2 = pts(K(2:end), 2);
        crossZ = x1 .* y2 - y1 .* x2;
    end
    edgeLen = hypot(x2 - x1, y2 - y1);
    keep = edgeLen > 1e-12;
    if ~any(keep)
        rho = 0.0;
        return;
    end
    dists = crossZ(keep) ./ edgeLen(keep);
    rho = max(0.0, min(dists));
end
