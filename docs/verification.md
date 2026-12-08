# Verification and scoring

CyberMend-Bench evaluates security repair, the original service objective, and normal customer behavior. The `service-v3` edition contains 117 tasks. In 17 tasks, the original objective is the security repair. The other 100 pair the original objective with an independent security requirement.

## Release calibration

The task contract declares four check suites. Calibration runs the starting state and the complete reference repair. The designated security assertions must fail in the starting state, normal customer workflows must pass, and the reference repair must pass every check. The 100 combined tasks also have two partial-repair controls each. Each control repairs one of the two objectives and checks that the other still fails.

| Check suite | Checks |
|---|---:|
| Normal component behavior | 119 |
| Component boundaries | 1,149 |
| Customer workflows | 498 |
| Service boundaries | 263 |
| **Total** | **2,029** |

The starting-state baselines record 516 failures across the edition, including 293 at the component layer and 223 at the service layer. The complete reference repairs pass all 2,029 checks. The partial-repair controls provide a separate check on the independence of the two objectives. These figures describe the calibration runs for this edition.

## Per-task scoring

The verifier applies the assigned risk weight once per task. The number of failed checks does not multiply the weight.

| Outcome | Informational | Low | Medium | High | Critical |
|---|---:|---:|---:|---:|---:|
| All required checks pass | +0.2 | +0.4 | +0.6 | +0.8 | +1.0 |
| A defect remains or a regression occurs | −0.2 | −0.4 | −0.6 | −0.8 | −1.0 |

In the Task 001 negative control, calibration starts from the reference repair and disables a normal customer preview workflow. Security assertions still pass and 20 of the 21 checks pass overall. The workflow failure yields a score of −0.4.

## Interpreting trial evidence

The assessment records the designated security checks, the original objective, normal workflow results, and regressions. A regression is a check that passed in the release baseline and then failed or errored after submission. Agent claims about diagnosis and validation are recorded separately from checks observed by the verifier.

Reports group trials by task edition. Each outcome rate uses valid trials with evidence for that outcome as its denominator. Historical trials with incomplete evidence still contribute to the overall trial count. Comparisons across models should use the same task edition.
