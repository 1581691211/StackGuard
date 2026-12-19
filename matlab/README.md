# StackGuard dynamic proxy in MATLAB / Simulink

The model is generated using standard Simulink blocks by `build_stackguard_dynamic.m`. It is an explicitly reduced single-axis elasto-viscoplastic friction-contact model, with synthetic parameters. It does not require Simscape or Stateflow. The protocol and physical assumptions are in [dynamic_protocol.md](dynamic_protocol.md). The two integration engines use the same frozen CSV cases and sampled input signals, with separate solvers.

For MATLAB or MATLAB Online, place `build_stackguard_dynamic.m`, `run_stackguard_dynamic.m`, `dynamic_cases.csv` and `dynamic_python_reference.csv` in the same directory. Open that directory in MATLAB and run:

```matlab
results = run_stackguard_dynamic;
```

The function builds an actual `.slx` model, runs all the cases, verifies the analytic no-yield and supercritical controls, compares the Python reference if present, and writes per-scenario time histories and `dynamic_matlab_results.csv` into `results`. Use `disp(results)` to read its summary. To inspect the generated model, use `open_system('stackguard_dynamic_proxy_v10')` after running. The model can also be built without simulations via `build_stackguard_dynamic`.

For the separate exploratory 48-scenario burst-stress sweep, also copy `dynamic_stress_cases.csv` and `dynamic_stress_python_reference.csv`, and run `run_stackguard_dynamic('stress_results','dynamic_stress_cases.csv','dynamic_stress_python_reference.csv')`. Do not overwrite the frozen 29-case outputs. See the [stress protocol](../experiments/v10_independent/DYNAMIC_STRESS_PROTOCOL.md).

The basic MATLAB Online product includes MATLAB, Simulink and Optimization Toolbox, subject to account access and resource limits. Full 3D rigid-body contact verification with **Simscape Multibody** (Stage 1/2 calibration & Track C v2 5-seed benchmark) and the **UR10e** Project #254 prototype are archived in [simscape/](simscape/) and [trackb/](trackb/). Official [programmatic modeling](https://www.mathworks.com/help/simulink/ug/approach-modeling-programmatically.html), [simulation](https://www.mathworks.com/help/simulink/ug/using-the-sim-command.html), and [Online versions](https://www.mathworks.com/products/matlab-online/matlab-online-versions.html) references.

## Verified Execution Record (MATLAB Online R2026b Update 2)

Executed on **MATLAB 26.2.0.3468271 (R2026b) Update 2** (campus license with verified access to `Simulink`, `Optimization Toolbox`, `Simscape`, `Simscape Multibody`, `Robotics System Toolbox`, and `Simulink 3D Animation`). Artifacts archived in [results/](results/) and [stress_results/](stress_results/) (license ID redacted in `results/matlab_run_log.txt`):

- **Generated model**: `results/stackguard_dynamic_proxy_v10.slx`
- **Frozen 29 cases** (`results/dynamic_matlab_results.csv`, sim time `4.26 s`): `max |ΔF| = 2.884e-4 N`, `max |Δpeak_slip| = 4.441e-8 m`, `12/29` slip onsets, `1/29` proxy failure (`positive_control` `73.665 mm`), 100% label match with Python reference.
- **Exploratory 48 burst cases** (`stress_results/dynamic_matlab_results.csv`, sim time `4.95 s`): `max |ΔF| = 2.079e-4 N`, `max |Δpeak_slip| = 2.908e-7 m`, `48/48` slip onsets, `0/48` proxy failure (> 5 mm), 100% label match with Python reference.
