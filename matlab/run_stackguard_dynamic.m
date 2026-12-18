function result = run_stackguard_dynamic(outputDir,caseFile,referenceFile)
%RUN_STACKGUARD_DYNAMIC Simulate the frozen cases and compare Python outputs.
here = fileparts(mfilename('fullpath'));
if nargin == 0, outputDir = fullfile(here,'results'); end
if nargin < 2, caseFile = fullfile(here,'dynamic_cases.csv'); end
if nargin < 3, referenceFile = fullfile(here,'dynamic_python_reference.csv'); end
if ~exist(outputDir,'dir'), mkdir(outputDir); end
cases = readtable(caseFile,'TextType','string');
model = build_stackguard_dynamic(outputDir);
g = 9.81;
count = height(cases);
staticRatio = zeros(count,1);
peakForce = zeros(count,1);
peakSlip = zeros(count,1);
finalSlip = zeros(count,1);
peakDisplacement = zeros(count,1);
forceRatio = zeros(count,1);
analyticForce = nan(count,1);
elapsed = zeros(count,1);
for i = 1:count
    row = cases(i,:);
    m = row.mass; k = row.k; mu = row.mu;
    damping = 2*row.zeta*sqrt(m*k);
    yieldForce = mu*m*g;
    tEnd = row.duration+row.hold;
    steps = round(tEnd/row.dt);
    t = linspace(0,tEnd,steps+1)';
    phase = t/row.duration;
    if row.profile == "ramp"
        shape = min(phase,1);
    elseif row.profile == "pulse"
        shape = sin(pi*phase).*(phase<=1);
    elseif row.profile == "burst"
        shape = sin(2*pi*row.cycles*phase).*(phase<=1);
    else
        error('Unknown excitation profile');
    end
    aSig = timeseries(g*row.peak_g*shape,t);
    in = Simulink.SimulationInput(model);
    in = in.setVariable('mass',m,'Workspace',model);
    in = in.setVariable('k',k,'Workspace',model);
    in = in.setVariable('c',damping,'Workspace',model);
    in = in.setVariable('eta',row.eta,'Workspace',model);
    in = in.setVariable('Fy',yieldForce,'Workspace',model);
    in = in.setVariable('aSig',aSig,'Workspace',model);
    in = in.setModelParameter('StopTime',num2str(tEnd,17),'MaxStep',num2str(row.dt,17));
    start = tic;
    out = sim(in);
    elapsed(i) = toc(start);
    f = out.get('force');
    p = out.get('slip');
    q = out.get('relativeDisplacement');
    peakForce(i) = max(abs(f.Data(:)));
    peakSlip(i) = max(abs(p.Data(:)));
    finalSlip(i) = p.Data(end);
    peakDisplacement(i) = max(abs(q.Data(:)));
    forceRatio(i) = peakForce(i)/yieldForce;
    staticRatio(i) = row.peak_g/mu;
    if startsWith(row.case_id,'analytic')
        theta = sqrt(k/m)*row.duration;
        analyticForce(i) = m*g*row.peak_g*(1+2*abs(sin(theta/2))/theta);
        assert(abs(peakForce(i)-analyticForce(i))/analyticForce(i)<.005, ...
            'Analytic force check failed for %s',row.case_id);
        assert(peakSlip(i)<1e-8,'Analytic no-yield control slipped');
    end
    trace = table(t, resampleScalar(f,t),resampleScalar(p,t),resampleScalar(q,t), ...
        'VariableNames',{'time_s','force_n','slip_m','displacement_m'});
    writetable(trace,fullfile(outputDir,char(row.case_id+"_trace.csv")));
    fprintf('%s: peak slip %.6f mm, force/Fy %.6f\n',row.case_id,1000*peakSlip(i),forceRatio(i));
end
result = table(cases.case_id,staticRatio,peakForce,forceRatio,peakSlip,finalSlip,peakDisplacement, ...
    peakSlip>1e-5,peakSlip>.005,analyticForce,elapsed,'VariableNames', ...
    {'case_id','static_ratio','peak_force_n','peak_force_ratio','peak_slip_m','final_slip_m', ...
    'peak_displacement_m','slip_onset','proxy_failure','analytic_force_n','elapsed_s'});
positiveControl = result.case_id=="positive_control";
if any(positiveControl)
    assert(all(result.proxy_failure(positiveControl)),'Positive control must slide');
end
writetable(result,fullfile(outputDir,'dynamic_matlab_results.csv'));

if exist(referenceFile,'file')
    reference = readtable(referenceFile,'TextType','string');
    assert(isequal(result.case_id,reference.case_id),'Reference case order mismatch');
    forceError = max(abs(result.peak_force_n-reference.peak_force_n));
    slipError = max(abs(result.peak_slip_m-reference.peak_slip_m));
    % Engine agreement tolerance allows slightly different solver sample grids.
    assert(forceError<=.02,'Python / Simulink force disagreement');
    assert(slipError<=.00005,'Python / Simulink peak plastic slip disagreement');
    assert(all(result.proxy_failure==logical(reference.proxy_failure)),'Proxy failure labels differ');
    fprintf('Reference agreement: force %.9g N; slip %.9g m\n',forceError,slipError);
end
fprintf('MATLAB %s; %d cases complete.\n',version,count);
end

function data = resampleScalar(signal,t)
% Zero crossings can log duplicate times; use the last continuous-state value.
[time,index] = unique(signal.Time,'last');
values = signal.Data(:);
assert(t(1)>=time(1)-1e-10 && t(end)<=time(end)+1e-10,'Incomplete trace');
data = interp1(time,values(index),min(max(t,time(1)),time(end)));
end
