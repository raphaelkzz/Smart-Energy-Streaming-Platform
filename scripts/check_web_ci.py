"""Exercise the disposable GitHub Actions container with random, CI-only accounts."""
import os
from pathlib import Path

from playwright.sync_api import sync_playwright, expect


def check(browser, width, height):
    page=browser.new_page(viewport={'width':width,'height':height}, locale='vi-VN')
    page.set_default_timeout(12000)
    page_errors=[]
    page.on('pageerror',lambda error:page_errors.append(str(error)))
    page.goto('http://127.0.0.1:8123/ui/')
    def snap(name):
        # Only unfilled login or signed-in mock UCI pages. No user credentials in artifacts.
        page.screenshot(path=f'previews/{name}-{width}.png')
        if page.locator('html').evaluate('(e) => e.scrollWidth > e.clientWidth + 2'):
            raise AssertionError(f'Page overflows at {width}: {name}')
    def button(text):
        return page.get_by_role('button',name=text,exact=True)
    def login(user):
        page.get_by_label('Tên đăng nhập',exact=True).fill(user)
        page.get_by_label('Mật khẩu',exact=True).fill(os.environ['TEST_'+user.upper()])
        button('Đăng nhập →').click()
    def check_inbox(role, count, meters):
        bell = page.locator('.inbox-bell')
        expect(bell).to_contain_text(str(count))
        bell.click()
        dialog = page.get_by_role('dialog')
        expect(dialog.get_by_label('Lọc công tơ').locator('option')).to_have_count(meters + 1)
        expect(dialog.get_by_text('Tải lại', exact=True)).to_be_visible()
        snap('alerts-' + role)
        button('Đóng cảnh báo').click()
    expect(page.get_by_text('Chào mừng trở lại')).to_be_visible()
    snap('login')
    login('admin_dien')
    expect(page.locator('.adm-people')).to_be_visible()
    page.reload()
    expect(page.locator('.adm-people').get_by_text('demo_dien',exact=True)).to_be_visible()
    snap('admin')
    check_inbox('admin', 365, 20)
    button('Lakehouse').click()
    expect(page.get_by_text('Quy trình Airflow')).to_be_visible()
    snap('pipeline')
    button('Chất lượng').click()
    expect(page.get_by_text('Kiểm tra dữ liệu UCI')).to_be_visible()
    button('Nguồn gốc dữ liệu').click()
    button('Kỳ cảnh báo').click()
    expect(page.get_by_text('fact_alert · 365 dòng')).to_be_visible()
    page.locator('.control-room').scroll_into_view_if_needed()
    snap('lineage')
    button('Đăng xuất').click()
    expect(page.get_by_text('Chào mừng trở lại')).to_be_visible()
    page.reload()
    login('demo_dien')
    check_inbox('customer', 200, 2)
    button('Xem MT_002').click()
    button('So sánh theo tháng').click()
    expect(page.get_by_text('Tháng 6 · Tăng 1,67% so với tháng trước')).to_be_visible()
    page.locator('.lake-month').scroll_into_view_if_needed()
    snap('customer')
    button('Đăng xuất').click()
    expect(page.get_by_text('Đã đăng xuất.')).to_be_visible()
    assert not page_errors, page_errors
    page.close()
    print('PASS web',width,height)


if __name__=='__main__':
    if os.environ.get('GITHUB_ACTIONS')!='true':
        raise SystemExit('Requires disposable CI container')
    Path('previews').mkdir(exist_ok=True)
    with sync_playwright() as p:
        with p.chromium.launch(channel='chrome') as browser:
            check(browser,1440,940)
            check(browser,390,844)
