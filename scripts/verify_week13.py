"""Verify a fresh W13_demo replay through the built customer UI on localhost."""
import argparse
import csv
import json
import secrets
import socket
import sys
import tempfile
import threading
import time
from decimal import Decimal
from pathlib import Path

import httpx
import uvicorn
from playwright.sync_api import expect, sync_playwright

from plan_replay_week04 import ROOT, digest
sys.path.insert(0, str(ROOT))
from api.alerts import frozen
from api.app import create_app
from api.auth import Accounts
from api.data import ClickHouse, CONFIG


def verify(run_id, out, video=None):
    if video is not None and video.exists():
        raise FileExistsError(video)
    replay = json.loads((ROOT / 'artifacts/research' / (run_id+'.result.json')).read_text())
    assert replay['pass'] and replay['scenario']=='W13_demo' and replay['observed_windows']==192
    assert replay['run_id']==run_id and replay['actual_counts']=={'accepted':192, 'tail':4}
    baseline = json.loads((ROOT / 'research/week10/run-20261107/test.json').read_text())
    predictions = ROOT / baseline['predictions_path']
    assert digest(predictions)==baseline['predictions_sha256']
    with predictions.open(newline='') as file:
        day = [r for r in csv.DictReader(file) if r['source_local_time'].startswith('2014-06-01')
               and r['meter_id'] in ('MT_002','MT_003')]
    assert len(day)==192 and all(not r['injected_event_id'] for r in day)
    if not (ROOT / 'frontend/dist/index.html').is_file():
        raise RuntimeError('Build the frontend before running browser verification')
    out.mkdir(parents=True, exist_ok=False)
    config = json.loads(CONFIG.read_text())
    params = dict(start='2014-06-01', end='2014-06-02')
    with tempfile.TemporaryDirectory() as tmp, socket.socket() as sock:
        accounts = Accounts(Path(tmp) / 'accounts.sqlite3')
        password = secrets.token_urlsafe(24)
        accounts.create('qa_customer', password, meters=['MT_003'])
        accounts.create('qa_admin', password, role='admin')
        app = create_app(accounts, ClickHouse(config, demo_run=run_id))
        sock.bind(('127.0.0.1', 0))
        base = 'http://127.0.0.1:'+str(sock.getsockname()[1])
        server = uvicorn.Server(uvicorn.Config(app, log_level='warning', access_log=False))
        thread = threading.Thread(target=server.run, kwargs={'sockets':[sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if server.started: break
                time.sleep(.05)
            with httpx.Client(base_url=base, trust_env=False) as client:
                def headers(name):
                    login = client.post('/auth/login', json={'username':name,'password':password})
                    login.raise_for_status()
                    return {'Authorization':'Bearer '+login.json()['access_token']}
                admin = headers('qa_admin')
                user = headers('qa_customer')
                counts = {}
                for meter in ('MT_002','MT_003'):
                    route = f'/meters/{meter}/alerts'
                    response = client.get(route, params=params, headers=admin)
                    response.raise_for_status()
                    payload = response.json()
                    assert payload['metadata']['run_id']==run_id
                    expected = {r['source_local_time']:(Decimal(r['power_kw']),Decimal(r['threshold_kw']))
                                for r in day if r['meter_id']==meter and r['mad_alert']=='1'}
                    observed = {r['source_local_time']:(Decimal(r['power_kw']),Decimal(r['threshold_kw']))
                                for r in payload['items']}
                    assert observed==expected and len(observed)==len(payload['items'])
                    counts[meter] = len(observed)
                assert counts == {'MT_002':0,'MT_003':8}
                route = '/meters/MT_003/alerts'
                first = client.get(route, params=params, headers=user).json()['items'][0]
                write = route+'/'+str(first['window_start_ms'])+'/review'
                assert client.get('/meters/MT_002/alerts', params=params, headers=user).status_code==404
                assert client.get(route, params=params).status_code==401
                assert client.put(write, json={'version':0,'note':''}).status_code==401
                note = 'Đã kiểm tra số đo bằng 0 lúc 01:00.'
                with sync_playwright() as pw:
                    browser = pw.chromium.launch(channel='msedge', headless=True, slow_mo=400 if video else 0)
                    size = {'width':1366,'height':900}
                    options = dict(record_video_dir=tmp, record_video_size=size) if video else {}
                    context = browser.new_context(viewport=size,locale='vi-VN',**options)
                    page = context.new_page()
                    def caption(message):
                        if video is None:
                            return
                        page.evaluate("""message => {
                          let el=document.getElementById('demo-caption');
                          if (!el) {el=document.createElement('aside');el.id='demo-caption';document.body.append(el);}
                          el.style.cssText='position:fixed;bottom:0;left:0;right:0;padding:16px;text-align:center;background:#163f35;color:white;font:22px Arial;z-index:1000;pointer-events:none';
                          el.textContent=message;
                        }""",message)
                        page.wait_for_timeout(3200)
                    page.set_default_timeout(15000)
                    errors = []
                    page.on('pageerror', lambda error: errors.append(str(error)))

                    def open_alerts():
                        page.goto(base+'/ui/')
                        caption('Đăng nhập bằng tài khoản khách hàng được cấp công tơ MT_003.')
                        page.get_by_label('Tên đăng nhập').fill('qa_customer')
                        page.get_by_label('Mật khẩu').fill(password)
                        page.get_by_role('button', name='Đăng nhập →').click()
                        page.get_by_role('button', name='MT_003', exact=False).first.wait_for()
                        page.get_by_label('Từ ngày').fill('2014-06-01')
                        page.get_by_label('Đến hết ngày').fill('2014-06-01')
                        page.get_by_role('button',name='Xem dữ liệu').click()
                        caption('Chọn ngày 01/06/2014 để xem lại số đo UCI đã phát qua hệ thống.')
                        page.get_by_role('button',name='Xem MT_003').click()
                        expect(page.get_by_text('96 số đo',exact=True)).to_be_visible()
                        caption('Công tơ có 96 khoảng đo trong ngày, mỗi khoảng dài 15 phút.')
                        page.get_by_role('button',name='Xem cảnh báo').click()
                        return page.get_by_role('region',name='Cảnh báo tiêu thụ')

                    panel = open_alerts()
                    item = panel.get_by_role('article').first
                    expect(panel.get_by_role('article')).to_have_count(8)
                    expect(item.get_by_text(first['source_local_time'])).to_be_visible()
                    item.scroll_into_view_if_needed()
                    caption('Có tám khoảng liên tiếp ghi 0 kW. Mở khoảng đầu lúc 01:00 để ghi nhận.')
                    item.get_by_role('button',name='Xác nhận cảnh báo').click()
                    expect(item.get_by_text('Đã xác nhận',exact=True)).to_be_visible()
                    item.get_by_label('Ghi chú cá nhân').fill(note)
                    item.get_by_role('button',name='Lưu ghi chú').click()
                    expect(item.get_by_role('button',name='Lưu ghi chú')).to_be_disabled()
                    caption('Đã xác nhận và lưu ghi chú. Đăng xuất rồi mở lại để kiểm tra.')
                    page.get_by_role('button',name='Đăng xuất').click()
                    expect(page.get_by_label('Mật khẩu')).to_be_visible()
                    panel = open_alerts()
                    item = panel.get_by_role('article').first
                    expect(item.get_by_label('Ghi chú cá nhân')).to_have_value(note)
                    expect(item.get_by_text('Đã xác nhận',exact=True)).to_be_visible()
                    panel.evaluate("el => el.scrollIntoView({block:'start'})")
                    caption('Sau khi đăng nhập lại, ghi chú cá nhân và trạng thái xác nhận vẫn còn.')
                    if video:
                        page.locator('#demo-caption').evaluate('el => el.remove()')
                    page.screenshot(path=str(out/'alert-review.png'))
                    page.set_viewport_size({'width':390,'height':844})
                    expect(item.get_by_label('Ghi chú cá nhân')).to_be_visible()
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                    item.screenshot(path=str(out/'alert-mobile.png'))
                    assert client.get(route, params=params, headers=admin).json()['items'][0]['version']==0
                    assert client.delete('/admin/users/qa_customer/meters/MT_003', headers=admin).status_code==204
                    panel.get_by_role('button',name='Tải lại cảnh báo').click()
                    expect(page.get_by_text('Quyền xem công tơ đã thay đổi.',exact=False)).to_be_visible()
                    expect(page.get_by_role('region',name='Cảnh báo tiêu thụ')).to_have_count(0)
                    assert client.put(write, headers=user,json={'note':'','version':2}).status_code==404
                    assert not errors, errors
                    caption('Khi quyền xem bị thu hồi, cảnh báo cũng biến mất ở lần tải tiếp theo.')
                    recording = page.video
                    context.close()
                    if video:
                        import subprocess
                        import imageio_ffmpeg
                        video.parent.mkdir(parents=True,exist_ok=True)
                        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-n','-i',
                                        str(recording.path()),'-an','-c:v','libx264','-pix_fmt','yuv420p',
                                        '-movflags','+faststart',str(video)],check=True)
                    browser.close()
        finally:
            server.should_exit = True
            thread.join(10)
    result = dict(run_id=run_id, source_sha256=replay['source_sha256'], broker_confirmed=replay['broker_confirmed'],
                  windows=replay['observed_windows'], max_absolute_error=replay['max_absolute_error'],
                  model_lock=frozen()[3], k=frozen()[2], alerts_by_meter=counts, reference_points=len(day),
                  first_alert=first['source_local_time'], review_persisted_after_login=True,
                  private_notes=True, revoked_read_write_blocked=True, mobile_width=390, browser_errors=errors)
    (out/'verification.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-id',required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--video',type=Path,help='Write a captioned MP4 of the actual demo')
    args = parser.parse_args()
    verify(args.run_id,args.out,args.video)
