# Individual reflection — Wang Yuheng

**Student ID: 33804474**

## i. Code summary

- Enhancement: annotated, step-by-step QR creation.
- Modules: [steps.py](qr_app/core/steps.py), [process.py](qr_app/gui/process.py).
- Classes/method: `EncodingStep`, `EncodingProcessWidget`, `set_steps`.
- Purpose: explain actual intermediate states with manual navigation.
- Collaboration: Lu Zhengyang participated in integrating process displays with generation.
- Dependencies: NumPy snapshots, PyQt5 painting, encoder and controller.
- Limitations: no step-image export; failed encoding may provide no visual steps.

## ii. Design and exploration

I developed the eight-step walkthrough and navigation, alongside appearance settings. Text logs exposed values but did not clearly connect them to matrix construction. Typed snapshots link bytes, bits, correction, placement and masking to actual encoding states.

I collaborated with Lu Zhengyang on integration so displayed steps belong to the current generation, without parsing logs or regenerating results. Input/settings changes must also invalidate old explanations.

A frozen dataclass does not prevent changes inside NumPy arrays. Copying arrays and marking them read-only protects earlier states from later updates. Appearance development involved contrast, quiet zones and PNG dimensions, connecting readability with scanning conditions.

## iii. Integration

The encoder creates eight `EncodingStep` objects. The [controller](qr_app/gui/controller.py#L150) calls `process.set_steps(outcome.log.steps, outcome.error)`. This associates steps and errors with the current result; input changes clear the previous walkthrough.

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

The generator builds a tuple of protected arrays without an intermediate list; controlled initialisation preserves normal frozen-dataclass assignment restrictions.

## vi. Lessons

I learned that visual explanations need to show the current stage, changing cells and their meaning. Integration with Lu Zhengyang showed that interface state is part of correctness: old steps can mislead users even when drawn accurately.

I also learned the difference between preventing reassignment and protecting an object's contents. Copying arrays and preserving actual states made the walkthrough more reliable. Appearance work connected visual choices with contrast and quiet-zone requirements. Navigation boundaries and snapshot immutability deserve explicit checks.

## Demonstration and verification

![Seventh encoding stage](evidence/screenshots/workbench.png)

Stage 7/8 shows flipped-cell markers, explanations and Previous/Next controls.

![Appearance settings](evidence/screenshots/appearance.png)

Colours, frame, quiet zone and contrast feedback are shown.

[Input editing](tests/test_workbench.py#L60) checks and clears eight steps; [contrast testing](tests/test_workbench.py#L84) blocks unsuitable colours. These do not cover every navigation action.

[CI](.gitlab-ci.yml) defines lint/testing; local Ruff and five tests passed.
