function out = stackguard_gate_lp(boxes, masses, mu, angles_deg, sides, outer)
%STACKGUARD_GATE_LP Native MATLAB (Optimization Toolbox) 3D contact equilibrium certificate gate.
%   Exact port of contact3d.py using linprog with inner/outer polyhedral friction cone
%   and omnidirectional sampling lower bound M * cos(Delta/2).
%
%   boxes      : N x 2 x 3 double ([lo; hi] in meters)
%   masses     : 1 x N double (kg)
%   mu         : scalar friction coefficient
%   angles_deg : vector of azimuth angles (default 0:45:315)
%   sides      : friction cone polygon sides (default 16)
%   outer      : logical (default false = certified inner cone)

    if nargin < 4 || isempty(angles_deg), angles_deg = 0:45:315; end
    if nargin < 5 || isempty(sides), sides = 16; end
    if nargin < 6 || isempty(outer), outer = false; end

    t0 = tic;
    m = double(masses(:));
    n = numel(m);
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

    % Extract horizontal contact patches & assemble wrench matrix W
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
        out = struct('feasible_rest', false, 'radial_g', zeros(size(angles_deg)), ...
            'min_sampled_g', 0, 'cert_lower_g', 0, 'axis4_min_g', 0, ...
            'weakest_angle_deg', NaN, 'patches', patches, 'elapsed_s', toc(t0));
        return;
    end

    Wall = cell2mat(Wblocks);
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
        out = struct('feasible_rest', false, 'radial_g', zeros(size(angles_deg)), ...
            'min_sampled_g', 0, 'cert_lower_g', 0, 'axis4_min_g', 0, ...
            'weakest_angle_deg', NaN, 'patches', patches, 'elapsed_s', toc(t0));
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

    % Compute angular gap Delta and certified omnidirectional lower bound M * cos(Delta/2)
    sortedAng = sort(mod(angles_deg(:), 360.0));
    if numel(sortedAng) >= 2
        gaps = [diff(sortedAng); 360.0 - sortedAng(end) + sortedAng(1)];
        maxGap = max(gaps);
    else
        maxGap = 360.0;
    end
    [minR, idxMin] = min(radial);
    certLower = minR * cosd(maxGap / 2.0);

    % Extract 4-axis score if {0,90,180,270} present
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
