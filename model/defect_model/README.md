# Student 1: Python defect-detection model

## Run on Google Colab (GPU runtime), for CodeBERT
Upload the `defect_model` folder, then:

    %cd defect_model
    !pip install -r requirements.txt
    !git clone --depth 1 https://github.com/jkoppel/QuixBugs.git
    !python train.py
    !python evaluate.py --model models/codebert
    !python predict.py demo.py

The data is already built. To rebuild it: `python build_dataset.py` (it executes code, so use Colab or a sandbox).

## Dataset
CodeXGLUE defect detection (Devign) contains C functions, so it does not fit a Python mentor.
We use MBPP (Google, CC-BY-4.0) and inject one bug per sample. A mutant is kept only if the
original passes its tests and the mutant fails them.

| Split | Functions | Samples |
|---|---|---|
| train | 776 | 3050 |
| val | 97 | 385 |
| test | 98 | 381 |

Classes: correct, off_by_one, wrong_comparison, wrong_operator, wrong_logic, wrong_variable.
Splits are made by function, so no function appears in two splits. All code is reformatted the
same way (comments and docstrings removed). Syntax errors are detected by the parser, not the model.

## Models
1. Baseline: TF-IDF (token 1-3 grams) + logistic regression.
2. Main model: `microsoft/codebert-base` fine-tuned, weighted cross-entropy, early stopping on val macro-F1.

Line localisation uses occlusion: each line is replaced by `pass`, and the line whose removal
lowers the defect probability the most is reported.

## Results
| Metric | Baseline | CodeBERT |
|---|---|---|
| 6-class macro-F1 (MBPP test) | 0.481 | to fill |
| Defect vs correct, balanced accuracy | 0.508 | to fill |
| Defect vs correct, ROC-AUC | 0.667 | to fill |
| Line localisation top-1 / top-3 | 0.640 / 0.784 | to fill |
| QuixBugs balanced accuracy (40 pairs) | 0.500 | to fill |

The baseline labels almost everything as defective. Its binary F1 (0.853) is misleading because
about 74% of test samples are buggy, so report balanced accuracy.

## Limitations
- Injected bugs are simpler and more regular than students' real bugs.
- One bug per sample, short functions, Python only.
- A prediction is a hint. Only the sandboxed tests can confirm a bug.

## Interface for the team
    from predict import Detector
    result = Detector("models/codebert").analyze(source_code)

Returns JSON: status, is_defective, defect_probability, defect_type, type_confidence,
suspicious_lines [{line, code, score}]. Line numbers refer to the student's own code.
- Student 2 (RAG): query the documentation with defect_type and the suspicious line.
- Student 3 (backend/tests): call analyze(), then generate pytest tests to confirm.
- Student 4 (avatar): highlight suspicious_lines; say "probably" until a test fails.
