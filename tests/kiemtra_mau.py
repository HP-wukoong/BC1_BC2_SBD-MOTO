"""BỘ FILE MẪU CHUẨN — mỗi lần nâng cấp tool: xuất mọi file từ DỮ LIỆU GIẢ (không có dữ liệu thật) rồi so TỪNG Ô với mẫu đã duyệt
   trong tests/mau_chuan/. So: giá trị, font (tên, cỡ, đậm, nghiêng, gạch chân), canh lề, xuống dòng, định dạng số, viền, nền,
   ô gộp, độ rộng cột, chiều cao dòng, dòng ẩn, bộ lọc, vùng in, khổ giấy. Lệch 1 ô → thoát mã 1 (CI không cho phát hành).
   Đổi mẫu CÓ CHỦ Ý (vd bỏ 1 cột theo yêu cầu): chạy  python tests/kiemtra_mau.py --cap-nhat  rồi commit thư mục tests/mau_chuan/.
   Kiểm tra thêm: mọi nhãn trong bảng mã NDT phải có mã ở tool Sửa XML PC-08.
   Cần: pip install playwright openpyxl && python -m playwright install chromium"""
import asyncio, os, sys, json, glob, datetime, threading, http.server, functools, socketserver, tempfile
import openpyxl
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAU = os.path.join(ROOT, 'tests', 'mau_chuan')
CAPNHAT = '--cap-nhat' in sys.argv
FAIL = []
def ok(lab, cond, extra=''):
    print(('  ĐẠT  ' if cond else '  SAI  ') + lab + (f' — {extra}' if extra else ''))
    if not cond: FAIL.append(lab)
def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    h = functools.partial(Q, directory=os.path.join(ROOT, 'docs'))
    s = socketserver.TCPServer(('127.0.0.1', 0), h); threading.Thread(target=s.serve_forever, daemon=True).start()
    return s.server_address[1]

def rgb(c):
    try: return c.rgb if isinstance(c.rgb, str) else None
    except Exception: return None
def dump(path):
    """Ảnh chụp chuẩn của 1 file xlsx — chỉ những gì người nhận file nhìn thấy / in ra."""
    wb = openpyxl.load_workbook(path); out = {}
    for ws in wb.worksheets:
        ps = ws.sheet_properties.pageSetUpPr
        d = {'merged': sorted(str(r) for r in ws.merged_cells.ranges), 'filter': ws.auto_filter.ref, 'print': ws.print_area,
             'page': [ws.page_setup.orientation, ws.page_setup.paperSize, bool(ps and ps.fitToPage), ws.page_setup.fitToWidth, ws.page_setup.fitToHeight],
             'cols': {k: round(v.width, 2) for k, v in sorted(ws.column_dimensions.items()) if v.width},
             'rows': {str(k): round(v.height, 2) for k, v in sorted(ws.row_dimensions.items()) if v.height},
             'hidden': sorted(k for k, v in ws.row_dimensions.items() if v.hidden), 'cells': {}}
        for row in ws.iter_rows():
            for c in row:
                b = c.border; bs = [b.left.style, b.right.style, b.top.style, b.bottom.style]
                if c.value is None and not any(bs): continue
                v = c.value
                if isinstance(v, (datetime.datetime, datetime.date)): v = v.isoformat()
                f, a = c.font, c.alignment
                d['cells'][c.coordinate] = [v, f.name, f.sz, bool(f.b), bool(f.i), f.u, a.horizontal, a.vertical, bool(a.wrap_text),
                                            c.number_format, *bs, rgb(c.fill.fgColor) if c.fill and c.fill.fill_type else None]
        out[ws.title] = d
    return out
LB = ['giá trị', 'font', 'cỡ chữ', 'đậm', 'nghiêng', 'gạch chân', 'canh ngang', 'canh dọc', 'xuống dòng', 'định dạng số', 'viền trái', 'viền phải', 'viền trên', 'viền dưới', 'màu nền']
def diff(a, b):
    D = []
    for sn in sorted(set(a) | set(b)):
        if sn not in a: D.append(f'thừa sheet “{sn}”'); continue
        if sn not in b: D.append(f'thiếu sheet “{sn}”'); continue
        x, y = a[sn], b[sn]
        for k in ('merged', 'filter', 'print', 'page', 'cols', 'rows', 'hidden'):
            if x[k] != y[k]: D.append(f'{sn}: {k} khác — mẫu {x[k]} / nay {y[k]}')
        for addr in sorted(set(x['cells']) | set(y['cells']), key=lambda s: (len(s), s)):
            p, q = x['cells'].get(addr), y['cells'].get(addr)
            if p == q: continue
            if p is None: D.append(f'{sn}!{addr}: ô mới có “{q[0]}”'); continue
            if q is None: D.append(f'{sn}!{addr}: mất ô “{p[0]}”'); continue
            for i, (u, w) in enumerate(zip(p, q)):
                if u != w: D.append(f'{sn}!{addr}: {LB[i]} — mẫu “{u}” / nay “{w}”')
    return D

# ===== DỮ LIỆU GIẢ (tên, số định danh đều bịa) =====
SETUP = r"""()=>{
  // bỏ các bước hỏi / chặn tương tác — bộ này chỉ so NỘI DUNG FILE
  cccdGate=async()=>true; errGate=()=>true; gGate=()=>true; xsbdGate=()=>true; examBad=()=>false; examCheck=()=>({E:[],W:[]}); formLoad=async()=>null;
  const P=(i,loai,x)=>Object.assign({cccd:'0521'+String(90000000+i*7919).slice(0,8),loai,ord:i,srcs:['hoso'],biLoai:false,lyDo:'',gcTL:'',phuTrach:'',sbd:'',
    ten:['NGUYỄN VĂN AN','TRẦN THỊ BÌNH','LÊ VĂN CƯỜNG','PHẠM THỊ DUNG','HOÀNG VĂN EM','VÕ THỊ GẤM','ĐẶNG VĂN HÙNG','BÙI THỊ KIM','ĐỖ VĂN LỘC','HỒ THỊ MAI',
      'NGÔ VĂN NAM','DƯƠNG THỊ OANH','LÝ VĂN PHÚC','MAI THỊ QUỲNH','TÔ VĂN SƠN','LÂM THỊ THU','CAO VĂN UY','TẠ THỊ VÂN'][i-1],
    ns:String(1+i%27).padStart(2,'0')+'/'+String(1+i%12).padStart(2,'0')+'/'+(1975+i),dc:'Phường Quy Nhơn, tỉnh Gia Lai',sk:'x',hangHS:'',soGPLX:'',maDK:'52003-2026-'+i,soHS:String(100+i)},x||{});
  const S=[P(1,'moi'),P(2,'moi',{hangHS:'B'}),P(3,'moi'),P(4,'moi',{biLoai:true,lyDo:'Chưa xử lý vi phạm'}),P(5,'moi'),P(6,'moi',{hangHS:'C'}),P(7,'moi'),P(8,'moi'),
    P(9,'tl',{gcTL:'L'}),P(10,'tl',{gcTL:'H'}),P(11,'tl',{gcTL:'L+H'}),P(12,'tl',{gcTL:'D'}),P(13,'tl',{gcTL:'D',hangHS:'B'}),P(14,'tl',{gcTL:'H',hangHS:'A'}),
    P(15,'g',{gOrd:1}),P(16,'g',{gOrd:2,hangHS:'B'}),P(17,'g',{gOrd:3})];
  const c=Object.assign(defCourse(),{id:'kMAU',ten:'A1m-99',soKhoa:'99',maKhoa:'52017K269999',maBC2:'K26A9001 K26A9002',thoiGian:10,khaiGiang:'2026-11-24',beGiang:'2026-12-03',
    ngaySH:'2026-12-21',ngayKy:'2026-12-11',students:S,seq:30});
  c.xml={moi:{code:'K26A9001',maKH:'52003K26A9001',ten:'HẠNG A1M-99',file:'x.xml',recs:S.filter(s=>s.loai==='moi').map(s=>({id:s.cccd,ten:s.ten,ns:s.ns})),nmv:1},
         tl:{code:'K26A9002',maKH:'52003K26A9002',ten:'HẠNG A1M-99-TL',file:'y.xml',recs:S.filter(s=>s.loai==='tl').map(s=>({id:s.cccd,ten:s.ten,ns:s.ns})),nmv:1},
         g:{code:'K26A9003',maKH:'52003K26A9003',ten:'HẠNG A1M-98-G',file:'z.xml',recs:S.filter(s=>s.loai==='g').map(s=>({id:s.cccd,ten:s.ten,ns:s.ns})),nmv:1,kg:'2026-11-24',bg:'2026-12-03',tg:10}};
  c.locBL={m:{[S[8].cccd]:{v:'24/05/2026',file:'mau_LOCTL.xlsx',row:5,nd:'V-L'},[S[9].cccd]:{v:'26/10/2026',file:'mau_LOCTL.xlsx',row:6,nd:'V-H'}}};
  DB={courses:{kMAU:c},cur:'kMAU',sbdCfg:{dv1:'CÔNG AN TỈNH GIA LAI',dv2:'HỘI ĐỒNG SÁT HẠCH',tai:'CÔNG TY CP ĐÀO TẠO VÀ DỊCH VỤ GTVT BÌNH ĐỊNH'}};
  normalizeDB(); writeNow(); render();
  const nd={moi:'SH lần đầu',moiH:'Sát hạch H',L:'SH lại LT',H:'SH lại H',LH:'SH lại LT + H'};
  const live=S.filter(s=>!s.biLoai);
  window.__ex={khoaThi:'GLĐ-2026-K999',ngayThi:'21/12/2026',file:'GLĐ-2026-K999.xls',rows:live.map((s,i)=>({sbd:String(i+1),ten:s.ten,cmt:s.cccd,id:s.cccd,ns:s.ns,hang:'A1m',nd:nd[ndCls(s)],flags:[]}))};
  return [live.length, gList(false,c).length];
}"""
JOBS = [('BC1', 'exportBC1()'), ('BC2', 'exportBC2()'), ('TongHop', 'exportTongHop()'), ('DSSH', 'exportDSSH()'), ('PC08', 'exportPC08()'),
        ('SBD', 'exportSBD(window.__ex)'), ('SBD_LT', "exportSBDPart(window.__ex,'LT')"), ('SBD_HINH', "exportSBDPart(window.__ex,'H')"), ('BAOLUU', 'exportBaoLuu(window.__ex)')]

async def main():
    port = serve(); url = f'http://127.0.0.1:{port}/'; tmp = tempfile.mkdtemp()
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(accept_downloads=True)
        await ctx.add_init_script("()=>{ try{ localStorage.setItem('soSatHachA1_v1_nguoi','-'); }catch(e){} }")
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
        got = []
        async def on_dl(d):
            f = os.path.join(tmp, d.suggested_filename); await d.save_as(f); got.append(f)
        pg.on('download', lambda d: asyncio.ensure_future(on_dl(d)))
        await pg.goto(url); await pg.wait_for_timeout(1500)
        await pg.evaluate("()=>{ localStorage.clear(); localStorage.setItem('soSatHachA1_v1_nguoi','-'); }"); await pg.reload(); await pg.wait_for_timeout(1500)
        await pg.evaluate("()=>{ const d=document.querySelector('#dlg'); d&&d.open&&d.close(); }")
        n = await pg.evaluate(SETUP); ok('Dựng dữ liệu giả', n[0] == 16 and n[1] == 3, f'{n[0]} thí sinh, {n[1]} khóa ghép')
        files = {}
        for lab, js in JOBS:
            k0 = len(got)
            await pg.evaluate("()=>{ const d=document.querySelector('#dlg'); d&&d.open&&d.close(); }"); await pg.wait_for_timeout(400)   # chờ sự kiện “đóng” của hộp cũ chạy xong
            await pg.evaluate(f"()=>{{ window.__p={js}; }}")
            for _ in range(60):
                await pg.wait_for_timeout(250)
                await pg.evaluate("()=>{ const b=[...document.querySelectorAll('#dlgF button.pri')].find(x=>/^Xuất file$/.test(x.textContent.trim())); if(b) b.click(); }")
                if len(got) > k0 and await pg.evaluate("()=>window.__p&&Promise.race([window.__p.then(()=>true),new Promise(r=>setTimeout(()=>r(false),50))])"): break
            await pg.wait_for_timeout(400)
            new = got[k0:]
            stop = await pg.evaluate("()=>{ const d=document.querySelector('#dlg'); return d&&d.open&&/Dừng|Chưa xuất|không/i.test(document.querySelector('#dlgT').textContent)?document.querySelector('#dlgT').textContent+': '+document.querySelector('#dlgB').innerText.slice(0,300):''; }")
            ok(f'Xuất {lab}', bool(new) and not stop, stop or ', '.join(os.path.basename(f) for f in new))
            for f in new: files[os.path.basename(f)] = f
        # nhãn NDT ↔ bảng mã tool Sửa XML PC-08
        labels = await pg.evaluate("()=>NDT.map(x=>[x.ndsh,x.so])")
        pn = await ctx.new_page(); await pn.goto(url + 'Sua_NDSH_XML.html'); await pn.wait_for_timeout(1200)
        res = await pn.evaluate("L=>L.map(([l,so])=>[l,so,String(resolveLabel(l))])", labels)
        bad = [f'“{l}” → “{r}” (đúng phải là {so})' for l, so, r in res if r != str(so)]
        ok('Mọi nhãn bảng mã NDT có đúng mã ở tool Sửa XML PC-08', not bad, '; '.join(bad))
        ok('Không có lỗi JavaScript', not errs, errs[:3])
        await b.close()
    os.makedirs(MAU, exist_ok=True)
    seen = set()
    for name, f in sorted(files.items()):
        if not name.lower().endswith('.xlsx'): continue
        key = name[:-5]; seen.add(key); js = os.path.join(MAU, key + '.json'); cur = dump(f)
        if CAPNHAT or not os.path.exists(js):
            json.dump(cur, open(js, 'w', encoding='utf-8'), ensure_ascii=False, indent=0, sort_keys=True)
            print(f'  GHI  mẫu chuẩn {key}.json'); continue
        D = diff(json.load(open(js, encoding='utf-8')), json.loads(json.dumps(cur, ensure_ascii=False)))
        ok(f'So từng ô với mẫu chuẩn: {name}', not D, f'{len(D)} chỗ lệch: ' + ' | '.join(D[:12]) if D else '')
    for js in glob.glob(os.path.join(MAU, '*.json')):
        k = os.path.basename(js)[:-5]
        if k not in seen:
            if CAPNHAT: os.remove(js); print(f'  XÓA  mẫu cũ {k}.json')
            else: ok(f'Có xuất file ứng với mẫu chuẩn {k}', False, 'không còn xuất ra file này')
    print('KẾT QUẢ:', 'TẤT CẢ ĐẠT' if not FAIL else f'{len(FAIL)} mục SAI')
    sys.exit(1 if FAIL else 0)
asyncio.run(main())
