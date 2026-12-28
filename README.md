# VISAI OpenSpeech Offline 337M — Thai & English benchmark

Benchmark ของ **[`VISAI-AI/visai-openspeech-offline-flash-preview`](https://huggingface.co/VISAI-AI/visai-openspeech-offline-flash-preview)** พร้อมคำทำนายรายคลิป สูตรคะแนน และคำอธิบายภาษาไทยสำหรับคนที่ต้องการเลือกใช้โมเดลหรืออ่านผลทดสอบให้เข้าใจ

ใช้ผลที่รันจริงไว้แล้วบนเสียงไทยและอังกฤษ **3,238 รายการ × 3 โหมด = 9,714 คำทำนายใหม่** การจัดทำ repo นี้ไม่ได้รันโมเดลเพิ่มหรือแก้คำทำนาย [ผลเต็ม](docs/results.md) · [แต่ละชุดใช้ทดสอบอะไร](docs/benchmarks-explained.md) · [ข้อท้าทายจากผลจริง](docs/challenges.md)

## หนึ่ง checkpoint เลือกได้สามโหมด

แม้ชื่อ checkpoint มีคำว่า `flash` แต่โมเดลชุดเดียวรองรับทั้งสามโหมดผ่าน [inference server ทางการ](https://github.com/visai-ai/visai-openspeech-inference-server)

| โหมด | วิธีถอดเสียง | เหมาะกับการพิจารณาอะไร |
|---|---|---|
| Flash | CTC greedy | ความเร็วและต้นทุน; ต้องดูคำที่ตกหล่นและคลิปสั้น |
| Normal | Attention decoder · greedy | สมดุลระหว่างข้อผิดพลาดกับเวลาคำขอ |
| Performance | Attention decoder · beam 4 | ลดข้อผิดพลาดโดยยอมใช้เวลามากขึ้น |

ผลด้านล่างเป็นการทดสอบ **offline** รับไฟล์เสียงเต็มแต่ละคลิป รุ่น streaming เป็นอีก checkpoint และไม่ได้ทดสอบใน repo นี้

## แต่ละชุดช่วยตอบคำถามอะไร

| ชุด | รายการที่ใช้ | ใช้ดูอะไร | ขอบเขต |
|---|---:|---|---|
| FLEURS ไทย | 1,021 | ถอดเสียงคนอ่านประโยคไทย | ครบ test split; ยังไม่แทนเสียงประชุม |
| TVSpeech | 570 | เสียงวิดีโอไทย ชื่อเฉพาะ และศัพท์เฉพาะ | ครบ test split ของโดเมนสื่อ |
| [LOTUSDIS](docs/lotusdis-breakdown.md) | 1,000 | เสียงสนทนา ไมค์ใกล้/ไกล และป้ายหลายผู้พูด | ตัวอย่างจาก test split; วัด ASR รายคลิป |
| FLEURS อังกฤษ | 647 | ถอดเสียงอ่านอังกฤษเป็นภาษาอังกฤษ | ครบ `en_us/test`; ไม่ครอบคลุมประชุมหรือทุกสำเนียง |

รวม **3 แหล่งข้อมูล · 4 ชุดเลือก · 2 ภาษา** LOTUSDIS มีไมค์ใกล้ 403 คลิป ไมค์ไกล 597 คลิป และป้ายหลายผู้พูด 272 คลิป แถวจากหลายไมค์อาจบันทึกเหตุการณ์เดียวกัน จึงไม่ใช่ 1,000 การประชุมอิสระ [ดูองค์ประกอบและระยะของแต่ละไมค์](docs/lotusdis-breakdown.md)

## ผล WER: ต้องแก้กี่คำ

**WER ต่ำกว่า = จำนวนการแก้คำต่อคำอ้างอิงน้อยกว่า** ใช้ tokenizer และ normalization เดียวกันภายในแต่ละภาษา ผลรวมคำนวณจาก edits ทั้งชุด ไม่เฉลี่ยเปอร์เซ็นต์รายคลิป

<!-- RESULTS:START -->
| ชุดทดสอบ | คลิป | Typhoon เดิม WER ↓ | VISAI Flash · CTC WER ↓ | VISAI Normal · greedy WER ↓ | VISAI Performance · beam 4 WER ↓ |
|---|---|---|---|---|---|
| FLEURS ไทย | 1,021 | 16.620% | 18.468% | 15.997% | 15.666% |
| TVSpeech | 570 | 10.907% | 10.924% | 9.009% | 8.779% |
| LOTUSDIS | 1,000 | 59.735% | 38.087% | 36.091% | 35.497% |
| FLEURS อังกฤษ · full 647 | 647 | 89.254% | 12.002% | 11.617% | 9.964% |
<!-- RESULTS:END -->

Typhoon เป็น **ผลเดิมที่เก็บไว้** บนชุดเลือกตรงกัน ไม่ได้รันใหม่พร้อม VISAI ในรอบนี้ Performance ได้ WER รวมต่ำสุดในตาราง แต่ไม่ได้ดีกว่าทุก metric หรือทุกกลุ่มย่อย [CER, S/D/I และผลแยกไมค์](docs/results.md)

**CER เปอร์เซ็นต์แปลงเป็น WER เปอร์เซ็นต์โดยตรงไม่ได้** ต้องคำนวณจาก reference และคำทำนายจริง เช่น FLEURS ไทยของ VISAI Performance มี WER ต่ำกว่า Typhoon เดิม แต่ normalized CER สูงกว่า [อ่านสูตรพร้อมตัวอย่าง](docs/metrics-and-methodology.md)

## ความเร็วที่วัดได้

ตัวเลขเป็น **ความยาวเสียงรวม / เวลาคำขอ HTTP รวม** หลัง warm-up ส่งทีละคลิป เช่น 10× realtime หมายถึงเสียง 60 วินาทีใช้เวลาคำขอประมาณ 6 วินาทีตามวิธีวัดนี้

<!-- SPEED:START -->
| ชุดทดสอบ | Flash · CTC · เท่า realtime ↑ | Normal · greedy · เท่า realtime ↑ | Performance · beam 4 · เท่า realtime ↑ |
|---|---|---|---|
| FLEURS ไทย | 208.11× | 57.66× | 33.07× |
| TVSpeech | 380.41× | 67.02× | 39.59× |
| LOTUSDIS | 32.37× | 21.30× | 14.64× |
| FLEURS อังกฤษ · full 647 | 164.10× | 51.48× | 31.49× |
<!-- SPEED:END -->

วัดบน GB10 ที่มีบริการอื่นทำงานร่วม ใช้กราฟ fp32 โดย CUDA เปิด TF32 ตาม default และแชร์ full encoder ระหว่างโหมด จึงเป็นความเร็วของ deployment รอบนี้ ยังไม่ใช่ผล concurrent users, streaming, cold start หรือ SLA [RTF, median/p95 และ log ที่เก็บไว้](docs/speed-and-logs.md)

## อังกฤษ 647 คลิปกับ 100 คลิปต่างกันอย่างไร

ผลหลักใช้ FLEURS อังกฤษครบ **647 คลิป** ส่วน OpenThai เดิมมีผล **100 คลิป** เราจึงคัด 100 คลิปที่ตรงกันจากผล VISAI เต็มชุดมาทำตารางเปรียบเทียบแยก โดยไม่เรียกโมเดลเพิ่มและไม่ปนคะแนนคนละจำนวนคลิป [ตารางที่จับคู่กันจริง](docs/results.md#อังกฤษ-100-คลิปที่ตรงกัน)

## จุดที่ควรอ่านก่อนเลือกใช้

- **เสียงประชุมยังยาก:** ดู LOTUSDIS แยกไมค์และป้ายผู้พูด ไม่ใช้คะแนนเสียงอ่านแทนงานประชุม
- **ความเร็วมีสิ่งแลกเปลี่ยน:** Flash มีคำทำนายว่าง 61/1,000 คลิปใน LOTUSDIS เทียบกับ Normal 7 และ Performance 3; ทั้งหมดยังอยู่ในคะแนน
- **คะแนนรวมซ่อนกลุ่มย่อย:** LOTUSDIS ไมค์ `lav123` มี WER ของ Normal ต่ำกว่า Performance แม้คะแนนรวมทั้งชุดจะเป็นอีกลำดับ
- **ตัวเลขกับคำอ่านยังต่างกัน:** `34` กับ `สามสิบสี่` ไม่ถูกทำให้เท่ากันตาม scorer นี้ การเปลี่ยนกติกาให้เปอร์เซ็นต์ลดลงไม่ได้แปลว่าโมเดลดีขึ้น

[ข้อท้าทายพร้อมหลักฐาน](docs/challenges.md) · [ขอบเขตที่ผลนี้ใช้ตอบได้](docs/data-provenance.md)

## ตรวจคะแนนซ้ำได้โดยไม่ใช้ GPU

```bash
git clone https://github.com/greatkub/visai-openspeech-offline-337m-benchmark.git
cd visai-openspeech-offline-337m-benchmark
python3.12 -m venv .venv
.venv/bin/pip install -r requirements-wer.txt -r requirements-validation.txt
make verify PYTHON=.venv/bin/python
```

ตรวจ hashes, ชุดคลิป, คำทำนาย, CER/WER, S/D/I, timing, journals, การคัด 100 คลิป และ JiWER พร้อมตรวจว่าตารางตรงกับ JSON ไม่โหลดเสียงหรือ weights [วิธีตรวจผลและรัน inference ใหม่](docs/reproduce.md)

## โครงสร้างและสิทธิ์

```text
data/catalog.json        ดัชนีเส้นทาง public ของหลักฐานทุกชุด
data/manifests/          รายการคลิปและ reference hashes
data/runs/               คำทำนายจริง เวลารายคลิป และ journals
data/derived/            WER/token/S/D/I และชุดอังกฤษ 100 คลิปที่คัดมา
data/baselines/          ผล Typhoon/OpenThai เดิมที่ใช้อ้างอิง
data/runtime/            environment และ provider settings ที่บันทึกไว้
data/provenance/         ที่มาและ hashes ของไฟล์ต้นฉบับ
benchmark/               สูตรคะแนนและ client สำหรับทดลองใหม่
scripts/                 ตรวจข้อมูลและสร้างตารางจาก JSON
docs/                    คำอธิบาย ผลเต็ม และข้อท้าทาย
```

มีเฉพาะผลข้อความ metric และโค้ด ไม่มีไฟล์เสียงหรือ model weights โค้ด/เอกสารใช้ [MIT](LICENSE) แต่ dataset และโมเดลยังอยู่ภายใต้สิทธิ์ต้นทาง VISAI weights ใช้ **CC BY-SA 4.0** และ official server ใช้ **Apache-2.0** [Attribution และเงื่อนไขของแต่ละแหล่ง](THIRD_PARTY_NOTICES.md)
