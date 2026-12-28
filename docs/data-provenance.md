# ที่มาของข้อมูลและขอบเขตที่ยืนยันได้

Repo นี้จัดผล benchmark ที่รันเสร็จแล้วให้ตรวจและอ่านได้จาก repo เดียว ไม่มีการรัน inference ใหม่เพื่อเผยแพร่ GitHub และไม่มีการแก้ reference หรือคำทำนายเพื่อเปลี่ยนคะแนน

## จำนวนที่ต้องแยกกัน

| รายการ | จำนวน | ความหมาย |
|---|---:|---|
| แหล่งข้อมูล | 3 | FLEURS, TVSpeech, LOTUSDIS |
| ชุดเลือกหลัก | 4 | FLEURS ไทย, TVSpeech, LOTUSDIS 1,000 และ FLEURS อังกฤษ |
| รายการเสียงที่เลือกต่อโหมด | 3,238 | ไทย 2,591 และอังกฤษ 647 |
| โหมด VISAI | 3 | Flash, Normal, Performance |
| ผลรัน / คำทำนาย VISAI ใหม่ | 12 / 9,714 | ทุกโหมดครบทุกชุด ไม่รวม warm-up |

LOTUSDIS เป็นแถวเสียงจากหลายไมค์ บางแถวสัมพันธ์กันผ่านเหตุการณ์และผู้พูด จำนวนรายการไม่ได้หมายถึงจำนวนการประชุมหรือผู้พูดอิสระ

## ชุดข้อมูลและ revision

| ชุด | จำนวนที่ใช้ / upstream test | Manifest | Dataset revision |
|---|---|---|---|
| FLEURS ไทย | 1,021 / 1,021 | [fleurs-th.json](../data/manifests/fleurs-th.json) | `70bb2e84b976b7e960aa89f1c648e09c59f894dd` |
| TVSpeech | 570 / 570 | [tvspeech.json](../data/manifests/tvspeech.json) | `b5cca17eb2933e96badabb96531545ed1f1bc318` |
| LOTUSDIS | 1,000 / 27,580 | [lotusdis-1000.json](../data/manifests/lotusdis-1000.json) | `45145d7ca2286498a31958b35628ab3c1969f808` |
| FLEURS อังกฤษ | 647 / 647 | [fleurs-en-us-full.json](../data/manifests/fleurs-en-us-full.json) | `70bb2e84b976b7e960aa89f1c648e09c59f894dd` |

ใช้ seed `20260816` และลำดับเดิมใน manifest พร้อม SHA-256 ของ reference ทุกแถว ชุดอังกฤษใช้ครบ 647 แถวของ test split และ LOTUSDIS ใช้ 1,000 แถวตามตัวอย่างสุ่มที่ตรึงไว้

ตอนจัดทำ public repo ปรับเฉพาะคำอธิบายในช่อง `note` ของ manifest ภาษาไทยทั้งสามไฟล์ให้ตรงกับขอบเขต VISAI โดยไม่เปลี่ยน indices, reference hashes, seed หรือ dataset revisions ส่วน manifest อังกฤษครบ 647 คลิปคง bytes เดิมไว้ [บันทึกต้นทางและการปรับ metadata](../data/provenance/source-notes.json)

ค่า manifest SHA ใน run identity ของผลต้นฉบับยังเป็น hash ก่อนปรับ `note` การตรวจ repo ใช้บันทึกการเปลี่ยน metadata และ checksum ของไฟล์ที่เผยแพร่ประกอบกัน ไม่อ้างว่า manifest ภาษาไทยทั้งไฟล์ยังเหมือนต้นฉบับทุก byte

## ผล VISAI ที่รันจริง

ใช้ [checkpoint ทางการ](https://huggingface.co/VISAI-AI/visai-openspeech-offline-flash-preview/tree/3305a4c99d3a6d33aa0a28a1faa88b3fd78959f5) revision `3305a4c99d3a6d33aa0a28a1faa88b3fd78959f5` และ [server source](https://github.com/visai-ai/visai-openspeech-inference-server/tree/0e972c61dd02bb498faddd049de19e304f999ffe) commit `0e972c61dd02bb498faddd049de19e304f999ffe` ผลทั้งไทยและอังกฤษรันวันที่ 28 ธ.ค. 2026

Client อ่าน cached audio จาก revision ที่ระบุ ตรวจ reference/order/duration ก่อนส่งและส่ง bytes เดิมครบคลิป เก็บ audio SHA-256 ทุกแถว ทั้งสามโหมดได้รับ bytes ตรงกัน ไม่มีการส่ง reference หรือป้ายผู้พูดให้โมเดล

Raw results, journals และผล WER ที่คัดมาเก็บคำทำนายและค่าเดิมไว้ การย้าย repo ไม่ได้ทำให้ model/server metadata เปลี่ยนเป็นการรันใหม่ [ดัชนีไฟล์สาธารณะ](../data/catalog.json) · [ไฟล์ที่คัดและ hash ต้นทาง](../data/provenance/copied-artifacts.json)

ผู้พัฒนาระบุว่า train splits ของ FLEURS และ LOTUSDIS อยู่ในการฝึกโมเดลนี้ แม้รอบนี้ใช้ test split ผลยังสะท้อนโดเมนที่เกี่ยวข้องกับข้อมูลฝึก ไม่ใช่หลักประกันกับเสียงจากโดเมนใหม่ทุกชนิด

## หลักฐานที่ตรวจซ้ำได้

Raw JSON เก็บ reference, hypothesis, dataset index, duration และ latency ทุกคลิป พร้อม request parameters และผลตอบกลับของ server ส่วน journals เก็บลำดับคำขอและ warm-up ที่ไม่รวมในคะแนนเวลา ไม่มีการตัด request ที่ผิดออกจากผลหลักเงียบ ๆ

ผล WER เก็บ token, S/D/I และโปรไฟล์คะแนนครบ การตรวจใน repo นี้คำนวณ CER/WER และเวลาสรุปซ้ำจากข้อความ ตรวจจำนวนแถวกับ manifest และตรวจ word edit distance ด้วย JiWER แยกจาก implementation หลัก

Audio SHA-256 รายคลิปยืนยันว่าไฟล์เสียงที่บันทึกไว้สำหรับทั้งสามโหมดตรงกัน การตรวจ archive โดยไม่ใช้เสียงไม่ได้เป็นการฟังประเมินหรือวิเคราะห์สาเหตุของเสียงที่ถอดผิดใหม่

## ทำไมบาง metadata ยังมี path ของ workspace เดิม

ไฟล์เดิมบางส่วนมี `source_path`, cache path, command หรือ hash ประกอบของเครื่องที่รันจริง เราคง strings เหล่านี้เป็นประวัติต้นทางเพื่อรักษาสำเนาเดิม ผลที่นำเสนอและตรวจคะแนนใน repo นี้ใช้เฉพาะ VISAI ทั้ง 12 ผลการรัน การตรวจจาก public repo ใช้เส้นทางและ hash ที่ประกาศใน [catalog](../data/catalog.json) ไม่ต้องสร้าง sibling repos หรือโฟลเดอร์ในเครื่องต้นทางตาม path เก่า

## คะแนนผู้พัฒนาเป็นคนละหลักฐาน

เราไม่ได้แปลง CER ใน model card ให้เป็น WER VISAI และไม่ได้ใช้คะแนนอังกฤษทางการแทน FLEURS อังกฤษของเรา ตารางอังกฤษใน [model card](https://huggingface.co/VISAI-AI/visai-openspeech-offline-flash-preview#results) เป็น WER จากอีกเจ็ดชุด ส่วนชุดไทยของผู้พัฒนาใช้ CER ภายใต้ pipeline ของเขา

การตรวจ repo โมเดลและโค้ดทางการก่อนรันไม่พบ raw predictions สำหรับคำนวณ WER ซ้ำในสอง repo นั้น ส่วนเว็บไซต์/API ของ leaderboard ตอบ HTTP 403 ในการตรวจครั้งนั้น จึงไม่อ้างว่าตรวจยืนยันการไม่มี raw predictions ในทุกแหล่งแล้ว

## สิ่งที่แจกจ่าย

เผยแพร่ข้อความอ้างอิง คำทำนาย metric metadata, logs ที่เกี่ยวข้อง และโค้ด ไม่มีไฟล์เสียง model weights หรือ API key Dataset และโมเดลยังคงสิทธิ์ต้นทาง [Third-party notices](../THIRD_PARTY_NOTICES.md) · [กติกาคะแนน](metrics-and-methodology.md) · [ขอบเขตความเร็ว](speed-and-logs.md)
