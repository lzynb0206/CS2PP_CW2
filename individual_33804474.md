# Individual reflection — Wang Yuheng

**Student ID: 33804474**

## i. Code summary

- Enhancement: annotated, step-by-step QR creation.
- Modules: [steps.py](qr_app/core/steps.py), [process.py](qr_app/gui/process.py).
- Key class/method: `EncodingStep`, `EncodingProcessWidget.set_steps`.
- Purpose: explain intermediate encoding states with manual navigation.
- Dependencies: NumPy snapshots, PyQt5 painting; populated by encoder and controller.
- Limitations: no step-image export; failed encoding may supply no visual steps.

## ii. Design and exploration

Text logs exposed values but made it difficult to connect bits with matrix construction. I used typed snapshots of actual encoding states to build eight annotated stages. This avoids parsing log strings or regenerating the QR, which could duplicate work and history entries.

Exploring snapshot behaviour revealed that a frozen dataclass does not prevent changes inside NumPy arrays. Copying arrays and making them read-only protects earlier stages from later matrix updates. Pending-cell shading and flipped-cell markers distinguish intermediate explanations from final output.

Alongside the walkthrough, I developed appearance settings and checked contrast, quiet zones and PNG dimensions. These checks reinforced the need to distinguish explanatory images from scannable output.

## iii. Integration

The encoder appends eight `EncodingStep` objects. The [controller](qr_app/gui/controller.py#L150) calls `process.set_steps(outcome.log.steps, outcome.error)`, keeping the preview, explanation and errors associated with one generation request.

## iv. Key-method example

```python
from qr_app.core.encoder import generate_qr
from qr_app.gui.process import EncodingProcessWidget

# Run inside the existing QApplication.
viewer = EncodingProcessWidget()
viewer.set_steps(generate_qr("known").log.steps)
viewer.select_step(6)
```

Given encoding snapshots, `set_steps` populates navigation and displays the first available step; index 6 then selects stage seven.

## v. Idiomatic Python

From [EncodingStep.__post_init__](qr_app/core/steps.py#L42):

```python
object.__setattr__(self, "candidates", tuple(snapshot(item) for item in self.candidates))
```

The generator expression builds an immutable tuple of protected arrays without an intermediate list; controlled initialisation preserves the frozen dataclass's normal assignment restrictions.

## vi. Challenges and lessons

Keeping explanations synchronised was as important as drawing them: edited input must invalidate old steps as well as the QR preview. Reliable teaching tools need accurate intermediate states, protected snapshots and clear navigation boundaries.

This taught me to validate state transitions and snapshot immutability explicitly. Interface simplification should preserve useful explanations and be checked against demonstration needs; annotated step export remains a useful improvement.

## Demonstration and verification

![Seventh encoding stage](evidence/screenshots/workbench.png)

Stage 7/8 shows flipped-cell markers, explanatory text and Previous/Next controls.

[Input editing](tests/test_workbench.py#L60) checks eight generated steps and clears them after editing; it does not cover every navigation action. [Contrast testing](tests/test_workbench.py#L84) covers the appearance validation I also developed.

[CI](.gitlab-ci.yml) defines lint and test jobs; local Ruff and all five tests passed.
