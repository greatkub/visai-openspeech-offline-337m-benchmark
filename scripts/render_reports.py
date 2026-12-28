#!/usr/bin/env python3
"""Render public educational tables from the preserved catalog artifacts."""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re
import statistics

ROOT = Path(__file__).resolve().parents[1]
MODES = [('Flash · CTC', 'flash'), ('Normal · greedy', 'normal'), ('Performance · beam 4', 'performance')]
MICS = [('lav123', 'Lavalier / ไมค์หนีบปก', 'ประมาณ 12–15 ซม.', 'near'),
        ('con123', 'Condenser', 'ประมาณ 0.5 เมตร*', 'near'),
        ('jbl', 'อุปกรณ์ JBL บนโต๊ะ', 'ประมาณ 2 เมตร', 'far'),
        ('bt3m', 'Bluetooth speakerphone', '3 เมตร', 'far'),
        ('bt10m', 'Bluetooth speakerphone', '10 เมตร', 'far')]


def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


def table(headers, rows):
    return '\n'.join(['| ' + ' | '.join(headers) + ' |', '|' + '---|' * len(headers)] +
                     ['| ' + ' | '.join(map(str, row)) + ' |' for row in rows])


def load_runs(catalog):
    records = []
    for selection in catalog['selections']:
        baseline = {'raw': read(selection['baseline']['raw']), 'wer': read(selection['baseline']['wer'])}
        modes = {}
        for run in selection['runs']:
            raw, wer = read(run['raw']), read(run['wer'])
            if hashlib.sha256((ROOT / run['raw']).read_bytes()).hexdigest() != wer['source_sha256']:
                raise ValueError(f'Raw checksum differs: {run["raw"]}')
            if len(raw['samples']) != selection['count'] or wer['summary']['samples'] != selection['count']:
                raise ValueError('Selection count differs')
            if raw['summary']['model'] != catalog['model'] or raw['meta']['deployment_mode'] != run['mode']:
                raise ValueError('Model/mode differs')
            modes[run['mode']] = {'raw': raw, 'wer': wer, 'paths': run}
        if set(modes) != {mode for _, mode in MODES}:
            raise ValueError('Expected all three modes')
        records.append((selection, baseline, modes))
    if len(records) != 4 or sum(s['count'] for s, _, _ in records) != 3238:
        raise ValueError('Expected four selections / 3,238 selected rows')
    return records


def render_lotus(selection, baseline, modes):
    raw = modes['flash']['raw']['samples']
    if len(raw) != 1000 or {row['mic'] for row in raw} != {m[0] for m in MICS}:
        raise ValueError('LOTUSDIS selection differs')
    counts = Counter(len(row['speaker_id'].split('&')) for row in raw)
    speakers = {p for row in raw for p in row['speaker_id'].split('&')}
    total = math.fsum(row['duration_seconds'] for row in raw)
    composition = []
    for mic, *_ in MICS:
        rows = [r for r in raw if r['mic'] == mic]
        single = sum('&' not in r['speaker_id'] for r in rows)
        composition.append((f'`{mic}`', len(rows), single, len(rows)-single,
                            f"{math.fsum(r['duration_seconds'] for r in rows):.2f}"))
    text = ['# LOTUSDIS: 1,000 คลิปของเราประกอบด้วยอะไร', '',
            'หน้านี้นับจาก manifest และผลจริงที่คงไว้ ไม่ได้สุ่มใหม่หรือรันโมเดลเพิ่ม ป้ายไมค์และผู้พูดใช้วิเคราะห์หลังถอดเสียง ไม่ได้ส่งให้โมเดล', '',
            '## ป้ายไมค์และระยะ', '',
            'ระยะอ้างอิง [README ทางการ: Device layout & splits](https://github.com/CAI-NECTEC/LOTUSDIS#device-layout--splits) เป็นการจัดวางโดยประมาณ ไม่ใช่การวัดระยะทุกคลิปในไฟล์ผล', '',
            table(['ป้าย', 'อุปกรณ์', 'ระยะโดยประมาณ', 'กลุ่ม'],
                  [(f'`{mic}`', name, distance, 'ใกล้' if zone == 'near' else 'ไกล') for mic, name, distance, zone in MICS]), '',
            '*README ระบุ condenser ประมาณ 0.5 เมตร แต่ [paper §3.2](https://arxiv.org/html/2509.18722v1#S3.SS2) เขียนรวม lavalier/condenser ว่า 12–15 ซม. จึงแสดงตาม README พร้อมหมายเหตุ ไม่ถือว่า metadata รายคลิปยืนยันระยะนี้', '',
            'Paper อธิบายอุปกรณ์จริง 9 ตัว แต่ข้อมูลที่ใช้มี 5 ป้าย เลข `123` ใน `lav123`/`con123` ไม่ใช่ระยะ 1–3 เมตร แหล่งที่ตรวจยังไม่อธิบายวิธีรวม/เลือกช่องละเอียดพอ จึงไม่สมมติว่าเป็นการเฉลี่ยหรือผสมเสียงแบบใด', '',
            '## จำนวนตามไมค์', '', table(['ไมค์', 'คลิป', 'ป้ายคนเดียว', 'ป้ายหลายคน', 'เสียงสะสม (s)'], composition), '',
            f'รวมไมค์ใกล้ **403 คลิป** และไมค์ไกล **597 คลิป** เสียงสะสม **{total:,.2f} วินาที** สั้นสุด {min(r["duration_seconds"] for r in raw):.2f} วินาที, มัธยฐาน {statistics.median(r["duration_seconds"] for r in raw):.2f} วินาที, ยาวสุด {max(r["duration_seconds"] for r in raw):.2f} วินาที เวลานี้นับทุกแถวข้ามไมค์ ไม่ใช่เวลาประชุมอิสระรวม', '',
            '## ผู้พูดตามป้าย', '', table(['รหัสผู้พูดต่อคลิป', 'คลิป', 'สัดส่วนคลิป'],
                                     [(n, counts[n], f'{counts[n]/10:.1f}%') for n in (1, 2, 3)]), '',
            f'พบ **{len(speakers)} รหัสผู้พูดที่ไม่ซ้ำกัน** หลังแยก `speaker_id` ด้วย `&` กลุ่มหลายผู้พูดรวม {counts[2]+counts[3]} คลิป สัดส่วนนี้ไม่ใช่เปอร์เซ็นต์เวลาพูดซ้อน และไม่ใช่ผลวัด speaker diarization/DER', '',
            '## WER ตามไมค์', '',
            table(['ไมค์', 'คลิป', 'Typhoon เดิม', *[name for name, _ in MODES]],
                  [(f'`{mic}`', baseline['wer']['by_mic'][mic]['samples'],
                    f"{baseline['wer']['by_mic'][mic]['wer']*100:.3f}%",
                    *[f"{modes[mode]['wer']['by_mic'][mic]['wer']*100:.3f}%" for _, mode in MODES]) for mic, *_ in MICS]), '',
            '## แยกไมค์พร้อมป้ายผู้พูด', '',
            table(['ไมค์', 'ป้าย', 'คลิป', *[name for name, _ in MODES]],
                  [(f'`{mic}`', 'คนเดียว' if group == 'single_speaker' else 'หลายคน',
                    modes['flash']['wer']['by_mic_and_overlap'][f'{mic}/{group}']['samples'],
                    *[f"{modes[mode]['wer']['by_mic_and_overlap'][f'{mic}/{group}']['wer']*100:.3f}%" for _, mode in MODES])
                   for mic, *_ in MICS for group in ('single_speaker', 'overlap')]), '',
            'WER แต่ละกลุ่มคือผลรวม word edits หารคำ reference ของกลุ่ม ไม่ใช่ค่าเฉลี่ยเปอร์เซ็นต์รายคลิป จึงเกิน 100% ได้เมื่อมีคำเพิ่มมากเมื่อเทียบกับ reference สั้น', '',
            '## ข้อจำกัด', '',
            '- 1,000 แถวไม่ใช่ 1,000 การประชุมอิสระ เหตุการณ์เดียวกันอาจถูกบันทึกผ่านหลายอุปกรณ์',
            '- สุ่ม 1,000 จาก 27,580 แถวด้วย seed `20260816` ไม่ได้บังคับให้ทุกไมค์มีจำนวนเท่ากันหรือจับประโยคเดียวกันครบทุกระยะ',
            '- อุปกรณ์ ระยะ เนื้อหา ห้อง และผู้พูดเปลี่ยนพร้อมกัน จึงพิสูจน์ผลของระยะเพียงอย่างเดียวไม่ได้',
            '- `overlap` เป็นกลุ่มจากป้ายหลายรหัสผู้พูด ไม่ได้วัดสัดส่วนเวลาพูดซ้อนใหม่จาก waveform', '',
            f'- [Manifest](../{selection["manifest"]})',
            *[f'- [{name} · raw](../{modes[mode]["paths"]["raw"]}) · [WER/token/กลุ่มย่อย](../{modes[mode]["paths"]["wer"]})' for name, mode in MODES], '',
            '[ผลเต็ม](results.md) · [ข้อท้าทาย](challenges.md) · [ที่มา](data-provenance.md)', '',
            'ตารางสร้างด้วย `python3 scripts/render_reports.py` จาก JSON และตรวจด้วย `--check` ระยะไมค์เป็นคำอธิบายจากต้นทาง แยกจากสถิติที่นับจากผลของเรา', '']
    return '\n'.join(text)


def render():
    catalog = read('data/catalog.json')
    records = load_runs(catalog)
    main = table(['ชุดทดสอบ', 'คลิป', 'Typhoon เดิม WER ↓', *[f'VISAI {name} WER ↓' for name, _ in MODES]],
                 [(s['label'], f"{s['count']:,}", f"{b['wer']['summary']['wer']*100:.3f}%",
                   *[f"{m[mode]['wer']['summary']['wer']*100:.3f}%" for _, mode in MODES]) for s, b, m in records])
    speed = table(['ชุดทดสอบ', *[f'{name} · เท่า realtime ↑' for name, _ in MODES]],
                  [(s['label'], *[f"{m[mode]['raw']['summary']['audio_seconds_per_wall_second']:.2f}×" for _, mode in MODES])
                   for s, _, m in records])
    report = ['# ผล VISAI OpenSpeech Offline 337M', '', main, '',
              '**4 ชุดเลือก · 3,238 รายการ · 3 โหมด · 12 ผลการรัน · 9,714 คำทำนาย VISAI ใหม่** ไม่รวม warm-up และไม่รวมชุดอังกฤษ 100 คลิปที่คัดจากผลเต็ม Typhoon/OpenThai เป็นผลเก่าที่นำมาอ้างอิง ไม่ได้รันเพิ่มตอนสร้าง repo', '',
              'WER คำนวณจากข้อความจริงด้วย profile เดียวกับ baseline ภายในภาษา ไม่ได้แปลงจาก CER เปอร์เซ็นต์ และไม่ตีความ `100 − WER` เป็นอัตราประโยคที่ถูกทั้งหมด [สูตรและตัวอย่าง](metrics-and-methodology.md)', '',
              '## Normalized CER', '',
              table(['ชุด', 'Typhoon เดิม', *[name for name, _ in MODES]],
                    [(s['label'], f"{b['raw']['summary']['normalized_cer']*100:.3f}%",
                      *[f"{m[mode]['raw']['summary']['normalized_cer']*100:.3f}%" for _, mode in MODES]) for s, b, m in records]), '',
              'CER กับ WER อาจจัดอันดับต่างกัน เช่น FLEURS ไทยของ Performance มี WER ต่ำกว่า Typhoon แต่ CER สูงกว่า คะแนนที่ต่ำกว่าจึงต้องระบุ metric เสมอ', '',
              '## อังกฤษ 100 คลิปที่ตรงกัน', '',
              'OpenThai เดิมมีเพียง 100 คลิป จึงเทียบกับ VISAI/Typhoon เฉพาะ 100 คลิปที่ตรงกันในตารางนี้ ไม่เทียบตรงกับผลอังกฤษครบ 647 คลิปด้านบน และไม่มีการเรียก VISAI ใหม่เพิ่มอีก 300 ครั้ง', '']
    pair = catalog['paired100']
    pair_rows = [(entry['label'], 100, f"{read(entry['wer'])['summary']['wer']*100:.3f}%",
                  f"{read(entry['raw'])['summary']['normalized_cer']*100:.3f}%") for entry in pair['baselines']]
    for run in pair['runs']:
        name = next(n for n, mode in MODES if mode == run['mode'])
        pair_rows.append((f'VISAI {name}', 100, f"{read(run['wer'])['summary']['wer']*100:.3f}%",
                          f"{read(run['raw'])['summary']['normalized_cer']*100:.3f}%"))
    report += [table(['โมเดล/โหมด', 'คลิป', 'WER ↓', 'Normalized CER ↓'], pair_rows), '',
               'Normal ต่างจาก Performance/OpenThai เพียง 2 word edits ใน 100 คลิปนี้ ไม่ได้รายงานว่าความต่างมีนัยสำคัญ และอันดับในชุดย่อยอาจต่างจากครบ 647 คลิป', '',
               '## ความเร็ว VISAI ที่สังเกตได้', '', speed, '',
               table(['ชุด', 'โหมด', 'RTF ↓', 'Median/คลิป (s)', 'p95/คลิป (s)'],
                     [(s['label'], name, f"{m[mode]['raw']['summary']['real_time_factor']:.4f}",
                       f"{m[mode]['raw']['summary']['latency_p50_seconds']:.3f}", f"{m[mode]['raw']['summary']['latency_p95_seconds']:.3f}")
                      for s, _, m in records for name, mode in MODES]), '',
               'RTF = ผลรวมเวลาคำขอ / ผลรวมความยาวเสียง วัด HTTP ทีละคลิปหลัง warm-up สองคำขอต่อชุด/โหมด ไม่รวมโหลดโมเดล ดาวน์โหลดข้อมูล preflight หรือ scoring เครื่อง GB10 มีโหลดร่วมและใช้ shared full encoder จึงไม่ใช่ concurrent throughput, cold start, streaming latency หรือ SLA [หลักฐานเวลาและ log](speed-and-logs.md)', '',
               '## S / D / I', '',
               table(['ชุด', 'โหมด', 'คำ reference', 'แทน S', 'ขาด D', 'เพิ่ม I'],
                     [(s['label'], name, *[f"{m[mode]['wer']['summary'][key]:,}" for key in
                                          ('reference_words', 'substitutions', 'deletions', 'insertions')])
                      for s, _, m in records for name, mode in MODES]), '',
               '## คำทำนายที่ไม่ตัดออกจากคะแนน', '',
               table(['ชุด', 'โหมด', 'คำทำนายว่าง (คลิป)', 'WER >100% (คลิป)'],
                     [(s['label'], name, sum(not row['hypothesis'].strip() for row in m[mode]['raw']['samples']),
                       sum(row['wer'] is not None and row['wer'] > 1 for row in m[mode]['wer']['samples']))
                      for s, _, m in records for name, mode in MODES]), '',
               'ทั้งหมดเป็นผลจาก request ที่สำเร็จ จำนวนคำทำนายว่างไม่ใช่จำนวน request ล้มเหลว ค่า WER เกิน 100% เพียงอย่างเดียวยังไม่พิสูจน์ว่าถอดซ้ำ [ตัวอย่างและข้อท้าทาย](challenges.md)', '',
               '## หลักฐานรายชุด', '',
               'ไฟล์ raw/derived ที่คัดมาเก็บ bytes เดิม รวม path ของเครื่องต้นทางใน metadata ใช้ catalog สำหรับเส้นทาง public ปัจจุบัน ไม่ต้องสร้างโฟลเดอร์ชื่อเดียวกับเครื่องต้นทาง [ที่มาและขอบเขต](data-provenance.md)', '']
    for s, baseline, modes in records:
        report += [f'### {s["label"]}', '', f'- [Manifest](../{s["manifest"]})',
                   f'- [Typhoon เดิม · raw](../{s["baseline"]["raw"]}) · [WER/token](../{s["baseline"]["wer"]})']
        report += [f'- [VISAI {name} · raw](../{modes[mode]["paths"]["raw"]}) · [WER/token](../{modes[mode]["paths"]["wer"]}) · [journal](../{modes[mode]["paths"]["journal"]})' for name, mode in MODES]
        report += ['']
    report += ['- [ชุดอังกฤษ 100 คลิป](../data/catalog.json) · [สรุปที่ตรวจแล้ว](../data/summary.json)',
               '- [Hashes ของข้อมูล](../data/ARTIFACTS.sha256) · [ที่มาของสำเนา](../data/provenance/copied-artifacts.json)', '',
               '[วิธีตรวจซ้ำโดยไม่ใช้ GPU และทดลองใหม่](reproduce.md) · [LOTUSDIS แยกไมค์/ผู้พูด](lotusdis-breakdown.md)', '']
    readme = (ROOT / 'README.md').read_text(encoding='utf-8')
    for marker, content in [('RESULTS', main), ('SPEED', speed)]:
        start, end = f'<!-- {marker}:START -->', f'<!-- {marker}:END -->'
        if readme.count(start) != 1 or readme.count(end) != 1:
            raise ValueError(f'README marker pair missing: {marker}')
        readme = re.sub(re.escape(start) + r'.*?' + re.escape(end), lambda _: start + '\n' + content + '\n' + end, readme, flags=re.S)
    lotus = next(record for record in records if record[0]['key'] == 'lotusdis-1000')
    return {'README.md': readme, 'docs/results.md': '\n'.join(report), 'docs/lotusdis-breakdown.md': render_lotus(*lotus)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    try:
        for relative, content in render().items():
            path = ROOT / relative
            if args.check:
                if path.read_text(encoding='utf-8') != content:
                    raise ValueError(f'Generated document differs: {relative}')
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding='utf-8')
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise SystemExit(f'Report failed: {error}') from error
    print('Verified public reports from catalog artifacts.' if args.check else 'Rendered public reports from preserved measurements.')


if __name__ == '__main__':
    main()
