function model = build_stackguard_dynamic(outputDir)
%BUILD_STACKGUARD_DYNAMIC Generate the single-axis elasto-plastic proxy model.
% Uses only standard Simulink blocks. No Simscape licence is needed.
if nargin == 0
    outputDir = fullfile(fileparts(mfilename('fullpath')), 'results');
end
if ~exist(outputDir,'dir'), mkdir(outputDir); end
model = 'stackguard_dynamic_proxy_v10';
if bdIsLoaded(model), close_system(model,0); end
load_system('simulink');
new_system(model);
set_param(model,'SolverType','Variable-step','Solver','ode45', ...
    'MaxStep','0.0005','RelTol','1e-7','AbsTol','1e-9', ...
    'StopTime','0.7','ReturnWorkspaceOutputs','on');

% Values live in the model workspace and are overridden per simulation.
ws = get_param(model,'ModelWorkspace');
assignin(ws,'mass',2);
assignin(ws,'k',8000);
assignin(ws,'c',2*.03*sqrt(2*8000));
assignin(ws,'eta',10);
assignin(ws,'Fy',.4*2*9.81);
assignin(ws,'aSig',timeseries([0;0.3*9.81;0.3*9.81],[0;.1;.7]));

% a -> acceleration feedback -> velocity. Trial force is k*e + c*v.
block('simulink/Sources/From Workspace','Demand',[35 65 130 95], ...
    'VariableName','aSig','Interpolate','on');
block('simulink/Math Operations/Sum','MassAccel',[200 59 225 101],'Inputs','+-');
block('simulink/Continuous/Integrator','Velocity',[265 65 305 95],'InitialCondition','0');
block('simulink/Math Operations/Gain','ViscousTrial',[345 65 410 95],'Gain','c');
block('simulink/Math Operations/Sum','TrialForce',[485 84 510 126],'Inputs','++');

% Plastic flow: sign(Ttrial)*max(abs(Ttrial)-Fy,0)/(eta+c).
block('simulink/Math Operations/Abs','Magnitude',[555 132 595 162]);
block('simulink/Sources/Constant','YieldForce',[555 185 610 215],'Value','Fy');
block('simulink/Math Operations/Sum','OverYield',[650 140 675 182],'Inputs','+-');
block('simulink/Discontinuities/Saturation','PositivePart',[710 145 755 175], ...
    'UpperLimit','inf','LowerLimit','0');
block('simulink/Math Operations/Sign','Direction',[555 225 595 255]);
block('simulink/Math Operations/Product','SignedRate',[800 171 835 213]);
block('simulink/Math Operations/Gain','PlasticRate',[870 177 935 207],'Gain','1/(eta+c)');
block('simulink/Continuous/Integrator','PlasticSlip',[980 177 1020 207],'InitialCondition','0');

% Actual force T = Ttrial - c*pdot. Elastic derivative edot = v - pdot.
block('simulink/Math Operations/Gain','ViscousCorrection',[870 95 935 125],'Gain','c');
block('simulink/Math Operations/Sum','TransmittedForce',[980 77 1005 119],'Inputs','+-');
block('simulink/Math Operations/Gain','InverseMass',[1060 77 1125 107],'Gain','1/mass');
block('simulink/Math Operations/Sum','ElasticRate',[345 280 370 322],'Inputs','+-');
block('simulink/Continuous/Integrator','ElasticDeformation',[410 286 450 316],'InitialCondition','0');
block('simulink/Math Operations/Gain','SpringForce',[485 286 550 316],'Gain','k');
block('simulink/Math Operations/Sum','TotalDisplacement',[1060 265 1085 307],'Inputs','++');

% Time histories are recorded independently of solver sample count.
block('simulink/Sinks/To Workspace','ForceLog',[1160 75 1260 105], ...
    'VariableName','force','SaveFormat','Timeseries');
block('simulink/Sinks/To Workspace','SlipLog',[1060 180 1160 210], ...
    'VariableName','slip','SaveFormat','Timeseries');
block('simulink/Sinks/To Workspace','RelativeDisplacementLog',[1160 270 1285 300], ...
    'VariableName','relativeDisplacement','SaveFormat','Timeseries');

wire('Demand/1','MassAccel/1');
wire('InverseMass/1','MassAccel/2');
wire('MassAccel/1','Velocity/1');
wire('Velocity/1','ViscousTrial/1');
wire('ViscousTrial/1','TrialForce/1');
wire('SpringForce/1','TrialForce/2');
wire('TrialForce/1','Magnitude/1');
wire('TrialForce/1','Direction/1');
wire('Magnitude/1','OverYield/1');
wire('YieldForce/1','OverYield/2');
wire('OverYield/1','PositivePart/1');
wire('PositivePart/1','SignedRate/1');
wire('Direction/1','SignedRate/2');
wire('SignedRate/1','PlasticRate/1');
wire('PlasticRate/1','PlasticSlip/1');
wire('PlasticRate/1','ViscousCorrection/1');
wire('TrialForce/1','TransmittedForce/1');
wire('ViscousCorrection/1','TransmittedForce/2');
wire('TransmittedForce/1','InverseMass/1');
wire('TransmittedForce/1','ForceLog/1');
wire('Velocity/1','ElasticRate/1');
wire('PlasticRate/1','ElasticRate/2');
wire('ElasticRate/1','ElasticDeformation/1');
wire('ElasticDeformation/1','SpringForce/1');
wire('ElasticDeformation/1','TotalDisplacement/1');
wire('PlasticSlip/1','TotalDisplacement/2');
wire('PlasticSlip/1','SlipLog/1');
wire('TotalDisplacement/1','RelativeDisplacementLog/1');
save_system(model,fullfile(outputDir,[model '.slx']));

    function block(source,name,position,varargin)
        add_block(source,[model '/' name],'Position',position,varargin{:});
    end
    function wire(source,destination)
        add_line(model,source,destination,'autorouting','on');
    end
end
