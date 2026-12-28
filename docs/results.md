# ผล VISAI OpenSpeech Offline 337M

| ชุดทดสอบ | คลิป | Typhoon เดิม WER ↓ | VISAI Flash · CTC WER ↓ | VISAI Normal · greedy WER ↓ | VISAI Performance · beam 4 WER ↓ |
|---|---|---|---|---|---|
| FLEURS ไทย | 1,021 | 16.620% | 18.468% | 15.997% | 15.666% |
| TVSpeech | 570 | 10.907% | 10.924% | 9.009% | 8.779% |
| LOTUSDIS | 1,000 | 59.735% | 38.087% | 36.091% | 35.497% |
| FLEURS อังกฤษ · full 647 | 647 | 89.254% | 12.002% | 11.617% | 9.964% |

**4 ชุดเลือก · 3,238 รายการ · 3 โหมด · 12 ผลการรัน · 9,714 คำทำนาย VISAI ใหม่** ไม่รวม warm-up และไม่รวมชุดอังกฤษ 100 คลิปที่คัดจากผลเต็ม Typhoon/OpenThai เป็นผลเก่าที่นำมาอ้างอิง ไม่ได้รันเพิ่มตอนสร้าง repo

WER คำนวณจากข้อความจริงด้วย profile เดียวกับ baseline ภายในภาษา ไม่ได้แปลงจาก CER เปอร์เซ็นต์ และไม่ตีความ `100 − WER` เป็นอัตราประโยคที่ถูกทั้งหมด [สูตรและตัวอย่าง](metrics-and-methodology.md)

## Normalized CER

| ชุด | Typhoon เดิม | Flash · CTC | Normal · greedy | Performance · beam 4 |
|---|---|---|---|---|
| FLEURS ไทย | 9.201% | 10.204% | 9.542% | 9.486% |
| TVSpeech | 5.797% | 6.282% | 4.837% | 4.756% |
| LOTUSDIS | 49.223% | 31.358% | 28.491% | 28.148% |
| FLEURS อังกฤษ · full 647 | 123.124% | 7.158% | 7.362% | 6.090% |

CER กับ WER อาจจัดอันดับต่างกัน เช่น FLEURS ไทยของ Performance มี WER ต่ำกว่า Typhoon แต่ CER สูงกว่า คะแนนที่ต่ำกว่าจึงต้องระบุ metric เสมอ

## อังกฤษ 100 คลิปที่ตรงกัน

OpenThai เดิมมีเพียง 100 คลิป จึงเทียบกับ VISAI/Typhoon เฉพาะ 100 คลิปที่ตรงกันในตารางนี้ ไม่เทียบตรงกับผลอังกฤษครบ 647 คลิปด้านบน และไม่มีการเรียก VISAI ใหม่เพิ่มอีก 300 ครั้ง

| โมเดล/โหมด | คลิป | WER ↓ | Normalized CER ↓ |
|---|---|---|---|
| Typhoon เดิม | 100 | 94.562% | 111.534% |
| OpenThai 2.1 เดิม | 100 | 10.067% | 5.735% |
| VISAI Flash · CTC | 100 | 12.315% | 7.484% |
| VISAI Normal · greedy | 100 | 9.978% | 6.358% |
| VISAI Performance · beam 4 | 100 | 10.067% | 6.266% |

Normal ต่างจาก Performance/OpenThai เพียง 2 word edits ใน 100 คลิปนี้ ไม่ได้รายงานว่าความต่างมีนัยสำคัญ และอันดับในชุดย่อยอาจต่างจากครบ 647 คลิป

## ความเร็ว VISAI ที่สังเกตได้

| ชุดทดสอบ | Flash · CTC · เท่า realtime ↑ | Normal · greedy · เท่า realtime ↑ | Performance · beam 4 · เท่า realtime ↑ |
|---|---|---|---|
| FLEURS ไทย | 208.11× | 57.66× | 33.07× |
| TVSpeech | 380.41× | 67.02× | 39.59× |
| LOTUSDIS | 32.37× | 21.30× | 14.64× |
| FLEURS อังกฤษ · full 647 | 164.10× | 51.48× | 31.49× |

| ชุด | โหมด | RTF ↓ | Median/คลิป (s) | p95/คลิป (s) |
|---|---|---|---|---|
| FLEURS ไทย | Flash · CTC | 0.0048 | 0.057 | 0.076 |
| FLEURS ไทย | Normal · greedy | 0.0173 | 0.200 | 0.340 |
| FLEURS ไทย | Performance · beam 4 | 0.0302 | 0.354 | 0.619 |
| TVSpeech | Flash · CTC | 0.0026 | 0.055 | 0.091 |
| TVSpeech | Normal · greedy | 0.0149 | 0.371 | 0.523 |
| TVSpeech | Performance · beam 4 | 0.0253 | 0.640 | 0.951 |
| LOTUSDIS | Flash · CTC | 0.0309 | 0.053 | 0.058 |
| LOTUSDIS | Normal · greedy | 0.0469 | 0.080 | 0.118 |
| LOTUSDIS | Performance · beam 4 | 0.0683 | 0.117 | 0.191 |
| FLEURS อังกฤษ · full 647 | Flash · CTC | 0.0061 | 0.059 | 0.070 |
| FLEURS อังกฤษ · full 647 | Normal · greedy | 0.0194 | 0.184 | 0.291 |
| FLEURS อังกฤษ · full 647 | Performance · beam 4 | 0.0318 | 0.314 | 0.520 |

RTF = ผลรวมเวลาคำขอ / ผลรวมความยาวเสียง วัด HTTP ทีละคลิปหลัง warm-up สองคำขอต่อชุด/โหมด ไม่รวมโหลดโมเดล ดาวน์โหลดข้อมูล preflight หรือ scoring เครื่อง GB10 มีโหลดร่วมและใช้ shared full encoder จึงไม่ใช่ concurrent throughput, cold start, streaming latency หรือ SLA [หลักฐานเวลาและ log](speed-and-logs.md)

## S / D / I

| ชุด | โหมด | คำ reference | แทน S | ขาด D | เพิ่ม I |
|---|---|---|---|---|---|
| FLEURS ไทย | Flash · CTC | 26,624 | 2,623 | 415 | 1,879 |
| FLEURS ไทย | Normal · greedy | 26,624 | 2,278 | 380 | 1,601 |
| FLEURS ไทย | Performance · beam 4 | 26,624 | 2,238 | 392 | 1,541 |
| TVSpeech | Flash · CTC | 36,563 | 1,939 | 1,322 | 733 |
| TVSpeech | Normal · greedy | 36,563 | 1,875 | 691 | 728 |
| TVSpeech | Performance · beam 4 | 36,563 | 1,832 | 686 | 692 |
| LOTUSDIS | Flash · CTC | 6,564 | 988 | 1,362 | 150 |
| LOTUSDIS | Normal · greedy | 6,564 | 1,245 | 948 | 176 |
| LOTUSDIS | Performance · beam 4 | 6,564 | 1,224 | 943 | 163 |
| FLEURS อังกฤษ · full 647 | Flash · CTC | 14,573 | 1,223 | 228 | 298 |
| FLEURS อังกฤษ · full 647 | Normal · greedy | 14,573 | 1,000 | 131 | 562 |
| FLEURS อังกฤษ · full 647 | Performance · beam 4 | 14,573 | 972 | 129 | 351 |

## คำทำนายที่ไม่ตัดออกจากคะแนน

| ชุด | โหมด | คำทำนายว่าง (คลิป) | WER >100% (คลิป) |
|---|---|---|---|
| FLEURS ไทย | Flash · CTC | 0 | 12 |
| FLEURS ไทย | Normal · greedy | 0 | 8 |
| FLEURS ไทย | Performance · beam 4 | 0 | 8 |
| TVSpeech | Flash · CTC | 0 | 0 |
| TVSpeech | Normal · greedy | 0 | 0 |
| TVSpeech | Performance · beam 4 | 0 | 0 |
| LOTUSDIS | Flash · CTC | 61 | 6 |
| LOTUSDIS | Normal · greedy | 7 | 14 |
| LOTUSDIS | Performance · beam 4 | 3 | 13 |
| FLEURS อังกฤษ · full 647 | Flash · CTC | 0 | 0 |
| FLEURS อังกฤษ · full 647 | Normal · greedy | 0 | 2 |
| FLEURS อังกฤษ · full 647 | Performance · beam 4 | 0 | 1 |

ทั้งหมดเป็นผลจาก request ที่สำเร็จ จำนวนคำทำนายว่างไม่ใช่จำนวน request ล้มเหลว ค่า WER เกิน 100% เพียงอย่างเดียวยังไม่พิสูจน์ว่าถอดซ้ำ [ตัวอย่างและข้อท้าทาย](challenges.md)

## หลักฐานรายชุด

ไฟล์ raw/derived ที่คัดมาเก็บ bytes เดิม รวม path ของเครื่องต้นทางใน metadata ใช้ catalog สำหรับเส้นทาง public ปัจจุบัน ไม่ต้องสร้างโฟลเดอร์ชื่อเดียวกับเครื่องต้นทาง [ที่มาและขอบเขต](data-provenance.md)

### FLEURS ไทย

- [Manifest](../data/manifests/fleurs-th.json)
- [Typhoon เดิม · raw](../data/baselines/typhoon-thai/raw/fleurs-th.json) · [WER/token](../data/baselines/typhoon-thai/wer/fleurs-th.json)
- [VISAI Flash · CTC · raw](../data/runs/2026-12-28/thai/raw/flash/fleurs-th.json) · [WER/token](../data/derived/thai/wer/flash/fleurs-th.json) · [journal](../data/runs/2026-12-28/thai/raw/flash/fleurs-th.progress.jsonl)
- [VISAI Normal · greedy · raw](../data/runs/2026-12-28/thai/raw/normal/fleurs-th.json) · [WER/token](../data/derived/thai/wer/normal/fleurs-th.json) · [journal](../data/runs/2026-12-28/thai/raw/normal/fleurs-th.progress.jsonl)
- [VISAI Performance · beam 4 · raw](../data/runs/2026-12-28/thai/raw/performance/fleurs-th.json) · [WER/token](../data/derived/thai/wer/performance/fleurs-th.json) · [journal](../data/runs/2026-12-28/thai/raw/performance/fleurs-th.progress.jsonl)

### TVSpeech

- [Manifest](../data/manifests/tvspeech.json)
- [Typhoon เดิม · raw](../data/baselines/typhoon-thai/raw/tvspeech.json) · [WER/token](../data/baselines/typhoon-thai/wer/tvspeech.json)
- [VISAI Flash · CTC · raw](../data/runs/2026-12-28/thai/raw/flash/tvspeech.json) · [WER/token](../data/derived/thai/wer/flash/tvspeech.json) · [journal](../data/runs/2026-12-28/thai/raw/flash/tvspeech.progress.jsonl)
- [VISAI Normal · greedy · raw](../data/runs/2026-12-28/thai/raw/normal/tvspeech.json) · [WER/token](../data/derived/thai/wer/normal/tvspeech.json) · [journal](../data/runs/2026-12-28/thai/raw/normal/tvspeech.progress.jsonl)
- [VISAI Performance · beam 4 · raw](../data/runs/2026-12-28/thai/raw/performance/tvspeech.json) · [WER/token](../data/derived/thai/wer/performance/tvspeech.json) · [journal](../data/runs/2026-12-28/thai/raw/performance/tvspeech.progress.jsonl)

### LOTUSDIS

- [Manifest](../data/manifests/lotusdis-1000.json)
- [Typhoon เดิม · raw](../data/baselines/typhoon-thai/raw/lotusdis-1000.json) · [WER/token](../data/baselines/typhoon-thai/wer/lotusdis-1000.json)
- [VISAI Flash · CTC · raw](../data/runs/2026-12-28/thai/raw/flash/lotusdis-1000.json) · [WER/token](../data/derived/thai/wer/flash/lotusdis-1000.json) · [journal](../data/runs/2026-12-28/thai/raw/flash/lotusdis-1000.progress.jsonl)
- [VISAI Normal · greedy · raw](../data/runs/2026-12-28/thai/raw/normal/lotusdis-1000.json) · [WER/token](../data/derived/thai/wer/normal/lotusdis-1000.json) · [journal](../data/runs/2026-12-28/thai/raw/normal/lotusdis-1000.progress.jsonl)
- [VISAI Performance · beam 4 · raw](../data/runs/2026-12-28/thai/raw/performance/lotusdis-1000.json) · [WER/token](../data/derived/thai/wer/performance/lotusdis-1000.json) · [journal](../data/runs/2026-12-28/thai/raw/performance/lotusdis-1000.progress.jsonl)

### FLEURS อังกฤษ · full 647

- [Manifest](../data/manifests/fleurs-en-us-full.json)
- [Typhoon เดิม · raw](../data/baselines/typhoon-english-full647/raw.json) · [WER/token](../data/baselines/typhoon-english-full647/wer.json)
- [VISAI Flash · CTC · raw](../data/runs/2026-12-28/english/raw/flash/fleurs-en-us.json) · [WER/token](../data/derived/english/wer/flash/fleurs-en-us.json) · [journal](../data/runs/2026-12-28/english/raw/flash/fleurs-en-us.progress.jsonl)
- [VISAI Normal · greedy · raw](../data/runs/2026-12-28/english/raw/normal/fleurs-en-us.json) · [WER/token](../data/derived/english/wer/normal/fleurs-en-us.json) · [journal](../data/runs/2026-12-28/english/raw/normal/fleurs-en-us.progress.jsonl)
- [VISAI Performance · beam 4 · raw](../data/runs/2026-12-28/english/raw/performance/fleurs-en-us.json) · [WER/token](../data/derived/english/wer/performance/fleurs-en-us.json) · [journal](../data/runs/2026-12-28/english/raw/performance/fleurs-en-us.progress.jsonl)

- [ชุดอังกฤษ 100 คลิป](../data/catalog.json) · [สรุปที่ตรวจแล้ว](../data/summary.json)
- [Hashes ของข้อมูล](../data/ARTIFACTS.sha256) · [ที่มาของสำเนา](../data/provenance/copied-artifacts.json)

[วิธีตรวจซ้ำโดยไม่ใช้ GPU และทดลองใหม่](reproduce.md) · [LOTUSDIS แยกไมค์/ผู้พูด](lotusdis-breakdown.md)
