classdef sm_util
%SM_UTIL Release-resilient helpers for programmatic Simscape Multibody R2026b modeling.

    methods (Static)
        function [foundName, ok] = set_smart(blk, exactNames, promptPatterns, value)
            %SET_SMART Set a dialog parameter by exact name or UI prompt match, adapting enum strings.
            dp = get_param(blk, 'DialogParameters');
            fnames = fieldnames(dp);
            foundName = '';
            ok = false;

            % 1. Try exact names (case-insensitive)
            for i = 1:numel(exactNames)
                idx = find(strcmpi(fnames, exactNames{i}), 1);
                if ~isempty(idx)
                    foundName = fnames{idx};
                    break;
                end
            end

            % 2. Fallback: match against DialogParameters.(f).Prompt
            if isempty(foundName) && ~isempty(promptPatterns)
                for p = 1:numel(promptPatterns)
                    pat = lower(promptPatterns{p});
                    for k = 1:numel(fnames)
                        info = dp.(fnames{k});
                        if isfield(info, 'Prompt') && ~isempty(info.Prompt)
                            if contains(lower(info.Prompt), pat)
                                foundName = fnames{k};
                                break;
                            end
                        end
                    end
                    if ~isempty(foundName)
                        break;
                    end
                end
            end

            if isempty(foundName)
                warning('sm_util:ParamNotFound', ...
                    'Could not match param on %s (tried: %s).', blk, strjoin(exactNames, ', '));
                return;
            end

            info = dp.(foundName);
            valToSet = value;
            if isnumeric(valToSet)
                if isscalar(valToSet)
                    valToSet = sprintf('%.12g', valToSet);
                else
                    valToSet = ['[' num2str(valToSet, '%.12g ') ']'];
                end
            end

            if isfield(info, 'Type') && strcmpi(info.Type, 'enum') && isfield(info, 'Enum') && ~isempty(info.Enum)
                enums = info.Enum;
                if iscell(valToSet)
                    cands = valToSet;
                else
                    cands = {char(valToSet)};
                end
                matchedEnum = '';
                for c = 1:numel(cands)
                    idx = find(strcmpi(enums, cands{c}), 1);
                    if ~isempty(idx)
                        matchedEnum = enums{idx};
                        break;
                    end
                end
                if isempty(matchedEnum)
                    for c = 1:numel(cands)
                        idx = find(contains(lower(enums), lower(cands{c})), 1);
                        if ~isempty(idx)
                            matchedEnum = enums{idx};
                            break;
                        end
                    end
                end
                if ~isempty(matchedEnum)
                    valToSet = matchedEnum;
                else
                    warning('sm_util:EnumMismatch', ...
                        'Enum mismatch on %s.%s: wanted %s, available: %s', ...
                        blk, foundName, strjoin(cands, '/'), strjoin(enums, ', '));
                    return;
                end
            elseif iscell(valToSet)
                valToSet = char(valToSet{1});
            end

            set_param(blk, foundName, char(valToSet));
            ok = true;
        end

        function ports = all_conn_ports(blk)
            ph = get_param(blk, 'PortHandles');
            ports = [ph.LConn(:); ph.RConn(:)];
        end

        function newPort = enable_and_get_port(blk, exactNames, promptPatterns, value)
            %ENABLE_AND_GET_PORT Turn on an optional Simscape port and return its newly added handle.
            before = sm_util.all_conn_ports(blk);
            [~, ok] = sm_util.set_smart(blk, exactNames, promptPatterns, value);
            if ~ok
                error('sm_util:EnablePortFailed', 'Failed to enable port on %s (%s)', blk, strjoin(exactNames, ', '));
            end
            after = sm_util.all_conn_ports(blk);
            diffP = setdiff(after, before, 'stable');
            if isempty(diffP)
                error('sm_util:NoNewPort', 'Enabling %s on %s did not add a new connection port.', strjoin(exactNames, ', '), blk);
            end
            newPort = diffP(1);
        end

        function add_block_first(candidates, dst)
            lastErr = [];
            for i = 1:numel(candidates)
                try
                    add_block(candidates{i}, dst);
                    return;
                catch ME
                    lastErr = ME;
                end
            end
            error('sm_util:AddBlockFailed', 'Failed adding %s. Last error: %s', dst, lastErr.message);
        end

        function probe = probe_r2026b_env()
            %PROBE_R2026B_ENV Dump DialogParameters of key Simscape blocks & check Robotics Toolbox.
            load_system('sm_lib');
            load_system('nesl_utility');
            tmpMdl = 'sg_probe_tmp';
            if bdIsLoaded(tmpMdl)
                close_system(tmpMdl, 0);
            end
            new_system(tmpMdl);

            blockList = {
                'brick',   {'sm_lib/Body Elements/Brick Solid'};
                'sphere',  {'sm_lib/Body Elements/Spherical Solid', 'sm_lib/Body Elements/Sphere Solid'};
                'contact', {'sm_lib/Forces and Torques/Spatial Contact Force'};
                'extf',    {'sm_lib/Forces and Torques/External Force and Torque'};
                'joint6',  {'sm_lib/Joints/6-DOF Joint'};
                'xform',   {'sm_lib/Frames and Transforms/Rigid Transform'};
                'sensor',  {'sm_lib/Frames and Transforms/Transform Sensor'};
                'mech',    {'sm_lib/Utilities/Mechanism Configuration'};
                'world',   {'sm_lib/Frames and Transforms/World Frame'};
                'solver',  {'nesl_utility/Solver Configuration'};
                'sl2ps',   {'nesl_utility/Simulink-PS Converter'};
                'ps2sl',   {'nesl_utility/PS-Simulink Converter'};
            };

            probe = struct();
            probe.matlab_version = version;
            probe.blocks = struct();
            for i = 1:size(blockList, 1)
                key = blockList{i, 1};
                cands = blockList{i, 2};
                dst = [tmpMdl '/' key];
                entry = struct('ok', false);
                try
                    sm_util.add_block_first(cands, dst);
                    dp = get_param(dst, 'DialogParameters');
                    ph = get_param(dst, 'PortHandles');
                    entry.ok = true;
                    entry.path = cands{1};
                    entry.n_lconn = numel(ph.LConn);
                    entry.n_rconn = numel(ph.RConn);
                    entry.n_inport = numel(ph.Inport);
                    entry.n_outport = numel(ph.Outport);
                    fn = fieldnames(dp);
                    pMeta = struct();
                    for k = 1:numel(fn)
                        f = fn{k};
                        infoK = dp.(f);
                        m = struct('type', '', 'prompt', '');
                        if isfield(infoK, 'Type'), m.type = infoK.Type; end
                        if isfield(infoK, 'Prompt'), m.prompt = infoK.Prompt; end
                        if isfield(infoK, 'Enum') && ~isempty(infoK.Enum), m.enum = infoK.Enum; end
                        pMeta.(f) = m;
                    end
                    entry.params = pMeta;
                catch ME
                    entry.error = ME.message;
                end
                probe.blocks.(key) = entry;
            end
            close_system(tmpMdl, 0);

            % Check Robotics System Toolbox UR10e availability for Track B (#254)
            probe.robotics = struct('ur10e_ok', false);
            try
                rbt = loadrobot('universalUR10e', 'DataFormat', 'column');
                probe.robotics.ur10e_ok = true;
                probe.robotics.ur10e_num_bodies = rbt.NumBodies;
                probe.robotics.ur10e_body_names = rbt.BodyNames;
            catch ME
                probe.robotics.ur10e_error = ME.message;
            end
        end
    end
end
