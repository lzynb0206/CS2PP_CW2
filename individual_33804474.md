# Individual reflection — Wang Yuheng

**Student ID: 33804474**

## i. Code summary

- Work undertaken: annotated, step-by-step QR creation.
- Modules: [steps.py](qr_app/core/steps.py), [process.py](qr_app/gui/process.py).
- Classes/method: `EncodingStep`, `EncodingProcessWidget`, `set_steps`.
- Purpose: explain actual intermediate states with manual navigation.
- Dependencies: NumPy snapshots, PyQt5 painting, encoder and controller.
- Limitations: no step-image export; failed encoding may provide no visual steps.

## ii. Design and exploration

I developed the eight-step walkthrough and its navigation controls. The log lists the bits and codewords, but it was hard to tell which cells changed during masking. I used snapshots from the encoder to show the matrix at each stage and highlight the cells that flipped. Users can move back to the placement step to compare the two grids.

One problem was that a frozen dataclass still allowed changes inside its NumPy arrays. I copied each matrix and marked the copy as read-only. This keeps an earlier step intact when the encoder builds another candidate.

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

I learnt that a correct diagram can still mislead someone if it belongs to an earlier input. Clearing the walkthrough when the input changes keeps the explanation tied to the current QR code. A more useful failure message could name the last completed step and explain why encoding stopped.

## Demonstration and verification

![Seventh encoding stage](evidence/screenshots/workbench.png)

Stage 7/8 shows flipped-cell markers, explanations and Previous/Next controls.

- [Snapshot isolation](tests/test_steps.py#L20) checks that changing the source leaves saved arrays intact and direct edits fail.
- [Stage order](tests/test_steps.py#L29) checks the highlights against flipped cells and the final snapshot against the output.
- [Navigation](tests/test_steps.py#L40) keeps the selector and canvas aligned and stops at both ends.

[GitLab CI](https://csgitlab.reading.ac.uk/cs2ppnu/group-06/cs2pp_cw/-/pipelines/9326) passed Ruff and all 20 tests.
