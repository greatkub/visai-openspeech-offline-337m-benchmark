# อ่านความเร็วและ log ให้ตรงกับสิ่งที่วัด

เวลารายคลิปอยู่ใน raw JSON ครบ **12 ผลการรัน / 9,714 คำทำนายใหม่** พร้อมความยาวเสียง ค่า median/p95 และผลรวมเวลาคำขอ ตารางสร้างจากค่าที่บันทึกไว้ ไม่ใช้ตัวเลข throughput จาก model card แทนผลรอบนี้ [ตารางเต็ม](results.md)

## สูตร

`RTF = ผลรวม latency_seconds / ผลรวม duration_seconds`

`เท่า realtime = ผลรวม duration_seconds / ผลรวม latency_seconds = 1/RTF`

ถ้าเสียงรวม 60 วินาทีใช้เวลาคำขอรวม 6 วินาที จะได้ RTF 0.1 หรือ 10× realtime ส่วน median/p95 เป็นการสรุปเวลาคำขอรายคลิป คลิปต่างความยาวจึงใช้ตีความข้ามชุดอย่างระมัดระวัง

ชื่อ field `audio_seconds_per_wall_second` ใน raw หมายถึงความยาวเสียงหารผลรวมเวลา HTTP requests ไม่ใช่ stopwatch ตั้งแต่เริ่ม job ทั้งหมด

## เวลารวมอะไรบ้าง

| อยู่ในเวลาคำขอ | ไม่อยู่ในเวลาคำขอ |
|---|---|
| ส่ง audio bytes ไป server | โหลด dataset และตรวจ reference/hash ก่อนส่ง |
| Server อ่านเสียง จัดการ sample format และหน้าต่างเสียง | ดาวน์โหลด weights/ข้อมูลและโหลดโมเดล |
| Inference และส่ง response กลับ | Warm-up สองคำขอต่อชุด/โหมด |
| การรอที่เกิดขึ้นภายใน HTTP request นั้น | คำนวณ CER/WER และเขียน journal ฝั่ง client หลัง response |

ทุกรอบส่งคำขอเรียงทีละคลิป ไม่ใช่การวัดหลายผู้ใช้พร้อมกัน ไม่ใช่ streaming และไม่ใช่เวลาจนเห็นคำแรก

## Runtime ที่ใช้จริง

- NVIDIA GB10 บนเครื่อง ARM64 ที่มีบริการอื่นทำงานร่วม
- ONNX Runtime GPU 1.32.0 / CUDA 13.0 / cuDNN 9.19
- โมเดลเป็น fp32 ONNX graphs และ CUDA provider เปิด `use_tf32=1` ตาม default จึงไม่อ้างว่าเป็น strict IEEE FP32 ทุก operation
- โหลด `encoder5` ได้จริง และแชร์ full encoder ระหว่าง CTC กับ decoder
- จำกัด threads ตามที่บันทึกใน environment และใช้ beam 4 สำหรับ Performance

requirements GPU ตัวอย่างของ server ต้นทางใช้ ORT 1.21.1 / CUDA 12 บน x86_64 ซึ่งไม่มี GPU wheel ที่ใช้กับเครื่อง ARM64 นี้ เราจึงบันทึก runtime ที่ปรับใช้ไว้ชัดเจน Source server และ weights ที่ตรึง revision ไม่ได้แก้ไข [ที่มาและไฟล์ยืนยัน](data-provenance.md)

Flash ใน server แบบแชร์ encoder อาจช้ากว่าการเปิดเฉพาะ CTC graph ที่เบากว่า ตัวเลขรอบนี้จึงเป็นผลของ deployment ที่บันทึกไว้ ไม่ใช่ความเร็วสูงสุดที่ทุก deployment ทำได้

## หลักฐานที่เผยแพร่

| หลักฐาน | ตำแหน่ง | ใช้อ่านอะไร |
|---|---|---|
| Raw results และ journals | `data/runs/2026-12-28/{thai,english}/raw/` | เวลาและผลทุกคลิป, warm-up, ลำดับคำขอ, audio hash |
| Runtime environment/lockfile | `data/runtime/{thai,english}/` | library versions และ hardware ที่บันทึกไว้ |
| Loaded engines/provider options | `data/runtime/{thai,english}/` | กราฟ, CUDA providers, TF32 และการแชร์ encoder |
| Client/server logs และ GPU CSV | `data/logs/{thai,english}/` | สถานะการรันและ GPU observations ระดับทั้งเครื่อง |
| Catalog และ checksum | [catalog.json](../data/catalog.json) · [ARTIFACTS.sha256](../data/ARTIFACTS.sha256) | จับคู่ไฟล์และตรวจว่าเปลี่ยนหรือไม่ |

GPU CSV เป็น observations ของทั้งเครื่อง รวมงานอื่นและบางช่วงเตรียมระบบ ไม่ใช่ resource attribution เฉพาะ VISAI บน GB10 ค่า memory บาง field เป็น `N/A` จึงใช้รายงาน peak VRAM ไม่ได้ และการตั้ง memory limit ของ runtime ก็ไม่ใช่การวัด memory ที่ใช้จริง

Server log บางไฟล์ครอบคลุมการเตรียมระบบ การตรวจ health และ pilot ก่อนเริ่มผลหลัก จึงไม่นับจำนวนบรรทัดใน log เป็นจำนวนคลิป benchmark ให้ใช้ raw results และ journals ของชุดที่ระบุใน catalog สำหรับตรวจจำนวนหลัก

## สิ่งที่ใช้สรุปต่อไม่ได้

ผลนี้ยังไม่ใช่ SLA, concurrent throughput, cold-start latency, ความหน่วง streaming หรือพลังงานต่อชั่วโมงเสียง เวลา Typhoon/OpenThai เดิมมาจากคนละช่วงและคนละ runtime; precision ของ Typhoon ไทยเดิมไม่ได้บันทึกครบ จึงไม่ใช่การคุมตัวแปรเพื่อพิสูจน์ความเร็วของตัวโมเดลล้วน ๆ

การวัดระบบใช้งานจริงควรเพิ่มโหลดหลายระดับ อัตราคำขอล้มเหลว เวลา queue และตัวชี้วัดที่ผู้ใช้รับรู้ ภายใต้ hardware/runtime ที่ระบุชัด โดยยังรายงานคุณภาพถอดเสียงควบคู่กัน
