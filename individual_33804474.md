# Individual reflection — Wang Yuheng

**Student ID: 33804474**

## i. Code summary

- Selected enhancement: annotated, step-by-step QR creation.
- Modules, attributed in README: [steps.py](qr_app/core/steps.py), [process.py](qr_app/gui/process.py).
- Key class/method: `EncodingStep`, `EncodingProcessWidget.set_steps`.
- Purpose: explain intermediate encoding states with manual navigation.
- Dependencies: NumPy snapshots, PyQt5 painting; populated by the encoder and controller.
- Limitations: no current step-image export; failed encoding may supply no visual steps.

## ii. Design and exploration

Commit `d3142bb` on 5 December added the walkthrough to an application already providing text logs. Typed snapshots connect the explanation to actual encoding values without parsing log strings or regenerating the QR.

A frozen dataclass alone cannot prevent mutations inside NumPy arrays. Copying arrays and marking them read-only protects earlier stages when later encoding changes the matrix. Highlighting pending and flipped cells distinguishes intermediate illustrations from final scannable output.

The development also involved a reversal: playback and step-image export were removed on 6 December (`d923bcb`, `9809533`). Manual navigation remains, but simplification left the brief's suggested export facility incomplete; the implementation should acknowledge that tradeoff.

## iii. Integration

The encoder appends eight `EncodingStep` objects. The [controller](qr_app/gui/controller.py#L150) calls `process.set_steps(outcome.log.steps, outcome.error)`, keeping the preview, explanation and error state associated with one generation request.

## iv. Key-method example

```python
from qr_app.core.encoder import generate_qr
from qr_app.gui.process import EncodingProcessWidget

# Run inside the existing QApplication.
viewer = EncodingProcessWidget()
viewer.set_steps(generate_qr("known").log.steps)
viewer.select_step(6)
```

Given encoding snapshots, `set_steps` populates navigation and displays the first available step; index 6 then selects the seventh stage.

## v. Idiomatic Python

From [EncodingStep.__post_init__](qr_app/core/steps.py#L42):

```python
object.__setattr__(self, "candidates", tuple(snapshot(item) for item in self.candidates))
```

The generator expression builds an immutable tuple of protected arrays; controlled initialisation preserves the frozen dataclass's normal assignment restrictions.

## vi. Challenges and revision

Old explanations must disappear when input changes. If revising this enhancement, I would restore annotated step-image export, retain pedagogically important details during interface simplification, and test navigation endpoints and snapshot immutability directly.

## Demonstration and verification

![Seventh encoding stage](evidence/screenshots/workbench.png)

The screenshot shows stage 7/8, flipped-cell markers, explanatory text and Previous/Next controls.

[Input-edit testing](tests/test_workbench.py#L60) checks eight steps after generation and clears them after editing; it does not test every navigation action.

[CI configuration](.gitlab-ci.yml) defines lint and unit-test jobs. Local checks passed Ruff and all five tests.
