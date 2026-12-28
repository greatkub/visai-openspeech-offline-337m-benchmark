# ตรวจผลและทดลอง inference ด้วยตัวเอง

การตรวจข้อความและคะแนนใช้ CPU ได้ ไม่ต้องดาวน์โหลดโมเดลหรือเสียง ส่วน inference เป็นอีกขั้นตอนหนึ่งที่ต้องเตรียม server และข้อมูลเสียงแยก

## ตรวจ archive โดยไม่ใช้ GPU

ใช้ Python 3.12 เพื่อให้ตรงกับ Unicode 15.0.0 ของโปรไฟล์คะแนน:

```bash
git clone https://github.com/greatkub/visai-openspeech-offline-337m-benchmark.git
cd visai-openspeech-offline-337m-benchmark
python3.12 -m venv .venv
.venv/bin/pip install -r requirements-wer.txt -r requirements-validation.txt
make verify PYTHON=.venv/bin/python
```

การตรวจใช้ข้อมูลใน repo นี้ ไม่ต้องมี workspace ต้นทางหรือ sibling repos ตรวจ hash, manifest, reference/order/duration, audio hash ข้ามโหมด, metadata, journals, CER/WER, token/S/D/I และ edit distance ด้วย JiWER รวมถึงตารางที่สร้างจาก JSON

โปรแกรมไม่โหลดเสียงเพื่ออ้างว่าได้พิสูจน์ audio bytes ของ baseline เก่าย้อนหลัง สิ่งที่ยืนยันได้จาก archive และข้อจำกัดระบุไว้ใน [provenance](data-provenance.md)

## สร้างตารางซ้ำ

```bash
.venv/bin/python scripts/render_reports.py
.venv/bin/python scripts/render_reports.py --check
```

การสร้างตารางไม่เรียกโมเดล ทุกค่ามาจากผลข้อความและ metadata ที่เผยแพร่ ผลต้นฉบับและตารางที่สร้างใหม่ตรวจความตรงกันได้ด้วย `make verify`

## เตรียม server สำหรับ inference ใหม่

ใช้ [server ทางการที่ commit เดิม](https://github.com/visai-ai/visai-openspeech-inference-server/tree/0e972c61dd02bb498faddd049de19e304f999ffe) และ [checkpoint เดิม](https://huggingface.co/VISAI-AI/visai-openspeech-offline-flash-preview/tree/3305a4c99d3a6d33aa0a28a1faa88b3fd78959f5) ติดตั้ง dependencies ให้เหมาะกับเครื่องตามคำแนะนำต้นทาง

ตัวอย่างการตั้งค่า server หลังติดตั้งแล้ว โดย API key อยู่ในไฟล์ส่วนตัว permission `0600`:

```bash
python -m speech_server serve \
  --model-repo VISAI-AI/visai-openspeech-offline-flash-preview \
  --model-revision 3305a4c99d3a6d33aa0a28a1faa88b3fd78959f5 \
  --model-name VISAI-AI/visai-openspeech-offline-flash-preview \
  --host 127.0.0.1 --port 8000 \
  --api-key-file /path/to/private-api-key-file \
  --device cuda --provider CUDA --precision fp32 \
  --modes decoder,ctc --decodes greedy,beam --beam 4 \
  --langs th,en,zh --no-word-boost --timestamps none
```

ตัวอย่างนี้เลือก CUDA ถ้าใช้ CPU ให้ตั้ง device/provider ตามเอกสารต้นทางและบันทึก runtime ใหม่ตามจริง การใช้ runtime หรือ hardware อื่นอาจทำให้คำทำนายและเวลาเปลี่ยน ไม่รับรองว่าจะเหมือน archive ทุก byte

## รันชุดเสียงเดิมด้วย client ของ repo นี้

ติดตั้ง dependencies สำหรับโหลด dataset และเรียก server:

```bash
.venv/bin/pip install -r requirements.txt
.venv/bin/python benchmark/run.py \
  --api-base http://127.0.0.1:8000 \
  --api-key-file /path/to/private-api-key-file \
  --selection fleurs-th \
  --modes flash normal performance \
  --output-dir outputs/new-run
```

| `--selection` | จำนวนตาม manifest |
|---|---:|
| `fleurs-th` | 1,021 |
| `tvspeech` | 570 |
| `lotusdis-1000` | 1,000 |
| `fleurs-en-us-full` | 647 |
| `all` | ครบทั้งสี่ชุด |

Client ดาวน์โหลดเสียงจาก pinned dataset revision แยกต่างหากเมื่อยังไม่มี cache และตรวจ reference ก่อนส่ง ใช้ `--dataset-cache` เลือกที่เก็บได้ ส่ง original bytes ครบคลิป พร้อม `lang=th/en` ตามชุดสำหรับ decoder ไม่ต้องส่ง language prompt ให้ CTC

ผลใหม่เก็บ audio SHA-256 และ `audio_bytes_match_archive` รายคลิป หาก representation/encoding ของ dataset loader ต่างจาก archive จะระบุเป็น `false` แม้ reference และ duration ยังตรงกัน จึงไม่อ้าง byte identity ย้อนหลังโดยไม่ตรวจ hash การตรวจชื่อโมเดลผ่าน HTTP ก็ไม่ยืนยัน revision ของ weights; ต้องตรึง revision ตอนเปิด server และบันทึก environment ตามจริง

ใช้ output directory ใหม่เพื่อคงหลักฐานเดิม Warm-up สองคำขอต่อชุด/โหมดไม่รวมในคะแนนเวลา หากใช้ `--pilot` ผลต้องระบุเป็น pilot แยกจากผลครบชุด ห้ามเปลี่ยนจำนวนหรือคัด request ที่ผิดออกแล้วเรียกว่าเป็น benchmark เดิม

คำนวณ WER พร้อมตรวจ JiWER จากผลใหม่ โดยเลือก output คนละไฟล์กับ raw:

```bash
.venv/bin/python benchmark/score_run.py \
  --input outputs/new-run/normal/fleurs-th.json \
  --output outputs/scored/fleurs-th-normal.json
```

โปรแกรมเลือกโปรไฟล์ไทยหรืออังกฤษจาก dataset/language metadata และใช้กติกาเดิม ไม่เรียกโมเดลใหม่หรือแปลงจากค่า CER รวม

Repo ไม่รวมไฟล์เสียงหรือ weights ตรวจเงื่อนไข dataset/model ต้นทางและเก็บ model revision, server commit, library versions, dtype/math options, hardware, load และคำสั่งที่ใช้จริงกับผลใหม่ [Notices](../THIRD_PARTY_NOTICES.md) · [อ่านเวลาและ log](speed-and-logs.md)
