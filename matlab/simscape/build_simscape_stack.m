function info = build_simscape_stack(mdlName, spec, cfg)
%BUILD_SIMSCAPE_STACK Build a 3D multi-box Simscape Multibody model using 4-corner patch spheres.
%
%   info = build_simscape_stack(mdlName, spec, cfg)
%
%   spec fields:
%     boxes   : N x 2 x 3 (or cell/3D array) [lo; hi] in meters
%     masses  : 1 x N masses in kg
%     mu      : scalar Coulomb friction coefficient
%     patches : struct array with fields upper (0-based), lower (-1=pallet, 0-based),
%               x0, y0, x1, y1, z, dx, dy, corners (4x3)
%     sphere_radius : scalar radius in meters (default 0.003)
%     init_tilt_deg : optional scalar initial tilt about +Y around +x bottom edge (for single-box SC2b)
%
%   cfg fields:
%     k, zeta, v_th, w_tr : contact stiffness, damping ratio, friction velocity threshold, transition width
%     solver, rel_tol, abs_tol, max_step, stop_time
%     wave_type : 'none' | 'ramp' | 'ramp_hold' | 'half_sine'
%     t_settle  : settling duration before loading (s)
%     t_load    : ramp duration or pulse duration (s)
%     a_peak_g  : peak horizontal acceleration in g
%     angle_deg : pallet acceleration angle in degrees (matching contact3d.py L42)
%     g         : gravity magnitude (9.81 m/s^2)

    load_system('simulink');
    load_system('sm_lib');
    load_system('nesl_utility');

    if bdIsLoaded(mdlName)
        close_system(mdlName, 0);
    end
    new_system(mdlName);

    g = cfg.g;
    nBoxes = numel(spec.masses);
    rSph = spec.sphere_radius;
    if ~isfield(spec, 'init_tilt_deg')
        spec.init_tilt_deg = 0.0;
    end

    % --- World, Solver Configuration, Mechanism Configuration (Time-Varying Apparent Gravity) ---
    bWorld = [mdlName '/World'];
    bSolver = [mdlName '/SolverCfg'];
    bMech = [mdlName '/MechCfg'];
    add_block('sm_lib/Frames and Transforms/World Frame', bWorld);
    add_block('nesl_utility/Solver Configuration', bSolver);
    add_block('sm_lib/Utilities/Mechanism Configuration', bMech);

    pWorld = get_param(bWorld, 'PortHandles').RConn(1);
    pMechFrame = get_param(bMech, 'PortHandles').RConn(1);
    add_line(mdlName, pWorld, get_param(bSolver, 'PortHandles').RConn(1));
    add_line(mdlName, pWorld, pMechFrame);

    % --- Shared Acceleration Waveform Generator (parameterized via Constant blocks for fast bisection) ---
    bClock = [mdlName '/Clock'];
    bWave = [mdlName '/AccelWave'];
    add_block('simulink/Sources/Clock', bClock);
    add_block('simulink/User-Defined Functions/MATLAB Function', bWave);
    set_wave_script(mdlName, bWave);
    add_line(mdlName, get_param(bClock, 'PortHandles').Outport(1), get_param(bWave, 'PortHandles').Inport(1));

    if ~isfield(cfg, 'n_pulses'), cfg.n_pulses = 1; end
    if ~isfield(cfg, 'T_period'), cfg.T_period = 0.5; end
    waveId = wave_name_to_id(cfg.wave_type);
    waveConsts = {
        'Const_a_peak',   cfg.a_peak_g;
        'Const_angle',    cfg.angle_deg;
        'Const_wave_id',  waveId;
        'Const_t_settle', cfg.t_settle;
        'Const_t_load',   cfg.t_load;
        'Const_n_pulses', cfg.n_pulses;
        'Const_T_period', cfg.T_period;
        'Const_g',        g;
    };
    phW = get_param(bWave, 'PortHandles');
    for wc = 1:size(waveConsts, 1)
        bC = [mdlName '/' waveConsts{wc, 1}];
        add_block('simulink/Sources/Constant', bC);
        set_param(bC, 'Value', sprintf('%.12g', waveConsts{wc, 2}));
        add_line(mdlName, get_param(bC, 'PortHandles').Outport(1), phW.Inport(wc + 1));
    end

    % Log applied acceleration [ax; ay] in m/s^2
    bLogA = [mdlName '/LogAccel'];
    add_block('simulink/Sinks/To Workspace', bLogA);
    set_param(bLogA, 'VariableName', 'sim_accel_xy', 'SaveFormat', 'Timeseries');
    add_line(mdlName, get_param(bWave, 'PortHandles').Outport(1), get_param(bLogA, 'PortHandles').Inport(1));

    % Feed apparent gravity [-ax(t); -ay(t); -g] into Mechanism Configuration (exact D'Alembert body force)
    bNegA = [mdlName '/NegAccel'];
    add_block('simulink/Math Operations/Gain', bNegA);
    set_param(bNegA, 'Gain', '-1');
    bGravZ = [mdlName '/GravZ'];
    add_block('simulink/Sources/Constant', bGravZ);
    set_param(bGravZ, 'Value', sprintf('%.12g', -g));
    bMuxG = [mdlName '/GravMux'];
    add_block('simulink/Signal Routing/Mux', bMuxG);
    set_param(bMuxG, 'Inputs', '2');
    add_line(mdlName, get_param(bWave, 'PortHandles').Outport(1), get_param(bNegA, 'PortHandles').Inport(1));
    add_line(mdlName, get_param(bNegA, 'PortHandles').Outport(1), get_param(bMuxG, 'PortHandles').Inport(1));
    add_line(mdlName, get_param(bGravZ, 'PortHandles').Outport(1), get_param(bMuxG, 'PortHandles').Inport(2));

    bSl2PsG = [mdlName '/GravSl2Ps'];
    add_block('nesl_utility/Simulink-PS Converter', bSl2PsG);
    sm_util.set_smart(bSl2PsG, {'Unit'}, {'unit'}, 'm/s^2');
    add_line(mdlName, get_param(bMuxG, 'PortHandles').Outport(1), get_param(bSl2PsG, 'PortHandles').Inport(1));

    pMechGravIn = sm_util.enable_and_get_port(bMech, {'UniformGravity'}, {'gravity'}, 'TimeVarying');
    add_line(mdlName, get_param(bSl2PsG, 'PortHandles').RConn(1), pMechGravIn);

    % --- Fixed Pallet Brick (top face at z = 0, spans [-1.0, 2.5] x [-1.0, 2.5], thickness 0.10 m) ---
    palDims = [3.5, 3.5, 0.10];
    palCtr = [0.75, 0.75, -0.05];
    bPalXf = [mdlName '/PalletXf'];
    bPalBrick = [mdlName '/PalletBrick'];
    add_block('sm_lib/Frames and Transforms/Rigid Transform', bPalXf);
    sm_util.set_smart(bPalXf, {'TranslationMethod'}, {'translation method'}, 'Cartesian');
    sm_util.set_smart(bPalXf, {'TranslationCartesianOffset'}, {'offset'}, palCtr);
    add_block('sm_lib/Body Elements/Brick Solid', bPalBrick);
    sm_util.set_smart(bPalBrick, {'BrickDimensions'}, {'dimensions'}, palDims);
    sm_util.set_smart(bPalBrick, {'InertiaType'}, {'inertia'}, 'CalculateFromGeometry');
    sm_util.set_smart(bPalBrick, {'BasedOnType'}, {'based on'}, 'Mass');
    sm_util.set_smart(bPalBrick, {'Mass'}, {'mass'}, 1000.0);
    sm_util.set_smart(bPalBrick, {'GraphicDiffuseColor'}, {'color'}, [0.45 0.48 0.52]);

    pPalFrame = get_param(bPalBrick, 'PortHandles').RConn(1);
    pPalGeo = sm_util.enable_and_get_port(bPalBrick, {'ExportEntireGeometry'}, {'entire geometry'}, 'on');
    add_line(mdlName, pWorld, get_param(bPalXf, 'PortHandles').LConn(1));
    add_line(mdlName, get_param(bPalXf, 'PortHandles').RConn(1), pPalFrame);

    % Identify which boxes act as supporting surfaces for upper boxes
    isSupporter = false(1, nBoxes);
    for p = 1:numel(spec.patches)
        loIdx = spec.patches(p).lower;
        if loIdx >= 0
            isSupporter(loIdx + 1) = true;
        end
    end

    % --- Create Each Box ---
    boxFramePorts = zeros(1, nBoxes);
    boxGeoPorts = zeros(1, nBoxes);
    boxCenters = zeros(nBoxes, 3);
    boxDims = zeros(nBoxes, 3);
    boxColors = [0.82 0.56 0.30; 0.30 0.58 0.80; 0.78 0.36 0.32; 0.36 0.72 0.48; 0.65 0.45 0.75];

    for i = 1:nBoxes
        lo = double(spec.boxes(i, 1, :)); lo = lo(:)';
        hi = double(spec.boxes(i, 2, :)); hi = hi(:)';
        dims = hi - lo;
        ctr = 0.5 * (lo + hi);
        boxDims(i, :) = dims;
        boxCenters(i, :) = ctr;
        mi = double(spec.masses(i));

        % 6-DOF Joint from World to Box i
        bJ = sprintf('%s/J6_%d', mdlName, i);
        add_block('sm_lib/Joints/6-DOF Joint', bJ);
        initPos = ctr;
        if i == 1 && abs(spec.init_tilt_deg) > 0
            % Tilt box 1 about +Y around its +x bottom edge (hi(1), ctr(2), lo(3))
            th = deg2rad(spec.init_tilt_deg);
            bx = dims(1) / 2.0;
            hz = dims(3) / 2.0;
            initPos = [hi(1) + (-bx * cos(th) + hz * sin(th)), ctr(2), lo(3) + (bx * sin(th) + hz * cos(th))];
        end
        sm_util.set_smart(bJ, {'PxPositionTargetSpecify'}, {'px position target specify'}, 'on');
        sm_util.set_smart(bJ, {'PxPositionTargetValue'}, {'px position target value'}, initPos(1));
        sm_util.set_smart(bJ, {'PyPositionTargetSpecify'}, {'py position target specify'}, 'on');
        sm_util.set_smart(bJ, {'PyPositionTargetValue'}, {'py position target value'}, initPos(2));
        sm_util.set_smart(bJ, {'PzPositionTargetSpecify'}, {'pz position target specify'}, 'on');
        sm_util.set_smart(bJ, {'PzPositionTargetValue'}, {'pz position target value'}, initPos(3));
        add_line(mdlName, pWorld, get_param(bJ, 'PortHandles').LConn(1));
        pJointOut = get_param(bJ, 'PortHandles').RConn(1);

        % Optional fixed initial tilt Rigid Transform (for SC2b exact 2-deg release)
        if i == 1 && abs(spec.init_tilt_deg) > 0
            bTilt = sprintf('%s/InitTilt_%d', mdlName, i);
            add_block('sm_lib/Frames and Transforms/Rigid Transform', bTilt);
            sm_util.set_smart(bTilt, {'RotationMethod'}, {'rotation method'}, 'StandardAxis');
            sm_util.set_smart(bTilt, {'RotationStandardAxis'}, {'axis'}, '+Y');
            sm_util.set_smart(bTilt, {'RotationAngle'}, {'angle'}, spec.init_tilt_deg);
            sm_util.set_smart(bTilt, {'RotationAngleUnits'}, {'angle units'}, 'deg');
            add_line(mdlName, pJointOut, get_param(bTilt, 'PortHandles').LConn(1));
            pBoxCenter = get_param(bTilt, 'PortHandles').RConn(1);
        else
            pBoxCenter = pJointOut;
        end
        boxFramePorts(i) = pBoxCenter;

        % Brick Solid for Box i (exact rigid-body box inertia I = m/12*(a^2+b^2))
        bSolid = sprintf('%s/Box_%d', mdlName, i);
        add_block('sm_lib/Body Elements/Brick Solid', bSolid);
        sm_util.set_smart(bSolid, {'BrickDimensions', 'Dimensions'}, {'dimensions'}, dims);
        sm_util.set_smart(bSolid, {'InertiaType'}, {'inertia'}, {'CalculateFromGeometry', 'Geometry'});
        sm_util.set_smart(bSolid, {'BasedOnType'}, {'based on'}, 'Mass');
        sm_util.set_smart(bSolid, {'Mass'}, {'mass'}, mi);
        col = boxColors(mod(i - 1, size(boxColors, 1)) + 1, :);
        sm_util.set_smart(bSolid, {'GraphicDiffuseColor'}, {'color'}, col);

        pSolidFrame = get_param(bSolid, 'PortHandles').RConn(1);
        add_line(mdlName, pBoxCenter, pSolidFrame);
        if isSupporter(i)
            boxGeoPorts(i) = sm_util.enable_and_get_port(bSolid, {'ExportEntireGeometry'}, {'entire geometry', 'export'}, 'on');
        end

        % Transform Sensor: World -> Box i center (Position XYZ + Quaternion Q)
        bSens = sprintf('%s/Sens_%d', mdlName, i);
        add_block('sm_lib/Frames and Transforms/Transform Sensor', bSens);
        phS0 = get_param(bSens, 'PortHandles');
        add_line(mdlName, pWorld, phS0.LConn(1));
        add_line(mdlName, pBoxCenter, phS0.RConn(1));
        sm_util.set_smart(bSens, {'ObservationFrame'}, {}, 'World');
        sm_util.set_smart(bSens, {'ExpressedInFrame'}, {}, 'World');

        pXYZ = sm_util.enable_and_get_port(bSens, {'SenseXYZ'}, {}, 'on');
        pQ = sm_util.enable_and_get_port(bSens, {'SenseQ'}, {}, 'on');

        bMuxS = sprintf('%s/SensMux_%d', mdlName, i);
        add_block('simulink/Signal Routing/Mux', bMuxS);
        set_param(bMuxS, 'Inputs', '2');
        sensPorts = [pXYZ, pQ];
        for sp = 1:2
            bPs2Sl = sprintf('%s/Ps2Sl_%d_%d', mdlName, i, sp);
            add_block('nesl_utility/PS-Simulink Converter', bPs2Sl);
            add_line(mdlName, sensPorts(sp), get_param(bPs2Sl, 'PortHandles').LConn(1));
            add_line(mdlName, get_param(bPs2Sl, 'PortHandles').Outport(1), get_param(bMuxS, 'PortHandles').Inport(sp));
        end
        bLogB = sprintf('%s/LogBox_%d', mdlName, i);
        add_block('simulink/Sinks/To Workspace', bLogB);
        set_param(bLogB, 'VariableName', sprintf('sim_box_%d', i), 'SaveFormat', 'Timeseries');
        add_line(mdlName, get_param(bMuxS, 'PortHandles').Outport(1), get_param(bLogB, 'PortHandles').Inport(1));
    end

    % --- 4-Corner Patch Sphere Contact Probes + Spatial Contact Force ---
    contactCount = 0;
    for p = 1:numel(spec.patches)
        pat = spec.patches(p);
        ui = pat.upper + 1;   % 1-based upper box index
        lj = pat.lower;       % -1=pallet, else 0-based lower box index
        if lj == -1
            pLowerGeo = pPalGeo;
            mEff = double(spec.masses(ui)) / 4.0;
            inset = 0.0;      % Pallet extends beyond box; exact corner contact!
        else
            pLowerGeo = boxGeoPorts(lj + 1);
            mEff = min(double(spec.masses(ui)), double(spec.masses(lj + 1))) / 4.0;
            inset = 5e-4;     % 0.5 mm inset keeps sphere strictly on flat top interior of lower brick
        end
        cDamp = 2.0 * cfg.zeta * sqrt(cfg.k * max(mEff, 0.1));

        cx_mid = 0.5 * (pat.x0 + pat.x1);
        cy_mid = 0.5 * (pat.y0 + pat.y1);
        uCtr = boxCenters(ui, :);

        for k = 1:4
            contactCount = contactCount + 1;
            corner = pat.corners(k, :);
            xk = corner(1);
            yk = corner(2);
            zk = corner(3);
            if inset > 0
                xk = xk + sign(cx_mid - xk) * min(inset, 0.01 * pat.dx);
                yk = yk + sign(cy_mid - yk) * min(inset, 0.01 * pat.dy);
            end
            % Sphere bottom pole at (xk, yk, zk) -> sphere center at (xk, yk, zk + rSph)
            relPos = [xk - uCtr(1), yk - uCtr(2), (zk + rSph) - uCtr(3)];

            bSXf = sprintf('%s/SphXf_%d', mdlName, contactCount);
            add_block('sm_lib/Frames and Transforms/Rigid Transform', bSXf);
            sm_util.set_smart(bSXf, {'TranslationMethod'}, {'translation method'}, 'Cartesian');
            sm_util.set_smart(bSXf, {'TranslationCartesianOffset'}, {'offset'}, relPos);
            add_line(mdlName, boxFramePorts(ui), get_param(bSXf, 'PortHandles').LConn(1));

            bSph = sprintf('%s/Sph_%d', mdlName, contactCount);
            sm_util.add_block_first({'sm_lib/Body Elements/Spherical Solid', 'sm_lib/Body Elements/Sphere Solid'}, bSph);
            sm_util.set_smart(bSph, {'SphereRadius', 'Radius'}, {'radius'}, rSph);
            sm_util.set_smart(bSph, {'InertiaType'}, {'inertia'}, 'CalculateFromGeometry');
            sm_util.set_smart(bSph, {'BasedOnType'}, {'based on'}, 'Mass');
            sm_util.set_smart(bSph, {'Mass'}, {'mass'}, 1e-9);
            sm_util.set_smart(bSph, {'GraphicDiffuseColor'}, {'color'}, [0.95 0.15 0.15]);

            pSphFrame = get_param(bSph, 'PortHandles').RConn(1);
            pSphGeo = sm_util.enable_and_get_port(bSph, {'ExportEntireGeometry'}, {'entire geometry'}, 'on');
            add_line(mdlName, get_param(bSXf, 'PortHandles').RConn(1), pSphFrame);

            bCF = sprintf('%s/CF_%d', mdlName, contactCount);
            add_block('sm_lib/Forces and Torques/Spatial Contact Force', bCF);
            sm_util.set_smart(bCF, {'NormalForceType'}, {}, 'SmoothSpringDamper');
            sm_util.set_smart(bCF, {'NormalStiffness'}, {}, cfg.k);
            sm_util.set_smart(bCF, {'NormalDamping'}, {}, cDamp);
            sm_util.set_smart(bCF, {'NormalTransitionRegionWidth'}, {}, cfg.w_tr);
            sm_util.set_smart(bCF, {'FrictionType'}, {}, 'SmoothStickSlip');
            sm_util.set_smart(bCF, {'CoefficientOfStaticFriction'}, {}, spec.mu);
            sm_util.set_smart(bCF, {'CoefficientOfDynamicFriction'}, {}, spec.mu);
            sm_util.set_smart(bCF, {'FrictionalCriticalVelocity'}, {}, cfg.v_th);

            phCF = get_param(bCF, 'PortHandles');
            add_line(mdlName, pSphGeo, phCF.LConn(1));
            add_line(mdlName, pLowerGeo, phCF.RConn(1));
        end
    end

    % --- Solver Configuration ---
    set_param(mdlName, ...
        'SolverType', 'Variable-step', ...
        'Solver', cfg.solver, ...
        'RelTol', sprintf('%.6g', cfg.rel_tol), ...
        'AbsTol', sprintf('%.6g', cfg.abs_tol), ...
        'MaxStep', sprintf('%.6g', cfg.max_step), ...
        'StopTime', sprintf('%.6g', cfg.stop_time), ...
        'SimMechanicsOpenEditorOnUpdate', 'off');

    info = struct();
    info.model = mdlName;
    info.n_boxes = nBoxes;
    info.n_contacts = contactCount;
    info.box_centers = boxCenters;
    info.box_dims = boxDims;
end

function wid = wave_name_to_id(wname)
    switch wname
        case 'none',      wid = 0;
        case 'ramp',      wid = 1;
        case 'ramp_hold', wid = 2;
        case 'half_sine', wid = 3;
        case 'ratchet',   wid = 4;
        otherwise,        error('Unsupported wave_type: %s', wname);
    end
end

function set_wave_script(mdlName, blkPath)
    rt = sfroot;
    chart = rt.find('-isa', 'Stateflow.EMChart', 'Path', blkPath);
    if isempty(chart)
        error('Could not find Stateflow.EMChart for %s in %s', blkPath, mdlName);
    end
    code = [ ...
        'function axy = accel_wave(t, a_peak_g, angle_deg, wave_id, t_settle, t_load, n_pulses, T_period, g)' newline ...
        '%#codegen' newline ...
        'aPeak = a_peak_g * g;' newline ...
        'tau = t - t_settle;' newline ...
        'a = 0.0;' newline ...
        'if tau > 0' newline ...
        '    if wave_id < 0.5' newline ...
        '        a = 0.0;' newline ...
        '    elseif wave_id < 1.5' newline ...
        '        if tau < t_load, a = aPeak * (tau / t_load); else, a = aPeak; end' newline ...
        '    elseif wave_id < 2.5' newline ...
        '        if tau < t_load' newline ...
        '            a = aPeak * (tau / t_load);' newline ...
        '        elseif tau < t_load + 0.45' newline ...
        '            a = aPeak;' newline ...
        '        else' newline ...
        '            a = 0.0;' newline ...
        '        end' newline ...
        '    elseif wave_id < 3.5' newline ...
        '        if tau < t_load, a = aPeak * sin(pi * tau / t_load); end' newline ...
        '    else' newline ...
        '        k = floor(tau / T_period);' newline ...
        '        tloc = tau - k * T_period;' newline ...
        '        if k < n_pulses && tloc < t_load' newline ...
        '            a = aPeak * sin(pi * tloc / t_load);' newline ...
        '        end' newline ...
        '    end' newline ...
        'end' newline ...
        'rad = angle_deg * (pi / 180.0);' newline ...
        'axy = [a * cos(rad); a * sin(rad)];' newline ...
        'end' newline];
    chart.Script = code;
end
