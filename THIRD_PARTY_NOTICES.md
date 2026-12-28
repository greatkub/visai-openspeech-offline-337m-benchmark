# Third-party notices

The benchmark software and documentation are copyright © 2026 greatkub and distributed under the [MIT License](LICENSE). Dataset reference material retains its upstream terms. This repository contains no dataset audio, model weights or API credentials.

## Dataset reference material

### FLEURS

- **Source:** [Google FLEURS](https://huggingface.co/datasets/google/fleurs), `th_th/test` and `en_us/test`.
- **Attribution:** Google; Alexis Conneau and coauthors, *FLEURS: Few-shot Learning Evaluation of Universal Representations of Speech* (2022). [Paper and full author list](https://arxiv.org/abs/2205.12446).
- **Declared license:** [Creative Commons Attribution 4.0 International — CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- **Material here:** References, model predictions and measurements for 1,021 Thai rows and 647 English rows. The separately reported English 100-row selection is contained within those 647 rows. References are preserved as recorded; audio is obtained separately from upstream.

### TVSpeech

- **Source:** [Typhoon TVSpeech](https://huggingface.co/datasets/typhoon-ai/TVSpeech), `test` split.
- **Attribution:** Typhoon Team / SCB 10X; Warit Sirichotedumrong and coauthors, *Typhoon ASR Real-time: FastConformer-Transducer for Thai Automatic Speech Recognition* (2026). [Technical report](https://arxiv.org/abs/2601.13044).
- **Declared license:** Creative Commons Attribution (**CC BY**). The source card does not identify a license version; none is inferred here.
- **Material here:** References, model predictions and measurements for 570 rows. The source describes public YouTube media and manually checked Thai transcripts; audio is not redistributed here.

### LOTUSDIS

- **Source:** [NECTEC LOTUSDIS](https://huggingface.co/datasets/nectec/LOTUSDIS), selected `test` rows. [Official repository](https://github.com/CAI-NECTEC/LOTUSDIS).
- **Attribution:** NECTEC; Pattara Tipaksorn, Sumonmas Thatphithakkul, Vataya Chunwijitra, and Kwanchiva Thangthai, *LOTUSDIS: A Thai far-field meeting corpus for robust conversational ASR* (2025). [Paper](https://arxiv.org/abs/2509.18722).
- **Declared license:** [Creative Commons Attribution-ShareAlike 4.0 International — CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
- **Material here:** A 1,000-row reference selection, predictions, timings, microphone/speaker metadata and analysis. References are preserved as recorded. Distributed adaptations of LOTUSDIS reference material retain CC BY-SA 4.0 terms; the software MIT license does not relicense that material.

The benchmark adds selections, predictions, measurements and score calculations. Preserve the applicable source attribution and license information when redistributing dataset-derived material. [Data provenance](docs/data-provenance.md) records preserved artifacts and their limitations.

## Models and serving runtime obtained separately

| Component | Upstream license declaration | Source |
|---|---|---|
| `VISAI-AI/visai-openspeech-offline-flash-preview` | CC BY-SA 4.0 | [VISAI OpenSpeech model card](https://huggingface.co/VISAI-AI/visai-openspeech-offline-flash-preview) |
| VISAI speech inference server | Apache-2.0 | [Official source and license](https://github.com/visai-ai/visai-openspeech-inference-server) |
| `typhoon-ai/typhoon-whisper-large-v3` | MIT in the model card | [Typhoon model card](https://huggingface.co/typhoon-ai/typhoon-whisper-large-v3) |
| `iapp/OpenThai2.1-ASR-Offline-20261212` | OpenThai Community License 1.1 | [OpenThai model card and license](https://huggingface.co/iapp/OpenThai2.1-ASR-Offline-20261212) |

VISAI attribution: **VISAI OpenSpeech by VISAI AI**. The benchmark uses the released checkpoint unchanged. The model card gives the attribution and share-alike requirements for sharing the model and derived models. This repository does not redistribute model weights or a derived model.

Typhoon's model card also links [OpenTyphoon terms](https://opentyphoon.ai/tac) and its [privacy notice](https://opentyphoon.ai/privacy). Consult the actual distribution and notices when downloading or using any model. The benchmark's MIT license does not replace model or runtime terms.

## Scoring dependencies

Thai WER uses [PyThaiNLP 5.3.5](https://pypi.org/project/pythainlp/5.3.5/) and its packaged Thai word list. Independent word-edit validation uses [JiWER 4.0.0](https://pypi.org/project/jiwer/4.0.0/) and [RapidFuzz 4.0.1](https://pypi.org/project/RapidFuzz/4.0.1/). These dependencies are obtained separately and keep their upstream licenses. [The scoring policy](docs/metrics-and-methodology.md) records their role.
